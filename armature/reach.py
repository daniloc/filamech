"""Where moving parts go. Cut these from a shell and it can wrap a joint without blocking it."""
from functools import lru_cache

import numpy as np
from manifold3d import CrossSection, Manifold

from .joint import R, ball_end, cup_end
from .skeleton import up
from .solids import hull, rod, union

SHROUD_R, BACK_BEND = 9.6, 25     # room for the jaws to spread inside a shroud; how far back a shrouded elbow bends
BONE_REACH = 6.95                 # a bone's corners swing 6.75 from its axis as it twists
KNEE_BACK = 10                    # how far an armored knee bends the wrong way

# The shoulder socket. An arm in any pose stays outside this round shape about the shoulder axis:
# the bare arm's cup comes within COLLAR of the ball's centre, so a collar closes round the neck to there;
# a shoulder pad swings through the ring outside it (DEEP); beyond SOCKET_R the armor comes out to SHALLOW.
COLLAR_R, COLLAR, SOCKET_R, DEEP, SHALLOW = 7.4, 6.9, 13.6, 8.9, 5.9
HIP_COLLAR_R, HIP_COLLAR = 7.4, 6.9      # the hip armor's collar round the hip neck, as at the shoulder


@lru_cache
def side_limits():
    """Largest sideways tilt that stays clear of the cup, for each swing angle, worst of several twists."""
    cup = cup_end(14)
    arm = ball_end(30) - Manifold.sphere(R + .02, 96)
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
    return tuple(table)


@lru_cache
def elbow_sweep():
    """Cutter: everywhere the upper arm goes in the forearm's frame, bending toward +z, with a little clearance.
    Cut it from anything that wraps the elbow and the shroud hides the joint without blocking it."""
    neck, body = [m.rotate((0, 90, 0)) for m in (Manifold.cylinder(9.4, 3.5, 3.5, 24), hull(Manifold.cylinder(2.9, 3.5, BONE_REACH, 32).translate((0, 0, 6.4)), Manifold.cylinder(30, BONE_REACH, BONE_REACH, 32).translate((0, 0, 9.3))))]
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


def shoulder_socket(shoulder_x, shoulder_y):
    """Cutter for one shoulder: everywhere the arm can be."""
    r, d, s, q = SOCKET_R, DEEP, SHALLOW, COLLAR_R
    prof = CrossSection([[(0, -COLLAR), (q, -COLLAR), (q + .8, -d), (r, -d), (r + d - s, -s), (60, -s), (60, 60), (0, 60)]])
    m = Manifold.revolve(prof, 96).rotate((0, 90, 0))                   # its axis now lies along x
    return m.translate((shoulder_x, shoulder_y, 0))


def hip_sweep():
    """Cutter for the thigh: everywhere the pelvis's neck and collar go as the leg lifts out to 90 degrees."""
    neck = Manifold.cylinder(9, 3.6, 3.6, 24)
    collar = Manifold.cylinder(40, HIP_COLLAR_R + .4, HIP_COLLAR_R + .4, 32).translate((0, 0, HIP_COLLAR - .5))
    out = [Manifold.sphere(6.4, 48)]
    at = lambda m, a: m.rotate((0, -90, 0)).rotate((0, 0, -a))          # from pointing in (-x) round to pointing up (+y)
    for m in (neck, collar):
        out += [hull(at(m, a), at(m, a + 8)) for a in range(-8, 96, 8)]
    return union(out)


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
