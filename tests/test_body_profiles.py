"""Check edited mounting surfaces, paired seams and the sloping outer skin."""
from dataclasses import replace
from itertools import product

import numpy as np
import pytest

from armature import ridge, sets
from armature.body_profiles import PROFILES, _shoulder_skin, _torso_skin, parts
from armature.fit import Figure, bone, overlap, printability, tip_gaps
from armature.parts import LAY
from armature.scale import S, real
from armature.sets import sleek
from armature.skeleton import CHEST_PORTS, WAIST_MAX


@pytest.mark.parametrize("site,gem", list(product(PROFILES, (False, True))))
def test_editable_body_default_is_stock(site, gem):
    stock = (sleek.build(gem=True) if gem else sets.load("sleek")).worn[site]
    assert parts(site, PROFILES[site].defaults, gem) == stock


def _extreme(site, upper):
    profile = PROFILES[site]
    return [limit[upper] for limit in profile.limits[:9]] + [100 if upper else 0]*3 + [1]*3


@pytest.mark.parametrize("site,gem,upper", list(product(PROFILES, (False, True), (False, True))))
def test_body_profiles_preserve_mounts_and_print_direction(site, gem, upper):
    p = PROFILES[site]
    values = _extreme(site, upper)
    changed = parts(site, values, gem)[0]
    assert changed.solid.genus() == 0 and len(changed.solid.decompose()) == 1
    assert overlap(changed.solid, bone("upper_arm" if site == "upper_arm" else "chest")) < 4.5
    printed = (changed.solid + changed.supports).rotate(LAY[changed.lay]).scale(S)
    assert len(printed.decompose()) == 1 and printability(printed) == (0, [])
    if site == "chest":
        upright = changed.solid.rotate((90, 0, 0))
        for y in np.arange(1.3, 20, .25):
            assert upright.slice(y).offset(-real(.4)).num_contour() == 1, y

    # Check the actual exterior faces before the cutters add the plug and bed web.
    if site == "upper_arm":
        skin = _shoulder_skin(p, values, gem)
    else:
        skin = _torso_skin(p, values, gem, 1 if site == "chest" else -1)
    _check_slope(skin, changed.lay)


def _check_slope(skin, lay):
    mesh = skin.rotate(LAY[lay]).to_mesh()
    tri = mesh.vert_properties[mesh.tri_verts][:, :, :3]
    normals = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    areas = np.linalg.norm(normals, axis=1)
    inclined = (areas > .001) & (np.ptp(tri[:, :, 2], axis=1) > .01)
    assert np.max(-normals[inclined, 2] / areas[inclined]) <= np.sin(np.pi/4) + 1e-5


@pytest.mark.parametrize("site,gem", list(product(PROFILES, (False, True))))
def test_crease_reshapes_each_body_station(site, gem):
    values = _extreme(site, True)
    values[9:] = [75, 75, 75, 0, 0, 0]
    smooth = parts(site, values, gem)[0].solid
    for station in range(3):
        creased = values.copy()
        creased[12+station] = 1
        changed = parts(site, creased, gem)[0].solid
        assert (smooth - changed).volume() + (changed - smooth).volume() > .1


@pytest.mark.parametrize("gem, upper", list(product((False, True), repeat=2)))
def test_edited_body_clears_mixed_neighbors(gem, upper):
    stock = sets.load("sleek")
    saved = {site: parts(site, _extreme(site, upper), gem) for site in PROFILES}
    for alternate in (False, True):
        mix = dict(stock.worn)
        if alternate:
            mix["upper_arm"] = ridge.parts("upper_arm", 10, 10, 1)
        else:
            mix["chest"] = ridge.parts("chest", 10, 10, 1)
            mix["chest_back"] = ridge.parts("chest_back", 10, 10, 1)
        for site in (("chest", "chest_back") if alternate else ("upper_arm",)):
            mix[site] = saved[site]
        figure = Figure(replace(stock, worn=mix))
        front, back = figure.armor.on("chest"), figure.armor.on("chest_back")
        assert overlap(front, back) < .01
        # A flush contact along the lap has no volume and can still bind.
        assert front.min_gap(back, 1) > real(.2)
        assert not tip_gaps(front, back, CHEST_PORTS), "two torso plugs share a hole"
        for raised, forward in product((0, 30, 60, 90, 100), range(0, 360, 45)):
            assert figure.arm(raised, forward, padded=True) < .3, (raised, forward)
        if alternate:
            for turn in (0, 30, WAIST_MAX):
                assert overlap(figure.torso_over_hips(turn), figure.hips) < .3
        else:
            for bend in (-25, 0, 20, 45, 60, 75, 90):
                assert figure.elbow(stock.on("forearm"), bend, 90, 0, padded=True) < .3


@pytest.mark.parametrize("site,gem", list(product(PROFILES, (False, True))))
def test_each_handle_and_roundness_changes_the_shell(site, gem):
    profile = PROFILES[site]
    values = profile.defaults.copy()
    values[9:12] = [74]*3
    base = parts(site, values, gem)[0].solid
    for index, (_, hi) in enumerate(profile.limits[:9]):
        moved = values.copy()
        moved[index] = hi
        changed = parts(site, moved, gem)[0].solid
        assert (base - changed).volume() + (changed - base).volume() > 1, index
    rounded = values[:9] + [100]*3 + values[12:]
    square = values[:9] + [0]*3 + values[12:]
    a = parts(site, rounded, gem)[0].solid
    b = parts(site, square, gem)[0].solid
    assert (a - b).volume() + (b - a).volume() > 1


@pytest.mark.parametrize("gem", [False, True])
def test_short_square_shoulder_flare_prints_from_the_round_base(gem):
    # Move the widest, deepest section down, then pinch in the dome.
    # Setting all controls to the same end misses the twisted diagonals.
    p = PROFILES["upper_arm"]
    ends = (1, 1, 0, 0, 1, 0, 0, 0, 0)
    values = [limit[end] for limit, end in zip(p.limits, ends)] + [0]*6
    _check_slope(_shoulder_skin(p, values, gem), "stand")


@pytest.mark.parametrize("gem", [False, True])
def test_shoulders_end_in_one_cap_without_pointed_tips(gem):
    p = PROFILES["upper_arm"]
    for values in (p.defaults, _extreme("upper_arm", False), _extreme("upper_arm", True)):
        solid = parts("upper_arm", values, gem)[0].solid.rotate((90, 0, 0))
        for y in np.arange(-3, solid.bounding_box()[5], .15):
            section = solid.slice(y)
            assert section.num_contour() == 1, y
            assert section.offset(-real(.4)).num_contour() == 1, y
