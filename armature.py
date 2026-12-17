"""Full armature built from the rev 3 snap joint, about 225 mm tall with a helmet on.

Run:  .venv/bin/python armature.py
Writes out/armature/*.stl, out/hands/*.stl, out/forearms/*.stl, out/feet/*.stl, out/heads/*.stl, out/armor/*.stl (Hero set), out/sleek/*.stl (Sleek set), out/connectors/*.stl (print orientation) and viewer/parts.js (data for viewer/index.html).

Every part is modelled flat in its print orientation: +Y is up the figure, +Z is off the bed.
The torso carries balls and the limbs cup onto them: a limb bone has its cup at the origin, opening
up, and a ball at (0, -length) for the next bone, so any limb fits any ball.
Armor ports are 5 mm round through-holes along Z. All dimensions are millimetres.
"""
import base64
import json
import sys
from math import atan2, radians, sin, tan
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

import ball_joint as J
import head as H
import leg_armor as LA
import sleek
import torso_armor as TA
from ball_joint import BED, BONE_W, TOP, ball_end, box, cup_end, hull, rect, rounded, union

ROOT = Path(__file__).parent
CHEST_ROUND = 2.6                     # radius along the edges of the chest
PORT_D, PORT_FIT, PEG_D = 5.0, 0.15, 4.8
LEG, UPPER_ARM, FOREARM = 44.0, 36.0, 35.5
CHEST_W, CHEST_Y1 = 32.0, 42.0        # chest y = 0 is where it meets the pelvis
WAIST_HALF, SOCKET_TOP = 8.0, 12.3    # half width at the waist, and the front face over the waist socket
WEDGE_Y0, WEDGE_Y1 = 11.5, 25.4       # that face slopes back to the shoulder plane between these
NECK_STEM = 10.0                      # ball centre to the body it is mounted on
SHOULDER_Y = 33.0
HIP_X, WAIST_Y, NECK_Y = 15.0, 11.0, CHEST_Y1 + NECK_STEM

# Waist: a post on the pelvis with two lugs, twist-locked into the chest. Turns only.
POST_D, POST_LEN, POST_FIT, POST_FLAT = 10.0, 14.0, 0.20, 4.3
POST_Z = BED + POST_FLAT              # post axis in the pelvis; it lies on the bed on a flat
BORE_Z = 3.4                          # the same axis in the chest
LUG_R, LUG_HALF, LUG_Y0, LUG_Y1 = 6.6, 2.4, 8.5, 12.5
WAIST_CLICKS, WAIST_MAX = 24, 60      # 15 degree clicks; it unlocks only at 90

# Wrist: a split shaft on the hand, in a recess in the forearm ringed with dimples.
SHAFT_D, SHAFT_LEN, SHAFT_FIT, SHAFT_FLAT = 6.5, 15.0, 0.15, 2.9
SHAFT_BUMP_Y, SHAFT_BUMP_H, SHAFT_BUMP_W = 12.0, 0.55, 1.4
WRIST_GROOVE, WRIST_DIMPLE, WRIST_CLICKS = 0.20, 0.45, 12
ANKLE_H = 20.0


def prism(poly, z0, z1):
    return Manifold.extrude(CrossSection([poly]), z1 - z0).translate((0, 0, z0))


def chamfered(x0, x1, y0, y1, z0, z1, c):
    return prism(chamfer_pts(x0, x1, y0, y1, c), z0, z1)


def chamfer_pts(x0, x1, y0, y1, c):
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


def rod(r, p0, axis, length, n=40):
    c = Manifold.cylinder(length, r, r, n)
    if axis == "x": c = c.rotate((0, 90, 0))
    if axis == "y": c = c.rotate((-90, 0, 0))
    return c.translate(p0)


def port(x, y):
    return rod(PORT_D / 2 + PORT_FIT / 2, (x, y, -20), "z", 50)


def down(m, y=0.0, x=0.0):   # +x of the joint frame points down the figure
    return m.rotate((0, 0, -90)).translate((x, y, 0))


def up(m, y=0.0, x=0.0):
    return m.rotate((0, 0, 90)).translate((x, y, 0))


def bone(length, ports, roll=0.0, front=False):
    """front=True turns the ports a quarter turn: a limb on a sideways ball hangs with its open face outward."""
    b = up(cup_end(17)) + up(ball_end(length - 11, roll=roll), -length)   # stems overlap, so no seam
    return b - union(port(0, y).rotate((0, 90, 0)).translate((0, 0, (BED + TOP) / 2)) if front else port(0, y) for y in ports)


CHEST_PORTS = [(-9.5, 35), (9.5, 35), (0, 29)]
PELVIS_PORTS = [(0, 0)]
ARM_PORTS, FOREARM_PORTS, LEG_PORTS = [(0, -19)], [(0, -14.9)], [(0, -18), (0, -28)]


def mirrored(pts):
    """Close a right-hand outline, listed bottom to top, with its mirror image."""
    return pts + [(-x, y) for x, y in reversed(pts)]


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
    return c - waist_socket() - union(port(*p) for p in CHEST_PORTS)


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
    rb = J.cap_radius(1.1, .3)
    p += union(Manifold.sphere(rb, 20).translate((s * (LUG_R + .3 - rb), (LUG_Y0 + LUG_Y1) / 2, 0)) for s in (1, -1))
    p -= box(-.7, .7, 1, 30, -9, 9)
    return p ^ box(-9, 9, -4, 30, -POST_FLAT, 9)


