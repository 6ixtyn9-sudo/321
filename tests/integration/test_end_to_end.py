import json

import pytest

from soccer_factory.automation.model import MODEL_VERSION
from soccer_factory.cli import main


def test_end_to_end_fixture_mode(tmp_path, monkeypatch):
    output = tmp_path / "reports"
    state = tmp_path / "ledger.json"
    args = ["cli", "automation", "--action", "auto", "--date", "2026-12-27", "--as-of", "2026-12-27T06:00:00Z", "--mode", "fixture", "--fixture-dir", "tests/fixtures/automation", "--state", str(state), "--output", str(output), "--sports", "soccer", "--workers", "1", "--freeze-before-minutes", "90"]
    monkeypatch.setattr("sys.argv", args)
    main()
    assert state.exists()
    # No duplicate latest.json report: the ledger is the durable record and
    # latest.txt/latest.md are the human-readable diagnostics.
    assert not (output / "latest.json").exists()
    assert (output / "latest.txt").exists() and (output / "latest.md").exists()
    assert (output / "PICKS_2026-12-27.txt").exists()
    ledger = json.loads(state.read_text())
    assert len(ledger["fixtures"]) == 2
    assert all(row["model_version"] == MODEL_VERSION and row["freeze_before_minutes"] == 90 for row in ledger["fixtures"].values())
    # Only the compact calibration state is persisted in the ledger.
    assert "pairwise_comparisons" not in json.dumps(ledger.get("calibration", {}))
    text = (output / "latest.txt").read_text()
    assert "LIVE ACCURACY (SETTLED FROZEN PICKS ONLY)" in text
    assert "unproven_insufficient_settled_frozen_picks" in text


def test_live_mode_refusal(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["cli", "automation", "--mode", "live"])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 1
    assert "--confirm-live flag" in capsys.readouterr().err
