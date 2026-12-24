"""Editable Envelope torso panels and shoulder pads, with stock mount surfaces."""
from dataclasses import replace

import numpy as np

from . import sets, shells
from .profiles import Profile, supported_skin
from .sets import sleek
from .solids import box


_TORSO_ROWS = (1, 2, 3)
_PAD_ROWS = (1, 2, 3)
_SEAM_CENTER = sum(shells.TORSO_SEAM) / 2


def _panel_rows(rows, indices, *, back=None, front=None):
    return [(y, left, right, z0 if back is None else back, z1 if front is None else front)
            for y, left, right, z0, z1, _ in (rows[i] for i in indices)]

PROFILES = {
    "chest": Profile(
        names=("Waist", "Ribs", "Chest"),
        rows=_panel_rows(sleek.TORSO, _TORSO_ROWS, back=shells.TORSO_SEAM[0]),
        ranges=[(-10, 24), (0, 12), (-17, 28), (-8, 22), (-16, 20), (-6, 16),
                (-12, 12), (-16, 16), (-12, 12)],
        base=sleek.TORSO[0][0], center=(0, 21, 7), size=63, gap=25, depth="front",
    ),
    "chest_back": Profile(
        names=("Waist", "Ribs", "Back"),
        rows=_panel_rows(sleek.TORSO, _TORSO_ROWS, front=shells.TORSO_SEAM[1]),
        ranges=[(-12, 20), (-7, 11), (-17, 25), (-11, 20), (-16, 20), (-6, 19),
                (-12, 12), (-16, 16), (-12, 12)],
        base=sleek.TORSO[0][0], center=(0, 21, -6), size=61, gap=25, depth="back",
    ),
    "upper_arm": Profile(
        names=("Lower", "Dome", "Crown"),
        rows=_panel_rows(sleek.SHOULDER, _PAD_ROWS, back=-4.5),
        ranges=[(-6, 18), (-4, 17), (-8, 18), (-6, 14), (-4, 9), (-4, 9),
                (-8, 10), (-8, 8), (-5, 5)],
        base=shells.PAD_LOW, center=(0, -8, 5), size=43, gap=20, depth="front",
    ),
}


def _smooth_panel(rows, stock, corner, sign, creases):
    """Loft through the finished sections, rather than clamping each vertex
    of the loft to the backing. Each angular ray has one monotone radius
    between controls, including where the backing takes over.
    """
    def ease(t):
        t = np.clip(t, 0, 1)
        return t*t*(3-2*t)

    def radius(w, d, power):
        return ((abs(cos)/w)**power + (abs(sin)/d)**power)**(-1/power)

    angles = np.linspace(0, 2*np.pi, 112, endpoint=False)
    cos, sin = np.cos(angles), np.sin(angles)
    side = sign*sin
    # Equal subdivisions include every handle without near-coincident rows.
    heights = np.r_[rows[0, 0], *(np.linspace(lo, hi, int(np.ceil((hi-lo)/.55))+1)[1:]
                               for lo, hi in zip(rows[:, 0], rows[1:, 0]))]
    cut = 4 if sign > 0 else 3
    width, back, front, power = [sleek.curve(stock[:, 0], stock[:, col], heights)[:, None]
                           for col in (2, 3, 4, 5)]
    nominal = radius(width, abs(np.where(sin > 0, front, back)-_SEAM_CENTER), power)
    allowance = 2.2*ease((side-.45)/.45)
    if sign > 0:
        allowance = allowance * ease((heights[:, None]-12.8)/9)
    backing = nominal-allowance
    controls = nominal[np.searchsorted(heights, rows[:, 0])]
    for i in _TORSO_ROWS:
        row, rounding = rows[i], corner[i]
        y = row[0]
        index = np.searchsorted(heights, y)
        exponent = power[index, 0]
        target = 2 if rounding > 0 else min(8, 2.5*exponent)
        edited = radius(row[2], abs(row[cut]-_SEAM_CENTER), exponent+(target-exponent)*abs(rounding))
        controls[i] = np.maximum(edited, backing[index])
    radii = np.stack([sleek.curve(rows[:, 0], column, heights, creases)
                      for column in controls.T], axis=1)
    # Ease into the backing over half a unit, even between moved handles.
    correction = np.maximum(.5-abs(radii-backing), 0)**2 / 2
    fade = ease((heights-rows[0, 0])/4)*ease((rows[-2, 0]-heights)/4)
    radii = np.maximum(radii, backing) + correction*fade[:, None]
    # Both halves retain the stock profile along the shared seam.
    r = nominal + ease(side/.62)*(radii-nominal)
    if not np.isfinite(r).all() or np.any(r <= 0):
        raise ValueError("Invalid torso section radius")
    return [np.column_stack((rr*cos, np.full(len(rr), y), _SEAM_CENTER+rr*sin))
            for y, rr in zip(heights, r)]