def waist_socket():
    """Cutter for the chest: bore, two entry slots at front and back, and the chamber the lugs turn in."""
    r, rc = POST_D / 2 + POST_FIT, LUG_R + .15
    s = rod(r, (0, -1, 0), "y", POST_LEN + 1.4, 64) + Manifold.cylinder(1.5, r + 1.5, r, 64).rotate((-90, 0, 0))
    s += rod(rc + .25, (0, -1, 0), "y", LUG_Y1 + 1.2, 64) ^ box(-LUG_HALF - .3, LUG_HALF + .3, -2, 30, -9, 9)
    s += rod(rc, (0, LUG_Y0 - .2, 0), "y", LUG_Y1 - LUG_Y0 + .4, 64)
    rd = J.cap_radius(1.4, .3)
    s += ring(WAIST_CLICKS, rc + .3 - rd, (LUG_Y0 + LUG_Y1) / 2, rd)
    return s.translate((0, 0, BORE_Z))


def wrist_shaft():
    """Split shaft up the y axis from y = 0, with a bump on each leg."""
    r = SHAFT_D / 2
    s = rod(r, (0, -4, 0), "y", SHAFT_LEN + 3.2, 48) + Manifold.cylinder(.8, r, r - .7, 48).rotate((-90, 0, 0)).translate((0, SHAFT_LEN - .8, 0))
    rb = J.cap_radius(SHAFT_BUMP_W, SHAFT_BUMP_H)
    s += union(Manifold.sphere(rb, 24).translate((k * (r + SHAFT_BUMP_H - rb), SHAFT_BUMP_Y, 0)) for k in (1, -1))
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


def forearm():
    end = -FOREARM
    b = up(cup_end(20)) + rounded([(-6.5, end), (6.5, end), (6.5, end + 17), (5, end + 21), (-5, end + 21), (-6.5, end + 17)], BED, 5.3)
    return b - union(port(*p) for p in FOREARM_PORTS) - wrist_socket().translate((0, end, 0))


def pelvis_outline():
    return mirrored([(3.5, -7), (HIP_X - 9.4, -5), (HIP_X - 9.4, 5), (WAIST_HALF, WAIST_Y)])


def pelvis():
    """Hip balls point straight out, like the shoulders, so a leg kicks by spinning round its ball's neck."""
    p = rounded(pelvis_outline(), BED, TOP) + waist_post().translate((0, WAIST_Y, POST_Z))
    p += ball_end(HIP_X - .5).translate((-HIP_X, 0, 0)) + ball_end(HIP_X - .5).rotate((0, 0, 180)).translate((HIP_X, 0, 0))
    return p - union(port(*q) for q in PELVIS_PORTS)


# ---------------------------------------------------------------- hands
# Anything can be a hand: model it onto wrist_shaft(), or leave a wrist_pocket() in it and
# press in a printed wrist_adapter(). Right hands are modelled: +x thumb side, +z back of the hand.

ADAPT_W, ADAPT_LEN, ADAPT_FIT = 8.0, 10.0, 0.08


def wrist_adapter():
    """Wrist shaft with a flat tongue that presses into a pocket in any other print."""
    f = SHAFT_FLAT
    tongue = chamfered(-ADAPT_W / 2, ADAPT_W / 2, -ADAPT_LEN, .5, -f, f, .8)
    return wrist_shaft() - box(-9, 9, -9, 0, -9, 9) + tongue


def wrist_pocket():
    """Cutter: subtract from any model, with the top of the model at y = 0."""
    f, g = SHAFT_FLAT + ADAPT_FIT, ADAPT_W / 2 + ADAPT_FIT
    return box(-g, g, -ADAPT_LEN - .5, 1, -f, f)


def soft(x0, x1, y0, y1, z0, z1, r=.9):
    """Box with rounded edges."""
    pts = [Manifold.sphere(r, 12).translate((x, y, z)) for x in (x0 + r, x1 - r) for y in (y0 + r, y1 - r) for z in (z0 + r, z1 - r)]
    return Manifold.batch_hull(pts)


def on_flat(m):
    return m ^ box(-60, 60, -80, 40, -SHAFT_FLAT, 60)


def cuff():
    return hull(soft(-5, 5, -2, -.3, -4, 5, .5), soft(-6.5, 6.5, -5, -3, -4, 7, .8))


def fist():
    h = cuff() + hull(soft(-6.4, 7, -6, -3.5, -1, 7.4), soft(-7.8, 7.8, -14.6, -10, .5, 8.4))
    for i, tip in enumerate((-16.6, -17.8, -18.2, -17.4)):     # little finger to index
        x = -5.85 + 3.9 * i
        a, b = x - 1.8, x + 1.8
        h += hull(soft(a, b, tip, -12.5, 3.5, 8.2), soft(a, b, tip - .2, -13.2, -1, 2.5))     # knuckle down to the fold
        h += hull(soft(a, b, tip + .2, -13.4, -4, 0), soft(a + .1, b - .1, -9, -6.2, -4, -.9))   # fingertip back up the palm
    h += hull(soft(5.6, 9.6, -7.5, -4, -2.5, 4.5), soft(7.4, 11, -11.5, -8, -4, 2.5)) + hull(soft(7.4, 11, -11.5, -8, -4, 2.5), soft(7.2, 10.2, -16, -13, -4, .6))
    h += prism([(-4.4, -5.6), (4.8, -5.6), (6, -8), (5.2, -12.2), (-5, -12.2), (-5.8, -8)], 6, 9.3)   # knuckle guard
    h = on_flat(h) - rod(PORT_D / 2 + PORT_FIT / 2, (-20, -10.4, 2.1), "x", 40)
    return h + wrist_shaft()


