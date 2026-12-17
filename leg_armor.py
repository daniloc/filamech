"""Pelvis, thigh and shin armor: each is a front and a back shell that close round the bone.

Every shell prints standing up, on webs from plugs.py that snap off. A shell has one plug and no two share a hole:
fronts go right through the bone in the upper port, backs in the lower. The pelvis has a single port, so its two
plugs meet there, well short of each other.

Frames: x to the figure's left, y up, z forward. Thigh: origin at the hip ball. Shin: origin at the knee ball.
The thigh is the left one, so its outer side is +x.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

from ball_joint import BED, TOP, box, hull, union
from plugs import brim, plug

GAP = .15                       # each shell stops this far from the seam
PLUG_FIT = .12
TIP_GAP = 1.2                   # between the two plugs that share the pelvis's port
MID = (BED + TOP) / 2           # middle of a bone's thickness


def loft(*sections):
    """Hull through octagonal sections given as (y, x0, x1, z0, z1, corner)."""
    pts = []
    for y, x0, x1, z0, z1, c in sections:
        for x, z in ((x0 + c, z0), (x1 - c, z0), (x1, z0 + c), (x1, z1 - c), (x1 - c, z1), (x0 + c, z1), (x0, z1 - c), (x0, z0 + c)):
            pts.append((x, y, z))
    return Manifold.hull_points(np.array(pts, float))


def ex(pts, z0, z1, grow=0.0):
    c = CrossSection([pts])
    c = c if c.area() > 0 else CrossSection([pts[::-1]])
    return Manifold.extrude(c.offset(grow, JoinType.Miter) if grow else c, z1 - z0).translate((0, 0, z0))


def rod_y(r, y0, y1, n=64):
    return Manifold.cylinder(y1 - y0, r, r, n).rotate((-90, 0, 0)).translate((0, y0, 0))


def insert(pts, floor, top):
    """Trim plug pressed in from the front, with ribs at the middle of two sides. Returns (plug, slot)."""
    plug = ex(pts, floor, top - .8) + Manifold.hull_points(np.array([(x, y, top - .8) for x, y in pts] + [(.8 * x + .2 * np.mean([p[0] for p in pts]), .86 * y + .14 * np.mean([p[1] for p in pts]), top) for x, y in pts], float))
    for i in (0, len(pts) // 2):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
        plug += Manifold.cylinder(top - 1.6 - floor, .3, .3, 10).translate(((x0 + x1) / 2, (y0 + y1) / 2, floor))
    return plug, ex(pts, floor, 60, PLUG_FIT)


def split(solid, seam):
    return solid ^ box(-60, 60, -90, 60, seam + GAP, 60), solid ^ box(-60, 60, -90, 60, -60, seam - GAP)


# ---------------------------------------------------------------- thigh

HIP_COLLAR_R, HIP_COLLAR = 7.4, 6.9      # the pelvis armor's collar round the hip neck, as at the shoulder


def hip_sweep():
    """Cutter for the thigh: everywhere the pelvis's neck and collar go as the leg lifts out to 90 degrees."""
    neck = Manifold.cylinder(9, 3.6, 3.6, 24)
    collar = Manifold.cylinder(40, HIP_COLLAR_R + .4, HIP_COLLAR_R + .4, 32).translate((0, 0, HIP_COLLAR - .5))
    out = [Manifold.sphere(6.4, 48)]
    at = lambda m, a: m.rotate((0, -90, 0)).rotate((0, 0, -a))          # from pointing in (-x) round to pointing up (+y)
    for m in (neck, collar):
        out += [hull(at(m, a), at(m, a + 8)) for a in range(-8, 96, 8)]
    return union(out)


