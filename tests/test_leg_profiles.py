"""Regressions for the edited hip, thigh and shin outlines."""

from dataclasses import replace
from itertools import product

import numpy as np
import pytest

from armature import labels, ridge, sets, shells, skeleton as K
from armature.parts import LAY
from armature.fit import Figure, bone, overlap, printability, tip_gaps
from armature.leg_profiles import PROFILES, _skin, parts
from armature.scale import S, real
from armature.solids import box
from armature.sets import sleek


def _extreme(site, limits, roundness, creases=(0, 1, 0)):
    profile = PROFILES[site]
    return [bound[end] for bound, end in zip(profile.limits, limits)] + [roundness]*3 + list(creases)


@pytest.mark.parametrize("site,gem", list(product(PROFILES, (False, True))))
def test_default_leg_profile_is_stock(site, gem):
    stock = sleek.build(gem=True) if gem else sets.load("sleek")
    assert parts(site, PROFILES[site].defaults, gem) == stock.worn[site]


@pytest.mark.parametrize("site,gem", list(product(PROFILES, (False, True))))
@pytest.mark.parametrize("end,roundness", [(0, 0), (1, 100), (1, 0)])
def test_edited_leg_shells_seat_and_print(site, gem, end, roundness):
    values = _extreme(site, [end]*9, roundness)
    made = parts(site, values, gem)
    front, back = (p.solid for p in made)
    assert overlap(front, back) < .01
    ports = K.PELVIS_PORTS if site == "pelvis" else K.LEG_PORTS
    gaps = tip_gaps(front, back, ports)
    assert min(gaps, default=30) > 1.0
    if site == "pelvis":
        assert len(gaps) == len(ports)
    stock = sets.load("sleek")
    mounted = replace(stock, worn=stock.worn | {site: made}).on(site)
    assert overlap(mounted, bone(site)) < 4.5
    assert abs(mounted.volume()-stock.on(site).volume()) > 5
    for part in made:
        assert len(part.solid.decompose()) == 1
        for printable in part.prints().values():
            assert len(printable.decompose()) == 1
            assert printability(printable.scale(S)) == (0, [])


@pytest.mark.parametrize("gem,neighbor", [(False, "hero"), (True, "sleek"), (True, "gem")])
def test_edited_legs_move_with_mixed_neighbors(gem, neighbor):
    stock = sleek.build(gem=True) if neighbor == "gem" else sets.load(neighbor)
    shapes = {site: parts(site, _extreme(site, [1]*9, 0), gem) for site in PROFILES}
    edited = Figure(replace(stock, worn=stock.worn | shapes))
    for site in PROFILES:
        mixed = Figure(replace(stock, worn=stock.worn | {site: shapes[site]}))
        for figure in (edited, mixed):
            for out, kick in product((0, 45, 90), (-60, 0, 45, 90, 100)):
                assert max(figure.leg(out, kick)) < .3, (site, out, kick)
            for bend, twist in product((-10, 0, 30, 60, 90), (0, 30)):
                assert figure.knee(bend, twist) < .3, (site, bend, twist)
            for pitch, roll in ((-27, 0), (27, 0), (0, -30), (0, 30)):
                assert figure.ankle(stock.end("foot"), pitch, roll) < 1.5
            for turn in (0, 30, K.WAIST_MAX):
                assert overlap(figure.hips, figure.torso_over_hips(turn)) < .3
            for shell in (figure.thigh, figure.shin):
                left = shell.translate((K.HIP_X, 0, 0))
                right = shell.mirror((1, 0, 0)).translate((-K.HIP_X, 0, 0))
                assert overlap(left, right) < .3


@pytest.mark.parametrize("site,gem", list(product(PROFILES, (False, True))))
def test_new_leg_faces_stay_over_supported_layers(site, gem):
    values = _extreme(site, [0, 0, 1, 1, 0, 0, 1, 0, 1], 0, creases=(1, 1, 1))
    _check_slope(site, values, gem)


def _check_slope(site, values, gem):
    mesh = _skin(site, tuple(values), gem).to_mesh64()
    tri = mesh.vert_properties[mesh.tri_verts, :3]
    normals = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    area = np.linalg.norm(normals, axis=1)
    inclined = (area > .001) & (np.ptp(tri[:, :, 1], axis=1) > .01)
    down = -1 if site == "thigh" else 1
    assert np.max(down*normals[inclined, 1]/area[inclined]) < np.sin(np.pi/4) + 1e-5