def open_hand():
    h = cuff() + hull(soft(-6.2, 6.6, -6, -3.5, -4, 5.6), soft(-7.6, 7.6, -15.5, -12, -4, 4.4))
    for x, ang, size in ((-5.8, -9, .8), (-2, -3, .95), (1.95, 2, 1), (5.8, 8, .9)):
        w, L = 1.75, 6.2 * size
        f = hull(soft(-w, w, -L, 1.5, -4, 3.4), soft(-w, w, -L - 1, -L + 1.5, -4, 3))
        f += hull(soft(-w + .1, w - .1, -2 * L + .2, -L - .8, -4, 2.6), soft(-w + .3, w - .3, -2.75 * L, -2 * L, -4, 1.6))
        h += f.rotate((0, 0, ang)).translate((x, -15, 0))
    th = hull(soft(-2, 2, -6, 2, -4, 3.4), soft(-1.8, 1.8, -8, -5, -4, 2.8)) + hull(soft(-1.8, 1.8, -9.6, -7.4, -4, 2.6), soft(-1.5, 1.5, -13, -10, -4, 1.4))
    h += th.rotate((0, 0, 38)).translate((6.2, -6.5, 0))
    h += prism([(-4.6, -5.4), (4.8, -5.4), (6, -8), (5.2, -13), (-5.2, -13), (-6, -8)], 3, 6.6)
    return on_flat(h) + wrist_shaft()


# ---------------------------------------------------------------- forearms
# Anything can be a forearm: give it a cup, or leave an elbow_pocket() in it and click in a
# printed elbow_adapter(). Origin is the elbow ball; the arm runs toward -y.

TONGUE_Y0, TONGUE_LEN, TONGUE_FIT, RIDGE = 11.3, 17.0, 0.12, 0.5


def elbow_adapter():
    """Cup for the elbow ball on a split tongue. A ridge on each leg hooks into the pocket for good."""
    h, end = BONE_W / 2, -TONGUE_Y0 - TONGUE_LEN
    a = up(cup_end(TONGUE_Y0 + 4)) + chamfered(-h, h, end, -TONGUE_Y0, BED, TOP, 1)
    y = end + 2.5
    a += prism([(-h - RIDGE, y + 1.6), (-h, y), (h, y), (h + RIDGE, y + 1.6), (h, y + 2), (-h, y + 2)], BED, TOP)
    return a - box(-.8, .8, end - 1, -TONGUE_Y0 - 3, -9, 9)


def elbow_pocket():
    """Cutter: subtract from any model whose top face is at y = -TONGUE_Y0."""
    f = TONGUE_FIT
    h, end = BONE_W / 2 + f, -TONGUE_Y0 - TONGUE_LEN
    y = end + 2.5
    c = box(-h, h, end - .5, -TONGUE_Y0 + 1, BED - f, TOP + f)
    g = h + RIDGE
    return c + prism([(-g, y + 1.8), (-h, y - .4), (h, y - .4), (g, y + 1.8), (g, y + 2), (h, y + 2.3), (-h, y + 2.3), (-g, y + 2)], BED - f, TOP + f)


SHROUD_R, BACK_BEND = 9.6, 25     # room for the jaws to spread inside a shroud; how far back a shrouded elbow bends


def elbow_sweep():
    """Cutter: everywhere the upper arm goes in the forearm's frame, bending toward +z, with a little clearance.
    Cut it from anything that wraps the elbow and the shroud hides the joint without blocking it."""
    neck, body = [m.rotate((0, 90, 0)) for m in (Manifold.cylinder(9.4, 3.5, 3.5, 24), hull(Manifold.cylinder(2.9, 3.5, 6.5, 32).translate((0, 0, 6.4)), Manifold.cylinder(30, 6.5, 6.5, 32).translate((0, 0, 9.3))))]
    limits, out = side_limits(), []
    tilt = lambda a: max(0, float(np.interp(abs(a), range(0, 101, 10), limits)))
    at = lambda m, a, t: m.rotate((0, 0, t)).rotate((0, -a, 0))
    for m in (neck, body):
        for a in range(-BACK_BEND, 95, 5):
            for k in (1, -1):      # straight in the middle, tilted to each side
                out.append(hull(at(m, a, 0), at(m, a + 5, 0), at(m, a, k * tilt(a)), at(m, a + 5, k * tilt(a + 5))))
    return up(union(out))


def elbow_bowl(floor):
    return rod(SHROUD_R, (0, floor, 0), "y", 40, 64) + elbow_sweep()


def buster():
    """Arm cannon: the whole forearm, with a shroud round the elbow. Prints standing on its muzzle, with a pocket for the elbow adapter."""
    prof = [(0, 7), (10.9, 7), (11.6, 6), (12.2, -8), (11.4, -9.4), (11.4, -11), (13, -13), (13.6, -28), (13.6, -38), (11.4, -40.2), (11.4, -43),
            (14.2, -46), (14.2, -52), (12.6, -54), (8, -54), (8, -44), (0, -36)]
    b = Manifold.revolve(CrossSection([prof[::-1]]), 72).rotate((-90, 0, 0))
    b = b if b.bounding_box()[4] < 10 else b.rotate((180, 0, 0))
    for i in range(6):
        b -= chamfered(-1.5, 1.5, -36, -24, 12.4, 16, 1).rotate((0, 60 * i + 30, 0))
    return b - elbow_pocket() - elbow_bowl(-TONGUE_Y0)


def gauntlet(body=None):
    """Armor sleeve that slides up the forearm from the wrist before the hand goes in, and shrouds the elbow. Prints standing on its wrist end."""
    end = -FOREARM + .3
    g = body or (
        loft((7, -11, 11, -11, 11, 5), (5, -11.8, 11.8, -11.8, 11.8, 5), (-9, -12.2, 12.2, -12.2, 12.2, 5), (-23, -13.4, 13.4, -12.4, 13.4, 5)) \
        + loft((-23, -13.4, 13.4, -12.4, 13.4, 5), (end, -10.6, 10.6, -9.6, 10.6, 4)))
    g -= elbow_bowl(-9) + box(-6.7, 6.7, -60, 0, -5.5, 5.5)
    return g + union(rod(.35, (k * 6.7, end + 2, z), "y", 12, 12) for k in (1, -1) for z in (-3, 3))     # crush ribs grip the bone


