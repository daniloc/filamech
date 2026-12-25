"""The bones: what every armor set is built on. Change a size here and every set has to be checked again.

Every bone is modelled flat in its print orientation: +y is up the figure, +z is off the bed.
The torso carries balls and the limbs cup onto them. A limb bone has its cup at the origin, opening up,
and a ball at (0, -length) for the next bone, so any limb fits any ball.
Armor ports are 5 mm round through-holes along z, except in the thigh, where they run front to back.
"""
from math import atan2, radians, sin, tan

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

from .joint import BED, TOP, ball_end, cap_radius, cup_end
from .scale import real
from .solids import box, hull, mirrored, rod, rounded, union

CHEST_ROUND = 2.6                     # radius along the edges of the chest
PORT_D, PORT_FIT, PEG_D = 5.0, real(0.15), 4.8
LEG, UPPER_ARM, FOREARM = 44.0, 36.0, 35.5
CHEST_W, CHEST_Y1 = 32.0, 42.0        # chest y = 0 is where it meets the pelvis
WAIST_HALF, SOCKET_TOP = 8.0, 12.3    # half width at the waist, and the front face over the waist socket
WEDGE_Y0, WEDGE_Y1 = 11.5, 25.4       # that face slopes back to the shoulder plane between these
NECK_STEM = 10.0                      # ball centre to the body it is mounted on
SHOULDER_Y = 33.0
HIP_X, WAIST_Y, NECK_Y = 15.0, 11.0, CHEST_Y1 + NECK_STEM

# Waist: a post on the pelvis with two lugs, twist-locked into the chest. Turns only.
POST_D, POST_LEN, POST_FIT, POST_FLAT = 10.0, 14.0, real(0.12), 4.3
POST_Z = BED + POST_FLAT              # post axis in the pelvis; it lies on the bed on a flat
BORE_Z = 3.4                          # the same axis in the chest
LUG_R, LUG_HALF, LUG_Y0, LUG_Y1 = 6.6, 2.4, 8.5, 12.5
WAIST_CLICKS, WAIST_MAX = 18, 60      # 20 degree clicks; it unlocks only at 90
WAIST_BUMP_W, WAIST_BUMP_H = real(1.2), real(0.45)     # the bump on each lug, at real size like the ball joint's
WAIST_DIMPLE_W, WAIST_DIMPLE_H = real(1.25), real(0.30)   # no wider or deeper than the bump reaches, so a clicked waist has no play
WAIST_ROWS = (9.5, 11.5)              # where along the post each lug's bumps sit: two rows, for twice the click of one
WAIST_AIR = real(0.15)                # lug to chamber wall; the bump presses the wall by its height less this

# Wrist: a split shaft on the hand, in a recess in the forearm ringed with dimples.
SHAFT_D, SHAFT_LEN, SHAFT_FIT, SHAFT_FLAT = 6.5, 15.0, real(0.15), 2.9
SHAFT_BUMP_Y, SHAFT_BUMP_H, SHAFT_BUMP_W = 12.0, 0.40 + SHAFT_FIT, 1.4
SPIN_BUMP_H = 0.18 + SHAFT_FIT                    # stays inside the groove, under its rim
WRIST_GROOVE, WRIST_DIMPLE, WRIST_CLICKS = 0.20, 0.45, 12
# Twist lock at the mouth of the wrist socket, for a muzzle: two lugs go in through notches in the bone's faces
# and turn a quarter turn into pockets in its sides. The pockets close up as it turns, so it ends tight.
LOCK_R, LOCK_HALF, LOCK_Y0, LOCK_Y1, LOCK_LEN = SHAFT_D / 2 + 1.35, 1.5, 2.2, 4.0, 7.5
LOCK_LOOSE, LOCK_TIGHT, LOCK_STEPS = real(.25), real(.05), 6      # room behind the lugs going in; how far they bite at the end
ANKLE_H = 20.0
FOOT_BED, HEAD_BED = -9.0, -11.0      # how far feet and heads reach below their joint, on the print bed