@pytest.mark.parametrize("gem", [False, True])
@pytest.mark.parametrize("roundness", [0, 40, 65, 100])
def test_shin_knee_rim_has_no_isolated_peaks(gem, roundness):
    values = _extreme("shin", [1]*9, roundness, creases=(1, 1, 1))
    made = parts("shin", values, gem)
    # Both shrouds end at their intended trim plane. The back has two
    # intentional prongs separated by the knee opening.
    for part, top, contours in zip(made, (5.2, 3), (1, 2)):
        assert part.solid.bounding_box()[4] == pytest.approx(top)
        upright = part.solid.rotate((90, 0, 0))
        for y in np.linspace(top-1.5, top-.015, 12):
            assert upright.slice(y).num_contour() == contours


@pytest.mark.parametrize("site,gem", list(product(PROFILES, (False, True))))
def test_each_leg_crease_changes_the_outline(site, gem):
    for i in range(3):
        values = PROFILES[site].defaults.copy()
        values[2*i] += 6
        baseline = _skin(site, values, gem)
        values[12+i] = 1
        creased = _skin(site, values, gem)
        assert (baseline-creased).volume()+(creased-baseline).volume() > .1


@pytest.mark.parametrize("gem,values", [
    (False, [61, 139, 131, 173, 131, 148, 38, 63, 124, 100, 100, 100, 1, 1, 1]),
    (False, [61, 127, 131, 173, 131, 148, 38, 63, 124, 100, 100, 100, 0, 1, 1]),
    (True, PROFILES["pelvis"].defaults[:9]+[100]*3+[0]*3),
    (False, [75, 139, 115, 153, 146, 163, 25, 79, 124, 75, 75, 75, 1, 0, 0]),
])
def test_pelvis_clearance_cannot_leave_a_bridge_or_loose_ear(gem, values):
    for part in parts("pelvis", values, gem):
        assert len(part.solid.decompose()) == 1
        assert part.solid.genus() == 0
        printable = next(iter(part.prints().values())).scale(S)
        assert len(printable.decompose()) == 1
        assert printability(printable) == (0, [])


@pytest.mark.parametrize("gem", [False, True])
def test_shin_flare_reaches_the_hem_and_mirrors_for_print(gem):
    profile = PROFILES["shin"]
    v = profile.defaults.copy()
    v[0] += 16  # Previous width limit. Existing shins still fit either leg.
    old = parts("shin", v, gem)
    assert all(p.side is None for p in old)
    v[0] = profile.limits[0][1]
    flared = parts("shin", v, gem)
    for before, after in zip(old, flared):
        def hem(part):
            return part.solid.rotate((90, 0, 0)).slice(-45).bounds()
        # Compare the finished shells within 0.4 printed mm of the bottom.
        assert (hem(after)[2]-hem(before)[2])*S > 5
        assert hem(after)[0] > -K.HIP_X
        assert abs(hem(after)[0]-hem(before)[0])*S < .5
        assert after.side == "left"
        printed = after.prints()
        left = printed[after.name+"_left"]
        right = printed[after.name+"_right"]
        # Only the two readable engravings may differ after reflection.
        l_cut = labels.cutter(after.name, "left", False, after.lay).rotate(LAY[after.lay])
        r_cut = labels.cutter(after.name, "right", True, after.lay).rotate(LAY[after.lay])
        a = left - r_cut.mirror((1, 0, 0))
        b = right.mirror((1, 0, 0)) - l_cut
        assert (a-b).volume() < 1e-6 and (b-a).volume() < 1e-6


def test_creased_shin_flare_has_no_steep_diagonals():
    # Wide ankle, narrow calf and quick changes in depth used to twist
    # individual triangles past 50 degrees even with supported layers.
    v = [233, 193, 129, 228, 130, 205, 84, 129, 167, 0, 0, 0, 1, 0, 0]
    _check_slope("shin", v, False)


