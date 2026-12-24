"""Adjustable helmet and boot profiles in the Envelope set."""

from dataclasses import replace
from functools import lru_cache

import numpy as np

from . import visor
from .profiles import Profile
from .scale import S
from .sets import sleek
from .skeleton import ANKLE_H, FOOT_BED, HEAD_BED


HELMET = Profile(
    names=("Face", "Brow", "Crown"),
    rows=((8, -14.4, 14.4, HEAD_BED, 13.85),
          (15, -14, 14, HEAD_BED, 13.6),
          (21, -11.6, 11.6, HEAD_BED, 10.6)),
    ranges=((-12, 55), (-10, 40), (-16, 70), (-14, 55), (-55, 70), (-45, 55),
            (-17, 18), (-21, 18), (-23, 48)),
    base=-6,
    center=(0, 13, 0),
    size=61,
    roundness=75,
    gap=22,
    depth="front",
)

# Original section ranges, retained to read saved v1 designs.
BOOT = Profile(
    names=("Heel", "Instep", "Toe"),
    rows=((-14, -8.41, 9.44, -ANKLE_H, -4.21),
          (13, FOOT_BED, 12.03, -ANKLE_H, -6.0),
          (22, -8.8, 10.4, -ANKLE_H, -13.87)),
    ranges=((-10, 23), (-14, 16), (-13, 25), (-20, 14), (-15, 28), (-18, 15),
            (-10, 11), (-13, 13), (-13, 9)),
    base=-17.6,
    center=(1, 3, -10),
    size=57,
    roundness=75,
    gap=25,
    depth="front",
    axes=(2, 0, 1),
    width="right",
)

PROFILES = {"head": HELMET, "foot": BOOT}


def _helmet_guard(values, lens):
    """Keep adjacent sections from folding into a waist or a cap brim.

    The deep recess around a wide or high visor needs a broad brow. Ease
    that minimum away above the opening so tall crowns can still taper.
    """
    kind, width, height, offset, _ = lens
    # Work in the editor's printed tenths. The recess reaches farther
    # toward the sides for a symbol, whose backing doesn't wrap around.
    top = (10-HELMET.base)*10*S + offset + height/2
    rim = width + (34 if kind else 15) + values[9]*.13
    levels = values[6:9]
    # Fall away from the rim, then enforce a maximum taper between any
    # two stations. Width accounts for both sides, depth only the face.
    safe = list(values)
    for axis, minimum, slope in ((0, rim, 1.3), (1, HELMET.defaults[3], .85)):
        sizes = [max(values[2*i+axis], minimum-slope*max(0, y-top))
                 for i, y in enumerate(levels)]
        for i, y in enumerate(levels):
            at = 2*i + axis
            floor = max(size-slope*abs(y-other) for size, other in zip(sizes, levels))
            safe[at] = min(HELMET.limits[at][1], round(floor))
    return tuple(safe)


@lru_cache(maxsize=16)
def _helmet_skin(values, gem):
    nominal, centers = sleek.visor_rows()
    if gem and list(values) == HELMET.defaults:
        # Keep the stock facet spacing when editing just the visor.
        return sleek.skin(nominal, c=centers, step=.5, gem=True)
    # Follow the adjusted crown up and inward with all three closing rings.
    rows = nominal.copy()
    height, _, width, _, depth = HELMET.sections(values)[2]
    for i, weight in enumerate((.65, .3, 0), start=5):
        y, left, right, back, front, exponent = nominal[i]
        w = weight*(width-11.6)
        rows[i] = (y+height-21, left-w, right+w, back, front+weight*(depth-10.6), exponent)
    return HELMET.skin(rows, values, gem=gem, c=centers, step=.5, nominal_rows=nominal,
                       finish=_bed_supported)


def _bed_supported(rings):
    """Support the back without spreading a closing ring into a spike."""
    supported = []
    for ring in rings:
        x, y, z = ring.T
        run = .7*np.maximum(0, z-HEAD_BED)
        w = max(1, max(x-run))
        supported.append(np.vstack((ring, (-w, y[0], HEAD_BED), (w, y[0], HEAD_BED))))
    return sleek._gem_bands(supported)


def boot_bulk(values):
    """Project old independent spans onto one coordinated boot profile."""
    if len(values) == 1:
        bulk = values[0]
        if type(bulk) is not int or not 0 <= bulk <= 100:
            raise ValueError("invalid boot profile")
        return bulk
    BOOT.sections(values)
    gain = sum(values[:6]) - sum(BOOT.defaults[:6])
    return min(100, max(0, 50 + gain))


@lru_cache(maxsize=96)
def _parts(site, values, gem):
    stock = sleek.build(gem).end(site).parts
    if site == "foot":
        bulk, = values
        if bulk == 50:
            return tuple(stock)
        solids = (sleek.boot(-ANKLE_H, FOOT_BED, gem, bulk=bulk),)
    else:
        lens = visor.DEFAULT
        if len(values) > 15:
            values, lens = values[:15], values[15:]
        if list(values) == HELMET.defaults and lens == visor.DEFAULT:
            return tuple(stock)
        skin = _helmet_skin(_helmet_guard(values, lens), gem)
        solids = sleek.visor(insert=True, gem=gem, skin_override=skin, lens_values=lens)
    return tuple(replace(part, solid=solid) for part, solid in zip(stock, solids, strict=True))


def parts(site, values, gem=False):
    # Validate before the cache lookup (e.g. True compares equal to 1).
    if site == "foot":
        values = (boot_bulk(values),)
    else:
        HELMET.sections(values[:15])
        if len(values) > 15:
            visor.validate(values[15:])
    return list(_parts(site, tuple(values), gem))