CHEST_PORTS = [(-9.5, 35), (9.5, 35), (0, 29)]
PELVIS_PORTS = [(0, 0)]
ARM_PORTS, FOREARM_PORTS, LEG_PORTS = [(0, -19)], [(0, -14.9)], [(0, -18), (0, -28)]


# Frame detail. All of it is cut in, never raised, so it can't foul the armor; it only marks the outermost wall.
GROOVE_W, GROOVE_D = real(.5), real(.3)
RING_GAP = real(.6)                   # between a port and the ring round it
CHANNEL_HALF, CHANNEL_D = real(.8), real(.4)
FACET_A, FACET_B, FACET_D = real(1.4), real(2.0), real(.5)     # the field of facets on the chest's front: half width, half height and depth of each
REACTOR_AT, REACTOR_R, TABLE_R = (0, 20.25), real(2.65), real(3.3) / .88 + real(.4)      # an optional reactor core, screwed in square to the bed; REACTOR_R is its root
THREAD, THREAD_STARTS, THREAD_PITCH = real(.5), 3, real(2.0)      # a thread down the whole core: how far it stands out, how many, and crest to crest
REACTOR_FIT, REACTOR_BITE, BITE_LEN = real(.15), real(.05), real(1.5)     # shaft clearance, maximum radial grip and length of the grip band
BITE_RAMP, RIM_RELIEF = real(.6), real(.3)  # ease into the grip from below and clear the lip at the driver face
REACTOR_FLOOR, REACTOR_SUNK = real(.8), real(.1)     # what is left of the chest's back under the core, with a window in it; how far the core's flat top sits under the lowest edge of its hole


def skin(m, axis, depth):
    """The outer layer of a solid along one axis."""
    v = [0, 0, 0]
    v[axis] = depth
    return m - (m.translate(v) ^ m.translate([-k for k in v]))


def hardpoints(b, ports, front=False):
    """A ring groove round each armor port on the faces it opens through (but not the face on the bed), so the ports read as mounting points."""
    r = PORT_D / 2 + PORT_FIT / 2 + RING_GAP
    rings = union(rod(r + GROOVE_W, (x, y, -20), "z", 50) - rod(r, (x, y, -21), "z", 52) for x, y in ports)
    if front:
        rings = rings.rotate((0, 90, 0)).translate((0, 0, (BED + TOP) / 2))
    if not front:
        rings ^= box(-99, 99, -99, 99, (BED + TOP) / 2, 99)      # none on the bed side: they would cut the first layer into islands
    return b - (rings ^ skin(b, 0 if front else 2, GROOVE_D))


def channels(b, length, front=False):
    """A recessed slot down each free side of a limb bone, like the barrel of a ram."""
    y0, y1, h, mid = -(length - 12.5) + CHANNEL_HALF, -13.5 - CHANNEL_HALF, CHANNEL_HALF, (BED + TOP) / 2
    slot = hull(rod(h, (0, y0, -20), "z", 40), rod(h, (0, y1, -20), "z", 40)) if front else hull(rod(h, (-20, y0, mid), "x", 40), rod(h, (-20, y1, mid), "x", 40))
    return b - (slot ^ skin(b, 2 if front else 0, CHANNEL_D))


def _on_slope(u, v, w=0.0):
    """A point on the chest's sloping front: u across, v up the slope from the reactor's centre, w out of the face."""
    (x, y), a = REACTOR_AT, atan2(SOCKET_TOP - TOP, WEDGE_Y1 - WEDGE_Y0)
    z = SOCKET_TOP - (y - WEDGE_Y0) * tan(a)
    return (x + u, y + v * np.cos(a) + w * np.sin(a), z - v * np.sin(a) + w * np.cos(a))


