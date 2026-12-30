"""Adversarial hardening tests for the automation runner and calibration.

These tests attack the guarantees the system claims: the ledger is
append-only and tamper-evident, fixture mode can never write canonical
state, frozen decisions settle exactly once, calibration never learns from
the future or from superseded models, experimental sports stay opt-in, and
an ESPN outage degrades loudly without touching published picks.
"""

import inspect
import json
import math
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

import pytest
import requests

from factory321 import cli
from factory321.automation import model, runner, sports_model
from factory321.automation.calibration import (
    Calibration,
    Observation,
    frozen_observations,
    merge_observations,
    probability_bin,
)
from factory321.automation.presentation import _ticket_day
from factory321.automation.runner import DEFAULT_STATE, load_state, run
from factory321.automation.source import (
    ESPN_BASE,
    Client,
    Fixture,
    SourceError,
    espn_url,
    parse_espn,
)

FIXTURES = Path("tests/fixtures/automation")
PRE = datetime(2026, 12, 26, 10, tzinfo=UTC)
RUN_NOW = datetime(2026, 12, 27, 6, tzinfo=UTC)


def execute(tmp_path, action="predict", now=RUN_NOW, **kwargs):
    return run(
        action=action,
        target=date(2026, 12, 27),
        days=1,
        leagues="all",
        mode="fixture",
        state_path=tmp_path / "ledger.json",
        output=tmp_path / "reports",
        fixture_dir=FIXTURES,
        now=now,
        **kwargs,
    )


def valid_record(**overrides):
    record = {
        "league": "espn:999",
        "league_name": "Northland First Division",
        "league_path": "espn/999",
        "fixture_id": "2001",
        "home": "Alpha",
        "away": "Beta",
        "kickoff_utc": "2026-12-27T15:00:00+00:00",
        "original_kickoff_utc": "2026-12-27T15:00:00+00:00",
        "issued_at": "2026-12-26T10:00:00+00:00",
        "market": "1x2",
        "selection": "1",
        "probability": 0.7,
        "raw_probability": 0.7,
        "baseline": 0.4,
        "result": "pending",
        "score": None,
        "sport": "soccer",
        "model_version": model.MODEL_VERSION,
    }
    record.update(overrides)
    return record


def write_ledger(tmp_path, records):
    state = {"schema_version": 1, "fixtures": {f"{row['league']}:{row['fixture_id']}": row for row in records}}
    path = tmp_path / "ledger.json"
    path.write_text(json.dumps(state))
    return path


# --------------------------------------------------------------------------
# Ledger integrity: corrupt or tampered state is rejected, never rewritten
# --------------------------------------------------------------------------


def test_corrupt_ledger_json_is_rejected_and_left_untouched(tmp_path):
    path = tmp_path / "ledger.json"
    path.write_text("{this is not json")
    before = path.read_bytes()
    with pytest.raises(ValueError):
        load_state(path)
    with pytest.raises(ValueError):
        execute(tmp_path)
    assert path.read_bytes() == before


@pytest.mark.parametrize(
    "mutate",
    [
        lambda row: row.update(probability=1.5),
        lambda row: row.update(probability=-0.1),
        lambda row: row.update(probability=float("nan")),
        lambda row: row.update(probability=float("inf")),
        lambda row: row.update(probability="0.7"),
        lambda row: row.update(probability=True),
        lambda row: row.update(baseline=2),
        lambda row: row.update(raw_probability=1.2),
        lambda row: row.update(result="banana"),
        lambda row: row.update(score=[1]),
        lambda row: row.update(score=[-1, 0]),
        lambda row: row.update(score=[True, 0]),
        lambda row: row.update(score="2-0"),
        lambda row: row.update(kickoff_utc="2026-12-27T15:00:00"),
        lambda row: row.update(kickoff_utc="not-a-date"),
        lambda row: row.update(selection="9"),
        lambda row: row.update(market="moneyline"),
        lambda row: row.update(sport="tennis"),
        lambda row: row.update(home=""),
        lambda row: row.pop("selection"),
    ],
)
def test_tampered_ledger_records_are_rejected(tmp_path, mutate):
    record = valid_record()
    mutate(record)
    path = write_ledger(tmp_path, [record])
    before = path.read_bytes()
    with pytest.raises(ValueError):
        load_state(path)
    assert path.read_bytes() == before