# ---------------------------------------------------------------- feet
# The armor is the foot: any print with a cup on it. Origin is the ankle ball, x runs to the toes,
# the sole is at y = -ANKLE_H. Printed on its inner side, so the cup's jaws still bend along the layers.

FOOT_BED = -9.0


def facet(pts, z0, z1, c0=.8, c1=2.5):
    """Convex outline with beveled edges top and bottom."""
    cs = CrossSection([pts if CrossSection([pts]).area() > 0 else pts[::-1]])
    lay = lambda q, z: np.array([(x, y, z) for x, y in q.to_polygons()[0]])
    return Manifold.hull_points(np.vstack([lay(cs.offset(-c0, JoinType.Miter), z0), lay(cs, z0 + c0), lay(cs, z1 - c1), lay(cs.offset(-c1, JoinType.Miter), z1)]))


def boot():
    """Right boot and its trim, flat side inward. The ankle guards stand clear of the jaws in front and behind."""
    h, b = -ANKLE_H, FOOT_BED
    f = facet([(-14, h), (25, h), (25.6, h + 3.4), (-14.6, h + 3.4)], b, 12, .8, 1.5)
    f += facet([(-14, h + 1), (-13, -11.5), (10, -11.5), (22, -15), (24.5, h + 1)], b, 11, .8, 3)
    f += facet([(9.9, -18), (9.9, -4.2), (12.8, -4.2), (21.5, -14.6), (21.5, -18)], b, 8, .8, 2.4)
    f += facet([(-9.9, -18), (-14.2, -18), (-15, -9.5), (-13, -4.2), (-9.9, -4.2)], b, 8, .8, 2.4)
    trim = facet([(15, h - .01), (27.4, h - .01), (27.4, h + 4.4), (19, h + 7.4), (15, h + 7.4)], b, 12.4, .8, 2.6)
    return f + up(cup_end(16, floor=b, slim=2.0)), trim - f


# ---------------------------------------------------------------- example armor
# Blockout shells only: they show size and how a shell seats on the ports.


def loft(*sections):
    """Hull through octagonal sections given as (y, x0, x1, z0, z1, corner)."""
    pts = []
    for y, x0, x1, z0, z1, c in sections:
        for x, z in ((x0 + c, z0), (x1 - c, z0), (x1, z0 + c), (x1, z1 - c), (x1 - c, z1), (x0 + c, z1), (x0, z1 - c), (x0, z0 + c)):
            pts.append((x, y, z))
    return Manifold.hull_points(np.array(pts, float))


def pegs(ports, z=TOP, length=6):
    return union(rod(PEG_D / 2, (x, y, z - length), "z", length + .6) for x, y in ports)


def channel(y0, y1, half=BONE_W / 2 + .3, z=TOP + .2):
    return box(-half, half, y0, y1, -60, z)     # open at the back, so a shell slides on from the front


JW = J.RO + .5


KNEE_BACK = 10        # how far an armored knee bends the wrong way


def leg_kit():
    """Pelvis, thigh and shin armor, each in place on its bone. The thigh is the left one."""
    if not _kit:
        out, webs = {}, _webs
        out["thigh_front"], out["thigh_back"], out["thigh_trim"], webs["thigh_front"], webs["thigh_back"] = LA.thigh(LEG_PORTS)
        out["shin_front"], out["shin_back"], out["shin_trim"], webs["shin_front"], webs["shin_back"] = LA.shin(LEG_PORTS, LEG, elbow_sweep().mirror((0, 0, 1)))
        leg = bone(LEG, [y for _, y in LEG_PORTS], roll=90, front=True).rotate((0, 90, 0))
        room = LA.swept(out["thigh_front"] + out["thigh_back"] + out["thigh_trim"], range(0, 91, 5)) + LA.swept(leg, range(0, 91, 5))
        out["pelvis_front"], out["pelvis_back"], out["pelvis_trim"], webs["pelvis_front"], webs["pelvis_back"] = LA.pelvis(pelvis_outline(), HIP_X, WAIST_Y, room)
        _kit.update(out)
    return _kit


_kit, _webs = {}, {}        # _webs: each shell's snap-off supports, only for the printable files


def armor():
    a = {}
    to_thigh = lambda m: m.rotate((0, -90, 0))      # drawn facing front; the thigh bone's own z faces out
    kit = leg_kit()
    a["thigh"] = ("Thigh armor", to_thigh(kit["thigh_front"] + kit["thigh_back"]), to_thigh(kit["thigh_trim"]))
    a["shin"] = ("Shin armor", kit["shin_front"] + kit["shin_back"], kit["shin_trim"])
    a["pelvis"] = ("Hip armor", kit["pelvis_front"] + kit["pelvis_back"], kit["pelvis_trim"])
    # upper arm: +z points away from the body, so this slides on from outside
    # a pauldron whose top slopes down and out, so it swings past the chest armor's shoulder socket
    pad = loft((5.6, -8.6, 8.6, -4.2, 8, 2.6), (-2, -13, 13, -4.6, 14.6, 5), (-14, -11.5, 11.5, -4.6, 13.5, 4)) - channel(-12, 30, JW)
    a["upper_arm"] = ("Shoulder armor", (pad + loft((-11, -9, 9, -7, 9, 3), (-22, -8, 8, -7, 8, 2.5))) - channel(-60, 60) - channel(-12, 30, JW) + pegs(ARM_PORTS),
                      loft((-6, -9, 9, 12, 16.4, 1.5), (-10, -9.6, 9.6, 12, 16, 1.5)))
    band = loft((-27, -13.6, 13.6, -12.4, 13.6, 5), (-30.5, -12.8, 12.8, -11.6, 12.8, 4.8))
    a["forearm"] = ("Gauntlet", gauntlet(), band - box(-6.7, 6.7, -60, 0, -5.5, 5.5))
    f, b, ft, bt, (_webs["chest_front"], _webs["chest_back"]) = TA.build(chest_space(), CHEST_PORTS, CHEST_W / 2 + NECK_STEM, SHOULDER_Y)
    a["chest"], a["chest_back"] = ("Chest plate", f, ft), ("Back plate", b, bt)
    return a


