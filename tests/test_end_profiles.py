"""Fit and printing checks for the helmet and boot outline editors."""

from dataclasses import replace

import numpy as np
import pytest
from manifold3d import JoinType, Manifold

from armature import sets, visor
from armature.end_profiles import PROFILES, _helmet_guard, boot_bulk, parts
from armature.fit import Figure, overlap, printability
from armature.scale import S, real
from armature.sets import sleek
from armature.shells import PLUG_FIT
from armature.skeleton import ANKLE_H, FOOT_BED, HEAD_BED
from armature.solids import box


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


@pytest.mark.parametrize("gem", [False, True])
def test_each_helmet_handle_shapes_the_solid(gem):
    site = "head"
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


@pytest.mark.parametrize("gem", [False, True])
def test_crown_moves_the_top_and_keeps_the_visor_connected(gem):
    p = PROFILES["head"]
    low = varied(p, (0,)*9, 75)
    high = varied(p, (1,)*9, 75)
    cap, lens = parts("head", low, gem)
    tall, _ = parts("head", high, gem)
    assert (tall.solid.bounding_box()[4]-cap.solid.bounding_box()[4])*S > 4
    assert len(lens.solid.decompose()) == 1
    assert printability(lens.solid.scale(S)) == (0, [])
    assert .5 < overlap(cap.solid, lens.solid)


@pytest.mark.parametrize("gem", [False, True])
@pytest.mark.parametrize("lens", [
    [0, 144, 14, 35, 18], [0, 192, 90, -11, 18],
    [1, 160, 90, 11, 12], [2, 90, 46, -33, 18], [3, 160, 80, 16, 32],
])
def test_visor_fits_pinched_helmet_and_prints(gem, lens):
    values = varied(PROFILES["head"], (0,)*9, 100)
    helmet, insert = parts("head", values+lens, gem)
    for part in (helmet, insert):
        assert len(part.solid.decompose()) == 1
        assert part.solid.genus() == int(part is helmet)  # one release slot
        assert printability(part.solid.scale(S)) == (0, [])
    check_bed_facing_shell("head", helmet.solid)
    assert .5 < overlap(helmet.solid, insert.solid) < 1.83
    assert overlap(helmet.solid, insert.solid.translate((0, 0, 20))) == pytest.approx(0)
    _, low, back, _, high, _ = insert.solid.bounding_box()
    # The bars carry crush ribs of radius .3. The cross has no ribs at
    # either vertical extreme, and the T has them only along its top.
    center = 10+lens[3]/(10*S)
    half = lens[2]/(20*S)-PLUG_FIT
    assert low == pytest.approx(center-half-(.3 if lens[0] in (0, 1) else 0), abs=.002)
    assert high == pytest.approx(center+half+(.3 if lens[0] != 2 else 0), abs=.002)
    if lens[1] == 192:
        assert (sleek.VISOR_BACK-back)*S > 3.5
        assert len(insert.solid.slice(back+.15).decompose()) == 2
        mesh = insert.solid.to_mesh()
        a, b, c = mesh.vert_properties[mesh.tri_verts, :3].transpose(1, 0, 2)
        n = np.cross(b-a, c-a)
        # The bridge is horizontal. Each sloped face up to it must be self-supporting.
        sloped = (np.maximum(abs(b[:, 2]-a[:, 2]), abs(c[:, 2]-a[:, 2])) > .01)
        assert np.all(-n[sloped, 2] <= np.hypot(n[sloped, 0], n[sloped, 1]) + .0001)
    else:
        assert back == pytest.approx(sleek.VISOR_BACK)


def test_visor_defaults_reproduce_original_and_strokes_change_both_parts():
    from armature.visor import DEFAULT
    profile = PROFILES["head"].defaults
    assert parts("head", profile+list(DEFAULT)) == parts("head", profile)
    narrow = parts("head", profile+[3, 130, 80, 0, 12])
    bold = parts("head", profile+[3, 130, 80, 0, 32])
    assert narrow[0].solid.volume() > bold[0].solid.volume()
    assert narrow[1].solid.volume() < bold[1].solid.volume()


@pytest.mark.parametrize("gem", [False, True])
def test_boot_dial_grows_outward_and_keeps_a_blunt_toe(gem):
    sizes = []
    for bulk in (0, 25, 50, 75, 100):
        boot, = parts("foot", [bulk], gem)
        body = boot.solid
        x0, y0, z0, x1, _, z1 = body.bounding_box()
        assert (y0, z0) == pytest.approx((-ANKLE_H, FOOT_BED))
        sizes.append((x1-x0, z1-z0, body.volume()))
        # The sole follows the toe and heel around all four corners.
        # The centre still has the full length of the runner.
        tread = body ^ box(-40, 40, y0, y0+3.3, -20, 20)
        assert tread.slice((z0+z1)/2).bounds()[::2] == pytest.approx((x0, x1))
        for z in (z0+.1, z1-.1):
            low, _, high, _ = tread.slice(z).bounds()
            assert low > x0+2 and high < x1-2
        # A vertical nose stands above the sole, even on the short runner.
        nose = body ^ box(x1-1, x1, -ANKLE_H, 0, -20, 20)
        assert (nose.bounding_box()[4]-y0)*S > 4
        check_bed_facing_shell("foot", body)
        for solid in boot.prints().values():
            assert len(solid.decompose()) == 1
            assert printability(solid.scale(S)) == (0, [])
    assert np.all(np.diff(sizes, axis=0) > 0)
    assert parts("foot", [50], gem) == sleek.build(gem).end("foot").parts