def test_ledger_key_mismatch_is_rejected(tmp_path):
    path = tmp_path / "ledger.json"
    record = valid_record()
    path.write_text(json.dumps({"schema_version": 1, "fixtures": {"espn:999:9999": record}}))
    with pytest.raises(ValueError, match="invalid prediction ledger record"):
        load_state(path)


def test_run_refuses_to_overwrite_tampered_ledger(tmp_path):
    record = valid_record(probability=9.9)
    path = write_ledger(tmp_path, [record])
    before = path.read_bytes()
    with pytest.raises(ValueError, match="probability"):
        execute(tmp_path)
    assert path.exists() and path.read_bytes() == before


def test_wrong_schema_version_is_rejected(tmp_path):
    path = tmp_path / "ledger.json"
    path.write_text(json.dumps({"schema_version": 99, "fixtures": {}}))
    with pytest.raises(ValueError, match="invalid prediction ledger"):
        load_state(path)


# --------------------------------------------------------------------------
# Fixture mode can never touch canonical outputs, even via aliasing tricks
# --------------------------------------------------------------------------


def test_fixture_mode_refuses_canonical_state_via_symlink(tmp_path):
    link = tmp_path / "ledger-link.json"
    link.symlink_to(Path.cwd() / DEFAULT_STATE)
    with pytest.raises(ValueError, match="canonical ledger"):
        run(action="predict", target=date(2026, 12, 27), days=1, leagues="all", mode="fixture",
            state_path=link, output=tmp_path / "reports", fixture_dir=FIXTURES, now=PRE)


def test_fixture_mode_refuses_canonical_picks_via_dotdot_path(tmp_path):
    sneaky = Path("data/automation/../automation/reports")
    with pytest.raises(ValueError, match="canonical picks"):
        run(action="predict", target=date(2026, 12, 27), days=1, leagues="all", mode="fixture",
            state_path=tmp_path / "ledger.json", output=sneaky, fixture_dir=FIXTURES, now=PRE)


# --------------------------------------------------------------------------
# Freeze cutoff boundary (kickoff 2026-12-27T15:00Z, 60-minute freeze)
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("now", "allowed"),
    [
        (datetime(2026, 12, 27, 13, 59, 59, tzinfo=UTC), True),
        (datetime(2026, 12, 27, 14, 0, 0, tzinfo=UTC), True),
        (datetime(2026, 12, 27, 14, 0, 1, tzinfo=UTC), False),
    ],
)
def test_freeze_cutoff_boundary_second_precision(tmp_path, now, allowed):
    _report, ok = execute(tmp_path, now=now)
    assert ok
    record = load_state(tmp_path / "ledger.json")["fixtures"].get("espn:999:2001")
    assert (record is not None) is allowed


# --------------------------------------------------------------------------
# Double settlement can never rewrite a graded decision
# --------------------------------------------------------------------------


def test_double_settlement_is_a_no_op():
    record = valid_record()
    runner._grade(record, (2, 0), "espn", PRE)
    settled_at = record["settled_at"]
    runner._grade(record, (0, 5), "espn", PRE + timedelta(days=1))
    runner._void(record, "late cancellation", "espn", PRE + timedelta(days=2))
    runner._hold(record, "disagreement")
    assert record["result"] == "win"
    assert record["score"] == [2, 0]
    assert record["settled_at"] == settled_at


def test_void_is_terminal():
    record = valid_record()
    runner._void(record, "cancelled", "espn", PRE)
    runner._grade(record, (2, 0), "espn", PRE + timedelta(days=1))
    assert record["result"] == "void" and record["score"] is None


# --------------------------------------------------------------------------
# Calibration: no future leakage, no invalid inputs, no stale-model feedback
# --------------------------------------------------------------------------


def _obs(probability, actual=True, *, source="walk_forward", day=date(2026, 12, 1), kickoff=None, settled_at=None, issued_at=None, selection="1", market="1x2", key=None, home="Alpha", away="Beta"):
    return Observation(
        "soccer", market, selection, probability, actual, key or f"test:{day}:{selection}:{probability}",
        day, home, away, kickoff, source, settled_at, issued_at,
    )


@pytest.mark.parametrize("value", [1.5, -0.1, math.nan, math.inf, True, "0.5", None])
def test_probability_bin_rejects_invalid_probabilities(value):
    with pytest.raises(ValueError):
        probability_bin(value)


