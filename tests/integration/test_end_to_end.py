import json

import pytest

from soccer_factory.automation.model import MODEL_VERSION
from soccer_factory.cli import main


def test_end_to_end_fixture_mode(tmp_path, monkeypatch):
    output = tmp_path / "reports"
    state = tmp_path / "ledger.json"
    args = ["cli", "automation", "--action", "auto", "--date", "2026-12-27", "--as-of", "2026-12-26T10:00:00Z", "--mode", "fixture", "--fixture-dir", "tests/fixtures/automation", "--state", str(state), "--output", str(output), "--sports", "soccer", "--workers", "1", "--freeze-before-minutes", "90"]
    monkeypatch.setattr("sys.argv", args)
    main()
    assert state.exists() and (output / "latest.json").exists()
    assert (output / "PICKS_2026-12-27.txt").exists()
    assert len(json.loads(state.read_text())["fixtures"]) == 2
    report = json.loads((output / "latest.json").read_text())
    assert report["discovery"]["source"] == "espn"
    assert report["freeze_before_minutes"] == 90
    assert all(row["model_version"] == MODEL_VERSION and row["freeze_before_minutes"] == 90 for row in report["predictions"])


def test_live_mode_refusal(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["cli", "automation", "--mode", "live"])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 1
    assert "--confirm-live flag" in capsys.readouterr().err