def _slope_frame(m):
    """Move a solid drawn with z out of the face and the origin at the reactor's centre onto the chest."""
    a = atan2(SOCKET_TOP - TOP, WEDGE_Y1 - WEDGE_Y0)
    return m.rotate((-np.degrees(a), 0, 0)).translate(_on_slope(0, 0))


def facets():
    """Cutter: a field of small facets over the chest's front face, as if it were cut from something very hard.
    Each is a shallow diamond pit, so the ridges between them stay at the old surface and armor still fits.
    A smooth border is left along the edges, and a smooth ring round the reactor."""
    a, b, d, slope = FACET_A, FACET_B, FACET_D, atan2(SOCKET_TOP - TOP, WEDGE_Y1 - WEDGE_Y0)
    up = 1 + 1 / d
    pit = Manifold.hull_points(np.array([(0, 0, -d), (a * up, 0, 1), (-a * up, 0, 1), (0, b * up, 1), (0, -b * up, 1)], float))
    long = (WEDGE_Y1 - WEDGE_Y0) / np.cos(slope)
    flat, tilted = [], []
    for j in range(-int(WEDGE_Y0 / b) - 1, int(long / b) + 2):          # v: distance up the face from the crease, flat part below it
        for i in range(-9, 10):
            u, v = 2 * a * i + a * (j % 2), b * j
            if v < b:
                flat.append(pit.translate((u, WEDGE_Y0 + v, SOCKET_TOP)))
            if v > -b:
                tilted.append(pit.rotate((-np.degrees(slope), 0, 0)).translate((u, WEDGE_Y0 + v * np.cos(slope), SOCKET_TOP - v * np.sin(slope))))
    w, edge = CHEST_W / 2, CHEST_ROUND + .4
    face = CrossSection([[(WAIST_HALF, 0), (w, WEDGE_Y1), (-w, WEDGE_Y1), (-WAIST_HALF, 0)]]).offset(-edge, JoinType.Miter)
    part = lambda y0, y1: Manifold.extrude(face ^ CrossSection.square((80, y1 - y0)).translate((-40, y0)), 40).translate((0, 0, -10))
    bezel = _slope_frame(Manifold.cylinder(20, TABLE_R, TABLE_R, 48).translate((0, 0, -10)))
    return (union(flat) ^ part(.3 + real(.8), WEDGE_Y0)) + ((union(tilted) ^ part(WEDGE_Y0, WEDGE_Y1 - real(.8))) - bezel)


def _sector(r0, r1, mid, half, z0, z1):
    """Part of a ring: between two radii, mid +- half degrees round the z axis."""
    fan = CrossSection([[(0, 0)] + [(2 * r1 * np.cos(t), 2 * r1 * np.sin(t)) for t in np.radians(np.linspace(mid - half, mid + half, 7))]])
    ring = CrossSection.circle(r1, 64) - CrossSection.circle(r0, 64)
    return Manifold.extrude(ring ^ fan, z1 - z0).translate((0, 0, z0))