def thigh_skin():
    m = loft((6.2, -4.4, 8.2, -9, 9, 3.4), (1, -6, 9.4, -11.4, 11.6, 4), (-10, -7.4, 9.6, -11.2, 12.2, 4))
    m += loft((-10, -7.4, 9.6, -11.2, 12.2, 4), (-20, -7.6, 9.2, -10.4, 12, 4), (-31, -7.2, 7.8, -8.4, 9.4, 3))
    m += loft((-9, -3.4, 7, 8, 13.4, 1.4), (-26, -3.0, 5.6, 7, 13.4, 1.4), (-29.6, -2.6, 5, 7, 9.8, 1))                    # front panel
    m += loft((-12, -4.2, 6.4, -12.8, -7, 1.6), (-26, -3.6, 5.2, -11.4, -6, 1.6), (-28.6, -3.2, 4.8, -9, -6, 1.2))              # hamstring panel
    for y in (-15.5, -19.5):
        m -= box(-2.8, 4.8, y - .5, y + .5, -20, -12)
    trim, slot = insert([(-1.6, -12), (5.2, -12), (4.2, -24.2), (-1.4, -24.2)], 8.6, 14.4)
    m -= slot
    return m, trim


def thigh(ports, body=None):
    """body: another outside shape to use in place of the Hero one; it gets the same inside and no trim."""
    m, trim = (body, Manifold()) if body else thigh_skin()
    # room inside: the bone, and the cup with its jaws opening front to back
    m -= box(BED - .3, TOP + .3, -60, 0, -5.3, 5.3)
    bowl = Manifold.extrude(CrossSection([[(-5.3, -11.6), (5.3, -11.6), (9.4, -7.5), (9.4, 30), (-9.4, 30), (-9.4, -7.5)]]), 60 + TOP + .4)     # (z, y) outline
    m -= bowl.rotate((0, 90, 0)).mirror((0, 0, 1)).translate((-60, 0, 0))
    m -= hip_sweep()
    f, b = split(m, 0)
    (pf, wf), (pb, wb) = plug(MID, ports[0][1], 5.3, -4.8, 1, bed=-31), plug(MID, ports[1][1], -5.3, 4.8, 1, bed=-31)
    return f + pf, b + pb, trim, wf + brim(f, 1), wb + brim(b, 1)


# ---------------------------------------------------------------- shin


def shin_skin(length):
    m = loft((7, -10.6, 10.6, -11, 11.4, 4.6), (0, -11.5, 11.5, -11.6, 12, 4.6), (-9, -11, 11, -11.8, 12, 4.2))
    m += loft((-9, -11, 11, -11.8, 12, 4.2), (-19, -10.6, 10.6, -13.4, 11.4, 4), (-32, -9.8, 9.8, -10.6, 11, 3.4))
    m += loft((-32, -9.8, 9.8, -10.6, 11, 3.4), (5 - length, -12.8, 12.8, -13.2, 13.6, 4))
    m += loft((-34, -12, 12, -7, 7, 2), (-1.6 - length, -12.8, 12.8, -5, 5, 2))            # side flaps over the ankle
    m += loft((7, -5, 5, 8.6, 12.6, 1.4), (4.4, -7, 7, 8.6, 15, 2), (-4, -6.4, 6.4, 8.6, 15, 2), (-9.5, -3.4, 3.4, 8.6, 13, 1))     # kneecap
    m += loft((-9, -3, 3, 8, 11.8, 1), (-11.5, -4.4, 4.4, 8, 13.6, 1.6), (5.6 - length, -6, 6, 8, 15, 1.8))               # shin plate
    for k in (1, -1):                                                                           # calf blocks
        m += loft((-8, *sorted((k * 1.6, k * 7.4)), -11.4, -7, 1), (-11, *sorted((k * 1.2, k * 8.2)), -14, -7, 1.6), (-19, *sorted((k * 1, k * 8.6)), -15.8, -7, 1.8), (-30, *sorted((k * 1.2, k * 6.6)), -12.4, -7, 1.6))
    for y in (-16, -19.4, -22.8):
        m -= box(-6.6, 6.6, y - .5, y + .5, -20, -14.3)
    cap, s1 = insert([(-3.4, 4.2), (3.4, 4.2), (4.4, .6), (2.4, -4), (-2.4, -4), (-4.4, .6)], 11, 16)
    bar, s2 = insert([(-1.5, -15), (1.5, -15), (2.6, 8.6 - length), (-2.6, 8.6 - length)], 11, 15.6)
    m -= s1 + s2
    return m, cap + bar


