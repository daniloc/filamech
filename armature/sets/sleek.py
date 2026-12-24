"""Envelope, the unadorned base set. Keep the sleek key for existing files, plates and recipes.

Each profile describes only the outside. shells.py supplies joint room, fittings and supports.
"""
from functools import lru_cache

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, Mesh, Mesh64

from .. import shells, visor as lenses
from ..connectors import TONGUE_Y0, elbow_adapter, elbow_pocket
from ..joint import cup_end
from ..parts import ArmorSet, End, Part
from ..scale import S, real
from ..reach import BACK_BEND, elbow_bowl
from ..shells import HIPS_TOP, JAW_ROOM, JAW_TOP, PAD_LOW, PLUG_FIT, TORSO_SEAM, neck_socket
from ..skeleton import ANKLE_H, FOOT_BED, FOREARM, HEAD_BED, LEG, NECK_Y
from ..solids import both, box, ex, union


def curve(t, y, at, creases=()):
    """Smooth interpolation that never overshoots its control points (monotone cubic)."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    h, d = np.diff(t), np.diff(y) / np.diff(t)
    m = np.zeros(len(t))
    for i in range(1, len(t) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    m[0], m[-1] = d[0], d[-1]
    i = np.clip(np.searchsorted(t, at) - 1, 0, len(h) - 1)
    s = (at - t[i]) / h[i]
    left, right = m[i], m[i + 1]
    if len(creases):
        left = np.where(np.isin(t[i], creases), d[i], left)
        right = np.where(np.isin(t[i + 1], creases), d[i], right)
    return (1 + 2 * s) * (1 - s) ** 2 * y[i] + s * (1 - s) ** 2 * h[i] * left + s * s * (3 - 2 * s) * y[i + 1] + s * s * (s - 1) * h[i] * right


# Match the printed triangle size across the kit. Use nominal sections so that
# editing a width never pops a whole row of faces in or out of existence.
GEM_WIDTH = real(4.0)
GEM_HEIGHT = GEM_WIDTH * np.sqrt(3) / 2


def gem_sides(rows):
    """Choose whole quadrants from a representative girth, allowing for boxy corners."""
    diameters = [(r-l+f-b)/2 for _, l, r, b, f, *_ in rows]
    girth = np.pi * np.percentile(diameters, 75) * 1.06
    return max(8, 4 * round(girth / (4*GEM_WIDTH)))


def gem_count(length):
    return max(1, round(length / GEM_HEIGHT))


def facet_ring(ring, n, phase):
    """Space corners by arc length in each quadrant, keeping the reflection axes exact."""
    quadrants = np.split(ring, 4)
    points = []
    for i, quadrant in enumerate(quadrants):
        q = np.vstack([quadrant, quadrants[(i+1) % 4][0]])
        distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        at = (np.arange(n//4) + phase/2) * (distance[-1] * 4 / n)
        points.append(np.column_stack([np.interp(at, distance, values) for values in q.T]))
    return np.vstack(points)


def torso_facet(ring, index):
    """Bow the flat panels so the staggered faces catch light across the sternum and spine."""
    center = sum(TORSO_SEAM)/2
    x, y, z = ring.T
    # Protect the corners of the rectangular waist cavity under the chord.
    x *= 1 + .025*np.clip((21-y)/9, 0, 1)*np.clip(y/6, 0, 1)
    # Let the extra depth vanish at the side edges and at the neck.
    crown = np.maximum(0, 1 - (x/max(abs(x)))**2)
    blend = np.clip((y-1)/8, 0, 1) * np.clip((39-y)/9, 0, 1)
    z += np.sign(z-center)*crown*(.65 + .85*blend)
    return facet_ring(ring, gem_sides(TORSO), (index+1) % 2)


def crown_panels(solid, rings):
    """Lift alternating peaks on the broad, nearly flat front and rear faces.

    Position peaks after triangulating. A convex hull taken afterwards would
    erase the valleys between them. Fade the relief at the sockets and seams.
    """
    levels = np.array([ring[0, 1] for ring in rings])
    center = sum(TORSO_SEAM)/2

    def lift(vertices):
        points = vertices.copy()
        x, y, z = points.T
        bands = np.rint(np.interp(y, levels, np.arange(len(levels))))
        phase = np.where(bands % 2, 1, -1)
        wave = phase*np.cos(2*np.pi*x/(3*GEM_WIDTH))
        mask = np.clip((abs(z-center)-7)/3, 0, 1) * np.clip((15-abs(x))/5, 0, 1)
        mask *= np.clip((y-3)/6, 0, 1) * np.clip((38-y)/7, 0, 1)
        z += np.sign(z-center)*mask*(.65+.82*wave)
        return points

    # A flared panel can use most of the available overhang already. Reduce
    # only peaks touching steep triangles, then check their neighbors again.
    mesh = solid.to_mesh64()
    base, faces = mesh.vert_properties[:, :3], mesh.tri_verts
    points = lift(base)
    for _ in range(16):
        triangles = points[faces]
        a, b, c = triangles.transpose(1, 0, 2)
        normals = np.cross(b-a, c-a)
        # Panels print neck down, with positive y pointing toward the bed.
        steep = normals[:, 1] > np.hypot(normals[:, 0], normals[:, 2]) + 1e-8
        steep &= np.ptp(triangles[:, :, 1], axis=1) > 1e-7
        if not steep.any():
            return Manifold(Mesh64(points, faces))
        ids = np.unique(faces[steep])
        points[ids, 2] = (points[ids, 2]+base[ids, 2])/2
    return solid


def skin(rows, n=None, step=1.0, c=(0.0, 0.0), gem=False, bed=None, creases=(), finish=None,
         stations=(), facet=None):
    """Tube along y. Each row: (y, x0, x1, z0, z1, squareness); 2 is an ellipse, 4 nearly a box.
    c is the (x, z) centre line, or a row-by-row list of them."""
    rows = sorted(rows)
    t = [r[0] for r in rows]
    cs = list(c) if isinstance(c[0], tuple) else [c] * len(rows)
    sides = (n or gem_sides(rows)) if gem else None
    n = 128 if gem else (n or 80)
    if gem:
        # Alternate a vertex and a flat on the centerline, as in Forge's staggered bands.
        ys = np.linspace(t[0], t[-1], max(3, gem_count(t[-1]-t[0]) + 1))
    else:
        ys = np.linspace(t[0], t[-1], max(4, int((t[-1] - t[0]) / step) + 1))
    if gem and len(stations):
        # Pin the ring count and phase while a handle moves or a crease toggles.
        ys = np.unique([t[0], *(y for y in stations if t[0] < y < t[-1]), t[-1]])
    elif len(creases):
        ys = np.unique(np.append(ys, [y for y in creases if t[0] < y < t[-1]]))
    x0, x1, z0, z1, e = (curve(t, [r[k] for r in rows], ys, creases) for k in range(1, 6))
    cx, cz = (curve(t, [q[k] for q in cs], ys, creases) for k in (0, 1))
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rings = []
    for i, y in enumerate(ys):
        co, si = np.cos(a), np.sin(a)
        if gem:
            co[abs(co)<1e-12] = si[abs(si)<1e-12] = 0
        u, w = np.sign(co) * np.abs(co) ** (2 / e[i]), np.sign(si) * np.abs(si) ** (2 / e[i])
        if gem:
            u *= 1.02
            w *= 1.02
        x = cx[i] + np.where(u > 0, u * (x1[i] - cx[i]), -u * (x0[i] - cx[i]))
        z = cz[i] + np.where(w > 0, w * (z1[i] - cz[i]), -w * (z0[i] - cz[i]))
        ring = np.column_stack([x, np.full(n, y), z])
        if gem:
            ring = facet(ring, i) if facet else facet_ring(ring, sides, i % 2)
        if gem and bed is not None and finish is None:
            # Boots print on their side. Extend each band to the bed just
            # enough to support both its toe and heel facets within 45°.
            run = np.maximum(0, x - bed) * MAX_SLOPE
            ring = np.vstack([ring, (bed, y, min(z + run)), (bed, y, max(z - run))])
        rings.append(ring)
    if finish:
        return finish(rings)
    if gem:
        return _gem_bands(rings)
    return _close_rings(rings, (cx[0], ys[0], cz[0]), (cx[-1], ys[-1], cz[-1]))


def _gem_bands(rings):
    """Hull only adjacent rings so the facets keep a pinched waist."""
    return union(Manifold.hull_points(np.vstack((a, b))) for a, b in zip(rings, rings[1:]))


def _close_rings(rings, start, end):
    k, n = len(rings), len(rings[0])
    v = np.vstack(rings + [[start, end]])
    j, q = np.arange(n), np.roll(np.arange(n), -1)
    f = [np.column_stack([i * n + j, (i + 1) * n + j, (i + 1) * n + q]) for i in range(k - 1)] + [np.column_stack([i * n + j, (i + 1) * n + q, i * n + q]) for i in range(k - 1)]
    f += [np.column_stack([np.full(n, k * n), j, q]), np.column_stack([np.full(n, k * n + 1), (k - 1) * n + q, (k - 1) * n + j])]
    m = Manifold(Mesh(v.astype(np.float32), np.vstack(f).astype(np.uint32)))
    if m.volume() < 0:
        m = Manifold(Mesh(v.astype(np.float32), np.vstack(f)[:, ::-1].astype(np.uint32)))
    return m


def even(y, w, z0, z1, e):
    return (y, -w, w, z0, z1, e)


# One continuous contour at the seam. The shoulder sockets and the two
# different sets of plugs are cut after separating the front and back.
TORSO = [
    even(1.2, 11.15, -9.2, 15.2, 5.8),
    even(10, 13.65, -9.8, 16.2, 6.3),
    even(20, 17.2, -11.7, 16.8, 3.3),
    even(29, 20.2, -13, 17.5, 2.8),
    even(36, 19.4, -12.4, 15, 2.7),
    even(shells.TORSO_TOP, 15, -9.5, 10.5, 2.7),
]

THIGH = [
    (shells.THIGH_LOW, -7.4, 7.8, -8.2, 8.8, 3.2),
    (-22, -7.5, 8.8, -10, 11.2, 2.9),
    (-11, -7.1, 9.6, -11.6, 12.1, 2.85),
    (-2, -6.2, 9.6, -11.8, 12, 2.85),
    (6.2, -4.2, 7.8, -10.4, 10.8, 3),
]

SHIN = [
    even(-LEG - 1.6, 12.9, -12.9, 13.2, 2.6),
    even(-40, 12.9, -13, 13.4, 2.6),
    even(-32, 11, -12.2, 12.6, 2.6),
    even(-24, 10.3, -13.2, 12.2, 2.5),
    even(-16, 10.6, -14, 12.5, 2.4),
    even(-8, 11.2, -12.8, 13.2, 2.4),
    even(1, 11.6, -11.6, 13, 2.3),
    even(7, 10.9, -11, 11.4, 2.3),
]

# Left arm, in the bone's frame. -x faces forward and +z faces out.
SHOULDER = [
    even(PAD_LOW, 8, -8, 8.4, 2.7),
    even(-14, 10.3, -8, 11, 2.5),
    even(-6, 12.3, -8, 13.4, 2.3),
    even(0, 11.9, -8, 12.2, 2.2),
    even(3, 10.4, -7, 10.4, 2.1),
    even(5, 8, -7, 7.6, 2.1),
]

# Editable sections from wrist to elbow, in (height, left, right, back, front) order.
GAUNTLET = [
    (-FOREARM + .3, -9.4, 9.4, -8.9, 9.4),
    (-26, -10.5, 10.5, -10.6, 11),
    (-15, -11.8, 11.8, -12.2, 12.4),
]


# Diameters and heights are stored in tenths of a printed mm. Retain the three
# roundness slots for older designs. The editor sets them together.
SPAN_LIMITS = [(120, 192), (120, 192), (125, 193), (125, 193), (148, 188), (148, 188)]
SPANS = [round(span * S * 10) for _, x0, x1, z0, z1 in GAUNTLET for span in (x1 - x0, z1 - z0)]
HEIGHTS = [round((r[0] - GAUNTLET[0][0]) * S * 10) for r in GAUNTLET]
ROUNDNESS = [75] * 3
PROFILE = SPANS + HEIGHTS + ROUNDNESS + [0, 0, 0]
LIMITS = SPAN_LIMITS + [(0, 75), (36, 116), (100, 152)] + [(0, 100)] * 3 + [(0, 1)] * 3
MIN_GAP = 36
MAX_SLOPE = .96
# Keep enough material around the rectangular opening as its outside rounds off.
ROUND_FLOOR = [round(120 + 14 * max(0, r - 75) / 25) for r in range(101)]
QUADRANT = 20


def profile_data():
    return dict(rows=GAUNTLET, defaults=PROFILE, limits=LIMITS, scale=S, minGap=MIN_GAP,
                maxSlope=MAX_SLOPE, floor=ROUND_FLOOR, quadrant=QUADRANT)


def _section(row, rounding):
    """Sample the same rays for every section, including the four exact corners at zero roundness."""
    _, x0, x1, z0, z1 = row
    a = np.arange(4 * QUADRANT) * (np.pi / (2 * QUADRANT))
    rays = np.column_stack([np.cos(a), np.sin(a)])
    rays /= np.abs(rays).max(axis=1, keepdims=True)
    if rounding:
        rays /= np.linalg.norm(rays, ord=200 / rounding, axis=1, keepdims=True)
    return rays * np.where(rays >= 0, [x1, z1], [-x0, -z0])


def _outward(delta, direction):
    """Fastest outward movement, including at a square corner. Inward taper needs no support."""
    return np.linalg.norm(np.maximum(delta * direction, 0), axis=-1).max()


def _loft_profile(rows, rounding, creases, gem=False):
    """Cubic transitions through the rings, with independent one-sided tangents at creases."""
    heights = np.array([r[0] for r in rows])
    sections = np.stack([_section(row, r) for row, r in zip(rows, rounding)])
    direction = np.sign(sections[0])
    spans = np.diff(heights)
    slopes = np.diff(sections, axis=0) / spans[:, None, None]
    tangents = np.zeros_like(sections)
    tangents[0], tangents[-1] = slopes[0], slopes[-1]
    a, b = slopes[:-1], slopes[1:]
    np.divide(2*a*b, a+b, out=tangents[1:-1], where=a*b > 0)
    rings = []
    for i, (length, slope) in enumerate(zip(spans, slopes)):
        rate = _outward(slope, direction)
        if rate > MAX_SLOPE + 1e-8:
            raise ValueError("too steep between sections")
        left = slope if creases[i] else tangents[i]
        right = slope if creases[i+1] else tangents[i+1]
        steps = max(2, int(np.ceil(length / .65)))
        t = np.linspace(0, 1, steps+1)[:, None, None]
        linear = sections[i] + t * length * slope
        bend = length * t * (1-t) * ((1-t)*(left-slope) - t*(right-slope))
        # Reduce the rounding of a steep transition only as much as needed.
        peak = _outward(np.diff(linear + bend, axis=0) * (steps / length), direction)
        if peak > MAX_SLOPE:
            bend *= max(0, MAX_SLOPE - rate) / (peak - rate)
        for j, (x, z) in enumerate((linear + bend)[:-1].transpose(0, 2, 1)):
            rings.append(np.column_stack([x, np.full(len(x), heights[i] + length*j/steps), z]))
    x, z = sections[-1].T
    rings.append(np.column_stack([x, np.full(len(x), heights[-1]), z]))
    if gem:
        return _gem_sleeve(rings, heights, rounding)
    return _close_rings(rings, (0, heights[0], 0), (0, heights[-1], 0))


def _gem_sleeve(rings, heights, rounding):
    """Resample the edited loft, preserving the movable sections and elbow rim."""
    # Keep a straight cuff below a raised wrist. Short bands need room for a
    # half-step between vertices so keep the same polygon through that cuff.
    ys = np.array([ring[0, 1] for ring in rings])
    extents = np.array([(x.min(), x.max(), z.min(), z.max()) for x, _, z in np.transpose(rings, (0, 2, 1))])
    stations = [heights[0]]
    # Fixed row counts prevent a half-step jump when a handle crosses a threshold.
    nominal = [row[0] for row in GAUNTLET] + [ELBOW_RIM]
    counts = [1] * (len(heights)-4) + [gem_count(b-a) for a, b in zip(nominal, nominal[1:])]
    for lo, hi, count in zip(heights, heights[1:], counts):
        stations.extend(np.linspace(lo, hi, count+1)[1:])
    bands = []
    sides = gem_sides(GAUNTLET)
    for i, y in enumerate(stations):
        left, right, back, front = [np.interp(y, ys, edge) for edge in extents.T]
        r = np.interp(y, heights, rounding) / 100
        # At the lip a polygon with flats on the axes surrounds the entire
        # elbow bowl. Move the off-axis corners outward as the shape squares up.
        phase = (len(stations)-1-i) % 2
        if len(heights) > 4 and i == 0:
            phase = (len(stations)-2) % 2
        # A half step gives a flat at the lip. Circumscribe the round
        # section there to preserve the wall over the moving elbow.
        row = (y, left, right, back, front)
        outline = _section(row, 100*r)
        x, z = facet_ring(outline, sides, 1-phase).T
        gain = 1 + .036*r
        # Give the broad flats of square cuffs enough crown to keep their
        # triangular facets distinct. The lip and its opening stay level.
        flat = (1-r)*.085*np.clip((-y-8)/10, 0, 1)
        x, z = (x*(gain + flat*(1 - (z/max(abs(z)))**2)),
                z*(gain + flat*(1 - (x/max(abs(x)))**2)))
        # Trim only corners that would advance farther than a layer can support.
        contour = CrossSection([np.column_stack([x, z])])
        if bands:
            reach = (y - stations[i-1]) * MAX_SLOPE
            contour ^= below.offset(reach, JoinType.Round, 64)
        below = contour
        x, z = contour.to_polygons()[0].T
        bands.append(np.column_stack([x, np.full(len(x), y), z]))
    return _gem_bands(bands)


# Above this plane the swept upper arm starts to cut through the rim, leaving
# isolated peaks on round sleeves. Finish just below the flare in the sweep.
ELBOW_RIM = 4.5


@lru_cache
def _elbow_opening():
    """A smooth U that contains the forward sweep, with radiused ends at the lip."""
    half, fillet = 8.0, 1.2
    t = np.linspace(0, np.pi / 2, 33)
    side = [(half * np.sin(a), -.5 - half * np.cos(a)) for a in t]
    side += [(half + fillet * (1 - np.cos(a)), ELBOW_RIM - fillet * (1 - np.sin(a))) for a in t[::2]]
    side.append((half + fillet, ELBOW_RIM + 1))
    return ex([(-x, y) for x, y in side[:0:-1]] + side, 0, 20)


def gauntlet(values, gem=False):
    """Cut the visible opening before applying the shared joint and grip clearances."""
    values = list(values)
    if len(values) == 6:
        values += PROFILE[6:]
    if len(values) != len(PROFILE) or any(type(v) is not int or not lo <= v <= hi
                                          for v, (lo, hi) in zip(values, LIMITS)):
        raise ValueError("invalid gauntlet profile")
    heights, rounding, creases = values[6:9], values[9:12], values[12:]
    if min(np.diff(heights)) < MIN_GAP:
        raise ValueError("sections too close")
    rows = list(GAUNTLET)
    for i, (y, x0, x1, z0, z1) in enumerate(GAUNTLET):
        if min(values[2*i:2*i+2]) < ROUND_FLOOR[rounding[i]]:
            raise ValueError("too thin for a round section")
        dw, dd = [(values[j] - SPANS[j]) / (20 * S) for j in (2*i, 2*i+1)]
        rows[i] = (y + (heights[i] - HEIGHTS[i]) / (10*S), x0-dw, x1+dw, z0-dd, z1+dd)
    # Carry the upper profile straight through the joint with a gentle taper.
    # Keep the rim thick enough around the elbow bowl at the narrowest setting.
    _, left, right, back, front = rows[-1]
    # Transfer part of the upper flare so a wide square rim clears the shoulder mid-bend.
    rx = 11.3 + .4 * max(0, (right - left) / 2 - 11.9)
    rz = 11.3 + .4 * max(0, (front - back) / 2 - 11.9)
    rows.append((ELBOW_RIM, -rx, rx, -rz, rz))
    rounding.append(rounding[-1])
    creases.append(0)
    if heights[0]:
        # Raising the first section extends its shape down to the wrist opening.
        rows.insert(0, (GAUNTLET[0][0], *rows[0][1:]))
        rounding.insert(0, rounding[0])
        creases.insert(0, 0)
    return shells.sleeve(_loft_profile(rows, rounding, creases, gem) - _elbow_opening())


def torso(gem=False):
    def panels(rings):
        return crown_panels(_gem_bands(rings), rings)
    m = skin(TORSO, c=(0, sum(TORSO_SEAM) / 2), gem=gem, facet=torso_facet,
             finish=panels if gem else None)
    return m ^ box(-60, 60, 0, 60, TORSO_SEAM[0], 60), m ^ box(-60, 60, 0, 60, -60, TORSO_SEAM[1])


def hip_rows(top):
    return [even(-12.6, 2.2, -4, 7.4, 2.2), even(-8, 4.6, -8.2, 10.8, 2.5),
                 even(-2, 8.6, -10.8, 12.2, 2.5), even(5, 10.2, -10.6, 11.6, 2.8),
                 even(top, 10.4, -9.8, 10.2, 3)]


def hips(top, gem=False):
    return skin(hip_rows(top), gem=gem)


@lru_cache
def ankle_cut():
    """Lift the hem at the front and back to let the boot rock."""
    hem = SHIN[0][0]
    z = np.linspace(-20, 20, 81)
    up = hem + 6.8 * np.clip((np.abs(z) - 4) / 7, 0, 1) ** 1.2
    cut = ex([(hem - 9, -20)] + list(zip(up, z)) + [(hem - 9, 20)], -30, 30)
    return cut.transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def shin(gem=False):
    return skin(SHIN, gem=gem) - ankle_cut()


def buster():
    """Arm cannon to match. Prints standing on its muzzle."""
    y = np.linspace(-54, 7, 62)
    r = curve([-54, -47, -36, -20, -6, 7], [9.4, 10.8, 12.4, 12.8, 12.3, 11.2], y)
    bore = [(0, -36), (6.6, -42.6), (6.6, -54)]
    prof = CrossSection([[(0, 7)] + list(zip(r, y))[::-1] + bore[::-1]])
    prof = prof if prof.area() > 0 else CrossSection([([(0, 7)] + list(zip(r, y))[::-1] + bore[::-1])[::-1]])
    m = Manifold.revolve(prof, 96).rotate((-90, 0, 0))                              # height becomes -z turned to y
    m = m if abs(m.bounding_box()[1] + 54) < 1 else m.rotate((180, 0, 0))
    return m - elbow_pocket() - elbow_bowl(-TONGUE_Y0)


# ---------------------------------------------------------------- boot


def boot(sole, bed, gem=False, *, bulk=50):
    """Right boot, printed on the inside. X toward the toe, Y up, Z outward.

    Interpolate a short runner and a broad sabaton. The foot grows outwards
    only. The level sole, jaw gap and bridge over the cup root stay fixed.
    """
    t = bulk / 100
    heel, toe, outer = -15.5-2*t, 23+5*t, 11+4*t
    deck = sole + 3.4
    # A continuous, chamfered outsole under the heel, socket and toe box.
    outline = [(heel+1, sole), (toe-1.4, sole), (toe, sole+1.4), (toe, deck),
               (heel, deck), (heel, sole+1)]
    tread = CrossSection([outline])
    base = Manifold.hull_points(np.vstack([
        np.column_stack((poly, np.full(len(poly), z)))
        for inset, z in ((0, bed), (0, outer-.9), (.9, outer))
        for poly in tread.offset(-inset, JoinType.Miter).to_polygons()
    ]))

    # Make each station reach the bed with a short, printable ramp. This
    # also keeps the gem toe supported when its first facet slopes inward.
    def supported(rings):
        result = []
        for ring in rings:
            x, y, z = ring.T
            run = .7*np.maximum(0, x-bed)
            result.append(np.vstack((ring, (bed, y[0], min(z+run)), (bed, y[0], max(z-run)))))
        return _gem_bands(result)

    def armor(rows):
        # Sweep the upper half of a superellipse along the length of the boot.
        # Its widest point lands just below the raised lip of the sole.
        mid = deck-.8
        sections = [(x, bed-1, out, 2*mid-top, top, 3.2+t) for x, out, top in rows]
        upper = skin(sections, c=(1, mid), gem=gem, step=.8, finish=supported,
                     stations=[row[0] for row in rows])
        return upper.transform(np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float))

    # Ankle guards flank the moving jaws. Give the toe a real end wall
    # even at the smallest setting, with a swept instep and a clipped nose.
    upper = armor([
        (heel+.45, outer-4, -9.4), (-13.8-t, outer-1.8, -5.4), (-12.2, outer-1.4, -5),
        (-9.9, outer-1.8, -11.6), (0, outer-2.8, -11.9),
        (9.9, outer-1.8, -11.6), (12.8, outer-1.2, -5), (15, outer-1, -5.6),
        (toe-4.5, outer-1, -10+1.6*t), (toe-.5, outer-3.5, -13+2.4*t),
    ]) ^ box(-60, 60, deck-.5, 60, bed, 60)
    socket = cup_end(16, floor=bed, slim=2.0).rotate((0, 0, 90))
    # Carry the swept toe and heel through the tread. The inside lies
    # on the bed, so the two leading bevels grow less than 1:1 per layer.
    footprint = [(heel+2.4, bed), (toe-2.4, bed), (toe, bed+3),
                 (toe, outer-4), (toe-4, outer), (heel+4, outer),
                 (heel, outer-4), (heel, bed+3)]
    plan = ex(footprint, -60, 60).rotate((90, 0, 0))
    return (((base + upper) ^ plan) + socket).simplify(0)


# ---------------------------------------------------------------- head


VISOR_BACK, VISOR_HALF = lenses.BACK, 10.8     # the colour insert's flat back, and where it ends at the sides


def visor_rows():
    rows = [even(-6, 11.6, -13, 12.2, 2.4), even(0, 13.6, -14, 13.8, 2.5),
            even(8, 14.4, -15, 14.6, 2.6), even(15, 14, -15, 13.6, 2.5),
            even(21, 11.6, -14.6, 10.6, 2.3), even(25, 7.6, -12.6, 6.4, 2.2),
            even(27, 3.6, -10, 2, 2), even(27.5, 1, -6, -2, 2)]
    c = [(0, 0), (0, 0), (0, 0), (0, -.5), (0, -2), (0, -3), (0, -4), (0, -4)]
    return rows, c


@lru_cache
def _neck_clearance():
    """Inside this cone the rim clears the flat shoulder deck at any heading.

    The low edge toward the chest drops by r*sin(nod) as the head nods.
    Leave the socket intact and lift only the outer corners of the skirt.
    """
    angle = np.radians(25)
    gap = NECK_Y - shells.TORSO_TOP - real(.1)
    radius = lambda y: (gap + y*np.cos(angle))/np.sin(angle)
    return Manifold.cylinder(72, radius(-7), radius(65), 96).rotate((-90, 0, 0)).translate((0, -7, 0))


def _hollow_helmet(m):
    def vault(w, z, y0, y1):
        o = CrossSection([[(w, -60), (w, z), (5, z + w - 5), (-5, z + w - 5), (-w, z), (-w, -60)][::-1]])
        o = o if o.area() > 0 else CrossSection([[(w, -60), (w, z), (5, z + w - 5), (-5, z + w - 5), (-w, z), (-w, -60)]])
        return Manifold.extrude(o, y1 - y0).rotate((90, 0, 0)).translate((0, y1, 0))
    w = JAW_ROOM
    neck = vault(w, 3, -30, 4.5) + vault(8, 3.2, 3.5, JAW_TOP)
    under = ex([(-30, 0), (-.5, 0), (-.5, 7.6), (-30, 37.1)], -w, w)                   # (y, z): the chin's underside climbs at 45 degrees
    neck += under.transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    m -= neck
    m += both(ex([(6.3, 5.6), (10, 5.6), (10, 12), (6.3, 12)], HEAD_BED, -6.4))
    return (m + neck_socket()) ^ _neck_clearance()


def visor(insert=False, gem=False, *, skin_override=None, lens_values=lenses.DEFAULT):
    """Helmet with a visor. Prints on its back; the cavity round the neck jaws closes with a 10 mm bridge.
    insert=True leaves a slot for a visor in a second color and returns (helmet, visor)."""
    rows, c = visor_rows()
    m = skin(rows, c=c, step=.5, gem=gem) if skin_override is None else skin_override
    m ^= box(-40, 40, -6, 60, HEAD_BED, 60)
    if lens_values != lenses.DEFAULT:
        return lenses.fitted(m, lens_values, _hollow_helmet)
    radius = 3.6
    ends = [CrossSection.circle(radius, 48).translate((s * (VISOR_HALF - radius), 10)) for s in (-1, 1)]
    hole = CrossSection.batch_hull(ends)
    if skin_override is not None:
        # A low, pinched crown can otherwise leave the upper insert ribs
        # detached. Keep material around the lens before cutting the socket.
        seat = hole.offset(real(.8), JoinType.Round)
        m += Manifold.extrude(seat, VISOR_BACK+2.2-HEAD_BED).translate((0, 0, HEAD_BED))
    m = _hollow_helmet(m)
    # A single capsule-shaped lens, slightly recessed into the same surface as the helmet.
    cut = lambda o: Manifold.extrude(o, 40).translate((0, 0, VISOR_BACK))
    fill = m.translate((0, 0, -.75))
    if not insert:
        return m - (cut(hole) - fill)
    lens = cut(hole.offset(-PLUG_FIT, JoinType.Miter)) ^ fill
    ribs = []
    for x in (2.6, 6.4):                                                              # crush ribs on the upper and lower edges
        col = hole ^ CrossSection.square((.02, 60), True).translate((x, 0))
        _, low, _, high = col.bounds()
        ribs += [Manifold.cylinder(3.4, .3, .3, 12).translate((k * x, y, VISOR_BACK)) for y in (low + PLUG_FIT, high - PLUG_FIT) for k in (1, -1)]
    return m - cut(hole) - lenses.push_slot(lens_values), lens + union(ribs)


# ---------------------------------------------------------------- the set


@lru_cache
def build(gem=False):
    front, back = shells.torso(*torso(gem))
    thigh_f, thigh_b = shells.thigh(skin(THIGH, c=(1, 0), gem=gem))
    shin_f, shin_b = shells.shin(shin(gem))
    hip_f, hip_b = shells.hips(hips(HIPS_TOP, gem), thigh_f.solid + thigh_b.solid)
    pad = shells.pad(skin(SHOULDER, gem=gem) ^ box(-40, 40, PAD_LOW, 6, -4.5, 40))
    slotted, lens = visor(insert=True, gem=gem)
    return ArmorSet("sleek", "Envelope", worn={
        "chest": [Part("chest_front", front.solid, pull=(0, 0, 1), lay="headfirst", supports=front.supports)],
        "chest_back": [Part("chest_back", back.solid, pull=(0, 0, -1), lay="headfirst", supports=back.supports)],
        "pelvis": [Part("pelvis_front", hip_f.solid, pull=(0, 0, .8), lay="headfirst", supports=hip_f.supports),
                   Part("pelvis_back", hip_b.solid, pull=(0, 0, -.8), lay="headfirst", supports=hip_b.supports)],
        "thigh": [Part("thigh_front", thigh_f.solid, pull=(0, 0, .8), lay="stand", supports=thigh_f.supports, side="left"),
                  Part("thigh_back", thigh_b.solid, pull=(0, 0, -.8), lay="stand", supports=thigh_b.supports, side="left")],
        "shin": [Part("shin_front", shin_f.solid, pull=(0, 0, .8), lay="headfirst", supports=shin_f.supports),
                 Part("shin_back", shin_b.solid, pull=(0, 0, -.8), lay="headfirst", supports=shin_b.supports)],
        "upper_arm": [Part("shoulder", pad.solid, pull=(0, 0, 1), lay="stand", supports=pad.supports, side="left")],
        "forearm": [Part("gauntlet", gauntlet(SPANS, gem), pull=(0, -1.6, 0), lay="stand")],
    }, ends=[
        End("head", "sleek", "Envelope, color visor", [Part("head_for_visor", slotted), Part("visor", lens, "trim", pull=(0, 0, 1))], nod=(-25, 25)),
        End("head", "sleek_plain", "Envelope, one color", [Part("head", visor())], nod=(-25, 25)),
        End("foot", "sleek", "Envelope", [Part("boot", boot(-ANKLE_H, FOOT_BED, gem), side="right")]),
        End("fore", "buster_sleek", "Envelope buster", [Part("buster", buster(), pull=(0, -1.4, 0), lay="stand")],
            hidden=[Part("elbow_adapter", elbow_adapter(), "bone")], whole_arm=True, bend_back=BACK_BEND),
    ])