def test_old_stretched_boot_loads_as_a_coordinated_profile():
    legacy = [119, 105, 129, 93, 116, 41, 14, 191, 251, 14, 14, 14, 0, 1, 0]
    assert boot_bulk(legacy) == 27
    assert parts("foot", legacy, True)[0].solid.volume() == pytest.approx(
        parts("foot", [27], True)[0].solid.volume())
    for bad in ([True], [-1], [101], [35.5], [0, 1], legacy[:-1]+[2]):
        with pytest.raises(ValueError):
            parts("foot", bad)


def test_high_wraparound_and_pinched_brow_preserve_a_continuous_crown():
    p = PROFILES["head"]
    for corner in ((0,)*9, (1, 1, 0, 0, 1, 1, 1, 0, 1), (0, 0, 1, 1, 0, 0, 1, 0, 1)):
        raw = varied(p, corner, 100)
        safe = _helmet_guard(raw, [0, 192, 90, 11, 18])
        p.sections(safe)
        assert safe[2] >= 192
        for i in (0, 1):
            dy = safe[7+i] - safe[6+i]
            assert abs(safe[i*2+2] - safe[i*2]) <= 1.3*dy+4
            assert abs(safe[i*2+3] - safe[i*2+1]) <= .85*dy+3
        shell = parts("head", raw+[0, 192, 90, 11, 18])[0].solid
        # A support ramp drawn past the centre used to flare the last
        # closing ring into a sharp horizontal horn at the back.
        top = shell.bounding_box()[4]
        tip = shell ^ box(-40, 40, top-.05, top+.05, -40, 40)
        assert tip.bounding_box()[3] < 2


@pytest.mark.parametrize("gem", [False, True])
@pytest.mark.parametrize("lens", [
    [0, 192, 90, 11, 18], [1, 160, 46, 33, 12], [2, 160, 90, 11, 32], [3, 160, 90, -11, 32],
])
def test_full_visor_lip_on_low_crowns(gem, lens):
    # Check the actual remaining material at the rim, including where
    # it wraps around the temples. A single intact solid isn't enough.
    values = varied(PROFILES["head"], (0,)*9, 0)
    shell, _ = parts("head", values+lens, gem)
    hole, _, drop = visor._outline(lens)
    rim = hole.offset(real(.8), JoinType.Round) - hole
    floor = visor._floor(drop)
    required = Manifold.extrude(rim, 60).translate((0, 0, HEAD_BED)) ^ floor
    required -= floor.translate((0, 0, real(1.9)))
    assert (required - shell.solid).volume() < .001


@pytest.mark.parametrize("gem", [False, True])
@pytest.mark.parametrize("lens", [
    list(visor.DEFAULT), [0, 144, 14, -35, 18], [0, 144, 14, 35, 18],
    [0, 192, 90, 11, 18], [1, 160, 46, 33, 12], [2, 90, 46, -33, 12], [3, 160, 90, 11, 12],
])
def test_visor_can_be_pushed_out_from_inside_chin(gem, lens):
    from armature.shells import neck_socket
    from armature.solids import rod

    helmet, insert = parts("head", PROFILES["head"].defaults+lens, gem)
    assert helmet.solid.genus() == 1
    assert overlap(visor.push_slot(lens), neck_socket()) < 1e-6
    # Sweep a 0.8 mm wire with a 1 mm bent end up into the slot, then
    # push the lens forward by 0.7 mm. The pin should touch only the lens.
    y = 10+real(lens[3]/10)
    r = real(.4)
    z = visor.BACK - real(1) - r
    entry = box(-r, r, -15, y+r, z-r, visor.BACK-.05)
    assert overlap(entry, helmet.solid+insert.solid) < 1e-6
    stem = rod(r, (0, -15, z), "y", y+15)
    tip = rod(r, (0, y, z), "z", real(1)+r)
    for travel in np.linspace(0, real(.7), 5):
        pusher = (stem+tip).translate((0, 0, travel))
        assert overlap(pusher, helmet.solid) < 1e-6
        assert overlap(pusher, insert.solid.translate((0, 0, travel))) < 1e-6
        assert overlap(pusher, insert.solid.translate((0, 0, travel-.1))) > .05


@pytest.mark.parametrize("gem", [False, True])
def test_integral_visor_has_no_release_slot(gem):
    assert sleek.visor(insert=False, gem=gem).genus() == 0