def test_calibration_fit_ignores_invalid_and_mismatched_observations():
    kickoff = datetime(2026, 12, 1, 15, tzinfo=UTC)
    settled = kickoff + timedelta(hours=3)
    valid = _obs(0.7, kickoff=kickoff, settled_at=settled, issued_at=kickoff - timedelta(days=1), source="frozen", key="espn:999:1")
    observations = [
        valid,
        _obs(1.5, key="espn:999:2"),
        _obs(math.nan, key="espn:999:3"),
        _obs(0.5, selection="9", key="espn:999:4"),
        _obs(0.5, market="moneyline", key="espn:999:5"),
        _obs(True, key="espn:999:6"),
    ]
    curve = Calibration.fit(observations, sports=("soccer",)).curve("soccer", "1x2")
    assert curve.n == 1 and curve.fixtures == 1


def test_calibration_as_of_excludes_future_settlement_and_future_fixtures():
    kickoff = datetime(2026, 12, 1, 15, tzinfo=UTC)
    frozen = _obs(0.7, kickoff=kickoff, settled_at=kickoff + timedelta(hours=5), issued_at=kickoff - timedelta(days=1), source="frozen", key="espn:999:1")
    future = _obs(0.7, day=date(2026, 12, 10), kickoff=datetime(2026, 12, 10, 15, tzinfo=UTC), key="espn:999:2")
    as_of = datetime(2026, 12, 1, 18, tzinfo=UTC)  # before the 20:00 settlement
    assert Calibration.fit([frozen, future], sports=("soccer",), as_of=as_of).curve("soccer", "1x2").n == 0
    # Once settled_at is in the past relative to as_of, the frozen pick counts.
    later = Calibration.fit([frozen], sports=("soccer",), as_of=kickoff + timedelta(hours=6))
    assert later.curve("soccer", "1x2").n == 1


def test_frozen_observations_reject_future_issue_and_post_kickoff_issue():
    base = valid_record(result="win", score=[2, 0], settled_at="2026-12-27T17:00:00+00:00")
    assert len(frozen_observations([base], as_of=datetime(2026, 12, 28, tzinfo=UTC))) == 1
    # Issued after kickoff: not a legitimate pre-match frozen pick.
    late = {**base, "issued_at": "2026-12-27T16:00:00+00:00"}
    assert frozen_observations([late], as_of=datetime(2026, 12, 28, tzinfo=UTC)) == []
    # Settled in the future relative to as_of: not yet learnable.
    assert frozen_observations([base], as_of=datetime(2026, 12, 27, 16, 0, tzinfo=UTC)) == []


def test_frozen_observations_reject_score_result_mismatch():
    record = valid_record(result="win", score=[0, 2], settled_at="2026-12-27T17:00:00+00:00")
    assert frozen_observations([record]) == []


def test_legacy_model_picks_do_not_feed_current_calibration():
    settled = "2026-12-27T17:00:00+00:00"
    legacy = valid_record(result="win", score=[2, 0], settled_at=settled,
                          model_version_at_issuance="soccer-dynamic", model_version=model.MODEL_VERSION)
    assert frozen_observations([legacy]) == []
    current = valid_record(result="win", score=[2, 0], settled_at=settled)
    assert len(frozen_observations([current])) == 1


def test_merge_observations_drops_conflicting_outcomes_for_same_event():
    day = date(2026, 12, 1)
    first = _obs(0.7, actual=True, day=day, key="espn:999:1")
    conflict = _obs(0.7, actual=False, day=day, key="espn:999:1")
    assert merge_observations([first, conflict]) == []


def test_prior_results_never_use_same_day_or_future_results():
    def finished(day, fixture_id):
        return Fixture("espn:999", fixture_id, "Alpha", "Beta", day, datetime.combine(day, time(15), UTC), "finished", (1, 0))

    rows = [finished(date(2026, 12, 25), "1"), finished(date(2026, 12, 26), "2"), finished(date(2026, 12, 28), "3")]
    allowed = model.prior_results(rows, date(2026, 12, 27), as_of_day=date(2026, 12, 26))
    assert [row.fixture_id for row in allowed] == ["1"]


