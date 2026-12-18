"""The written spec has to match the code, and `armature check` has to tell a part that fits from one that doesn't."""
from armature import check, sets, spec
from armature.joint import BED
from armature.parts import TURN
from armature.scale import S
from armature.solids import box, write_stl


def test_spec_files_are_current():
    for path, text in spec.files().items():
        assert path.read_text() == text, f"{path.name} is stale: run `armature spec`"


def test_spec_is_in_printed_millimetres():
    s = spec.spec()
    assert s["joint"]["ball_d"] == 8.0 and s["joint"]["squeeze_per_side"] == 0.3
    assert s["bones"]["thigh"]["ports"][0]["axis"] == "x" and s["bones"]["shin"]["ports"][0]["axis"] == "z"


def as_modelled(solid, site, path):
    """Write a shell the way an outside part arrives: at printed size, around the bone's own STL."""
    write_stl(solid.rotate(TURN.get(site, (0, 0, 0))).translate((0, 0, -BED)).scale(S), path, drop=False)
    return path


def test_check_passes_a_shell_that_fits(tmp_path):
    front = sets.load("sleek").worn["thigh"][0].solid
    passed, report = check.run(as_modelled(front, "thigh", tmp_path / "thigh.stl"), "thigh")
    assert passed, report


def test_check_fails_a_block(tmp_path):
    passed, report = check.run(as_modelled(box(-8, 8, -30, -5, -8, 8), "thigh", tmp_path / "block.stl"), "thigh")
    assert not passed and "seat_on_their_bones" in report
