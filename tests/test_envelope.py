"""The neutral shells and the editable gauntlet must stay closed and printable."""
import json
import shutil
import subprocess
from itertools import product

import numpy as np
import pytest

from armature import armory, build, sets
from armature.fit import Figure, bone, overlap, printability, tilt_limit
from armature.scale import S, real
from armature.sets import sleek


@pytest.mark.parametrize("gem", [False, True])
def test_envelope_has_continuous_walls(gem):
    armor = sleek.build(gem=True) if gem else sets.load("sleek")
    for site, parts in armor.worn.items():
        for p in parts:
            assert len(p.solid.decompose()) == 1
            assert p.solid.genus() == int(site == "forearm"), p.name
    # The corners of the waist pocket used to break through the outer skin.
    front = armor.on("chest").rotate((90, 0, 0))
    for y in np.arange(1.3, 20, .25):
        assert front.slice(y).offset(-real(.4)).num_contour() == 1, y


def test_unedited_profile_matches_base():
    a = sets.load("sleek").on("forearm")
    b = armory.resolve("forearmL", ["sleek", 5, 5, 0, 1, 0, *sleek.SPANS])[0].solid
    assert (a - b).is_empty() and (b - a).is_empty()
    with pytest.raises(ValueError):
        armory.resolve("forearmR", ["sleek", 5, 5, 0, 1, 0, *([0] * 6)])


@pytest.mark.parametrize("spans", list(product(*sleek.SPAN_LIMITS)))
def test_gauntlet_range(spans):
    sleeve = sleek.gauntlet(spans)
    m = sleeve.rotate((90, 0, 0)).scale(S)
    assert len(m.decompose()) == 1 and printability(m) == (0, [])
    assert overlap(sleeve, bone("forearm")) < 4.5
    fig = Figure(sets.load("sleek"))
    for bend in (-25, 0, 45, 90):
        assert fig.elbow(sleeve, bend, 90, 0, padded=True) < .3


SHAPED = [150, 150, 150, 150, 165, 165, 15, 85, 147, 0, 100, 26, 0, 1, 0]


def test_legacy_independent_sections_and_crease():
    sleeve = armory.resolve("forearmL", ["sleek", 5, 5, 0, 1, 0, *SHAPED])[0].solid
    upright = sleeve.rotate((90, 0, 0))
    # Inspect the actual outside of the solid at each dragged height.
    for i, height in enumerate(SHAPED[6:9]):
        y = sleek.GAUNTLET[i][0] + real((height - sleek.HEIGHTS[i]) / 10)
        ring = upright.slice(y)
        x0, z0, x1, z1 = ring.bounds()
        assert (x1-x0)*S == pytest.approx(SHAPED[2*i]/10, abs=.05)
        outer = max(ring.to_polygons(), key=lambda poly: np.ptp(poly[:, 0]))
        fill = abs(np.dot(outer[:, 0], np.roll(outer[:, 1], 1) - np.roll(outer[:, 1], -1))) / 2
        ratio = fill / ((x1-x0)*(z1-z0))
        if i == 0:
            assert ratio == pytest.approx(1)
            assert upright.slice(y - real(1)).bounds() == pytest.approx(ring.bounds())
        elif i == 1:
            assert ratio == pytest.approx(np.pi/4, abs=.001)
        else:
            assert .9 < ratio < 1
    smooth = sleek.gauntlet(SHAPED[:12] + [0, 0, 0])
    assert abs(smooth.volume() - sleeve.volume()) > 1
    assert overlap(sleeve, bone("forearm")) < 4.5
    assert printability(upright.scale(S)) == (0, [])


