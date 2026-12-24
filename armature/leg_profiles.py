"""Envelope outlines below the waist, with the original joint cuts and pegs."""

from dataclasses import replace
from functools import lru_cache

import numpy as np

from . import sets, shells
from .profiles import Profile, supported_skin
from .scale import S
from .sets import sleek
from .solids import box, ex, mirrored


def _control_rows(rows, y):
    """Sample the original outline at heights that can be moved safely."""
    heights = [row[0] for row in rows]
    extents = [sleek.curve(heights, col, y) for col in zip(*(row[1:] for row in rows))]
    return list(zip(y, *extents))


# Leave the top half of the thigh alone. Its corners pass close to the chest
# during a high kick, even when the matching hip shell is absent.
_THIGH_EDIT = _control_rows(sleek.THIGH, (-27, -22, -17))
_THIGH_ROWS = [sleek.THIGH[0], *_THIGH_EDIT, *_control_rows(sleek.THIGH, (-12,)), *sleek.THIGH[2:]]
# Keep the reverse knee shroud out of the editable calf curve. The bent
# thigh brushes close to the back at y=-8 through -10.
_SHIN_EDIT = _control_rows(sleek.SHIN, (-34, -26, -19))
_SHIN_ROWS = [*sleek.SHIN[:2], *_SHIN_EDIT, *_control_rows(sleek.SHIN, (-12,)), *sleek.SHIN[5:]]
_HIP_ROWS = sleek.hip_rows(shells.HIPS_TOP)


PROFILES = {
    "thigh": Profile(
        names=("Knee", "Lower thigh", "Mid thigh"),
        rows=[(y, left+1, right+1, back, front) for y, left, right, back, front, _ in _THIGH_EDIT],
        ranges=[(0, 14), (0, 14), (0, 22), (0, 20), (0, 14), (0, 12),
                (-6, 7), (-8, 8), (-7, 6)],
        base=shells.THIGH_LOW, center=(1, -13, 0), size=54, roundness=75, gap=17,
    ),
    "shin": Profile(
        names=("Ankle", "Calf", "Upper shin"),
        rows=[row[:5] for row in _SHIN_EDIT],
        # Keep the original symmetric range, then flare away from the other leg.
        symmetric_limit=16,
        ranges=[(-9, 80), (-8, 60), (-9, 68), (-8, 60), (-9, 44), (-8, 40),
                (-10, 10), (-10, 10), (-10, 10)],
        base=sleek.SHIN[0][0], center=(0, -22, 0), size=72, roundness=75, gap=20,
    ),
    "pelvis": Profile(
        names=("Hem", "Hip", "Waist"),
        rows=[row[:5] for row in _HIP_ROWS[1:4]],
        ranges=[(0, 14), (0, 12), (0, 16), (0, 20), (-5, 10), (0, 15),
                (-6, 7), (-8, 8), (-7, 7)],
        base=_HIP_ROWS[0][0], center=(0, -1, 1), size=36, roundness=75, gap=20,
    ),
}


@lru_cache
def _knee_back_clearance():
    # Staggered corners at the top can otherwise reach the thigh at 90°.
    # Taper this added clearance into the calf rather than stepping the skin.
    edge = [(-20, -22), (-10.5, -13), (8, -13), (8, -60), (-20, -60)]
    return ex(edge, -40, 40).transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


@lru_cache
def _hip_flank_clearance():
    # At the flanks, the hip sweep meets the waist pocket. Keep the corners
    # open so shell material cannot form a narrow bridge or a loose sliver.
    # Only the front seam needs relief, leaving the deep front face editable.
    edge = [(2.5, -13), (2.8, -10), (3.5, -7.2), (4.7, -5.8),
            (5.5, -5.2), (6.45, -3.1), (8.4, -1), (30, 1), (30, 11)]
    return tuple(box(-40, 40, -13, 11, z0, z1) - ex(mirrored(edge), z0, z1)
                 for z0, z1 in ((-.2, 5.65), (-40, 0)))


def parts(site, values, gem=False):
    """Each selected half keeps the standard split plane, web and mounting peg."""
    if site == "shin" and len(values) == 30:
        front, rear = values[:15], values[15:]
        shin, calf = parts(site, front, gem)[0], parts(site, rear, gem)[1]
        if front != rear:
            fitted = shells.tuck_calf(_shin_skin(tuple(front), gem), calf.solid)
            calf = replace(calf, solid=fitted, side=shin.side or calf.side)
        return [shin, calf]
    PROFILES[site].sections(values)
    return list(_parts(site, tuple(values), gem))


