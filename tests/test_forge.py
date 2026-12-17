"""Cannons from the forge: whatever someone drags together has to fit, bend and print.

This runs the page's own geometry code (forge/cannon.js) under Node, then measures the STLs like any other part.
"""
import json
import shutil
import subprocess

import numpy as np
import pytest
from manifold3d import JoinType, Manifold, Mesh

from armature import build, connectors, sets
from armature.fit import Figure, overlap, printability, tilt_limit
from armature.reach import BACK_BEND

PRESETS = ["sleek", "hero", "brick", "gem", "drill"]
RANDOM = [str(i) for i in range(40)]
EDITED = [f"{n}:{how}" for n in [*PRESETS, "3", "11"] for how in ("fat", "thin", "flare", "stub", "facet", "rows")]   # the whole-cannon grips and sliders, pulled hard
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="needs Node to run the page's code")


@pytest.fixture(scope="module")
def cannons(tmp_path_factory):
    folder = tmp_path_factory.mktemp("cannons")
    build.forge()
    run = subprocess.run(["node", build.FORGE / "bake.mjs", folder, *PRESETS, *RANDOM, *EDITED], capture_output=True, text=True, check=True)
    facts = {f["name"]: f for f in map(json.loads, run.stdout.splitlines())}
    return {n: (load(folder / f"{n.replace(':', '-')}.stl"), facts[n]) for n in PRESETS + RANDOM + EDITED}


def load(path):
    tri = np.frombuffer(path.read_bytes()[84:], np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))["v"]
    points, index = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    return Manifold(Mesh(points.astype(np.float32), index.reshape(-1, 3).astype(np.uint32)))


@pytest.mark.parametrize("name", PRESETS + RANDOM + EDITED)
def test_cannon(cannons, name):
    standing, facts = cannons[name]
    assert standing.volume() > 5000 and len(standing.decompose()) == 1
    assert facts["same"], "the design code doesn't bring back the same cannon"

    floating, islands = printability(standing)
    assert not floating and not islands, f"starts in mid-air at {islands} mm"
    z, top = .1, standing.bounding_box()[5]
    below = standing.slice(z)
    while z + .2 < top:
        z += .2
        here = standing.slice(z)
        out = (here - below.offset(.3, JoinType.Round)).offset(-.1, JoinType.Round).area()
        assert out < .5, f"{out:.1f} mm2 overhangs too steeply at {z:.1f} mm"
        below = here

    arm = standing.rotate((-90, 0, 0)).translate((0, 7 - top, 0))          # back into the elbow's frame
    adapter = connectors.elbow_adapter()
    assert overlap(adapter, arm) < .3, "the cup doesn't seat"
    assert overlap(adapter.translate((0, 1, 0)), arm) > 1, "the cup isn't held in"
    fig = Figure(sets.load("sleek"))
    for bend in (-BACK_BEND, 0, 45, 90):
        for tilt in (-1, 0, 1):
            assert fig.elbow(arm, bend, 45, tilt * tilt_limit(bend), padded=False) < .3, f"blocks the elbow at bend {bend}"


def test_presets_match_the_cannons_they_came_from(cannons):
    """Same barrel, without the fins and grooves the forge can't make yet."""
    for name, end in (("sleek", sets.load("sleek").end("fore")), ("hero", sets.load("hero").end("fore"))):
        made, was = cannons[name][0].rotate((-90, 0, 0)), end.solid()
        made = made.translate((0, 7 - cannons[name][0].bounding_box()[5], 0))
        assert (made - was).volume() < 450 and (was - made).volume() < 900, name