def test_historical_observations_respect_the_as_of_day():
    def finished(day, fixture_id):
        return Fixture("espn:999", fixture_id, "Alpha", "Beta", day, datetime.combine(day, time(15), UTC), "finished", (2, 0))

    def canned(fixture, history, as_of_day=None):
        return model.Forecast(
            {"1x2": {"1": 0.6, "X": 0.25, "2": 0.15}}, {"1x2": {"1": 0.4, "X": 0.3, "2": 0.3}},
            1.5, 1.0, 0.0, len(history), 3, 3, 5, 5,
        )

    rows = [finished(date(2026, 12, 1), "1"), finished(date(2026, 12, 2), "2"), finished(date(2026, 12, 5), "5"), finished(date(2026, 12, 10), "10")]
    from factory321.automation.calibration import historical_observations

    # as_of Dec 5: the Dec 5 fixture itself (same-day) and the future Dec 10
    # fixture are both excluded; Dec 1 has no prior history to learn from.
    observations = historical_observations(rows, "soccer", canned, model.outcome, as_of_day=date(2026, 12, 5))
    assert {item.fixture_key for item in observations} == {"espn:999:2"}


# --------------------------------------------------------------------------
# Soccer top-band shrink: top band pulled toward baseline, mid band untouched
# --------------------------------------------------------------------------


def test_top_band_shrink_pulls_leaders_toward_baseline_only():
    baseline = {"1x2": {"1": 0.45, "X": 0.27, "2": 0.28}}
    raw = {"1x2": {"1": 0.85, "X": 0.08, "2": 0.07}}
    shrunk = model._shrink_top_band(raw, baseline)["1x2"]
    assert baseline["1x2"]["1"] < shrunk["1"] < raw["1x2"]["1"]
    assert sum(shrunk.values()) == pytest.approx(1)
    mid = {"1x2": {"1": 0.55, "X": 0.25, "2": 0.20}}
    assert model._shrink_top_band(mid, baseline) == mid


def test_forecast_raw_probabilities_are_shrunk_and_coherent():
    from factory321.automation.espn import _fixture

    payload = json.loads((FIXTURES / "events.json").read_text())
    rows = [_fixture(final) for final in parse_espn(payload, date(2026, 12, 27), espn_url(date(2026, 12, 27))) if final.league_id == "999"]
    target = next(row for row in rows if row.fixture_id == "2001")
    value = model.forecast(target, rows, as_of_day=date(2026, 12, 26))
    assert value is not None
    # Unshrunk, Alpha's home probability was ~0.85; the shrink pulls it well below.
    assert value.raw_probabilities["1x2"]["1"] < 0.70
    assert sum(value.raw_probabilities["1x2"].values()) == pytest.approx(1)
    # Derived double-chance stays coherent with the shrunk singles.
    singles = value.raw_probabilities["1x2"]
    assert value.raw_probabilities["double_chance"]["1X"] == pytest.approx(singles["1"] + singles["X"])


# --------------------------------------------------------------------------
# Picks date split at the SAST midnight boundary
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("kickoff_utc", "sast_day"),
    [
        ("2026-12-27T21:59:59+00:00", date(2026, 12, 27)),
        ("2026-12-27T22:00:00+00:00", date(2026, 12, 28)),
        ("2026-12-27T22:30:00+00:00", date(2026, 12, 28)),
        ("2027-01-01T21:59:00+00:00", date(2027, 1, 1)),
        ("2027-01-01T22:01:00+00:00", date(2027, 1, 2)),
    ],
)
def test_ticket_day_sast_midnight_boundary(kickoff_utc, sast_day):
    assert _ticket_day({"kickoff_utc": kickoff_utc}) == sast_day
    assert runner._ticket_day({"kickoff_utc": kickoff_utc}) == sast_day


# --------------------------------------------------------------------------
# Single-provider risk: malformed/partial payloads and host fallback
# --------------------------------------------------------------------------


def _response(status, content=b""):
    result = requests.Response()
    result.status_code = status
    result._content = content
    return result


def test_parse_espn_rejects_malformed_payloads():
    with pytest.raises(SourceError):
        parse_espn({}, date(2026, 12, 27), "https://example.test")
    with pytest.raises(SourceError):
        parse_espn({"events": "not-a-list"}, date(2026, 12, 27), "https://example.test")
    with pytest.raises(SourceError):
        parse_espn([], date(2026, 12, 27), "https://example.test")


def test_parse_espn_skips_malformed_events_but_keeps_valid_ones():
    payload = json.loads((FIXTURES / "scoreboard-20261227.json").read_text())
    valid = payload["events"][0]
    payload["events"] = [None, "junk", {}, {"competitions": []}, valid]
    finals = parse_espn(payload, date(2026, 12, 27), espn_url(date(2026, 12, 27)))
    assert len(finals) == 1 and finals[0].score == (2, 0)