@lru_cache(maxsize=128)
def _parts(site, values, gem):
    profile = PROFILES[site]
    stock = sleek.build(gem=True) if gem else sets.load("sleek")
    if tuple(profile.defaults) == values:
        return tuple(stock.worn[site])

    skin = _shin_skin(values, gem) if site == "shin" else _skin(site, values, gem)
    if site == "thigh":
        halves = shells.thigh(skin)
    elif site == "shin":
        halves = shells.shin(skin)
    else:
        thigh_front, thigh_back = stock.worn["thigh"]
        halves = shells.hips(skin, thigh_front.solid + thigh_back.solid)
        halves = tuple(shells.Shell(half.solid - cut, half.supports)
                       for half, cut in zip(halves, _hip_flank_clearance()))
    handed = site == "shin" and any(values[j]-profile.defaults[j] > profile.symmetric_limit
                                     for j in (0, 2, 4))
    return tuple(replace(p, solid=half.solid, supports=half.supports, side="left" if handed else p.side)
                 for p, half in zip(stock.worn[site], halves))


@lru_cache(maxsize=128)
def _shin_skin(values, gem):
    if tuple(PROFILES["shin"].defaults) == values:
        return sleek.shin(gem)
    return _skin("shin", values, gem) - sleek.ankle_cut() - _knee_back_clearance()


def _flared_shin(rings, gem):
    """Limit flare along fixed rays so even the diagonals print knee first.

    Matching points by superellipse parameter can twist a triangle sideways
    when a wide, square ankle follows a narrow calf. Instead each pair of
    rings shares radial edges. Both triangles of every quad then have one
    edge whose outward slope is bounded by the layer spacing.
    """
    # A large calf immediately above a pinched ankle used to leave the
    # seam cover standing nearly 3 mm off the side like a fin. Ease only
    # the outer flank as it narrows, keeping it under the printable lip.
    for i in range(len(rings)-2, -1, -1):
        ring, previous = rings[i], rings[i+1]
        floor = previous[:, 0].max() - .9*(previous[0, 1]-ring[0, 1])
        width = ring[:, 0].max()
        if width < floor:
            ring[ring[:, 0] > 0, 0] *= floor/width
    if gem:
        return supported_skin(rings, gem=True, top_first=True)
    angles = np.linspace(0, 2*np.pi, 128, endpoint=False)
    rays = np.column_stack((np.cos(angles), np.sin(angles)))
    result = []
    for ring in reversed(rings):
        y = ring[0, 1]
        points = ring[:, (0, 2)]
        # Intersect each ray with its segment of this convex cross-section.
        index = np.searchsorted(np.unwrap(np.arctan2(points[:, 1], points[:, 0])), angles)
        a, b = points[index-1], points[index % len(points)]
        edge = b-a
        radius = (a[:, 0]*edge[:, 1] - a[:, 1]*edge[:, 0]) / (
            rays[:, 0]*edge[:, 1] - rays[:, 1]*edge[:, 0])
        if result:
            radius = np.minimum(radius, previous + sleek.MAX_SLOPE*(last_y-y))
        x, z = (rays*radius[:, None]).T
        result.append(np.column_stack((x, np.full(len(x), y), z)))
        previous, last_y = radius, y
    return sleek._close_rings(result[::-1], (0, rings[0][0, 1], 0), (0, rings[-1][0, 1], 0))


def _skin(site, values, gem):
    rows = {"thigh": _THIGH_ROWS, "shin": _SHIN_ROWS, "pelvis": _HIP_ROWS}[site]
    if site == "shin":
        # Carry the extra width through both hem rows to make a bell-shaped cuff.
        p = PROFILES[site]
        flare = max(0, values[0]-p.defaults[0]-p.symmetric_limit)/(10*S)
        rows = [(y, left, right+flare, back, front, e)
                for y, left, right, back, front, e in rows[:2]] + rows[2:]
        if any(values[j]-p.defaults[j] > (20 if j%2 else p.symmetric_limit)
               for j in range(6)):
            return p.skin(rows, values, gem=gem, finish=lambda rings: _flared_shin(rings, gem))
    center = (1, 0) if site == "thigh" else (0, 0)
    return PROFILES[site].skin(rows, values, gem=gem, c=center, finish=lambda rings: supported_skin(
        rings, center=center, gem=gem, top_first=site != "thigh", limit=.78))