@pytest.mark.parametrize("values,reason", [
    (sleek.SPANS + [0, 36, 135, 100, 74, 80, 0, 0, 0], "too thin"),
    (SHAPED[:6] + [50, 85, 147] + SHAPED[9:], "too close"),
    ([134, 134, 193, 193, 160, 160, 0, 36, 135, 100, 0, 70, 0, 0, 0], "too steep"),
    (SHAPED[:-1] + [2], "invalid"),
])
def test_reject_bad_section(values, reason):
    with pytest.raises(ValueError, match=reason):
        sleek.gauntlet(values)


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node to run the editor")
def test_browser_drags_match_print_limits():
    script = """
        globalThis.ARMATURE={gauntlet:JSON.parse(process.argv[1])};
        const {adjust,expand,validProfile}=await import('./armory/sections.mjs');
        const old=[120,120,125,125,148,148], spec=['sleek',5,5,0,1,0];
        let p=expand(old);
        const result=[p];
        for(const [j,value] of [[9,100],[6,75],[9,0],[0,120],[2,193],[3,193],[7,116],
                                [8,152],[6,75],[12,1],[13,1],[14,1],[9,100]]) {
            p=adjust(p,j,value).values;
            if(!validProfile([...spec,...p])) throw Error(p);
            result.push(p);
        }
        console.log(JSON.stringify(result));
    """
    profiles = json.loads(subprocess.check_output(
        ["node", "--input-type=module", "-e", script, json.dumps(sleek.profile_data())],
        cwd=build.ROOT, text=True))
    assert profiles[1][:2] == [134, 134]  # enlarge to accommodate a round wrist
    assert profiles[2][6] == sleek.HEIGHTS[1] - sleek.MIN_GAP
    assert all(len(set(p[9:12])) == 1 for p in profiles)
    assert profiles[1][9:12] == [100] * 3 and profiles[3][9:12] == [0] * 3
    assert profiles[5][2] < 193  # stop the flare before the unsupported slope
    original = sleek.gauntlet(profiles[0][:6])
    assert original.volume() == pytest.approx(sleek.gauntlet(profiles[0]).volume())
    fig = Figure(sets.load("sleek"))
    for profile in profiles:
        g = sleek.gauntlet(profile)
        assert len(g.decompose()) == 1 and printability(g.rotate((90, 0, 0)).scale(S)) == (0, [])
        for bend in (-25, 45, 90):
            assert fig.elbow(g, bend, 90, 0, padded=True) < .3


@pytest.mark.parametrize("roundness", [0, 50, 100])
def test_corners_continue_to_elbow_rim(roundness):
    values = [150, 150, 150, 150, 188, 188, 0, 61, 152] + [roundness] * 3 + [0] * 3
    sleeve = sleek.gauntlet(values)
    upright = sleeve.rotate((90, 0, 0))
    # On the intact side of the elbow, compare each corner to the normalized
    # diagonal of a superellipse. This catches a return to a round shroud.
    for y in (-34, -26, -17, -12, -6, 0, 4, sleek.ELBOW_RIM - .05):
        ring = upright.slice(y)
        _, _, width, depth = ring.bounds()
        points = np.concatenate(ring.to_polygons())
        diagonal = np.max(points[:, 0] / width + points[:, 1] / depth)
        assert diagonal == pytest.approx(2 ** (1 - roundness / 200), abs=.001), y
    assert len(sleeve.decompose()) == 1 and printability(upright.scale(S)) == (0, [])
    fig = Figure(sets.load("sleek"))
    for bend in (-25, 0, 20, 45, 60, 65, 70, 75, 90):
        assert fig.elbow(sleeve, bend, 90, 0, padded=True) < .3
        for twist in (0, 45, 90):
            for side in (-1, 1):
                assert fig.elbow(sleeve, bend, twist, side * tilt_limit(bend), padded=False) < .3


def check_elbow_edge(sleeve):
    """Trace the finished lip from above, including the sides the swing cutter can nick."""
    top = sleeve.bounding_box()[4]
    assert top == pytest.approx(sleek.ELBOW_RIM, abs=.001)
    # Two paths through the wall, around the back and past both sides.
    for radius in (10.3, 11.05):
        for theta in np.radians(np.arange(-115, 116)):
            x, z = radius*np.sin(theta), -radius*np.cos(theta)
            hits = sleeve.ray_cast((x, top+1, z), (x, -10, z))
            assert hits and abs(hits[0].position[1] - top) < real(.01), (x, z)
    # Trace both sides of the intentional U from the bottom up to the lip.
    # A second dip here is a scallop even if the top face remains connected.
    for sign in (-1, 1):
        heights = []
        for x in np.linspace(0, 9.4, 189):
            z = np.sqrt(10.45**2 - x**2)
            hits = sleeve.ray_cast((sign*x, top+1, z), (sign*x, -10, z))
            assert hits, (x, z)
            heights.append(hits[0].position[1])
        assert heights[0] < -8 and heights[-1] == pytest.approx(top)
        assert np.min(np.diff(heights)) >= -real(.01)
    cap = sleeve.rotate((90, 0, 0)).slice(top - real(.01))
    assert cap.num_contour() == 1 and cap.offset(-real(.4)).num_contour() == 1


@pytest.mark.parametrize("gem", [False, True])
def test_elbow_edge_through_entire_slider(gem):
    for r in range(101):
        spans = [max(v, sleek.ROUND_FLOOR[r]) for v in sleek.SPANS]
        check_elbow_edge(sleek.gauntlet(spans + sleek.HEIGHTS + [r]*3 + [0]*3, gem=gem))


@pytest.mark.parametrize("width,depth,r", list(product((148, 188), (148, 188), (40, 41, 75, 100))))
def test_elbow_edge_with_reshaped_upper_section(width, depth, r):
    check_elbow_edge(sleek.gauntlet([150, 150, 150, 150, width, depth, 15, 85, 152, r, r, r, 0, 1, 1]))


