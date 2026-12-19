"""Adjustable helmet and boot profiles in the Envelope set."""

from dataclasses import replace
from functools import lru_cache

import numpy as np

from .profiles import Profile
from .sets import sleek
from .skeleton import ANKLE_H, FOOT_BED, HEAD_BED


HELMET = Profile(
    names=("Visor", "Brow", "Crown"),
    rows=((8, -14.4, 14.4, HEAD_BED, 13.85),
          (15, -14, 14, HEAD_BED, 13.6),
          (21, -11.6, 11.6, HEAD_BED, 10.6)),
    ranges=((-12, 25), (-10, 16), (-16, 24), (-14, 20), (-20, 25), (-18, 22),
            (-8, 8), (-10, 10), (-12, 16)),
    base=-6,
    center=(0, 10, 0),
    size=54,
    roundness=75,
    gap=22,
    depth="front",
)

# The local ring axis is the length of the boot. Its inner side is the print bed,
# and the sole is the fixed edge for changing the height of each section.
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


def _helmet(values, gem):
    rows, centers = sleek.visor_rows()
    skin = HELMET.skin(rows, values, gem=gem, c=centers, step=.5,
                       finish=lambda rings: _bed_supported(rings, HEAD_BED, axis=2))
    return sleek.visor(insert=True, gem=gem, skin_override=skin)


def _bed_supported(rings, bed, axis):
    """Carry the bed-facing facets down to an inner wall that can print."""
    other = 2 - axis
    supported = []
    for ring in rings:
        run = .7 * np.maximum(0, ring[:, axis] - bed)
        edge = ring[[0, 0]].copy()
        edge[:, axis] = bed
        edge[:, other] = (min(ring[:, other] + run), max(ring[:, other] - run))
        supported.append(np.vstack((ring, edge)))
    return sleek._gem_bands(supported)


def _boot(values, gem):
    # Move each stock row according to the displacement of its adjacent handles.
    # Pin both ends and the cup root so the stock pieces of the outer skin
    # remain registered around the ankle after the edits.
    delta = np.asarray(BOOT.sections(values)) - np.asarray(BOOT.rows)
    heel, instep, toe = (row[0] for row in BOOT.rows)
    anchors = (-17.6, heel, 0, instep, toe, 25)
    shifts = np.array([(0,)*5, delta[0], (0,)*5, delta[1], delta[2], (0,)*5])
    rounding = values[9]
    exponent_scale = 2 ** ((BOOT.roundness - rounding)/125)
    creases = [row[0] for row, crease in zip(BOOT.rows, values[12:15]) if crease]
    moved_creases = tuple(x + np.interp(x, anchors, shifts[:, 0]) for x in creases)
    # Keep the phase of every facet band stable when a crease toggles.
    stations = (-15.8, heel, -12, -9.9, -5, 1, 6, 9.9, 11.5, instep, 17.5, toe, 23)
    moved_stations = tuple(x + np.interp(x, anchors, shifts[:, 0]) for x in stations)

    def edit(rows):
        x_values, *fields = zip(*rows)
        sampled = {row[0]: row for row in rows}
        for x in (heel, instep, toe):
            if x_values[0] < x < x_values[-1] and x not in sampled:
                sampled[x] = (x, *(sleek.curve(x_values, field, x) for field in fields))
        moved = []
        for x, inner, outer, top, exponent in sorted(sampled.values()):
            # The available width is measured from the bed. Put the entire
            # adjustment on the outside so a narrow boot keeps its bed face.
            offset, _, width, _, rise = [np.interp(x, anchors, component) for component in shifts.T]
            moved.append((x + offset, inner, outer + width, top + rise, exponent * exponent_scale))
        return moved

    body = sleek.boot(-ANKLE_H, FOOT_BED, gem, edit_rows=edit, creases=moved_creases,
                      finish=lambda rings: _bed_supported(rings, FOOT_BED, axis=0),
                      stations=moved_stations)
    # Boolean seams between the overlapping upper and lower bands can leave a
    # coplanar sliver. Collapse those faces without moving the print surfaces.
    return (body.simplify(0),)


@lru_cache(maxsize=96)
def _parts(site, values, gem):
    profile = PROFILES[site]
    profile.sections(values)
    stock = sleek.build(gem).end(site).parts
    if list(values) == profile.defaults:
        return tuple(stock)
    solids = _helmet(values, gem) if site == "head" else _boot(values, gem)
    return tuple(replace(part, solid=solid) for part, solid in zip(stock, solids, strict=True))


def parts(site, values, gem=False):
    return list(_parts(site, tuple(values), gem))