# ---------------------------------------------------------------- output


def pack(m):
    mesh = m.to_mesh()
    v = np.round(mesh.vert_properties[:, :3] * 400).astype("<i2")
    assert len(v) < 65536
    f = mesh.tri_verts.astype("<u2")
    return {"v": base64.b64encode(v.tobytes()).decode(), "f": base64.b64encode(f.tobytes()).decode()}


def piece(m, mat, *d):
    """One printed part for the viewer: its colour, and the way it moves per mm of the pull-apart slider."""
    return {"m": mat, "d": d or (0, 0, 0), **pack(m)}


def armor_pieces(shells):
    """The same armor as armor(), one entry per printed part. Directions are in each bone's own frame."""
    kit, out = leg_kit(), {}
    turn = lambda m: m.rotate((0, -90, 0))      # the thigh's frame: front is -x
    out["thigh"] = [piece(turn(kit["thigh_front"]), "armor", -.8, 0, 0), piece(turn(kit["thigh_back"]), "armor", .8, 0, 0), piece(turn(kit["thigh_trim"]), "trim", -1.25, 0, 0)]
    for k in ("shin", "pelvis"):
        out[k] = [piece(kit[k + "_front"], "armor", 0, 0, .8), piece(kit[k + "_back"], "armor", 0, 0, -.8)]
        out[k] += [piece(q, "trim", 0, 0, 1.25) for q in kit[k + "_trim"].decompose()]
    out["chest"] = [piece(shells["chest"][1], "armor", 0, 0, 1), piece(shells["chest"][2], "trim", 0, 0, 1.5)]
    out["chest_back"] = [piece(shells["chest_back"][1], "armor", 0, 0, -1), piece(shells["chest_back"][2], "trim", 0, -.5, -1)]
    out["upper_arm"] = [piece(shells["upper_arm"][1], "armor", 0, 0, 1), piece(shells["upper_arm"][2], "trim", 0, 0, 1)]      # still one part
    out["forearm"] = [piece(shells["forearm"][i], c, 0, -1.6, 0) for i, c in ((1, "armor"), (2, "trim"))]                       # slides off over the wrist
    return out


def sleek_pieces(k):
    """The Sleek set for the viewer, in the same form as armor_pieces()."""
    turn = lambda m: m.rotate((0, -90, 0))
    out = {p: [piece(k[p + "_front"], "armor", 0, 0, .8), piece(k[p + "_back"], "armor", 0, 0, -.8)] for p in ("shin", "pelvis")}
    out["thigh"] = [piece(turn(k["thigh_front"]), "armor", -.8, 0, 0), piece(turn(k["thigh_back"]), "armor", .8, 0, 0)]
    out["chest"], out["chest_back"] = [piece(k["chest_front"], "armor", 0, 0, 1)], [piece(k["chest_back"], "armor", 0, 0, -1)]
    out["upper_arm"], out["forearm"] = [piece(k["shoulder"], "armor", 0, 0, 1)], [piece(k["gauntlet"], "armor", 0, -1.6, 0)]
    return out


def side_limits():
    """Largest sideways tilt that stays clear of the cup, for each swing angle, worst of several twists."""
    cup = cup_end(14)
    arm = ball_end(30) - Manifold.sphere(J.R + .02, 96)
    table = []
    for swing in range(0, 101, 10):
        best = 45
        for sgn in (1, -1):
            for sw in (1, -1):
                for tw in (0, 45, 90, 180):
                    a = 0
                    while a <= 45 and (arm.rotate((tw, 0, 0)).rotate((0, 0, sgn * a)).rotate((0, sw * swing, 0)) ^ cup).volume() < .01:
                        a += 3
                    best = min(best, a - 3)
        table.append(best)
    return table


