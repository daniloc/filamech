"""Cannons from the forge: whatever someone drags together has to fit, bend and print.

This runs the page's own geometry code (forge/cannon.js) under Node, then measures the STLs like any other part.
A cannon is a ring arm: sleeve pieces that slide up the forearm bone, and a muzzle that twist-locks into the wrist.
"""
import json
import shutil
import subprocess

import numpy as np
import pytest
from manifold3d import JoinType, Manifold, Mesh

from armature import build, contact, rings, sets
from armature import skeleton as K
from armature.fit import Figure, bone, overlap, printability, tilt_limit
from armature.reach import BACK_BEND, SHROUD_R
from armature.scale import S
from armature.solids import rod

CLEAR, RIBS = 0.3, 4.5          # as in test_fit.py: surfaces brushing; crush ribs biting on purpose
PRESETS = ["sleek", "hero", "brick", "gem", "drill"]
RANDOM = [str(i) for i in range(40)]
EDITED = [f"{n}:{how}" for n in [*PRESETS, "3", "11"] for how in ("fat", "thin", "flare", "stub", "facet", "rows")]   # the whole-cannon grips and sliders, pulled hard
EDITED += [f"{n}:whole" for n in PRESETS]                                                                               # and the sleeve left in one piece
FITTED = PRESETS + RANDOM[:8] + [n for n in EDITED if n.startswith("brick")]
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="needs Node to run the page's code")


@pytest.fixture(scope="module")
def cannons(tmp_path_factory):
    """name: (pieces, facts). A piece is (name, the STL as it prints, the same back on the arm in design units)."""
    folder = tmp_path_factory.mktemp("cannons")
    build.forge()
    run = subprocess.run(["node", build.FORGE / "bake.mjs", folder, *PRESETS, *RANDOM, *EDITED], capture_output=True, text=True, check=True)
    out = {}
    for facts in map(json.loads, run.stdout.splitlines()):
        pieces = []
        for p in facts["pieces"]:
            standing = load(folder / f"{facts['name'].replace(':', '-')}-{p['name']}.stl")
            pieces.append((p["name"], standing, standing.scale(1 / S).rotate((-90, 0, 0)).translate((0, p["low"], 0))))
        out[facts["name"]] = pieces, facts
    return out


def load(path):
    tri = np.frombuffer(path.read_bytes()[84:], np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))["v"]
    points, index = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    return Manifold(Mesh(points.astype(np.float32), index.reshape(-1, 3).astype(np.uint32)))


def whole(pieces):
    return sum((placed for _, _, placed in pieces), Manifold())


@pytest.mark.parametrize("name", PRESETS + RANDOM + EDITED)
def test_cannon(cannons, name):
    pieces, facts = cannons[name]
    assert facts["same"], "the design code doesn't bring back the same cannon"
    assert facts["old"], "a cannon1 code doesn't open as the same cannon"
    assert [p for p, _, _ in pieces][::len(pieces) - 1] == ["muzzle", "elbow"] and len(pieces) <= 4

    for piece, standing, _ in pieces:           # at printed size, where a layer is 0.2 mm
        assert len(standing.decompose()) == 1, f"the {piece} is in more than one body"
        contact.require(piece, standing)
        floating, islands = printability(standing)
        assert not floating and not islands, f"the {piece} starts in mid-air at {islands} mm"
        z, top = .1, standing.bounding_box()[5]
        below = standing.slice(z)
        while z + .2 < top:
            z += .2
            here = standing.slice(z)
            out = (here - below.offset(.3, JoinType.Round)).offset(-.1, JoinType.Round).area()
            assert out < .5, f"{out:.1f} mm2 of the {piece} overhangs too steeply at {z:.1f} mm"
            below = here

    arm = whole(pieces)
    fig = Figure(sets.load("sleek"))
    for bend in (-BACK_BEND, 0, 45, 90):
        for tilt in (-1, 0, 1):
            assert fig.elbow(arm, bend, 45, tilt * tilt_limit(bend), padded=False) < .3, f"blocks the elbow at bend {bend}"


@pytest.mark.parametrize("name", FITTED)
def test_cannon_fits_its_bone(cannons, name):
    """The same questions test_fit.py asks of the ring arms in rings.py."""
    forearm = bone("forearm")
    (_, _, muzzle), *sleeve = [p for p in cannons[name][0]]
    for piece, _, m in sleeve:
        assert m.bounding_box()[1] > rings.STACK_END - .01, f"the {piece} leaves the muzzle no room to turn"
        bite = overlap(m, forearm)
        for out in (0, 3, 8, 15, 25):
            assert overlap(m.translate((0, -out, 0)), forearm) < max(RIBS, bite + CLEAR), f"the {piece} jams {out} mm from home"
    elbow = sleeve[-1][2]
    assert elbow.bounding_box()[1] < rings.SKIRT + .01, "the elbow piece is too short to sit steady"
    assert overlap(elbow.translate((0, 1, 0)), forearm) > overlap(elbow, forearm) + .5, "nothing stops the sleeve sliding up"
    for (a, _, m), (b, _, n) in zip(cannons[name][0], cannons[name][0][1:]):
        assert overlap(m, n) < .01, f"{a} and {b}"
    assert muzzle.bounding_box()[4] < rings.WRIST + K.LOCK_LEN + .01
    hole = rings.hole(rings.WRIST - 1, rings.WRIST - .01)
    assert (hole - muzzle).volume() < .01, "the sleeve can slip off over the muzzle"

    turned = lambda a: muzzle.translate((0, K.FOREARM, 0)).rotate((0, a, 0)).translate((0, -K.FOREARM, 0))
    way = min((1, -1), key=lambda k: overlap(turned(k * 45), forearm))
    assert overlap(turned(way * 90), forearm) < .01 and overlap(turned(way * 90).translate((0, -6, 0)), forearm) < .01, "it doesn't go on"
    assert max(overlap(turned(way * a), forearm) for a in range(30, 91, 15)) < .05, "it catches while turning"
    assert overlap(muzzle, forearm) < .5, "it jams before it is home"
    assert overlap(muzzle.translate((0, -1, 0)), forearm) > .5, "nothing holds it on"
    assert overlap(turned(-way * 20), forearm) > .3, "nothing stops it turning too far"
    assert max(overlap(turned(way * a), s) for a in range(0, 91, 15) for _, _, s in sleeve) < .01, "the muzzle rubs the sleeve as it turns"


def test_brick_comes_apart_like_the_one_that_was_printed(cannons):
    assert [p for p, _, _ in cannons["brick"][0]] == ["muzzle", "ring-2", "ring-1", "elbow"]
    assert [p for p, _, _ in cannons["brick:whole"][0]] == ["muzzle", "elbow"]


def test_presets_match_the_cannons_they_came_from(cannons):
    """Same barrel, without the grooves the forge can't make yet. The insides differ now (a bone, not an elbow cup), so both are filled first."""
    core = rod(SHROUD_R, (0, rings.WRIST, 0), "y", rings.TOP_OF_STACK - rings.WRIST, 64)
    for name, end in (("sleek", sets.load("sleek").end("fore")), ("hero", sets.load("hero").end("fore"))):
        made, was = whole(cannons[name][0]) + core, end.solid() + core
        assert (made - was).volume() < 450 and (was - made).volume() < 900, name
