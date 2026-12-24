"""Ridge armor for the designer. Only the outer profiles change. All coordinates are in the set's frame."""
from dataclasses import replace
from functools import lru_cache

import numpy as np
from manifold3d import Manifold

from . import sets, shells
from .scale import real
from .skeleton import FOREARM, REACTOR_AT
from .solids import both, ex, loft, union


def vents(body, n, face, middle):
    """Recesses across a flat panel. The returning wall climbs at 45 degrees in either print direction."""
    relief = real(.8)
    half = real(.5) / 2
    over = 2                 # past anything that flares out beyond the face, or a loose fin is left there
    cuts = []
    for i in range(n):
        y = middle + (i - (n - 1) / 2) * real(2.9)
        yz = [(y - half, face - relief), (y + half, face - relief),
              (y + half + relief + over, face + over), (y - half - relief - over, face + over)]
        cuts.append(ex(yz, -40, 40).transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)))
    return body - union(cuts) if cuts else body


def number_cut(mark, face, right):
    """Seven-segment engraving. Bevel each stroke at 45 degrees, including where the ceiling prints."""
    strokes = ("abcdef", "bc", "abdeg", "abcdg", "bcfg", "acdfg", "acdefg", "abc", "abcdefg", "abcdfg")
    edges = {"a": (0, 1, 1), "b": (1, .5, 0), "c": (1, -.5, 0), "d": (0, -1, 1),
             "e": (-1, -.5, 0), "f": (-1, .5, 0), "g": (0, 0, 1)}
    half, depth = real(.55) / 2, real(.4)
    blocks = []
    for i, digit in enumerate(mark):
        for key in strokes[int(digit)]:
            x, y, horizontal = edges[key]
            cx, cy = 1 + (i - (len(mark) - 1) / 2) * 6.5 + x * 1.65, -3.5 + y * 3.2
            dx, dy = (1.65, 0) if horizontal else (0, 1.6)
            points = [(cx + sx * (dx + half + r), cy + sy * (dy + half + r), face - depth + r)
                      for sx in (-1, 1) for sy in (-1, 1) for r in (0, depth + .1)]
            blocks.append(Manifold.hull_points(np.array(points)))
    cut = union(blocks)
    # The whole pad will be mirrored for the right side. Reverse the numerals about their own center first.
    return cut.mirror((1, 0, 0)).translate((2, 0, 0)) if right else cut


def shoulder(w, d, n, mark, right):
    """Stand on the peg end. The outer edge sweeps back as the pad gets wider."""
    z = 14 + 6 * d
    width = 11 + 4 * w
    skin = loft((shells.PAD_LOW, -8, 8, -4, 9, 2),
                (-8, -width, width + 2, -4, z, 4),
                (1, -width, width + 3, -4, z, 4),
                (2.6, -8, 11, -3, z - 5, 3))
    return shells.pad(skin - number_cut(mark, z, right) if mark else vents(skin, n, z, -3))


def sleeve(w, d, n):
    """Octagonal gauntlet flaring from an independently sized cuff."""
    cuff, r = 9.6 + w * 4, 12 + d * 4
    end = -FOREARM + .3
    skin = loft((end, -cuff, cuff, -cuff, cuff, 3.8),
                (-25, -r, r, -r, r, 5), (-14, -r, r, -r, r, 5),
                (-9, -13, 13, -13, 12.7, 5),
                (1, -11.7, 11.7, -11.7, 11.7, 5), (6, -11, 11, -11, 11, 5))
    return shells.sleeve(vents(skin, n, r, -19))


def panel(site, w, d, n):
    """Faceted plates rooted in the outside of the Envelope shells. Keep the seams, print beds and joint ends."""
    if site == "chest":
        radius, face = 11 + 7 * w, 20 + d * 4
        plate = loft((11, -5, 5, 14, face - 4, 1),
                     (21, -radius, radius, 12, face, 3),
                     (31, -radius, radius, 12, face, 3),
                     (shells.TORSO_TOP, -12, 12, 8, 14, 2))
        return vents(plate, n, face, 26)
    if site == "chest_back":
        radius, face = 3.5 + 2 * w, 20 + d * 7
        pod = loft((10, 6, 10, 8, face - 5, 1.6),
                   (17, 8 - radius, 8 + radius, 8, face, 2),
                   (28, 8 - radius, 8 + radius, 8, face, 2),
                   (shells.TORSO_TOP, 5, 10, 6, 13, 2))
        return both(vents(pod, n, face, 22)).mirror((0, 0, 1))
    if site == "thigh":
        radius, face = 2.8 + 2.2 * w, 14 + 3 * d
        plate = loft((-30, -2, 4, 7, 9, 1),
                     (-21, 2.8 - radius, 2.8 + radius, 8, face, 2),
                     (-12, 2.8 - radius, 2.8 + radius, 8, face, 2),
                     (-7, 0, 5, 10, 13, 1))
        return vents(plate, n, face, -16)
    radius, face = 5 + 4.5 * w, 16 + 5 * d
    plate = loft((-37, -4, 4, 10, face - 2, 2),
                 (-30, -radius, radius, 9, face, 3),
                 (-14, -radius, radius, 9, face, 3),
                 (-4, -4, 4, 10, 13, 1))
    return vents(plate, n, face, -22)


@lru_cache(maxsize=128)
def parts(site, width, depth, count, window=False, mark="", right=False):
    """One slider step is a tenth of the available range. Width and depth can move independently."""
    front, *others = sets.load("sleek").worn[site]
    w, d = width / 10, depth / 10
    if site == "upper_arm":
        solid, supports = shoulder(w, d, count, mark, right)
        return [replace(front, solid=solid, supports=supports)]
    if site == "forearm":
        return [replace(front, solid=sleeve(w, d, count))]
    solid = front.solid + panel(site, w, d, count)
    if site == "chest" and window:
        r = real(3.55)
        diamond = ex([(0, -r), (r, 0), (0, r), (-r, 0)], 0, 32).translate((*REACTOR_AT, 0))
        solid -= diamond
    return [replace(front, solid=solid), *others]