if __name__ == "__main__":
    parts = {
        "pelvis": ("Pelvis", pelvis(), PELVIS_PORTS, 1), "chest": ("Chest", chest(), CHEST_PORTS, 1),
        "upper_arm": ("Upper arm", bone(UPPER_ARM, [y for _, y in ARM_PORTS], roll=90), ARM_PORTS, 2),
        "forearm": ("Forearm", forearm(), FOREARM_PORTS, 2),
        "thigh": ("Thigh", bone(LEG, [y for _, y in LEG_PORTS], roll=90, front=True), LEG_PORTS, 2),
        "shin": ("Shin", bone(LEG, [y for _, y in LEG_PORTS], roll=90), LEG_PORTS, 2)}
    out = ROOT / "out" / "armature"
    out.mkdir(parents=True, exist_ok=True)
    data = {"parts": {}, "armor": {}, "hands": {}, "forearms": {}, "feet": {}, "heads": {}, "limits": side_limits(), "dims": dict(
        LEG=LEG, UPPER_ARM=UPPER_ARM, FOREARM=FOREARM, SHOULDER_X=CHEST_W / 2 + NECK_STEM, SHOULDER_Y=SHOULDER_Y, SHAFT_FLAT=SHAFT_FLAT, FOOT_BED=FOOT_BED, HEAD_BED=H.HEAD_BED, BACK_BEND=BACK_BEND, KNEE_BACK=KNEE_BACK,
        HIP_X=HIP_X, WAIST_Y=WAIST_Y, NECK_Y=NECK_Y, ANKLE_H=ANKLE_H, TOP=TOP, BED=BED, POST_Z=POST_Z, BORE_Z=BORE_Z,
        WAIST_MAX=WAIST_MAX, WAIST_STEP=360 / WAIST_CLICKS, WRIST_STEP=360 / WRIST_CLICKS)}
    grams = 0
    for k, (label, m, ports, n) in parts.items():
        bb = m.bounding_box()
        grams += n * m.volume() * 1.27e-3
        print(f"{label:16} x{n} pieces {len(m.decompose())} size {[round(bb[i+3]-bb[i],1) for i in range(3)]} bed {bb[2]:.2f} tris {m.num_tri()}")
        J.write_stl(m, out / f"{k}.stl")
        data["parts"][k] = {"label": label, "ports": ports, "n": n, "side": k == "thigh", **pack(m)}
    shells = armor()
    moving = armor_pieces(shells)
    for k, (label, m, acc) in shells.items():
        print(f"  armor {label:16} pieces {len(m.decompose())}")
        data["armor"][k] = {"label": label, "pieces": moving[k]}
    def save(folder, name, m):
        d = ROOT / "out" / folder
        d.mkdir(parents=True, exist_ok=True)
        J.write_stl(m, d / f"{name}.stl")
        bb = m.bounding_box()
        print(f"  {folder}/{name:18} pieces {len(m.decompose())} size {[round(bb[i+3]-bb[i],1) for i in range(3)]}")
    bu, ea, ad = buster(), elbow_adapter(), wrist_adapter()
    for k, label, m in (("fist", "Fist", fist()), ("open", "Open hand", open_hand())):
        save("hands", k + "_right", m)
        save("hands", k + "_left", m.mirror((1, 0, 0)))
        data["hands"][k] = {"label": label, "pieces": [piece(m, "part")]}
        if k == "fist": grams += 2 * m.volume() * 1.27e-3
    bo, bt = boot()
    save("feet", "boot_right", bo + bt)
    save("feet", "boot_left", (bo + bt).mirror((0, 0, 1)).rotate((0, 180, 0)))
    data["feet"]["boot"] = {"label": "Boot", "pieces": [piece(bo, "armor"), piece(bt, "trim")]}
    grams += 2 * (bo + bt).volume() * 1.27e-3
    kit = dict(zip(("helmet", "face", "eyes", "crest"), H.hero()))
    for k, m in kit.items():
        save("heads", "hero_" + k, m)
    hero = union(kit.values())
    data["heads"]["hero"] = {"label": "Hero", "pieces": [piece(kit["helmet"], "armor"), piece(kit["face"], "face", 0, 0, 1.1),
        piece(kit["eyes"], "trim", 0, 0, .55), piece(kit["crest"], "trim", 0, .35, .8)]}
    grams += hero.volume() * 1.27e-3
    save("armor", "gauntlet", shells["forearm"][1].rotate((90, 0, 0)))
    headfirst, stand = lambda m: m.rotate((-90, 0, 0)), lambda m: m.rotate((90, 0, 0))
    save("armor", "chest_front", headfirst(shells["chest"][1] + _webs["chest_front"]))         # upside down, on their flat tops
    save("armor", "chest_back", headfirst(shells["chest_back"][1] + _webs["chest_back"]))
    for k, m in leg_kit().items():
        if k.endswith("trim"):
            pass                                                                          # face up
        elif k.startswith("thigh"):
            m = stand(m + _webs[k])                                                       # on its lower end
        else:
            m = headfirst(m + _webs[k])                                                        # upside down
        if k.startswith("thigh"):
            save("armor", k + "_left", m)
            save("armor", k + "_right", m.mirror((1, 0, 0)))
        else:
            save("armor", k, m)
    save("armor", "chest_gem_and_vents", shells["chest"][2])
    save("armor", "chest_thrusters", shells["chest_back"][2].rotate((90, 0, 0)))
    save("connectors", "elbow_sweep_cutter", elbow_sweep() ^ rod(30, (0, -30, 0), "y", 60))
    save("forearms", "buster", bu.rotate((90, 0, 0)))
    data["forearms"]["buster"] = {"label": "Buster", "pieces": [piece(ea, "part"), piece(bu, "armor", 0, -1.4, 0)]}
    save("connectors", "ball", ball_end(20))
    save("connectors", "cup", cup_end(20))
    save("connectors", "wrist_shaft", wrist_shaft())
    save("connectors", "wrist_adapter", ad)
    save("connectors", "wrist_pocket_cutter", wrist_pocket())
    save("connectors", "elbow_adapter", ea)
    save("connectors", "elbow_pocket_cutter", elbow_pocket())
    save("connectors", "armor_peg", rod(PEG_D / 2, (0, 0, 0), "z", 6))
    # ---- the Sleek set: one color, no trim
    sk, webs = sleek.build(sys.modules[__name__])
    moving = sleek_pieces(sk)
    for k in data["armor"]:
        data["armor"][k]["sleek"] = moving[k]
    data["heads"]["sleek"] = {"label": "Sleek, color visor", "pieces": [piece(sk["head_for_visor"], "armor"), piece(sk["visor"], "trim", 0, 0, 1)]}
    data["heads"]["sleek_plain"] = {"label": "Sleek, one color", "pieces": [piece(sk["head"], "armor")]}
    data["feet"]["sleek"] = {"label": "Sleek", "pieces": [piece(sk["boot"], "armor")]}
    data["forearms"]["buster_sleek"] = {"label": "Sleek buster", "pieces": [piece(ea, "part"), piece(sk["buster"], "armor", 0, -1.4, 0)]}
    for k, m in sk.items():
        m = m + webs[k] if k in webs else m
        if k in ("thigh_front", "thigh_back", "shoulder", "gauntlet", "buster"):
            m = stand(m)
        elif k not in ("head", "head_for_visor", "visor", "boot"):
            m = headfirst(m)
        if k in ("thigh_front", "thigh_back", "shoulder"):
            save("sleek", k + "_left", m)
            save("sleek", k + "_right", m.mirror((1, 0, 0)))
        elif k == "boot":
            save("sleek", "boot_right", m)
            save("sleek", "boot_left", m.mirror((1, 0, 0)))
        else:
            save("sleek", k, m)
    data["grams"] = round(grams)
    (ROOT / "viewer").mkdir(exist_ok=True)
    (ROOT / "viewer" / "parts.js").write_text("window.ARMATURE=" + json.dumps(data, separators=(",", ":")) + ";\n")
    print("solid grams", round(grams), "side limits by swing", data["limits"], "parts.js KB", (ROOT / "viewer/parts.js").stat().st_size // 1024)
    # ---- fit checks, as overlap volumes in mm3
    def ov(a, b): return round((a ^ b).volume(), 2)
    ch, pe = chest(), pelvis().translate((0, -WAIST_Y, BORE_Z - POST_Z))
    def waist(turn, lift): return ov(ch.translate((0, 0, -BORE_Z)).rotate((0, turn, 0)).translate((0, lift, BORE_Z)), pe)
    squeeze = ov(ball_end(20), cup_end(14))
    def on_ball(limb, body, at, turn, mat=(0, 0, 0)):   # overlap beyond the ball's own squeeze
        return round(ov(limb.rotate(mat).rotate(turn).translate(at), body) - squeeze, 1)
    arm, sx = parts["upper_arm"][1], CHEST_W / 2 + NECK_STEM
    print("squeeze", squeeze, "arm raised", [(a, on_ball(arm, ch, (sx, SHOULDER_Y, 0), (0, 0, a), (0, 90, 0))) for a in (0, 10, 45, 90, 135, 180)])
    print("arm forward", [(a, on_ball(arm, ch, (sx, SHOULDER_Y, 0), (-a, 0, 0), (0, 90, 0))) for a in (45, 90, 180, 270)])
    pv = pelvis()
    tg = parts["thigh"][1]
    print("leg kicked", [(a, on_ball(tg, pv, (HIP_X, 0, 0), (-a, 0, 0), (0, 90, 0))) for a in (-90, -45, 0, 45, 90, 135)],
          "out", [(a, on_ball(tg, pv, (HIP_X, 0, 0), (0, 0, a), (0, 90, 0))) for a in (-3, 0, 5, 10, 45, 90)],
          "out, against the chest", [(a, ov(tg.rotate((0, 90, 0)).rotate((0, 0, a)).translate((HIP_X, 0, 0)), ch.translate((0, WAIST_Y, POST_Z - BORE_Z)))) for a in (45, 90, 100)])
    ar = armor()
    sh = ar["upper_arm"][1].rotate((0, 90, 0))
    print("armor: plate/chest", ov(ar["chest"][1], ch), "belt/pelvis", ov(ar["pelvis"][1], pv), "(pegs only, else 0) plate against bare arm, shoulder armor", [
        (a, ov(arm.rotate((0, 90, 0)).rotate((0, 0, a)).translate((sx, SHOULDER_Y, 0)), ar["chest"][1]), ov(sh.rotate((0, 0, a)).translate((sx, SHOULDER_Y, 0)), ar["chest"][1])) for a in (0, 9, 45, 90)])
    shelled = ar["chest"][1] + ar["chest"][2] + ar["chest_back"][1] + ar["chest_back"][2]
    for label, m in (("bare arm", arm), ("arm with pauldron", sh.rotate((0, -90, 0)) + ar["upper_arm"][2])):
        print("torso armor against", label, "raised", [(a, max(ov(m.rotate((0, 90, 0)).rotate((0, 0, a)).rotate((-w, 0, 0)).translate((sx, SHOULDER_Y, 0)), shelled) for w in (0, 45, 90, 180, 270))) for a in (0, 30, 60, 90, 100, 105, 110, 180)])
    th = (ar["thigh"][1] + tg).rotate((0, 90, 0))
    th, hp, sn = th + ar["thigh"][2].rotate((0, 90, 0)), pv + ar["pelvis"][1] + ar["pelvis"][2], ar["shin"][1] + ar["shin"][2]
    up_top = shelled.translate((0, WAIST_Y, POST_Z - BORE_Z))
    print("armored leg (out, kicked): against hips", [(o, k, round(ov(th.rotate((0, 0, o)).rotate((-k, 0, 0)).translate((HIP_X, 0, 0)), hp) - squeeze, 1)) for o in (0, 45, 90) for k in (-60, 0, 60, 120)],
          "against torso", [(o, k, ov(th.rotate((0, 0, o)).rotate((-k, 0, 0)).translate((HIP_X, 0, 0)), up_top)) for o in (0, 45, 90) for k in (-60, 0, 90, 105)])
    print("hip armor under torso armor, waist turned", [(a, ov(shelled.translate((0, 0, -BORE_Z)).rotate((0, a, 0)).translate((0, WAIST_Y, POST_Z)), hp - pv)) for a in (0, 30, 60)])
    kn = (th ^ box(-50, 50, 6.3 - LEG, 60, -50, 50)).translate((0, LEG, 0))
    print("armored knee by bend and twist", [(a, t, ov(kn.rotate((0, t, 0)).rotate((-a, 0, 0)), sn)) for a in (-KNEE_BACK, 0, 30, 60, 90) for t in (0, 30)],
          "legs together", ov(th.translate((HIP_X, 0, 0)), th.mirror((1, 0, 0)).translate((-HIP_X, 0, 0))), ov(sn.translate((HIP_X, 0, 0)), sn.translate((-HIP_X, 0, 0))))
    torso = ch + shelled
    hc = lambda nod, tilt, turn: ov(hero.rotate((0, turn, 0)).rotate((0, 0, tilt)).rotate((nod, 0, 0)).translate((0, NECK_Y, 0)), torso)
    base = ov(cup_end(17).rotate((0, 0, -90)).translate((0, NECK_Y, 0)), ch)
    fc, hm = kit["face"], kit["helmet"]
    print("head kit seated: face", ov(fc, hm), "eyes", ov(kit["eyes"], fc), ov(kit["eyes"], hm), "crest ribs", ov(kit["crest"], hm), "crest on face", ov(kit["crest"], fc),
          "face pulled off (must catch, then clear)", [(d, ov(fc.translate((0, 0, d)), hm)) for d in (.1, .2, .4, .8, 1.5, 8)])
    def jaws_open():     # swing one jaw out from the root of its slot and look for contact
        shell = union(H.hero(cup=False)) ^ box(-40, 40, -40, 9.5, -40, 40)
        jaw = H.socket() ^ box(0, 40, -40, 9.5, -40, 40)
        return [(d, ov(jaw.translate((0, -11, 0)).rotate((0, 0, float(np.degrees(d / 14)))).translate((0, 11, 0)), shell)) for d in (0, .7, 1.4, 1.8)]
    print("head (ball squeeze is", base, ") nod", [(a, round(hc(a, 0, 0) - base, 1)) for a in (-40, -35, -30, -25, -20, -10, 0, 10, 20, 25, 30, 40)], "turn", [(a, round(hc(0, 0, a) - base, 1)) for a in (30, 60, 90, 180)], "nod 20 turned 45", round(hc(20, 0, 45) - base, 1),
          "jaws opened to take the ball, against the shell", jaws_open(),
          "tilt", [(a, round(hc(0, a, 0) - base, 1)) for a in (10, 15, 20, 27)])
    print("elbow adapter in buster", ov(ea, bu), "pulled", [(o, ov(ea.translate((0, o, 0)), bu)) for o in (.2, .5, 1)])
    ua = parts["upper_arm"][1].translate((0, UPPER_ARM, 0))
    ga, sleeve = ar["forearm"][1], ar["upper_arm"][1]
    lim = data["limits"]
    def elbow(shell, bone):     # worst overlap at each bend, over twists and the tilt the bare joint allows
        rows = []
        for a in (-25, -10, 0, 10, 20, 40, 60, 75, 90):
            t = max(0, float(np.interp(abs(a), range(0, 101, 10), lim)))
            rows.append((a, max(ov(bone.rotate((0, tw, 0)).rotate((0, 0, k * t)).rotate((a, 0, 0)), shell) for tw in (0, 45, 90) for k in (1, 0, -1))))
        return rows
    clean = ua ^ box(-50, 50, 6.3, 60, -50, 50)      # neck and bone, without the ball
    print("elbow, bare upper arm: buster", elbow(bu, clean), "gauntlet", elbow(ga, clean))
    print("elbow, armored upper arm, no tilt: buster", [(a, ov(sleeve.translate((0, UPPER_ARM, 0)).rotate((0, 90, 0)).rotate((a, 0, 0)), bu)) for a in (-25, 0, 45, 90)])
    fa = parts["forearm"][1]
    print("gauntlet on forearm (ribs only)", ov(ga, fa), "jaws spread 1.4", ov(ga, fa.translate((1.4, 0, 0)) ^ box(-20, 20, -3, 20, -20, 20)), "buster round adapter", ov(bu, ea.translate((1.4, 0, 0)) ^ box(-20, 20, -3, 20, -20, 20)))
    shn = parts["shin"][1].translate((0, LEG, 0)) ^ box(-50, 50, 6.3, 60, -50, 50)
    foot_ = bo + bt
    print("ankle, pitch", [(a, ov(shn.rotate((0, 90, 0)).rotate((0, 0, a)), foot_)) for a in (-27, -15, 0, 15, 27)], "roll", [(a, ov(shn.rotate((0, 90, 0)).rotate((a, 0, 0)), foot_)) for a in (-60, -50, -40, -30, 0, 30, 40, 50, 60)],
          "with shin shell", [(a, ov(ar["shin"][1].translate((0, LEG, 0)).rotate((0, 90, 0)).rotate((0, 0, a)), foot_)) for a in (-20, 0, 20)])
    print("waist seated, by turn", [(a, waist(a, 0)) for a in (0, 7.5, 15, 30, 45, 60)])
    print("waist lifted 1 mm (must block)", [(a, waist(a, 1)) for a in (0, 15, 30, 45, 60, 75, 90)])
    print("waist going in at 90", [(l, waist(90, l)) for l in (0, .5, 2, 5, 10, 15, 17)])
    fo, hd = forearm().translate((0, FOREARM, 0)), fist()
    def wrist(turn, out): return ov(fo, hd.rotate((0, turn, 0)).translate((0, -out, 0)))
    print("wrist by turn", [(a, wrist(a, 0)) for a in (0, 5, 10, 15, 30, 90)], "pulled", [(o, wrist(0, o)) for o in (.3, .6, 1, 1.5, 4)])