def _thread(grow, z0, z1):
    """A threaded rod up the z axis, grown by `grow` all round. The thread's phase is fixed in z, so rod and hole mesh."""
    n, lead = 96, THREAD_STARTS * THREAD_PITCH
    wave = lambda t: abs((THREAD_STARTS * t / (2 * np.pi)) % 1 * 2 - 1)        # 1 at each crest, 0 between
    pts = [((REACTOR_R + THREAD * wave(t) + grow) * np.cos(t), (REACTOR_R + THREAD * wave(t) + grow) * np.sin(t)) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    turn = 360 * (z1 - z0) / lead
    rod = Manifold.extrude(CrossSection([pts]), z1 - z0, int((z1 - z0) / .2), turn)
    return rod.rotate((0, 0, 360 * z0 / lead)).translate((0, 0, z0))


def _core_top():
    """Height of the core's flat top: under the chest's sloping front all the way round its hole, so nothing catches on it."""
    a, r = atan2(SOCKET_TOP - TOP, WEDGE_Y1 - WEDGE_Y0), REACTOR_R + THREAD + REACTOR_FIT
    return _on_slope(0, 0)[2] - r * tan(a) - REACTOR_SUNK


def reactor_seat():
    """Cutter: a threaded hole square to the bed, from the chest's sloping front almost to its back, where a window lets light in."""
    (x, y), floor = REACTOR_AT, BED + REACTOR_FLOOR
    hole = _thread(REACTOR_FIT, floor, 30) + Manifold.cylinder(REACTOR_FLOOR + 2, REACTOR_R - real(.5), REACTOR_R - real(.5), 48).translate((0, 0, BED - 1))
    return hole.translate((x, y, 0))


def _reactor_shaft(floor, top):
    """Preserve thread depth and phase while blending the grip into the shaft at both ends."""
    def taper(vertices):
        below_face = top - vertices[:, 2]
        amount = np.minimum((BITE_LEN - below_face) / BITE_RAMP, below_face / RIM_RELIEF)
        growth = (REACTOR_FIT + REACTOR_BITE) * np.clip(amount, 0, 1)
        xy = vertices[:, :2]
        xy *= (1 + growth / np.linalg.norm(xy, axis=1))[:, None]
        return vertices

    return _thread(0, floor, top).warp_batch(taper)


def reactor(placed=False, turn=0.0):
    """An optional core for the chest: a rod threaded from top to bottom with a slot to turn it by. Its top is flat and sits
    inside the hole, under the chest's surface. Screw it in clockwise until it stops on the floor; the last of it is snug.
    Prints standing on its flat end. placed=True puts it where it goes, turn degrees short of home, for the picture and the tests."""
    (x, y), floor, top = REACTOR_AT, BED + REACTOR_FLOOR, _core_top()
    rod = _reactor_shaft(floor, top)
    r = .55 * REACTOR_R
    ring = Manifold.cylinder(2, r + GROOVE_W, r + GROOVE_W, 48) - Manifold.cylinder(2, r, r, 48)
    rod -= ring.translate((0, 0, top - real(.4))) + box(-20, 20, -real(.4), real(.4), top - real(.7), top + 2)
    if not placed:
        return rod.translate((0, 0, -floor))
    return rod.rotate((0, 0, turn)).translate((x, y, THREAD_STARTS * THREAD_PITCH * turn / 360))


def _strokes(lines, width):
    """2D grooves along polylines."""
    dot, out = CrossSection.circle(width / 2, 12), CrossSection()
    for pts in lines:
        for a, b in zip(pts, pts[1:]):
            out += CrossSection.batch_hull([dot.translate(a), dot.translate(b)])
    return out


def panel_lines():
    """Cutter: grooves on the chest's back, and a line with three vents along each flank."""
    w, d = CHEST_W / 2, GROOVE_D
    edge = lambda y, inset: WAIST_HALF + (w - WAIST_HALF) * y / WEDGE_Y1 - inset
    back = [[(k * edge(2.5, 2.6), 2.5), (k * edge(23.5, 2.6), 23.5)] for k in (1, -1)]      # a V inside the flanks
    back += [[(-edge(23.5, 2.6), 23.5), (edge(23.5, 2.6), 23.5)], [(0, 15.5), (0, 23.5)]]     # a bar under the shoulders, and a spine
    out = Manifold.extrude(_strokes(back, GROOVE_W), d + 1).translate((0, 0, BED - 1))
    shape = CrossSection([[(WAIST_HALF, 0), (w, WEDGE_Y1), (-w, WEDGE_Y1), (-WAIST_HALF, 0)]])
    rim = shape - shape.offset(-d, JoinType.Miter)
    mid = (BED + TOP) / 2
    out += Manifold.extrude(rim ^ CrossSection.square((60, 20.5)).translate((-30, 2.5)), GROOVE_W).translate((0, 0, mid - 1.6))
    out += union(Manifold.extrude(rim ^ CrossSection.square((60, GROOVE_W)).translate((-30, y)), 3.4).translate((0, 0, mid - .4)) for y in (16.5, 18.5, 20.5))
    return out


def port(x, y):
    return rod(PORT_D / 2 + PORT_FIT / 2, (x, y, -20), "z", 50)


def down(m, y=0.0, x=0.0):   # +x of the joint frame points down the figure
    return m.rotate((0, 0, -90)).translate((x, y, 0))


def up(m, y=0.0, x=0.0):
    return m.rotate((0, 0, 90)).translate((x, y, 0))


def bone(length, ports, roll=0.0, front=False):
    """front=True turns the ports a quarter turn: a limb on a sideways ball hangs with its open face outward."""
    b = up(cup_end(17)) + up(ball_end(length - 11, roll=roll), -length)   # stems overlap, so no seam
    b -= union(port(0, y).rotate((0, 90, 0)).translate((0, 0, (BED + TOP) / 2)) if front else port(0, y) for y in ports)
    return channels(hardpoints(b, [(0, y) for y in ports], front), length, front)


def wedge(points):
    """Lower chest: a V from the waist out to the shoulders, its front sloping back to the shoulder plane.
    points(x, y, z) gives the points to hull for each corner, so the same shape makes the part and armor clearance."""
    w = CHEST_W / 2
    out = []
    for y, z in ((0, SOCKET_TOP), (WEDGE_Y0, SOCKET_TOP), (WEDGE_Y1, TOP)):
        x = WAIST_HALF + (w - WAIST_HALF) * y / WEDGE_Y1
        out += [points(k * x, y, z) for k in (1, -1)]
    return Manifold.hull_points(np.vstack(out))


def yoke():
    w = CHEST_W / 2
    return mirrored([(w, WEDGE_Y1 - 2), (w, SHOULDER_Y + 5), (6, CHEST_Y1)])


def chest():
    w, r = CHEST_W / 2, CHEST_ROUND
    low = r * sin(radians(50))
    tuck = r * tan(atan2(SOCKET_TOP - TOP, WEDGE_Y1 - WEDGE_Y0) / 2)     # keeps the rounded slope inside wedge()
    ball = Manifold.sphere(r, 24).to_mesh().vert_properties[:, :3]
    cut = Manifold.sphere(r, 24).trim_by_plane((0, 0, 1), -low).to_mesh().vert_properties[:, :3]

    def corner(x, y, z):
        c = np.array([x - r * np.sign(x), y - (tuck if y else 0), 0])
        return np.vstack([ball + c + (0, 0, z - r), cut + c + (0, 0, BED + low)])
    c = (wedge(corner) ^ box(-60, 60, .3, 60, BED, 60)) + rounded(yoke(), BED, TOP)
    c += down(ball_end(NECK_STEM + 7), NECK_Y)
    c += ball_end(NECK_STEM + 7).translate((-w - NECK_STEM, SHOULDER_Y, 0))
    c += ball_end(NECK_STEM + 7).rotate((0, 0, 180)).translate((w + NECK_STEM, SHOULDER_Y, 0))
    return hardpoints(c - waist_socket() - union(port(*p) for p in CHEST_PORTS), CHEST_PORTS) - facets() - reactor_seat() - panel_lines()


def chest_space(g=.35):
    """Cutter: room for the chest inside armor that slides on from the front."""
    w = wedge(lambda x, y, z: np.array([(x + i * g, y + j * g, k) for i in (1, -1) for j in (1, -1) for k in (-60, z + g)]))
    return w + Manifold.extrude(CrossSection([yoke()]).offset(g, JoinType.Miter), 60 + TOP + .2).translate((0, 0, -60))


def ring(count, r, y, sphere_r):
    """Spheres spaced evenly round the y axis."""
    return union(Manifold.sphere(sphere_r, 20).translate((r, y, 0)).rotate((0, 360 / count * i, 0)) for i in range(count))


def waist_post():
    """Post up the y axis from y = 0. The slit lets the two lugs spring in as they click round."""
    r = POST_D / 2
    p = rod(r, (0, -4, 0), "y", POST_LEN + 4, 64) + Manifold.cylinder(1, r + 1, r, 64).rotate((-90, 0, 0))
    p += rod(LUG_R, (0, LUG_Y0, 0), "y", LUG_Y1 - LUG_Y0, 64) ^ box(-9, 9, 0, 30, -LUG_HALF, LUG_HALF)
    rb = cap_radius(WAIST_BUMP_W, WAIST_BUMP_H)
    p += union(Manifold.sphere(rb, 20).translate((s * (LUG_R + WAIST_BUMP_H - rb), y, 0)) for s in (1, -1) for y in WAIST_ROWS)
    p -= box(-.7, .7, 1, 30, -9, 9)
    return p ^ box(-9, 9, -4, 30, -POST_FLAT, 9)


def waist_socket():
    """Cutter for the chest: bore, two entry slots at front and back, and the chamber the lugs turn in."""
    r, rc = POST_D / 2 + POST_FIT, LUG_R + WAIST_AIR
    s = rod(r, (0, -1, 0), "y", POST_LEN + 1.4, 64) + Manifold.cylinder(1.5, r + 1.5, r, 64).rotate((-90, 0, 0))
    s += rod(LUG_R + WAIST_BUMP_H + real(.15), (0, -1, 0), "y", LUG_Y1 + 1.2, 64) ^ box(-LUG_HALF - .3, LUG_HALF + .3, -2, 30, -9, 9)
    s += rod(rc, (0, LUG_Y0 - .2, 0), "y", LUG_Y1 - LUG_Y0 + .4, 64)
    rd = cap_radius(WAIST_DIMPLE_W, WAIST_DIMPLE_H)
    s += union(ring(WAIST_CLICKS, rc + WAIST_DIMPLE_H - rd, y, rd) for y in WAIST_ROWS)
    return s.translate((0, 0, BORE_Z))


def wrist_shaft(bump=SHAFT_BUMP_H):
    """Split shaft up the y axis from y = 0, with a bump on each leg. SPIN_BUMP_H clears the dimples' edges, so it turns freely."""
    r = SHAFT_D / 2
    s = rod(r, (0, -4, 0), "y", SHAFT_LEN + 3.2, 48) + Manifold.cylinder(.8, r, r - .7, 48).rotate((-90, 0, 0)).translate((0, SHAFT_LEN - .8, 0))
    rb = cap_radius(SHAFT_BUMP_W, bump)
    s += union(Manifold.sphere(rb, 24).translate((k * (r + bump - rb), SHAFT_BUMP_Y, 0)) for k in (1, -1))
    return (s - box(-.8, .8, 2, 30, -9, 9)) ^ box(-9, 9, -4, 30, -SHAFT_FLAT, 9)


def wrist_socket():
    """Cutter for the forearm: recess, a shallow groove that holds the hand in, and the dimples that click."""
    r = SHAFT_D / 2 + SHAFT_FIT
    s = rod(r, (0, -1, 0), "y", SHAFT_LEN + 1.4, 48) + Manifold.cylinder(.8, r + .8, r, 48).rotate((-90, 0, 0))
    g = r + WRIST_GROOVE
    s += rod(g, (0, SHAFT_BUMP_Y - .5, 0), "y", 1, 48)
    for k in (1, -1):   # sloped sides, so the hand pulls out on purpose and not by itself
        s += Manifold.cylinder(.3, g, r, 48).rotate((-90 * k, 0, 0)).translate((0, SHAFT_BUMP_Y + .5 * k, 0))
    rd = .8
    return s + ring(WRIST_CLICKS, r + WRIST_DIMPLE - rd, SHAFT_BUMP_Y, rd)


def _turned_y(profile):
    """Revolve an (r, y) outline about the y axis."""
    c = CrossSection([profile])
    return Manifold.revolve(c if c.area() > 0 else CrossSection([profile[::-1]]), 64).rotate((-90, 0, 0))


def lock_post():
    """Post up the y axis from y = 0 with two lugs, shown locked: lugs along x. It prints standing, so nothing on it needs to bend."""
    r = SHAFT_D / 2
    post = rod(r, (0, -1, 0), "y", LOCK_LEN + 1, 48) ^ _turned_y([(0, -2), (r, -2), (r, LOCK_LEN - .8), (r - .8, LOCK_LEN), (0, LOCK_LEN)])
    lugs = _turned_y([(r - .2, LOCK_Y0 - (LOCK_R - r) - .2), (LOCK_R, LOCK_Y0), (LOCK_R, LOCK_Y1), (r - .2, LOCK_Y1)])     # sloped below, so they print
    return post + (lugs ^ box(-9, 9, -9, 9, -LOCK_HALF, LOCK_HALF))


def lock_pockets():
    """Cutter for the wrist socket: the notches the lugs enter by, along z, and the way round to their pockets, along x."""
    rp, rc, w = SHAFT_D / 2 + SHAFT_FIT, LOCK_R + real(.15), LOCK_HALF + real(.2)
    out = [box(-w, w, -1, LOCK_Y1 + real(.3), -9, 9)]
    for i in range(LOCK_STEPS + 1):
        c = LOCK_LOOSE - (LOCK_LOOSE + LOCK_TIGHT) * i / LOCK_STEPS
        ring = _turned_y([(0, LOCK_Y0 - c - (LOCK_R - rp)), (rp, LOCK_Y0 - c - (LOCK_R - rp)), (rc, LOCK_Y0 - c + rc - LOCK_R), (rc, LOCK_Y1 + real(.3)), (0, LOCK_Y1 + real(.3))])
        out.append(ring ^ box(-w, w, -9, 9, -9, 9).rotate((0, 90 * i / LOCK_STEPS, 0)))
    return union(out)


def forearm():
    end = -FOREARM
    b = up(cup_end(20)) + rounded([(-6.5, end), (6.5, end), (6.5, end + 17), (5, end + 21), (-5, end + 21), (-6.5, end + 17)], BED, 5.3)
    return hardpoints(b - union(port(*p) for p in FOREARM_PORTS), FOREARM_PORTS) - (wrist_socket() + lock_pockets()).translate((0, end, 0))


def pelvis_outline():
    return mirrored([(3.5, -7), (HIP_X - 9.4, -5), (HIP_X - 9.4, 5), (WAIST_HALF, WAIST_Y)])


def pelvis():
    """Hip balls point straight out, like the shoulders, so a leg kicks by spinning round its ball's neck."""
    p = rounded(pelvis_outline(), BED, TOP) + waist_post().translate((0, WAIST_Y, POST_Z))
    p += ball_end(HIP_X - .5).translate((-HIP_X, 0, 0)) + ball_end(HIP_X - .5).rotate((0, 0, 180)).translate((HIP_X, 0, 0))
    return hardpoints(p - union(port(*q) for q in PELVIS_PORTS), PELVIS_PORTS)


def upper_arm():
    return bone(UPPER_ARM, [y for _, y in ARM_PORTS], roll=90)


def thigh():
    return bone(LEG, [y for _, y in LEG_PORTS], roll=90, front=True)


def shin():
    return bone(LEG, [y for _, y in LEG_PORTS], roll=90)


# name: (label, build, ports, how many, do the ports run front to back?)
BONES = {
    "pelvis": ("Pelvis", pelvis, PELVIS_PORTS, 1, False),
    "chest": ("Chest", chest, CHEST_PORTS, 1, False),
    "upper_arm": ("Upper arm", upper_arm, ARM_PORTS, 2, False),
    "forearm": ("Forearm", forearm, FOREARM_PORTS, 2, False),
    "thigh": ("Thigh", thigh, LEG_PORTS, 2, True),
    "shin": ("Shin", shin, LEG_PORTS, 2, False),
}
