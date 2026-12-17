"""Chest and back armor: two shells that close round the whole torso and meet the shoulders as round sockets.

    front, back   print upside down on their flat tops, each with three plugs for the chest's ports;
                  the plugs' snap-off supports come from plugs.py
    trim          gem, two vents and two thrusters, each on a plug, for a second color

Chest frame: y = 0 at the waist joint, +z forward, shoulder balls at x = +-shoulder_x.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

from ball_joint import BED, TOP, box, union
from plugs import plug

TOP_Y = 42.4                   # both shells are cut flat here, which is the face they print on
SEAM = (-.6, -1.0)             # where the front stops and the back starts
PLUG_FIT = .12
# The shoulder socket. An arm in any pose stays outside this round shape about the shoulder axis:
# the bare arm's cup comes within COLLAR of the ball's centre, so a collar closes round the neck to there;
# a shoulder pad swings through the ring outside it (DEEP); beyond SOCKET_R the armor comes out to SHALLOW.
COLLAR_R, COLLAR, SOCKET_R, DEEP, SHALLOW = 7.4, 6.9, 13.6, 8.9, 5.9


def loft(*sections, seam=0):
    """Hull through octagonal sections given as (y, half width, z0, z1, corner). seam=-1 or 1 leaves the corners square at z0 or z1."""
    pts = []
    for y, w, z0, z1, c in sections:
        a, b = (0 if seam < 0 else c), (0 if seam > 0 else c)
        for x, z in ((w - a, z0), (w, z0 + a), (w, z1 - b), (w - b, z1)):
            pts += [(x, y, z), (-x, y, z)]
    return Manifold.hull_points(np.array(pts, float))


def slab(*levels):
    """Hull through outlines at given depths: (z, [(x, y), ...])."""
    return Manifold.hull_points(np.array([(x, y, z) for z, pts in levels for x, y in pts], float))


def both(m):
    return m + m.mirror((1, 0, 0))


def ex(pts, z0, z1, grow=0.0):
    c = CrossSection([pts])
    c = c if c.area() > 0 else CrossSection([pts[::-1]])
    return Manifold.extrude(c.offset(grow, JoinType.Miter) if grow else c, z1 - z0).translate((0, 0, z0))


def socket(shoulder_x, shoulder_y):
    """Cutter for one shoulder: everywhere the arm can be."""
    r, d, s, q = SOCKET_R, DEEP, SHALLOW, COLLAR_R
    prof = CrossSection([[(0, -COLLAR), (q, -COLLAR), (q + .8, -d), (r, -d), (r + d - s, -s), (60, -s), (60, 60), (0, 60)]])
    m = Manifold.revolve(prof, 96).rotate((0, 90, 0))                   # its axis now lies along x
    return m.translate((shoulder_x, shoulder_y, 0))


WEB_SIDE = .5
TIP_GAP = 1.2                  # front and back plugs share the chest's ports, so their tips stop this far apart

GEM = [(3.6 * np.cos(a), 27.2 + 3.6 * np.sin(a)) for a in np.radians(range(30, 390, 60))]
VENT = [(8.3, 25.0), (15.2, 26.9), (15.2, 31.3), (8.3, 29.4)]


def front():
    a, lo = SEAM[0], 9.0
    m = loft((1.2, 10.8, a, 13.8, 3), (11, 13.8, a, 14.4, 3.5), (22, 18.2, a, 14.4, 4), seam=-1)                         # wraps the ribs to the side seam
    m += loft((2.4, 5.2, lo, 15.2, 1.6), (18, 8.4, lo, 16, 1.6))                                                 # abs
    for y in (6.6, 11.6):
        m -= slab((14.1, [(-20, y), (20, y)]), (17, [(-20, y - 1.6), (20, y - 1.6), (-20, y + 1.6), (20, y + 1.6)])) ^ box(-7.6, 7.6, 0, 20, 0, 30)
    pec = slab((a, [(1, 19), (20.1, 20), (20.1, 36), (14, TOP_Y), (1, TOP_Y)]), (9.5, [(1, 18.5), (10, 17.2), (20.1, 20), (20.1, 36), (14, TOP_Y), (1, TOP_Y)]),
               (17.4, [(6.2, 23.4), (10, 21.8), (17.2, 24), (17.2, 31.6), (13, 35), (6.2, 33.6)]))
    m += both(pec)
    m += loft((16, 4.4, lo, 16.6, 1.2), (34, 4.8, lo, 16.6, 1.2), (TOP_Y, 3.6, lo, 11.4, 1.2))                    # sternum
    m += slab((lo, [(1.75 * x, 27.2 + 1.75 * (y - 27.2)) for x, y in GEM]), (17.6, [(1.62 * x, 27.2 + 1.62 * (y - 27.2)) for x, y in GEM]), (18.4, [(1.4 * x, 27.2 + 1.4 * (y - 27.2)) for x, y in GEM]))
    return m


def back():
    b, hi = SEAM[1], -7.0
    m = loft((1.2, 10.8, -8.8, b, 3), (11, 13.8, -9.4, b, 3.5), (22, 18.2, -9.6, b, 4), seam=1)
    for y in (5.2, 9.6, 14):                                                                                     # spine plates
        m += loft((y - 1.6, 4.4, -11.4, hi, 1), (y + 1.9, 3.0, -9.5, hi, 1))
    blade = slab((b, [(1, 19), (20.1, 20), (20.1, 36), (14, TOP_Y), (1, TOP_Y)]), (-8.5, [(1, 18.5), (10, 17.2), (20.1, 20), (20.1, 36), (14, TOP_Y), (1, TOP_Y)]),
                 (-13.6, [(6, 23), (10, 21.4), (17.2, 24), (17.2, 31.6), (12.4, 36), (6, 36)]))
    m += both(blade)
    m += loft((19, 3.4, -16.6, hi, 1.4), (26, 5.2, -18.2, hi, 1.6), (36, 5.2, -17.4, hi, 1.6), (TOP_Y, 4.2, -12.6, hi, 1.4))     # pack
    pod = Manifold.hull_points(np.array([(x, y, z) for y, w, z0, z1 in ((20.4, 4.4, -18.6, -9.4), (24, 4.9, -20, -9), (33, 4.9, -20, -9), (TOP_Y, 3.2, -10.5, -9)) for x, z in
                                         ((8.6 - w + 1.5, z0), (8.6 + w - 1.5, z0), (8.6 + w, z0 + 1.5), (8.6 + w, z1), (8.6 - w, z1), (8.6 - w, z0 + 1.5))], float))
    return m + both(pod)


def along_y(m, x, y, z):
    """Stand a z-axis shape along -y, starting at y."""
    return m.rotate((90, 0, 0)).translate((x, y, z))


def build(chest, ports, shoulder_x, shoulder_y, skins=None):
    """Returns front, back, front trim, back trim, all in place, then the snap-off webs for front and back.
    skins: (front, back) outside shapes to use in place of the Hero ones; they get the same inside and no trim."""
    g = .35
    sil = lambda z0, z1: ex([(-8, -5), (8, -5), (8, 0), (16, 25.4), (16, 38), (6, 42), (-6, 42), (-16, 38), (-16, 25.4), (-8, 0)], z0, z1, g)
    def bones(z0, z1, neck0, neck1):      # the shoulder and neck stems, opened toward the side each shell slides in from
        return union([box(-17.4, 17.4, shoulder_y - 5.35, shoulder_y + 5.35, z0, z1), box(-30, 30, shoulder_y - 3.1, shoulder_y + 3.1, neck0, neck1), box(-5.4, 5.4, 34, 60, z0, z1)])
    arms = both(socket(shoulder_x, shoulder_y))
    keep = box(-60, 60, 0, TOP_Y, -60, 60)
    outside = skins or (front(), back())
    f = (outside[0] ^ keep) - chest - bones(-60, TOP + g, -60, 3.0) - arms
    k = (outside[1] ^ keep) - sil(BED - .3, 60) - bones(BED - .3, 60, BED - .3, 60) - arms
    # each plug's web runs toward the flat top, which is the bed; above the outer pair it meets the shell's own roof
    roof = lambda x: None if x == 0 else 42 + g - (abs(x) + WEB_SIDE - 6) * .4
    mid, webs = (BED + TOP) / 2, []
    for root, tip in ((TOP + g, mid + TIP_GAP / 2), (BED - .3, mid - TIP_GAP / 2)):
        made = [plug(x, y, root, tip, -1, roof(x)) for x, y in ports]
        webs.append(union(w for _, w in made))
        if root > 0: f += union(q for q, _ in made)
        else: k += union(q for q, _ in made)
    if skins:
        return f, k, Manifold(), Manifold(), webs
    # front trim on plugs, pressed in from the front
    rib = lambda x, y, z0, z1: Manifold.cylinder(z1 - z0, .3, .3, 10).translate((x, y, z0))
    gem = slab((11, GEM), (18.6, GEM), (20.2, [(.55 * x, 27.2 + .55 * (y - 27.2)) for x, y in GEM]))
    gem += union(rib(3.12 * np.cos(a), 27.2 + 3.12 * np.sin(a), 11, 17) for a in np.radians((0, 120, 240)))
    vent = ex(VENT, 11, 16.2)
    for i in range(3):
        y = 25.55 + 1.45 * i
        vent += ex([(8.3, y), (15.2, y + 1.9), (15.2, y + 2.6), (8.3, y + .7)], 16, 17.6)
    vent += rib(8.3, 27.2, 11, 16) + rib(15.2, 29.1, 11, 16)
    f = f - ex(GEM, 11, 40, PLUG_FIT) - both(ex(VENT, 11, 40, PLUG_FIT))
    # thrusters on round plugs, pressed up into the pods
    noz = Manifold.cylinder(1.2, 2.9, 2.9, 10) + Manifold.cylinder(6.4, 2.9, 4.5, 10).translate((0, 0, 1.2)) + Manifold.cylinder(1.2, 4.5, 4.5, 10).translate((0, 0, 7.6))
    noz -= Manifold.cylinder(5.6, 2.2, 3.7, 10).translate((0, 0, 3.3))
    noz += Manifold.cylinder(5.5, 2.2, 2.2, 24).translate((0, 0, -5.4)) + union(rib(2.2 * np.cos(a), 2.2 * np.sin(a), -4.8, 0) for a in np.radians((90, 210, 330)))
    k -= both(along_y(Manifold.cylinder(6, 2.2 + PLUG_FIT, 2.2 + PLUG_FIT, 24).translate((0, 0, -5.7)), 8.6, 20.4, -14.3))
    return f, k, gem + both(vent), both(along_y(noz, 8.6, 20.3, -14.3)), webs
