"""Regressions for the edited hip, thigh and shin outlines."""

from dataclasses import replace
from itertools import product

import numpy as np
import pytest

from armature import sets, skeleton as K
from armature.fit import Figure, bone, overlap, printability, tip_gaps
from armature.leg_profiles import PROFILES, _skin, parts
from armature.scale import S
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
        assert (left-right.mirror((1, 0, 0))).is_empty()


def test_creased_shin_flare_has_no_steep_diagonals():
    # Wide ankle, narrow calf and quick changes in depth used to twist
    # individual triangles past 50 degrees even with supported layers.
    v = [233, 193, 129, 228, 130, 205, 84, 129, 167, 0, 0, 0, 1, 0, 0]
    _check_slope("shin", v, False)