@pytest.mark.parametrize("gem", [False, True])
@pytest.mark.parametrize("flared_panel", [0, 1])
def test_independent_shin_and_calf(gem, flared_panel):
    p = PROFILES["shin"]
    flare = _extreme("shin", [1]*9, 0, creases=(1, 0, 1))
    outlines = [p.defaults, p.defaults]
    outlines[flared_panel] = flare
    pair = parts("shin", outlines[0]+outlines[1], gem)
    for panel, values in enumerate(outlines):
        expected = parts("shin", values, gem)[panel]
        if panel == 0:
            assert pair[panel].solid is expected.solid
            assert pair[panel].side == ("left" if flared_panel == 0 else None)
        else:
            # Only the leading edges of the calf may be bevelled for the
            # shin. A mirrored shin requires its own mirrored rebate.
            assert pair[panel].side == "left"
            assert (pair[panel].solid - expected.solid).volume() < 1e-6
            cut = expected.solid - pair[panel].solid
            assert overlap(cut, box(-8, 8, -50, 8, -30, 5)) < 1e-6
            assert overlap(cut, box(-30, 30, -50, 8, -30, -10)) < 1e-6
            assert abs(pair[panel].solid.bounding_box()[3]-expected.solid.bounding_box()[3])*S < .5
        for m in pair[panel].prints().values():
            assert len(m.decompose()) == 1
            assert printability(m.scale(S)) == (0, [])
    assert overlap(pair[0].solid, pair[1].solid) < .01
    armor = sets.load("sleek")
    fig = Figure(replace(armor, worn=armor.worn | {"shin": pair}))
    for angle in (0, 45, 90):
        assert fig.knee(angle, 30) < .3
    for pitch, roll in ((-27, 0), (27, 0), (0, -30), (0, 30)):
        assert fig.ankle(armor.end("foot"), pitch, roll) < 1.5


def _check_shin_cover(pair):
    front, back = (p.solid for p in pair[:2])
    # Each strip has one designed opening. Check the exact endpoints and
    # full 0.6 mm width on BOTH uninterrupted runs, including the free edge.
    for z in (shells.MID, shells.MID-shells.LIP_OVER+.01):
        lip = front.slice(z)
        for x0, x1 in ((-35, -6), (6, 35)):
            side = lip ^ box(x0, x1, -50, 10, -10, 10).slice(z)
            port = K.LEG_PORTS[0][1]
            low = port - real(1.6 + 2.5 + 1.2) + (z - shells.MID)
            high = port + real(1.6 + .55)
            runs = sorted(side.decompose(), key=lambda c: c.bounds()[1])
            assert len(runs) == side.num_contour() == 2
            for run, (start, end) in zip(runs, ((-45.6, low), (high, 5.2))):
                assert run.bounds()[1::2] == pytest.approx((start, end))
                assert run.area() == pytest.approx((end-start)*real(.6))
    assert front.min_gap(back, 1) > real(.10)
    for retreat in np.linspace(0, shells.LIP_OVER, 7):
        assert overlap(front, back.translate((0, 0, -retreat))) < 1e-6


def test_stock_shin_covers_and_printed_calf_recipe():
    for key in ("hero", "sleek"):
        _check_shin_cover(sets.load(key).worn["shin"])
    _check_shin_cover(ridge.parts("shin", 10, 10, 3))
    front = [186, 160, 166, 160, 130, 166, 67, 141, 187, 0, 0, 0, 0, 0, 0]
    rear = [186, 228, *front[2:]]
    _check_shin_cover(parts("shin", front+rear, True))


@pytest.mark.parametrize("gem", [False, True])
def test_wide_calf_over_narrow_ankle_has_no_fin(gem):
    values = [144, 160, 206, 160, 183, 166, 87, 121, 167, 100, 100, 100, 1, 1, 1]
    front = parts("shin", values, gem)[0]
    lip = front.solid.slice(shells.MID)
    # Compare the strip with the actual side just in front of the root,
    # across the sharpest inward turn. A thin fin used to stick out 3 mm.
    flank = front.solid.slice(shells.MID+shells.GAP+shells.LIP_ROOT+.01)
    for y in np.arange(-34, -29, .25):
        strip = box(4, 35, y, y+.05, -10, 10).slice(0)
        assert ((lip ^ strip).bounds()[2]-(flank ^ strip).bounds()[2])*S < 1.5
    _check_slope("shin", values, gem)
    rear = _extreme("shin", [1]*9, 0)
    pair = parts("shin", values+rear, gem)
    _check_shin_cover(pair)
    for part in pair:
        assert printability(part.print_for("left").scale(S)) == (0, [])