def test_client_falls_back_to_alternate_host_on_403(monkeypatch):
    calls = []

    def get(url, **kwargs):
        calls.append(url)
        return _response(403) if url.startswith(ESPN_BASE) else _response(200, b'{"events":[]}')

    client = Client(sleep=lambda _: None)
    monkeypatch.setattr(client.session, "get", get)
    snapshot = client.get(f"{ESPN_BASE}/all/scoreboard?dates=20261227")
    assert "site.web.api.espn.com" in snapshot.url
    assert len(calls) == 2


def test_client_reports_failure_when_both_hosts_fail(monkeypatch):
    monkeypatch.setattr(Client().session, "get", lambda url, **kw: _response(403))
    client = Client(sleep=lambda _: None)
    monkeypatch.setattr(client.session, "get", lambda url, **kw: _response(403))
    with pytest.raises(SourceError, match="alternate ESPN host"):
        client.get(f"{ESPN_BASE}/all/scoreboard?dates=20261227")


def test_client_rejects_empty_bodies_after_retries(monkeypatch):
    client = Client(sleep=lambda _: None)
    monkeypatch.setattr(client.session, "get", lambda url, **kw: _response(200, b""))
    with pytest.raises(SourceError, match="empty response"):
        client.get(f"{ESPN_BASE}/all/scoreboard?dates=20261227")


def test_client_refuses_non_espn_hosts_without_any_request(monkeypatch):
    called = []
    client = Client(sleep=lambda _: None)
    monkeypatch.setattr(client.session, "get", lambda url, **kw: called.append(url) or _response(200, b"{}"))
    with pytest.raises(SourceError, match="only ESPN"):
        client.get("https://example.test/scoreboard")
    assert called == []


# --------------------------------------------------------------------------
# Degraded reporting: ESPN down preserves frozen picks, fails loudly
# --------------------------------------------------------------------------


def test_source_outage_preserves_picks_and_reports_unavailable(tmp_path, monkeypatch):
    _report, ok = execute(tmp_path)
    assert ok
    picks_path = tmp_path / "reports" / "PICKS_2026-12-27.txt"
    before = picks_path.read_bytes()
    ledger_before = (tmp_path / "ledger.json").read_text()

    def unavailable(*args, **kwargs):
        raise SourceError("ESPN unavailable for test")

    monkeypatch.setattr(runner, "discover", unavailable)
    monkeypatch.setattr(runner, "_espn", unavailable)
    failed, ok = run(action="auto", target=date(2026, 12, 27), days=1, leagues="all", mode="live",
                     state_path=tmp_path / "ledger.json", output=tmp_path / "reports",
                     now=datetime.now(UTC), sports="soccer", workers=1)
    assert not ok
    assert failed["source_status"] == "unavailable"
    assert failed["errors"]
    assert picks_path.read_bytes() == before
    fixtures = load_state(tmp_path / "ledger.json")["fixtures"]
    assert set(fixtures) == {"espn:999:2001", "espn:999:2002"}
    assert all(row["result"] == "pending" for row in fixtures.values())
    assert json.loads(ledger_before)["fixtures"].keys() == fixtures.keys()


def test_no_latest_json_is_generated(tmp_path):
    report, ok = execute(tmp_path)
    assert ok
    assert not (tmp_path / "reports" / "latest.json").exists()
    assert (tmp_path / "reports" / "latest.txt").exists()
    assert (tmp_path / "reports" / "latest.md").exists()
    assert (tmp_path / "reports" / "benchmark.json").exists()
    assert report["accuracy_evidence"]["basis"] == "settled_frozen_picks_only"
    assert report["accuracy_evidence"]["live_accuracy_status"] == "unproven_insufficient_settled_frozen_picks"
    assert report["accuracy_evidence"]["walk_forward_replay_observations"] > 0
    assert report["metrics"]["overall"]["evidence"] == "settled_frozen_picks_only"


# --------------------------------------------------------------------------
# Sports scope: all sports by default, explicit lists narrow the run
# --------------------------------------------------------------------------


def test_defaults_are_all_sports_everywhere(monkeypatch):
    assert inspect.signature(run).parameters["sports"].default == "all"
    monkeypatch.setattr("sys.argv", ["cli", "automation"])
    assert cli.parse_args().sports == "all"
    from factory321.automation.sports import requested_sports

    assert requested_sports() == ("soccer", "nba", "nfl", "nhl")
    assert requested_sports("") == ("soccer", "nba", "nfl", "nhl")
    assert requested_sports("all") == ("soccer", "nba", "nfl", "nhl")
    assert requested_sports("soccer") == ("soccer",)