@pytest.mark.parametrize("slot", sorted(armory.SLOTS))
def test_gem_changes_the_printed_shell(slot):
    spec = [5, 5, 0, 1, 0]
    plain = armory.resolve(slot, ["sleek", *spec])
    faceted = armory.resolve(slot, ["gem", *spec])
    assert [p.name for p in plain] == [p.name for p in faceted]
    assert abs(plain[0].solid.volume() - faceted[0].solid.volume()) > 1
    for part in faceted:
        for body in part.prints().values():
            assert len(body.decompose()) == 1
            assert printability(body.scale(S)) == (0, [])


@pytest.mark.parametrize("profile", [
    SHAPED,
    [120, 192, 125, 125, 148, 188, 40, 79, 116, 25, 25, 25, 1, 0, 1],
    [120, 120, 193, 193, 148, 148, 58, 107, 152, 40, 40, 40, 1, 0, 0],
])
def test_gem_gauntlet_flare(profile):
    g = armory.resolve("forearmL", ["gem", 5, 5, 0, 1, 0, *profile])[0].solid
    check_elbow_edge(g)
    assert overlap(g, bone("forearm")) < 4.5
    assert len(g.decompose()) == 1 and printability(g.rotate((90, 0, 0)).scale(S)) == (0, [])
    mesh = g.to_mesh()
    tri = mesh.vert_properties[mesh.tri_verts]
    normals = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    area = np.linalg.norm(normals, axis=1)
    # Check the inclined faces themselves. A whole row can overhang without
    # starting a new island, so the layer connectivity check alone misses it.
    inclined = (area > .001) & (np.ptp(tri[:, :, 1], axis=1) > .01)
    assert np.max(-normals[inclined, 1] / area[inclined]) < np.sin(np.pi/4) + 1e-5


def test_gem_facets_share_a_printed_pitch():
    # Check actual triangle edges, excluding bed faces, thin cuts and tiny fragments.
    for site in ("head", "chest", "chest_back", "upper_armL", "forearmL", "pelvis",
                 "thighL", "shinL", "footL"):
        mesh = armory.resolve(site, ["gem", 5, 5, 0, 1, 0])[0].solid.to_mesh64()
        triangles = mesh.vert_properties[mesh.tri_verts, :3] * S
        a, b, c = triangles.transpose(1, 0, 2)
        n = np.cross(b-a, c-a)
        area = np.linalg.norm(n, axis=1)/2
        exposed = (area > 1) & (np.ptp(triangles[:, :, 1], axis=1) > .5) & (abs(n[:, 1]) < area*1.7)
        edges = np.linalg.norm(triangles - np.roll(triangles, 1, axis=1), axis=2)
        median = np.median(edges[exposed])
        assert .75 < median / (sleek.GEM_WIDTH*S) < 1.25, (site, median)


@pytest.mark.parametrize("site", ["chest", "chest_back"])
def test_gem_torso_has_relief_across_the_center(site):
    # Measure the peaks between the shoulder openings, away from the more
    # obvious side bevels. A simple loft would leave long, flat strips here.
    mesh = armory.resolve(site, ["gem", 5, 5, 0, 1, 0])[0].solid.to_mesh64()
    points = mesh.vert_properties[:, :3]
    x, y, z = points.T
    outside = (z > 14) if site == "chest" else (z < -9)
    peaks = []
    for h in np.unique(y[(y > 8) & (y < 33)]):
        band = points[outside & (abs(y-h) < 1e-5) & (abs(x)<8)]
        axis = band[abs(band[:, 0]) < .01]
        adjacent = band[abs(band[:, 0]) > 3]
        if len(axis) and len(adjacent):
            peaks.append(abs(axis[0, 2])-abs(adjacent[:, 2]).mean())
    assert len(peaks) >= 2 and np.median(peaks)*S > .65, peaks


@pytest.mark.parametrize("gem", [False, True])
@pytest.mark.parametrize("roundness", [70, 75, 81, 100])
def test_narrow_gauntlet_cuff_has_two_walls_around_grip(gem, roundness):
    # Check the bed before the ridges start. A thin corner here can
    # leave a gap at the first layer even though the mesh is closed.
    spans = [max(lo, sleek.ROUND_FLOOR[roundness]) for lo, _ in sleek.SPAN_LIMITS]
    values = spans + [0, 36, 100] + [roundness]*3 + [1, 0, 1]
    sleeve = sleek.gauntlet(values, gem).rotate((90, 0, 0))
    wrist = sleeve.bounding_box()[2]
    for y in wrist + real(np.arange(.1, 1.5, .2)):
        assert sleeve.slice(y).offset(-real(.4)).num_contour() == 2, y
