"""Recessed assembly marks, read looking into each shell with the figure upright."""

from functools import lru_cache

import numpy as np
from manifold3d import Manifold

from .joint import BED, TOP
from .scale import real
from .shells import BACK_GAP, MID
from .skeleton import ANKLE_H
from .solids import union

# Centers on the flat bone clearances, before mirroring. The two letters
# straddle the middle so the breakaway web can't take a stroke with it.
WALL = {
    "thigh_front": (MID, -24.4, 5.3), "thigh_back": (MID, -21.6, -5.3),
    "shin_front": (0, -24.4, TOP+.3), "shin_back": (0, -21.6, BED-.3),
    "chest_front": (4.8, 31.1, TOP+.35), "chest_back": (0, 17, BED-BACK_GAP),
    "pelvis_front": (3.6, 5.6, TOP+.3), "pelvis_back": (3.6, 5.6, BED-.3),
    "shoulder": (0, -6.5, TOP+.2), "gauntlet": (0, -30.5, 5.5),
    "boot": (0, -ANKLE_H, 0),
}
# These shells can also be printed from a single, interchangeable file.
UNIVERSAL = {"shin_front", "shin_back", "gauntlet"}
DEPTH, STROKE = real(.4), real(.52)

# Centerlines in design units. Square ends and clipped corners keep the
# small counters open without requiring any fonts on the build machine.
_STEM = [(-1.25, -2.5), (-1.25, 2.5)]
_BOWL = [(-1.25, 2.5), (.65, 2.5), (1.25, 1.9), (1.25, .6), (.65, 0), (-1.25, 0)]
_PATHS = {
    "L": [[(-1.25, 2.5), (-1.25, -2.5), (1.25, -2.5)]],
    "F": [_STEM + [(1.25, 2.5)], [(-1.25, 0), (.7, 0)]],
    "R": [_STEM, _BOWL, [(-.35, 0), (1.25, -2.5)]],
    "B": [_STEM, _BOWL, [(x, -y) for x, y in _BOWL]],
}


@lru_cache
def _letter(char, up):
    # The roof of every groove closes at 45 degrees. Reverse the bevel
    # on parts that print headfirst, keeping the lettering upright.
    r = STROKE/2
    def stroke(a, b):
        points = [(x+i, y+j+up*(z+DEPTH/2), z) for x, y in (a, b)
                  for i in (-r, r) for j in (-r, r) for z in (-DEPTH, .05)]
        # Sweep the floor of the stroke to the opening, keeping the lower
        # edge vertical and beveling only the ceiling.
        points.extend((x+i, y-r*up-DEPTH/2*up, .05) for x, y in (a, b) for i in (-r, r))
        return Manifold.hull_points(np.asarray(points))
    return union(stroke(a, b) for path in _PATHS[char] for a, b in zip(path, path[1:]))


@lru_cache
def cutter(name, hand, mirrored, lay):
    """Cut in the final hand's frame so a right-hand R is never backwards."""
    x, y, z = WALL[name]
    code = hand[:1].upper()
    if name.endswith(("_front", "_back")):
        code += "F" if name.endswith("_front") else "B"
    up = -1 if lay == "headfirst" else 1
    text = union(_letter(c, up).translate(((i-(len(code)-1)/2)*5.5, 0, 0))
                 for i, c in enumerate(code))
    if name == "boot":
        text = text.rotate((90, 0, 0))  # underside of the sole, clear of the ankle cup
    elif z > 0:
        text = text.rotate((0, 180, 0))  # the inside of a front plate faces -Z
    return text.translate((-x if mirrored else x, y, z))