def _torso_skin(profile, values, gem, sign):
    edited = profile.sections(values)
    stock = np.array(sleek.TORSO)
    # The base is a fixed lip around the waist. The final shoulder and bed
    # sections also stay fixed to keep a shared seam with the opposite shell.
    rows = stock.copy()
    for index, row, nominal in zip(_TORSO_ROWS, edited, profile.rows):
        rows[index, :5] += np.array(row) - nominal
    creases = [rows[index, 0] for index, crease in zip(_TORSO_ROWS, values[12:15]) if crease]
    corner = np.zeros(len(rows))
    delta = values[9] - profile.roundness
    corner[list(_TORSO_ROWS)] = delta / (100-profile.roundness if delta > 0 else profile.roundness)
    if not gem:
        rings = _smooth_panel(rows, stock, corner, sign, creases)
        return supported_skin(rings, (0, _SEAM_CENTER), top_first=True, limit=.80 if sign > 0 else .81)

    base_y, top_y = rows[[0, -1], 0]
    angles = np.linspace(0, 2*np.pi, 128, endpoint=False)
    # Use a fixed number of rows between the handles. This keeps the
    # half-side stagger stable when a section moves.
    counts = [sleek.gem_count(h) for h in np.diff(stock[:4, 0])]
    stock_rim = np.linspace(base_y, top_y, sleek.gem_count(top_y-base_y)+1)[-2:]
    heights = np.r_[base_y, *(np.linspace(lo, hi, count+1)[1:]
                             for lo, hi, count in zip(rows[:, 0], rows[1:, 0], counts)), stock_rim]
    stock_shape = [sleek.curve(stock[:, 0], stock[:, col], heights) for col in range(1, 6)]
    cut_col = 4 if sign > 0 else 3
    depths = sleek.curve(rows[:, 0], rows[:, cut_col], heights, creases)
    widths = sleek.curve(rows[:, 0], rows[:, 2], heights, creases)
    corners = sleek.curve(rows[:, 0], corner, heights, creases)
    rings = []
    for index, (y, depth, width, roundness) in enumerate(zip(heights, depths, widths, corners)):
        fixed_rim = index >= len(heights)-2
        cos, sin = np.cos(angles), np.sin(angles)
        cos[abs(cos)<1e-12] = sin[abs(sin)<1e-12] = 0
        left, right, back, front, exponent = [s[index] for s in stock_shape]
        # Near the split plane both independent panels retain the same
        # outline. Across the face the edits change the width and curvature.
        influence = np.clip(abs(sin)*3, 0, 1)
        influence *= 0 if fixed_rim else np.clip((y-base_y)/4, 0, 1)
        baseline = exponent
        target_exponent = 2 if roundness > 0 else min(8, 2.5 * baseline)
        exponent += (target_exponent - baseline) * abs(roundness) * influence
        x = np.sign(cos) * np.abs(cos) ** (2 / exponent)
        z = np.sign(sin) * np.abs(sin) ** (2 / exponent)
        w = np.where(cos > 0, right, -left)
        editable_side = sign*sin > 0
        w += (width - right) * influence * editable_side
        edge = np.where(sin > 0, front, back)
        edge = np.where(editable_side, edge + (depth - edge) * influence, edge)
        # Near the bone and shoulder cutouts, reserve the stock backing.
        # The remainder can pull in enough to sculpt the face and bevel.
        amount = np.clip((abs(sin) - .48) / .42, 0, 1)
        if sign > 0:
            amount *= np.clip((y-12.8)/9, 0, 1)
        stock_x = np.abs(cos) ** (2 / baseline) * np.where(cos > 0, right, -left)
        stock_z = np.abs(sin) ** (2 / baseline) * np.abs(np.where(sin > 0, front, back) - _SEAM_CENTER)
        x = np.maximum(abs(x*w), stock_x - amount * 2.2) * np.sign(cos)
        z = np.maximum(abs(z*(edge-_SEAM_CENTER)), stock_z - amount * 2.2) * np.sign(sin)
        x, z = x * 1.02, _SEAM_CENTER + z * 1.02
        ring = np.column_stack((x, np.full(len(x), y), z))
        rings.append(sleek.torso_facet(ring, index))
    solid = supported_skin(rings, (0, _SEAM_CENTER), gem, top_first=True, limit=.80 if sign > 0 else .81)
    return sleek.crown_panels(solid, rings)


def _shoulder_skin(profile, values, gem):
    # A short, square flare rotates the diagonals where the round bed
    # meets the first handle. Reserve enough slope for both triangles.
    return profile.skin(sleek.SHOULDER, values, gem=gem,
                        finish=lambda rings: supported_skin(rings, gem=gem, limit=.78))


def parts(site, values, gem=False):
    """Apply outside edits before cutting the same clearances, plugs and print webs."""
    profile = PROFILES[site]
    template = (sleek.build(gem=True) if gem else sets.load("sleek")).worn[site]
    profile.sections(values)
    if list(values) == list(profile.defaults):
        return template
    if site == "upper_arm":
        outside = _shoulder_skin(profile, values, gem)
        shell = shells.pad(outside ^ box(-40, 40, shells.PAD_LOW, 6, -4.5, 40))
    else:
        sign = 1 if site == "chest" else -1
        outside = _torso_skin(profile, values, gem, sign)
        front, back = sleek.torso(gem)
        if sign > 0:
            front = outside ^ box(-60, 60, 0, 60, shells.TORSO_SEAM[0], 60)
        else:
            back = outside ^ box(-60, 60, 0, 60, -60, shells.TORSO_SEAM[1])
        shell = shells.torso(front, back)[0 if sign > 0 else 1]
    return [replace(template[0], solid=shell.solid, supports=shell.supports)]