def shin(ports, length, knee_sweep, body=None):
    m, trim = (body, Manifold()) if body else shin_skin(length)
    m -= box(-5.3, 5.3, -60, 0, BED - .3, TOP + .3) + rod_y(9.6, -5, 40) + Manifold.cylinder(4.4, 5.2, 9.6, 64).rotate((-90, 0, 0)).translate((0, -9.4, 0)) + knee_sweep
    m -= Manifold.sphere(11.2, 64).translate((0, -length, 0)) + rod_y(10.9, -length - 20, -length)
    f, b = split(m, MID)
    b ^= box(-60, 60, -90, 3, -60, 60)         # beside the knee's opening the back would taper to points; this leaves feet to print on
    (pf, wf), (pb, wb) = plug(0, ports[0][1], TOP + .3, BED + .2, -1), plug(0, ports[1][1], BED - .3, TOP - .2, -1)
    return f + pf, b + pb, trim, wf + brim(f, -1), wb + brim(b, -1)


# ---------------------------------------------------------------- pelvis


def swept(mesh, raises, gap=.5, rmax=60):
    """Cutter round the hip axis (x, through the origin, body toward -x): everything the part passes through
    when it lifts out by any of the raises and kicks round to any angle."""
    v = mesh.refine_to_length(.8).to_mesh().vert_properties[:, :3]
    inner = np.full(rmax + 2, 30.0)
    for a in np.radians(raises):
        x, y = v[:, 0] * np.cos(a) - v[:, 1] * np.sin(a), v[:, 0] * np.sin(a) + v[:, 1] * np.cos(a)
        r = np.hypot(y, v[:, 2]).astype(int)
        np.minimum.at(inner, np.minimum(r, rmax + 1), x)
    pts = []
    for i in range(rmax):                                # each ring also covers its neighbours
        q = min(inner[max(0, i - 1):i + 2]) - gap
        pts += [(i, q), (i + 1, q)]
    prof = CrossSection([pts + [(rmax, 60), (0, 60)]])
    return Manifold.revolve(prof if prof.area() > 0 else CrossSection([(pts + [(rmax, 60), (0, 60)])[::-1]]), 96).rotate((0, 90, 0))


def pelvis_skin(top):
    m = loft((top, -10, 10, -9.6, 9.6, 2.6), (3, -9.6, 9.6, -10.8, 11, 3), (-7, -6, 6, -8.6, 9.8, 2.6), (-9.4, -4, 4, -6.5, 8, 2))
    m += loft((top, -6.4, 6.4, 5, 11.6, 1.6), (1, -5.6, 5.6, 5, 13.2, 1.8), (-12.5, -2.6, 2.6, 4, 9.6, 1.2))                  # front plate
    m += loft((top, -7, 7, -11.4, -5, 1.8), (2, -6.4, 6.4, -13, -5, 1.8), (-10.5, -3.4, 3.4, -9.4, -4, 1.4))                  # back plate
    for y in (6.2, 2.6):
        m -= box(-4.6, 4.6, y - .5, y + .5, -20, -11.6)
    trim, slot = insert([(-2.9, 7.6), (2.9, 7.6), (3.6, 2.6), (0, -4.4), (-3.6, 2.6)], 8.4, 14)
    m -= slot
    return m, trim


def pelvis(outline, hip_x, waist_y, sweep, body=None):
    m, trim = (body, Manifold()) if body else pelvis_skin(waist_y - .5)
    m -= ex(outline, BED - .3, TOP + .3, .3)
    m -= box(-6.6, 6.6, -5.35, 5.35, BED - .3, TOP + .3) + box(-30, 30, -3.1, 3.1, BED - .3, 3)                            # hip stems and necks
    s = sweep.translate((hip_x, 0, 0))
    m -= s + s.mirror((1, 0, 0))
    m -= Manifold.hull_points(np.array([(x, y, z) for x in (-6.6, 6.6) for y, z in ((-5.2, TOP + .3), (-5.2, BED - .3), (-10.6, MID))], float))       # 45 degree ceiling under the hips
    f, b = split(m, MID)
    (pf, wf), (pb, wb) = plug(0, 0, TOP + .3, MID + TIP_GAP / 2, -1), plug(0, 0, BED - .3, MID - TIP_GAP / 2, -1)
    return f + pf, b + pb, trim, wf, wb
