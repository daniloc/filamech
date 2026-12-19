"""Fit and printing checks for the helmet and boot outline editors."""

from dataclasses import replace

import numpy as np
import pytest

from armature import sets
from armature.end_profiles import PROFILES, parts
from armature.fit import Figure, overlap, printability
from armature.scale import S
from armature.sets import sleek
from armature.skeleton import ANKLE_H, FOOT_BED, HEAD_BED


def varied(profile, corner, rounding):
    values = [limit[choice] for choice, limit in zip(corner, profile.limits)]
    for i in range(7, 9):
        values[i] = max(values[i], values[i-1] + profile.gap)
    return values + [rounding]*3 + [1, 1, 1]


def check_bed_facing_shell(site, solid):
    mesh = solid.to_mesh()
    tri = mesh.vert_properties[:, :3][mesh.tri_verts]
    normal = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    area2 = np.linalg.norm(normal, axis=1)
    # Test the new sidewalls and crown away from the stock cup interior.
    x, y, z = tri.transpose(2, 0, 1)
    outside = (x.max(axis=1) < -8.5) | (x.min(axis=1) > 8.5)
    if site == "head":
        outside |= y.min(axis=1) > 17
    inclined = outside & (area2 > .1) & (np.ptp(z, axis=1) > .01)
    assert np.max(-normal[inclined, 2] / area2[inclined]) <= np.sin(np.pi/4) + .0001


@pytest.mark.parametrize("site", ["head", "foot"])
@pytest.mark.parametrize("gem", [False, True])
def test_outline_defaults_are_stock(site, gem):
    assert parts(site, PROFILES[site].defaults, gem) == sleek.build(gem).end(site).parts


@pytest.mark.parametrize("site", ["head", "foot"])
@pytest.mark.parametrize("gem", [False, True])
def test_each_outline_handle_shapes_the_solid(site, gem):
    profile = PROFILES[site]
    stock = parts(site, profile.defaults, gem)[0].solid
    for index in (*range(9), 9, 12, 13, 14):
        values = profile.defaults.copy()
        if index == 9:
            values[9:12] = [0]*3
        else:
            values[index] = profile.limits[index][1]
        variant = parts(site, values, gem)[0].solid
        assert (variant - stock).volume() + (stock - variant).volume() > 1, index


@pytest.mark.parametrize("site", ["head", "foot"])
@pytest.mark.parametrize("gem", [False, True])
@pytest.mark.parametrize("corner,rounding", [
    ((0,)*9, 100),
    ((1,)*9, 0),
    ((0, 1, 0, 1, 0, 1, 1, 0, 1), 75),
    ((1, 0, 1, 0, 1, 0, 0, 1, 0), 40),
])
def test_reshaped_ends_print_and_clear_mixed_armor(site, gem, corner, rounding):
    profile = PROFILES[site]
    edited = parts(site, varied(profile, corner, rounding), gem)
    stock = sets.load("sleek").end(site)
    end = replace(stock, parts=edited)
    check_bed_facing_shell(site, edited[0].solid)
    for part in edited:
        assert len(part.solid.decompose()) == 1
        for solid in part.prints().values():
            assert printability(solid.scale(S)) == (0, [])
    if site == "head":
        helmet, visor = [p.solid for p in edited]
        assert helmet.bounding_box()[2] == pytest.approx(HEAD_BED)
        # The visor is seated by small crush ribs and keeps a clear back.
        stock_helmet, stock_visor = [p.solid for p in stock.parts]
        assert .5 < overlap(helmet, visor) <= overlap(stock_helmet, stock_visor) + .01
        low, high = stock.nod
        poses = ([dict(nod=a) for a in (low, 0, high)] + [dict(turn=a) for a in (45, 90, 180)]
                 + [dict(tilt=a) for a in (-20, 20)] + [dict(nod=15, turn=45)])
        for armor in ("sleek", "hero"):
            fig = Figure(sets.load(armor))
            assert max(fig.head(end, **pose) for pose in poses) < 1.5
    else:
        bounds = edited[0].solid.bounding_box()
        assert bounds[1] == pytest.approx(-ANKLE_H)
        assert bounds[2] == pytest.approx(FOOT_BED)
        for armor in ("sleek", "hero"):
            fig = Figure(sets.load(armor))
            roll = fig.armor.limits["ankle_roll"]
            poses = ((-27, 0), (0, 0), (27, 0), (0, -roll), (0, roll))
            assert max(fig.ankle(end, pitch, r) for pitch, r in poses) < 1.5
