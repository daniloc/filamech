"""The Sleek armor set: smooth, swept, and one color, so there are no trim pieces at all.

Only the outsides live here. The insides, plugs and snap-off supports are the same as the Hero set's.
Every skin is a smooth tube through a few control sections; edit the tables to reshape it.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, Mesh

from .. import shells
from ..connectors import TONGUE_Y0, elbow_adapter, elbow_pocket
from ..joint import cup_end
from ..parts import ArmorSet, End, Part
from ..reach import BACK_BEND, elbow_bowl
from ..shells import HIPS_TOP, JAW_ROOM, JAW_TOP, PAD_LOW, PLUG_FIT, TORSO_SEAM, neck_socket
from ..skeleton import ANKLE_H, FOOT_BED, FOREARM, HEAD_BED, LEG
from ..solids import both, box, ex, union


def curve(t, y, at):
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
    return (1 + 2 * s) * (1 - s) ** 2 * y[i] + s * (1 - s) ** 2 * h[i] * m[i] + s * s * (3 - 2 * s) * y[i + 1] + s * s * (s - 1) * h[i] * m[i + 1]


def skin(rows, shrink=0.0, n=80, step=1.0, c=(0.0, 0.0)):
    """Smooth tube along y. Each row: (y, x0, x1, z0, z1, squareness); 2 is an ellipse, 4 nearly a box.
    c is the (x, z) centre line, or a row-by-row list of them."""
    rows = sorted(rows)
    t = [r[0] for r in rows]
    cs = list(c) if isinstance(c[0], tuple) else [c] * len(rows)
    ys = np.linspace(t[0], t[-1], max(4, int((t[-1] - t[0]) / step) + 1))
    x0, x1, z0, z1, e = (curve(t, [r[k] for r in rows], ys) for k in range(1, 6))
    cx, cz = (curve(t, [q[k] for q in cs], ys) for k in (0, 1))
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    co, si = np.cos(a), np.sin(a)
    rings = []
    for i, y in enumerate(ys):
        u, w = np.sign(co) * np.abs(co) ** (2 / e[i]), np.sign(si) * np.abs(si) ** (2 / e[i])
        x = cx[i] + np.where(u > 0, u * (x1[i] - cx[i] - shrink), -u * (x0[i] - cx[i] + shrink))
        z = cz[i] + np.where(w > 0, w * (z1[i] - cz[i] - shrink), -w * (z0[i] - cz[i] + shrink))
        rings.append(np.column_stack([x, np.full(n, y), z]))
    k = len(ys)
    v = np.vstack(rings + [[[cx[0], ys[0], cz[0]], [cx[-1], ys[-1], cz[-1]]]])
    j, q = np.arange(n), np.roll(np.arange(n), -1)
    f = [np.column_stack([i * n + j, (i + 1) * n + j, (i + 1) * n + q]) for i in range(k - 1)] + [np.column_stack([i * n + j, (i + 1) * n + q, i * n + q]) for i in range(k - 1)]
    f += [np.column_stack([np.full(n, k * n), j, q]), np.column_stack([np.full(n, k * n + 1), (k - 1) * n + q, (k - 1) * n + j])]
    m = Manifold(Mesh(v.astype(np.float32), np.vstack(f).astype(np.uint32)))
    if m.volume() < 0:
        m = Manifold(Mesh(v.astype(np.float32), np.vstack(f)[:, ::-1].astype(np.uint32)))
    return m


def even(y, w, z0, z1, e):
    return (y, -w, w, z0, z1, e)


def keel(line, x=0.0, lean=0.0):
    """Knife-edged ridge along y: line = [(y, z at its root, z at its edge, half width at the root)]."""
    out = []
    for p, q in zip(line, line[1:]):
        out.append(Manifold.hull_points(np.array([v for y, r, e, w in (p, q) for v in ((x - w, y, r), (x + w, y, r), (x + lean - .35, y, e), (x + lean + .35, y, e))], float)))
    return union(out)


def line(pts, w=.7):
    """Outline of an engraved line through points, tapering to nothing at its far end."""
    p = np.array(pts, float)
    s = np.array([0, *np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    at = np.linspace(0, s[-1], 24)
    x, y = curve(s, p[:, 0], at), curve(s, p[:, 1], at)
    g = np.column_stack([-np.gradient(y), np.gradient(x)]); g /= np.hypot(*g.T)[:, None]
    h = (w / 2 * np.clip(1.15 - at / s[-1], .28, 1))[:, None]
    q = np.column_stack([x, y])
    return [tuple(v) for v in np.vstack([q + g * h, (q - g * h)[::-1]])]


# ---------------------------------------------------------------- torso

FRONT = [even(1.2, 10.9, -10, 15, 4), even(10, 13.4, -10, 16.2, 4.2), even(20, 17, -10, 16.6, 3.2), even(29, 20.4, -10, 17.4, 2.8), even(36, 19.4, -10, 14, 2.8), even(42.4, 14.4, -9, 9.6, 2.8)]
BACK = [even(1.2, 10.9, -9.2, 10, 3.4), even(10, 13.4, -9.6, 10, 3.2), even(20, 17, -11.4, 10, 2.8), even(29, 20.4, -13.4, 10, 2.6), even(36, 19.4, -12.4, 10, 2.6), even(42.4, 14.4, -9, 9, 2.8)]


def torso():
    c = (0, -.8)
    f = skin(FRONT, c=c)
    f += keel([(2, 13, 15.6, 3), (14, 14, 18, 5), (28, 15, 20, 7), (36, 12, 16.4, 6), (42.4, 7, 10.4, 4)])          # prow
    inner = skin(FRONT, 1.6, c=c)
    f -= both(ex([(7.2, 33), (17.2, 34.6), (16.4, 31.2), (9.4, 28.6)], 0, 40)) - inner                               # swept intakes
    groove = skin(FRONT, .6, c=c)
    for pts in ([(7, 22), (13, 24.6), (21, 25)], [(5.2, 15), (11, 18.6), (19, 20)], [(3.8, 8), (9, 12), (16, 14)]):
        f -= both(ex(line(pts, .9), 0, 40)) - groove
    b = skin(BACK, c=c)
    b += both(keel([(12, -8.6, -10.4, 1.6), (22, -9, -17.6, 3), (34, -9, -18.6, 3), (42.4, -6, -9.6, 2)], 7.6, 1.2))   # twin fins
    b += keel([(2, -7, -10, 2.4), (16, -8, -13, 3), (30, -9, -15, 3.4), (42.4, -6, -9.4, 2.4)])                        # spine
    return f ^ box(-60, 60, 0, 60, TORSO_SEAM[0], 60), b ^ box(-60, 60, 0, 60, -60, TORSO_SEAM[1])


# ---------------------------------------------------------------- hips and legs


def hips(top):
    m = skin([even(-12.6, 2.2, -4, 7.4, 2.2), even(-8, 5.4, -8.2, 10.8, 2.3), even(-2, 8.6, -10.8, 12.2, 2.5), even(5, 10.2, -10.6, 11.6, 2.8), even(top, 10.4, -9.8, 10.2, 3)])
    return m + keel([(-12.4, 5, 8, 1.4), (-4, 9, 14, 3.4), (4, 9, 13.8, 3.6), (top, 8, 10.8, 3)])


def thigh():
    rows = [(-31, -7.4, 7.8, -8.2, 8.8, 3.2), (-22, -7.5, 8.8, -10, 11.2, 2.9), (-11, -7.4, 9.6, -11.6, 12.6, 3), (-2, -6.2, 9.6, -11.8, 12.2, 3), (6.2, -4.2, 7.8, -10.4, 10.8, 3)]
    m = skin(rows, c=(1, 0))
    m += keel([(-30.6, 6, 8.8, 1.6), (-16, 9, 14.4, 3), (-4, 9, 13, 3), (3, 8, 11.4, 2)], 1.2)
    groove = skin(rows, .6, c=(1, 0))
    side = ex(line([(-5, 8), (-14, 3), (-27, -3)], .9), 0, 40)                       # drawn as (y, z), cut in from the outer side
    return m - (side.transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)) - groove)


def shin(length):
    hem = -1.6 - length
    rows = [even(hem, 12.9, -12.9, 13.2, 2.6), even(-40, 12.9, -13, 13.4, 2.6), even(-34, 11.4, -12, 12.6, 2.6), even(-26, 9.8, -12.4, 11.6, 2.6), even(-19, 9.9, -14.4, 11.8, 2.5),
            even(-8, 11.1, -12.4, 12.8, 2.4), even(1, 11.6, -11.6, 12.8, 2.3), even(7, 10.9, -11, 11.4, 2.3)]
    m = skin(rows)
    m += keel([(6.8, 8, 11.6, 2), (2, 10, 15.4, 4.4), (-8, 10, 15.6, 4), (-24, 9, 14.2, 3), (-38, 10, 15, 2.4), (hem, 10, 14, 1.4)])       # knee flowing into a prow
    m += keel([(-12.6, -10, -14.2, 1.4), (-20, -10, -18.4, 2.2), (-29, -9, -15.8, 1.8), (-37, -9, -12.6, 1.2)])                               # calf fin
    z = np.linspace(-20, 20, 81)                                                     # hem sweeps up in front and behind, clear of the boot
    up = hem + 6.8 * np.clip((np.abs(z) - 4) / 7, 0, 1) ** 1.2
    cut = ex([(hem - 9, -20)] + list(zip(up, z)) + [(hem - 9, 20)], -20, 20)
    m -= cut.transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    groove = skin(rows, .6)
    return m - (both(ex(line([(8.9, -11), (8.6, -19), (6.2, -35)], .9), 0, 40)) - groove)


# ---------------------------------------------------------------- arms


def gauntlet(end):
    m = skin([even(end, 9.4, -8.6, 9.4, 3), even(-28, 10.4, -10, 10.8, 2.8), even(-17, 11.8, -12, 12.4, 2.5), even(-6, 12.2, -12.4, 12.2, 2.3), even(7, 11.3, -11.3, 11.3, 2.1)])
    return m + keel([(end + 2, -7, -8.6, 1.2), (-20, -9, -14.4, 2.2), (-8, -10, -18, 2.4), (4, -9, -15, 1.6)])          # elbow blade


def buster():
    """Arm cannon to match. Prints standing on its muzzle."""
    y = np.linspace(-54, 7, 62)
    r = curve([-54, -47, -36, -20, -6, 7], [9.4, 10.8, 12.4, 12.8, 12.3, 11.2], y)
    bore = [(0, -36), (6.6, -42.6), (6.6, -54)]
    prof = CrossSection([[(0, 7)] + list(zip(r, y))[::-1] + bore[::-1]])
    prof = prof if prof.area() > 0 else CrossSection([([(0, 7)] + list(zip(r, y))[::-1] + bore[::-1])[::-1]])
    m = Manifold.revolve(prof, 96).rotate((-90, 0, 0))                              # height becomes -z turned to y
    m = m if abs(m.bounding_box()[1] + 54) < 1 else m.rotate((180, 0, 0))
    m += union(keel([(-50, 8, 10.4, 1), (-34, 10, 16, 1.8), (-18, 10, 16.4, 2), (-6, 10, 12.8, 1.4)]).rotate((0, a, 0)) for a in (60, 180, 300))
    return m - elbow_pocket() - elbow_bowl(-TONGUE_Y0)


def shoulder():
    """Teardrop pauldron; its narrow end trails behind the arm. Drawn for the left arm in the arm bone's frame: -x is forward, z outward.
    """
    rows = [(PAD_LOW, -7.4, 7.8, -8, 8, 3), (-14, -10, 11.4, -9, 11.4, 2.6), (-6, -12.2, 15, -9, 13.6, 2.4), (1, -11.6, 15.4, -9, 12.4, 2.3), (5.6, -8, 10.4, -7, 7.6, 2.2)]
    m = skin(rows) ^ box(-40, 40, PAD_LOW, 5.6, -4.5, 40)
    m += keel([(PAD_LOW + 4, 7, 9.6, 1.4), (-10, 9, 15, 2.6), (-2, 9, 15, 2.6), (4, 6, 9.4, 1.4)], 1)
    return m


# ---------------------------------------------------------------- boot


def boot(sole, bed):
    """Right boot, flat side inward, drawn and printed like the Hero one: x to the toes, y up, z outward."""
    to = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)                 # the tube runs along x; its width lies along z
    def body(rows, shrink=0.0):                                                      # rows: (x, inner z, outer z, top y, squareness)
        return skin([(x, a, b, 2 * sole - t, t, e) for x, a, b, t, e in rows], shrink, c=(1.5, sole)).transform(to)
    low = [(-15, -8, 9, -13.4, 2.6), (-8, -10.6, 11.8, -11.6, 3), (8, -10.8, 12.2, -11.6, 3), (17, -10.2, 11.8, -13.8, 2.6), (24, -7.6, 9.6, -16.4, 2.4), (28.6, -2.5, 5.4, -18.8, 2.2)]
    m = body(low)
    m += body([(9.9, -9, 9, -4, 2.6), (13, -8.4, 9, -6, 2.5), (18, -6.6, 8.4, -11, 2.4), (24, -4, 6, -16.2, 2.2)])                 # instep rising to the ankle
    m += body([(-17.6, -3, 5, -5.2, 2.4), (-14, -7, 8.4, -4.2, 2.6), (-9.9, -8.6, 9, -4.2, 2.8)])                                   # heel, swept back
    m ^= box(-60, 60, sole, 60, bed, 60)
    return m + cup_end(16, floor=bed, slim=2.0).rotate((0, 0, 90))


# ---------------------------------------------------------------- head


VISOR_BACK, VISOR_HALF = 7.4, 11.0     # the colour insert's flat back, and where it ends at the sides


def visor(insert=False):
    """Helmet with a visor. Prints on its back; the cavity round the neck jaws closes with a 10 mm bridge.
    insert=True leaves a slot for a visor in a second color and returns (helmet, visor)."""
    rows = [even(-6, 11.6, -13, 12.2, 2.4), even(0, 13.6, -14, 13.6, 2.4), even(8, 14.4, -15, 14.6, 2.4), even(15, 14, -15.5, 13.4, 2.4), even(22, 11.8, -15, 9.6, 2.3), even(27, 8, -13.4, 4, 2.2), even(30, 3.6, -11.6, -3, 2)]
    c = [(0, 0), (0, 0), (0, 0), (0, -.5), (0, -2), (0, -4.6), (0, -7.2)]
    m = skin(rows, c=c, step=.6)
    m += keel([(10.5, 12, 14.8, 1.2), (16, 11, 16.6, 2), (23, 6, 13, 2), (30, -9, 4, 1.4), (32.4, -6.6, -2, .8)])                     # crest
    m += keel([(-5.2, 10, 12.8, 1.2), (-1, 11, 15.4, 2.6), (4.6, 12, 15.2, 1.6)])                                                  # chin
    fin = lambda x, g: [(x, y, z) for y, z in ((3 + g, -1), (8 + g, 3.4 - g), (14, 2.6 - g), (28.4 - 2.4 * g, -8.4), (28.8 - 2.4 * g, -11), (8 + g, -11))]
    m += both(Manifold.hull_points(np.array(fin(12, 0) + fin(16, 2), float)))                                                    # ear fins, swept back
    band = [(-16, 14.4), (-8.6, 12.2), (0, 9.8), (8.6, 12.2), (16, 14.4), (16, 11.4), (8.2, 7.4), (2.2, 5.6), (0, 6.6), (-2.2, 5.6), (-8.2, 7.4), (-16, 11.4)]
    m -= ex(band, 1, 40) - skin(rows, 1.5, c=c, step=.6)
    eye = [(2.6, 7.6), (9.4, 10.2), (9.8, 11.4), (3.2, 9.2)]
    eyes = both(ex(eye, 1, 40)) ^ skin(rows, .7, c=c, step=.6)
    m += eyes
    groove = skin(rows, .7, c=c, step=.6)
    for pts in ([(4.4, 2.6), (8, 3.8), (12.6, 6.4)], [(4.2, -.4), (7.6, .6), (12, 2.8)]):
        m -= both(ex(line(pts, .9), 0, 40)) - groove
    m ^= box(-40, 40, -6, 60, HEAD_BED, 60)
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
    m += neck_socket()
    if not insert:
        return m
    middle = CrossSection.square((2 * VISOR_HALF, 60), True)
    hole = CrossSection([band]) if CrossSection([band]).area() > 0 else CrossSection([band[::-1]])
    hole = hole ^ middle
    cut = lambda o: Manifold.extrude(o, 40).translate((0, 0, VISOR_BACK))
    fill = skin(rows, 1.5, c=c, step=.6) + eyes
    lens = cut(hole.offset(-PLUG_FIT, JoinType.Miter)) ^ fill
    ribs = []
    for x in (2.6, 7.4):                                                              # crush ribs on the upper and lower edges
        col = hole ^ CrossSection.square((.02, 60), True).translate((x, 0))
        _, low, _, high = col.bounds()
        ribs += [Manifold.cylinder(3.4, .3, .3, 12).translate((k * x, y, VISOR_BACK)) for y in (low + PLUG_FIT, high - PLUG_FIT) for k in (1, -1)]
    return m - cut(hole), lens + union(ribs)


# ---------------------------------------------------------------- the set


def build():
    front, back = shells.torso(*torso())
    thigh_f, thigh_b = shells.thigh(thigh())
    shin_f, shin_b = shells.shin(shin(LEG))
    hip_f, hip_b = shells.hips(hips(HIPS_TOP), thigh_f.solid + thigh_b.solid)
    pad = shells.pad(shoulder())
    slotted, lens = visor(insert=True)
    return ArmorSet("sleek", "Sleek", worn={
        "chest": [Part("chest_front", front.solid, pull=(0, 0, 1), lay="headfirst", supports=front.supports)],
        "chest_back": [Part("chest_back", back.solid, pull=(0, 0, -1), lay="headfirst", supports=back.supports)],
        "pelvis": [Part("pelvis_front", hip_f.solid, pull=(0, 0, .8), lay="headfirst", supports=hip_f.supports),
                   Part("pelvis_back", hip_b.solid, pull=(0, 0, -.8), lay="headfirst", supports=hip_b.supports)],
        "thigh": [Part("thigh_front", thigh_f.solid, pull=(0, 0, .8), lay="stand", supports=thigh_f.supports, side="left"),
                  Part("thigh_back", thigh_b.solid, pull=(0, 0, -.8), lay="stand", supports=thigh_b.supports, side="left")],
        "shin": [Part("shin_front", shin_f.solid, pull=(0, 0, .8), lay="headfirst", supports=shin_f.supports),
                 Part("shin_back", shin_b.solid, pull=(0, 0, -.8), lay="headfirst", supports=shin_b.supports)],
        "upper_arm": [Part("shoulder", pad.solid, pull=(0, 0, 1), lay="stand", supports=pad.supports, side="left")],
        "forearm": [Part("gauntlet", shells.sleeve(gauntlet(-FOREARM + .3)), pull=(0, -1.6, 0), lay="stand")],
    }, ends=[
        End("head", "sleek", "Sleek, color visor", [Part("head_for_visor", slotted), Part("visor", lens, "trim", pull=(0, 0, 1))], nod=(-25, 25)),
        End("head", "sleek_plain", "Sleek, one color", [Part("head", visor())], nod=(-25, 25)),
        End("foot", "sleek", "Sleek", [Part("boot", boot(-ANKLE_H, FOOT_BED), side="right")]),
        End("fore", "buster_sleek", "Sleek buster", [Part("buster", buster(), pull=(0, -1.4, 0), lay="stand")],
            hidden=[Part("elbow_adapter", elbow_adapter(), "bone")], whole_arm=True, bend_back=BACK_BEND),
    ])
