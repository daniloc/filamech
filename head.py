"""A head with a sculpted face, split by color so a basic printer can make it without paint.

    helmet   prints on its back, with the neck cup built in
    face     prints flat on its back and snaps in from the front
    eyes     one small plate, trapped behind the face, showing through the eye holes
    crest    gem and crest, pressed into a slot in the helmet

Every part prints face up, so features are drawn in the printer's sharp x/y plane and only relief is built
from layers. Nothing needs support. Origin is the neck ball, +y is up, +z is forward.
The surface under the features is a height map; eyes, brows and mouth are crisp outlines cut into it or raised from it.
The neck ball sits up inside the skull, hidden from the front, sides and back.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, Mesh

from ball_joint import cup_end, rect, union

HEAD_BED = -11.0
EYE_FLOOR = 8.9
FACE_BACK = 6.4                     # the face rests on the helmet at this height, clear of the jaws
FIT = 0.15                          # gap round the face, per side
# The face's sides are bow springs: a thin strip with a slot behind it and a bump that clicks into the helmet.
SPRING_Y0, SPRING_Y1, SPRING_T, SPRING_GAP, SPRING_TOP = 7.6, 17.0, 0.8, 0.7, 8.4
SNAP = 0.30                         # how far each bump hooks behind the helmet's edge
PLUG_Z = 4.0                        # floor of the crest's slot
LIFT = 10.0                         # how far the ball sits above the line the face is drawn from
JAW_ROOM, JAW_TOP = 9.6, 11.2       # the jaws need this half width free, up to this far above the ball


def both(pts):
    """Close a right-hand outline, listed bottom to top, with its mirror image."""
    return pts + [(-x, y) for x, y in reversed(pts)]


def cs(pts):
    c = CrossSection([pts])
    return c if c.area() > 0 else CrossSection([pts[::-1]])


def pair(pts):
    """The same shape on both sides of the face."""
    return cs(pts) + cs([(-x, y) for x, y in pts])


def ex(c, z0, z1):
    return Manifold.extrude(c, z1 - z0).translate((0, 0, z0))


def layers(outline, steps):
    """Hull through (z, inset) copies of a convex outline."""
    c = cs(outline)
    return Manifold.hull_points(np.vstack([[(x, y, z) for x, y in c.offset(-d, JoinType.Miter).to_polygons()[0]] for z, d in steps]))


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def surface(x, y):
    """Height of the bare face: cheeks, eye sockets, nose, lips and chin."""
    ax = np.abs(x)
    z = 12.2 - 2.5 * (ax / 9) ** 2.4
    z -= 1.5 * np.exp(-((ax - 4.5) / 3.3) ** 4 - ((y - 17.9) / 2.9) ** 4)                        # eye sockets
    z += .5 * np.exp(-((ax - 6) / 2.2) ** 2 - ((y - 13) / 1.7) ** 2)                             # cheekbones
    z -= .7 * np.exp(-((ax - 6.4) / 2) ** 2 - ((y - 9.4) / 1.9) ** 2)                            # hollow below them
    t = np.clip((19.6 - y) / (19.6 - 13), 0, 1)                                                  # nose: bridge to tip
    z += np.where(y > 13, (.35 + 2.2 * t ** 1.5) * np.clip(1.25 - ax / (.75 + .95 * t), 0, 1), 0) * smooth(20.6, 18.8, y)
    z += np.where((y <= 13) & (y > 12.1), 2.5 * (y - 12.1) / .9 * np.clip(1.25 - ax / 1.7, 0, 1), 0)
    z += .3 * np.exp(-(x / 2.2) ** 4 - ((y - 10.7) / .6) ** 2)                                  # upper lip
    z += .5 * np.exp(-(x / 1.7) ** 4 - ((y - 8.7) / .6) ** 2)                                    # lower lip
    z += .95 * np.exp(-(x / 2.7) ** 4 - ((y - 6.1) / 1.15) ** 2)                                 # chin
    return z


def relief(dz=0.0, step=.2, x1=10.4, y0=3.0, y1=27.0, base=2.0):
    """Solid under the face surface raised by dz."""
    xs, ys = np.arange(-x1, x1 + .01, step), np.arange(y0, y1 + .01, step)
    X, Y = np.meshgrid(xs, ys)
    n, m = X.shape
    top = np.column_stack([X.ravel(), Y.ravel(), (surface(X, Y) + dz).ravel()])
    v = np.vstack([top, np.column_stack([X.ravel(), Y.ravel(), np.full(n * m, base)])])
    i = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).ravel()
    f = np.vstack([np.column_stack([i, i + 1, i + m + 1]), np.column_stack([i, i + m + 1, i + m])])
    k = n * m
    edge = np.concatenate([np.arange(m - 1), np.arange(m - 1, k - 1, m), np.arange(k - 1, k - m, -1), np.arange(k - m, 0, -m)])
    nxt = np.roll(edge, -1)
    f = np.vstack([f, f[:, ::-1] + k, np.column_stack([edge, edge + k, nxt + k]), np.column_stack([edge, nxt + k, nxt])])
    return Manifold(Mesh(v.astype(np.float32), f.astype(np.uint32))).simplify(.012)


EYE = [(1.5, 16.2), (1.9, 18.0), (4.1, 19.5), (7.1, 19.9), (8.1, 18.9), (7.3, 17.0), (6.0, 15.3), (3.2, 15.1)]
LID = [(.9, 16.5), (1.5, 18.3), (3.9, 20.1), (7.2, 20.8), (9.2, 20.3), (8.3, 18.9), (7.1, 19.75), (4.2, 19.35), (2.05, 17.8)]
BROW = [(1.2, 20.6), (1.3, 21.9), (5.2, 23.7), (8.9, 23.6), (8.5, 22.7), (5.3, 22.4)]
MOUTH = [(-2.5, 9.9), (-2.3, 9.45), (0, 9.35), (2.3, 9.5), (3.0, 10.1), (2.7, 10.25), (2.1, 9.95), (0, 9.85), (-2.3, 9.95)]
SEAM = [(5.9, 13.4), (6.5, 13.4), (6.5, 11.2), (5.3, 8.9), (5.3, 5), (4.7, 5), (4.7, 9.1), (5.9, 11.4)]
HALF = 9.9                          # half width of the face opening
FACE = both([(2.5, 5.0), (5.4, 6.0), (8.3, 8.4), (HALF, 8.4), (HALF, 26.5)])
FLANGE = both([(5.4, 6.0), (8.0, 6.4), (HALF, 6.6), (HALF, 12)])      # low edge that closes the springs' lower ends
OPENING = both([(7.0, 0), (8.3, 5.2), (HALF, 6.6), (HALF, 21.9), (8.6, 25), (3, 24.2), (1.3, 23.0)])


def socket():
    """Neck cup opening down, ball at the origin. A nape plate, split down the middle, rides on the two
    jaws: it hides the ball from behind and opens with them. It stops the head tipping back past about 30 degrees."""
    c = cup_end(17, floor=HEAD_BED, slim=2.0, back=False).rotate((0, 0, -90))
    for k in (1, -1):
        edge = lambda y, z: [(k * x, yy, z) for x, yy in ((.5, y), (6, y), (7.5, y + 1.6), (7.5, 3.4), (6.5, 4.5), (.5, 4.5))]
        c += Manifold.hull_points(np.array(edge(-5.6, HEAD_BED) + edge(-3.4, -6.4), float))
    return c


def snap_bar(reach, slack=0.0):
    """Ridge down both sides of the face, sloped so it clicks in from the front and prints without support."""
    x, y0, y1 = HALF - FIT - .3, 10.9 - slack, 13.7 + slack
    prof = [(x, 6.5 - slack), (x + .3, 6.5 - slack), (HALF + reach, 7.15 - slack), (HALF + reach, 7.4 + slack), (x + .3, 7.95 + slack), (x, 7.95 + slack)]   # (x, z)
    bar = Manifold.extrude(cs(prof), y1 - y0).rotate((90, 0, 0)).translate((0, y1, 0))
    return bar + bar.mirror((1, 0, 0))


def hero(cup=True):
    """Returns helmet, face, eyes, crest, each in place. cup=False leaves the neck cup out, for fit checks."""
    shell = both([(10, 4.0), (13, 5.6), (14.8, 11), (14.8, 25), (11.6, 34), (5, 38.4)])
    h = layers(shell, [(HEAD_BED, 6), (-7, 1.6), (-4, 0), (4, 0), (10, 2.2), (13.4, 5.6)])
    opening = cs(OPENING)
    # raised rim round the face, ending on the cheek guards
    rim = (opening.offset(1.3, JoinType.Miter) - opening) ^ cs([(-12, 9), (12, 9), (12, 30), (-12, 30)])
    h += ex(rim, 4, 14.2)
    # pods over the ears; their lower edge is a 45 degree point, so they print without support
    pod = [(18, -8.4), (23.4, -3), (23.4, 3), (20.6, 6), (15.4, 6), (12.6, 3), (12.6, -3)]
    for k in (1, -1):
        h += Manifold.hull_points(np.array([(k * 13, y, z) for y, z in pod] + [(k * 16.6, 18 + (y - 18) * .78, (z + 1) * .78 - 1) for y, z in pod]))
    # cheek vents
    for y in (7.4, 9.2, 11.0):
        h -= ex(pair([(11.6, y), (13.5, y + .75), (13.5, y + 1.45), (11.6, y + .7)]), 9.0, 30)
    h += layers(both([(2.6, 25.0), (4.2, 28.3), (2.4, 31.6)]), [(5, 0), (14, 0), (14.4, .4)])      # collar for the gem

    # crest and gem: one piece on a plug that fills a slot in the helmet
    fin = Manifold.hull_points(np.array([(k * a, y, z) for k in (1, -1) for a, y, z in ((1.7, 29.6, 12), (1.7, 38.6, 5), (1.7, 38.6, 1), (.75, 31.4, 17), (.75, 35.4, 16.6), (.75, 40.6, 6), (.75, 40.6, 2), (1.7, 29.6, 1))]))
    gem = both([(1.4, 26.2), (2.7, 28.3), (1.4, 30.4)])
    foot = cs(gem) + cs([(-1.7, 29.6), (1.7, 29.6), (1.7, 41), (-1.7, 41)])
    crest = (fin + layers(gem, [(PLUG_Z, 0), (14.6, 0), (15.6, .9)]) + (ex(foot, PLUG_Z, 12.5) ^ h)).trim_by_plane((0, 0, 1), PLUG_Z)
    crest += union(Manifold.cylinder(6, .32, .32, 12).translate((k * 1.7, y, PLUG_Z)) for k in (1, -1) for y in (32.2, 35.6))   # crush ribs
    h -= ex(cs(both([(1.7, 25.7), (3.2, 28.3), (1.7, 30.9)])), 13.7, 30) + ex(foot.offset(.12, JoinType.Miter), PLUG_Z, 40)

    # the recess the face drops into, with a groove each side for its bumps
    h -= ex(opening, FACE_BACK, 40) + snap_bar(SNAP + .12, .12)

    edge = opening.offset(-FIT, JoinType.Miter)
    body = ex(cs(FACE) ^ edge, FACE_BACK, 40) + ex(cs(FLANGE) ^ edge, FACE_BACK, SPRING_TOP)
    shut = lambda outline, dz: ex(outline, FACE_BACK, 30) ^ relief(dz)     # outline raised or sunk relative to the skin
    skin = (relief() + shut(pair(BROW), .85) + shut(pair(LID), 1.0)) ^ body
    skin -= ex(cs(MOUTH), 2.5, 30) - relief(-.75)
    skin -= ex(pair(SEAM), 2.5, 30) - relief(-.5)
    skin -= ex(pair(EYE), 0, 30)
    # side springs: strip, slot, and the cheek above cut back so the strip can move
    x = HALF - FIT - SPRING_T
    skin -= ex(pair([(x - SPRING_GAP, SPRING_Y0), (x, SPRING_Y0), (x, SPRING_Y1), (x - SPRING_GAP, SPRING_Y1)]), 0, 40)
    skin -= ex(pair([(x - SPRING_GAP, 0), (HALF + 1, 0), (HALF + 1, SPRING_Y1), (x - SPRING_GAP, SPRING_Y1)]), SPRING_TOP, 40)
    skin += snap_bar(SNAP) ^ ex(cs(rect(x, 20, 0, 40)) + cs(rect(-20, -x, 0, 40)), 0, 40)

    # eye plate in a pocket behind the face
    plate = cs(both([(6.9, 14.3), (7.2, 17.4), (8.7, 17.9), (8.7, 20.9)]))
    skin -= ex(plate, 0, 8.0)
    iris = cs([(4.75 + 1.8 * np.cos(a), 17.6 + 2.2 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 32, endpoint=False)])
    pupil = cs([(4.7 + .7 * np.cos(a), 17.3 + 1.0 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 24, endpoint=False)])
    lens = cs(EYE).offset(-.12, JoinType.Miter)
    iris = (iris - pupil) ^ lens
    eyes = ex(plate.offset(-.12, JoinType.Miter), FACE_BACK, 7.9) + ex(lens + lens.mirror((1, 0)), 7, EYE_FLOOR) + ex(iris + iris.mirror((1, 0)), 7, EYE_FLOOR + .9)

    # room for the jaws to spread: full width round the ball, narrower toward the root of the slot.
    # 45 degree sides leave a ledge for the face to rest on, and the middle stays open.
    def vault(w, z, y0, y1):
        c = cs(both([(w, -60), (w, z), (5, z + w - 5), (5, 12)]))
        return Manifold.extrude(c, y1 - y0).rotate((90, 0, 0)).translate((0, y1, 0))
    mid = LIFT + 4.5
    h -= vault(JAW_ROOM, 3, -20, mid) + vault(8, 3.2, mid - 1, LIFT + JAW_TOP)
    # below the jaws the helmet closes in around the nape plate
    h += ex(pair([(6.3, LIFT + 5.6), (10, LIFT + 5.6), (10, LIFT + 12), (6.3, LIFT + 12)]), HEAD_BED, -6.4)
    if cup:
        h += socket().translate((0, LIFT, 0))
    return tuple(m.translate((0, -LIFT, 0)) for m in (h, skin, eyes, crest))