def test_discovery_scope_matches_requested_sports(tmp_path, monkeypatch):
    seen = []

    def fake_discover(client, target, days, now, workers, sports=("soccer",)):
        seen.append(sports)
        raise SourceError("stop after capture")

    monkeypatch.setattr(runner, "discover", fake_discover)
    kwargs = {"action": "predict", "target": date(2027, 1, 2), "days": 1, "leagues": "all", "mode": "live",
              "now": datetime.now(UTC), "client": object(), "workers": 1}
    run(state_path=tmp_path / "a" / "ledger.json", output=tmp_path / "a" / "reports", **kwargs)
    run(state_path=tmp_path / "b" / "ledger.json", output=tmp_path / "b" / "reports", sports="soccer", **kwargs)
    assert seen == [("soccer", "nba", "nfl", "nhl"), ("soccer",)]


def test_previously_frozen_experimental_pick_still_settles_on_soccer_only_run(tmp_path):
    nba = {
        "league": "espn:nba", "league_name": "NBA", "league_path": "espn/nba", "fixture_id": "nba-1",
        "home": "Strong", "away": "Weak", "kickoff_utc": "2026-12-26T15:00:00+00:00",
        "issued_at": "2026-12-26T10:00:00+00:00", "market": "winner", "selection": "home",
        "probability": 0.7, "raw_probability": 0.7, "baseline": 0.5, "result": "pending",
        "score": None, "sport": "nba", "model_version": sports_model.MODEL_VERSION,
    }
    path = write_ledger(tmp_path, [nba])
    report, ok = run(action="settle", target=date(2026, 12, 27), days=1, leagues="all", mode="fixture",
                     state_path=path, output=tmp_path / "reports", fixture_dir=FIXTURES,
                     now=datetime(2026, 12, 27, 18, tzinfo=UTC), sports="soccer", workers=1)
    assert ok, report["errors"]
    assert report["predictions"] == []
    settled = [row for row in report["settlements"] if row["league"] == "espn:nba"]
    assert settled, "pending NBA pick must be inside the settlement scope of a soccer-only run"
    assert settled[0]["result"] == "pending"  # no NBA final in the soccer fixture feed
    assert "final not found" in settled[0].get("hold_reason", "")


# --------------------------------------------------------------------------
# Ledger calibration compaction keeps restore fidelity without the bloat
# --------------------------------------------------------------------------


def test_compacted_calibration_summary_restores_same_curves(tmp_path):
    observations = [_obs(0.7, index < 2, key=f"espn:999:{index}", home=f"Home {index}", away=f"Away {index}") for index in range(20)]
    summary = Calibration.fit(observations, sports=("soccer",)).summary()
    assert "pairwise_comparisons" in summary["scopes"]["soccer:1x2"]  # full report form
    path = tmp_path / "ledger.json"
    path.write_text(json.dumps({"schema_version": 1, "fixtures": {}, "calibration": summary}))
    loaded = load_state(path)["calibration"]
    scope = loaded["scopes"]["soccer:1x2"]
    assert "pairwise_comparisons" not in scope
    assert "band_comparisons" not in scope
    assert "rank_inversions" not in scope
    restored = Calibration.from_summary(loaded)
    assert restored.curve("soccer", "1x2").active
    assert restored.curve("soccer", "1x2").n == 20


def test_legacy_soccer_picks_are_retained_tagged_not_deleted(tmp_path):
    legacy = valid_record(model_version="soccer-dynamic", form={}, selection_evidence={})
    path = write_ledger(tmp_path, [legacy])
    loaded = load_state(path)
    record = loaded["fixtures"]["espn:999:2001"]
    assert record["model_version"] == model.MODEL_VERSION
    assert record["model_version_at_issuance"] == "soccer-dynamic"
    # And their outcomes are excluded from current-model calibration feedback once settled.
    settled = {**record, "result": "win", "score": [2, 0], "settled_at": "2026-12-27T17:00:00+00:00"}
    assert frozen_observations([settled]) == []


def test_unknown_model_receipts_without_evidence_are_still_removed(tmp_path):
    record = valid_record(model_version="some-unknown-model")
    path = write_ledger(tmp_path, [record])
    state = load_state(path)
    assert state["fixtures"] == {}
    assert state["_dropped_records"] == [f"{record['league']}:{record['fixture_id']}"]
