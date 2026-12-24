"""Saved recipes and experimental assembly options from the command line."""
import json
import sys

import pytest

from armature import cli, inspect_fit


def test_torso_plugs_press_in_three_separate_ports(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["armature", "preflight", "--site", "chest_back",
                                     "--step", ".25", "--json"])
    with pytest.raises(SystemExit) as result:
        cli.main()
    assert result.value.code == 0
    report = json.loads(capsys.readouterr().out)
    assert report["settings"]["step_mm"] == .25
    checks = {(r["moving"], r["fixed"]): r for r in report["checks"]}
    assert checks["chest_front", "chest bone"]["contacts"] == 4
    assert checks["chest_back", "chest bone"]["contacts"] == 2
    assert checks["chest_front", "chest_back"]["gap_mm"] > .2
    assert checks["chest_back", "chest ribs"]["status"] == "clear"
    assert checks["chest_front", "chest ribs"]["status"] == "risk"


def test_preflight_checks_both_sides_of_asymmetric_design(tmp_path, monkeypatch, capsys):
    path = tmp_path / "design.json"
    slots = {"forearmL": ["gem", 5, 5, 0, 1, 0], "forearmR": ["ridge", 4, 4, 0, 0, 0]}
    path.write_text(json.dumps(dict(version=1, slots=slots)))
    monkeypatch.setattr(sys, "argv", ["armature", "preflight", str(path), "--site", "forearm",
                                     "--offset", "0", "--tolerance", ".2"])
    with pytest.raises(SystemExit) as result:
        cli.main()
    assert result.value.code == 0
    output = capsys.readouterr().out
    assert "gauntlet L" in output and "gauntlet R" in output
    assert "Check retention" in output


def test_preflight_refuses_missing_or_bare_slots():
    with pytest.raises(ValueError, match="missing or invalid slot"):
        inspect_fit.checks(dict(version=1, slots={}), site="thigh")
    slots = {name: ["bare", 5, 5, 0, 0, 0] for name in ("chest", "chest_back")}
    with pytest.raises(ValueError, match="no fitted armor"):
        inspect_fit.checks(dict(version=1, slots=slots), site="chest")
