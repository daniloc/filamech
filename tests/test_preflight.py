"""Printed units, actual travel and separation of crush ribs from hard collisions."""
from dataclasses import replace

import pytest

from armature import sets
from armature.fit import bone, overlap
from armature.parts import Part
from armature.preflight import analyze
from armature.scale import S, real
from armature.solids import box


def _pair(dx, **options):
    # One printed mm on each side, 2 mm apart on the insertion axis.
    # Well away from the skeleton so the only possible snag is on the mate.
    front = box(30, 31, 0, 1, 0, 1).scale(real(1))
    back = front.translate((real(dx), 0, real(2)))
    parts = [Part("shin_front", front), Part("shin_back", back)]
    result = analyze({"shin": parts}, **options)
    return next(row for row in result if row.fixed == "shin_back")


def test_collision_midway_even_though_both_endpoints_clear():
    row = _pair(0, tolerance_mm=0, offset_mm=0, step_mm=.25)
    assert row.status == "collision"
    assert row.gap_mm == 0
    assert row.at_mm == pytest.approx(2)
    assert row.overlap_mm3 == pytest.approx(1)
    assert row.contacts == row.press_mm3 == 0


def test_tolerance_and_sideways_offset_are_independent():
    row = _pair(1.2, tolerance_mm=.12, offset_mm=.1)
    assert row.status == "risk"
    assert row.gap_mm == pytest.approx(.2)
    assert row.shifted_gap_mm == pytest.approx(.1)
    assert row.shift_mm == (.1, 0., 0.)
    assert row.margin_mm == pytest.approx(-.02)
    assert row.overlap_mm3 == 0
    straight = _pair(1.2, tolerance_mm=.12, offset_mm=0)
    assert straight.status == "clear"
    assert straight.shifted_gap_mm == straight.gap_mm
    assert straight.margin_mm == pytest.approx(.08)
    assert row.samples == 5*straight.samples


def test_gap_search_does_not_clip_large_clearances():
    assert _pair(4.5).gap_mm == pytest.approx(3.5)


def test_press_features_are_recorded_and_peg_cores_still_checked():
    armor = sets.load("sleek")
    checks = analyze(armor.worn, tolerance_mm=.05, offset_mm=.05)
    assert len(checks) == 16
    assert all(row.status != "collision" for row in checks)
    by_pair = {(c.moving, c.fixed): c for c in checks}
    grip = by_pair["gauntlet", "forearm bone"]
    assert grip.contacts == 8
    assert grip.press_span_mm == pytest.approx(.195, abs=.001)
    assert grip.press_mm3 == pytest.approx(overlap(armor.on("forearm"), bone("forearm"))*S**3)
    pad = by_pair["shoulder", "upper_arm bone"]
    assert pad.contacts == 2
    assert pad.press_mm3 > 0
    assert by_pair["thigh_back", "thigh bone"].press_mm3 > 0
    assert by_pair["chest_front", "chest_back"].gap_mm > .2
    # Isolate the particular rib pocket that bound on the first printed kit.
    ribs = by_pair["chest_back", "chest ribs"]
    assert ribs.gap_mm == pytest.approx(.352, abs=.001)
    assert ribs.shifted_gap_mm == pytest.approx(.305, abs=.001)
    assert ribs.contacts == 0
    # Larger offsets hit the solid portion of a peg even after shaving the ribs.
    back = analyze({"chest_back": armor.worn["chest_back"]}, tolerance_mm=0, offset_mm=.2)
    stem = next(c for c in back if c.fixed == "chest bone")
    assert stem.status == "risk" and stem.gap_mm > .14 and stem.shifted_gap_mm == 0


def test_unexpected_material_cannot_hide_behind_press_contact():
    shoulder, = sets.load("sleek").worn["upper_arm"]
    lump = box(-1, 1, -15, -13, 3, 7)
    row, = analyze({"upper_arm": [replace(shoulder, solid=shoulder.solid+lump)]})
    assert row.contacts == 2
    assert row.status == "collision" and row.overlap_mm3 > 0


@pytest.mark.parametrize("options", [
    {"step_mm": 0}, {"step_mm": float("nan")}, {"offset_mm": -1}, {"tolerance_mm": float("inf")},
])
def test_invalid_parameters(options):
    with pytest.raises(ValueError):
        analyze({}, **options)


def test_unknown_sites_rejected_and_trim_skipped():
    with pytest.raises(ValueError):
        analyze({"head": []})
    assert analyze({"shin": [Part("trim", box(0, 1, 0, 1, 0, 1), color="trim")]}) == []


def test_original_cuff_ribs_register_as_press_instead_of_hard_contact():
    from armature import skeleton
    from armature.solids import rod, union

    end = -skeleton.FOREARM + .3
    bore = box(-6.7, 6.7, end-1, 0, -5.5, 5.5)
    shell = box(-8, 8, end, -20, -7, 7) - bore
    ribs = union(rod(.35, (k*6.7, end+2, z), "y", 12, 12) for k in (-1, 1) for z in (-3, 3))
    result, = analyze({"forearm": [Part("gauntlet", shell+ribs)]}, offset_mm=0)
    assert result.contacts == 4 and result.press_span_mm == pytest.approx(.10)
    assert result.overlap_mm3 == 0
