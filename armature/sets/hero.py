"""Hero: faceted armor with press-in trim for a second color."""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

from .. import shells
from ..connectors import TONGUE_Y0, elbow_adapter, elbow_pocket
from ..joint import TOP, cup_end
from ..parts import ArmorSet, End, Part
from ..reach import BACK_BEND, elbow_bowl
from ..shells import HIPS_TOP, PLUG_FIT, TORSO_SEAM, TORSO_TOP, Shell
from ..skeleton import ANKLE_H, ARM_PORTS, FOOT_BED, FOREARM, LEG, PEG_D, up
from ..solids import both, box, chamfered, ex, facet, loft, rod, union
from . import hero_head

# ---------------------------------------------------------------- torso


def even_loft(*sections, seam=0):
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


GEM = [(3.6 * np.cos(a), 27.2 + 3.6 * np.sin(a)) for a in np.radians(range(30, 390, 60))]
VENT = [(8.3, 25.0), (15.2, 26.9), (15.2, 31.3), (8.3, 29.4)]


def chest_front():
    a, lo = TORSO_SEAM[0], 9.0
    m = even_loft((1.2, 10.8, a, 13.8, 3), (11, 13.8, a, 14.4, 3.5), (22, 18.2, a, 14.4, 4), seam=-1)                         # wraps the ribs to the side seam
    m += even_loft((2.4, 5.2, lo, 15.2, 1.6), (18, 8.4, lo, 16, 1.6))                                                 # abs
    for y in (6.6, 11.6):
        m -= slab((14.1, [(-20, y), (20, y)]), (17, [(-20, y - 1.6), (20, y - 1.6), (-20, y + 1.6), (20, y + 1.6)])) ^ box(-7.6, 7.6, 0, 20, 0, 30)
    pec = slab((a, [(0, 19), (20.1, 20), (20.1, 36), (14, TORSO_TOP), (0, TORSO_TOP)]), (9.5, [(0, 18.5), (10, 17.2), (20.1, 20), (20.1, 36), (14, TORSO_TOP), (0, TORSO_TOP)]),
               (17.4, [(6.2, 23.4), (10, 21.8), (17.2, 24), (17.2, 31.6), (13, 35), (6.2, 33.6)]))
    m += both(pec)
    m += even_loft((16, 4.4, lo, 16.6, 1.2), (34, 4.8, lo, 16.6, 1.2), (TORSO_TOP, 3.6, lo, 11.4, 1.2))                    # sternum
    m += slab((lo, [(1.75 * x, 27.2 + 1.75 * (y - 27.2)) for x, y in GEM]), (17.6, [(1.62 * x, 27.2 + 1.62 * (y - 27.2)) for x, y in GEM]), (18.4, [(1.4 * x, 27.2 + 1.4 * (y - 27.2)) for x, y in GEM]))
    return m


def chest_back():
    b, hi = TORSO_SEAM[1], -7.0
    m = even_loft((1.2, 10.8, -8.8, b, 3), (11, 13.8, -9.4, b, 3.5), (22, 18.2, -9.6, b, 4), seam=1)
    for y in (5.2, 9.6, 14):                                                                                     # spine plates
        m += even_loft((y - 1.6, 4.4, -11.4, hi, 1), (y + 1.9, 3.0, -9.5, hi, 1))
    blade = slab((b, [(0, 19), (20.1, 20), (20.1, 36), (14, TORSO_TOP), (0, TORSO_TOP)]), (-8.5, [(0, 18.5), (10, 17.2), (20.1, 20), (20.1, 36), (14, TORSO_TOP), (0, TORSO_TOP)]),
                 (-13.6, [(6, 23), (10, 21.4), (17.2, 24), (17.2, 31.6), (12.4, 36), (6, 36)]))
    m += both(blade)
    m += even_loft((19, 3.4, -16.6, hi, 1.4), (26, 5.2, -18.2, hi, 1.6), (36, 5.2, -17.4, hi, 1.6), (TORSO_TOP, 4.2, -12.6, hi, 1.4))     # pack
    pod = Manifold.hull_points(np.array([(x, y, z) for y, w, z0, z1 in ((20.4, 4.4, -18.6, -9.4), (24, 4.9, -20, -9), (33, 4.9, -20, -9), (TORSO_TOP, 3.2, -10.5, -9)) for x, z in
                                         ((8.6 - w + 1.5, z0), (8.6 + w - 1.5, z0), (8.6 + w, z0 + 1.5), (8.6 + w, z1), (8.6 - w, z1), (8.6 - w, z0 + 1.5))], float))
    return m + both(pod)


def along_y(m, x, y, z):
    """Stand a z-axis shape along -y, starting at y."""
    return m.rotate((90, 0, 0)).translate((x, y, z))


def torso():
    """Front and back shells, then the gem and vents, then the thrusters."""
    front, back = shells.torso(chest_front(), chest_back())
    # front trim on plugs, pressed in from the front
    rib = lambda x, y, z0, z1: Manifold.cylinder(z1 - z0, .3, .3, 10).translate((x, y, z0))
    gem = slab((11, GEM), (18.6, GEM), (20.2, [(.55 * x, 27.2 + .55 * (y - 27.2)) for x, y in GEM]))
    gem += union(rib(3.12 * np.cos(a), 27.2 + 3.12 * np.sin(a), 11, 17) for a in np.radians((0, 120, 240)))
    vent = ex(VENT, 11, 16.2)
    for i in range(3):
        y = 25.55 + 1.45 * i
        vent += ex([(8.3, y), (15.2, y + 1.9), (15.2, y + 2.6), (8.3, y + .7)], 16, 17.6)
    vent += rib(8.3, 27.2, 11, 16) + rib(15.2, 29.1, 11, 16)
    front = Shell(front.solid - ex(GEM, 11, 40, PLUG_FIT) - both(ex(VENT, 11, 40, PLUG_FIT)), front.supports)
    # thrusters on round plugs, pressed up into the pods
    noz = Manifold.cylinder(1.2, 2.9, 2.9, 10) + Manifold.cylinder(6.4, 2.9, 4.5, 10).translate((0, 0, 1.2)) + Manifold.cylinder(1.2, 4.5, 4.5, 10).translate((0, 0, 7.6))
    noz -= Manifold.cylinder(5.6, 2.2, 3.7, 10).translate((0, 0, 3.3))
    noz += Manifold.cylinder(5.5, 2.2, 2.2, 24).translate((0, 0, -5.4)) + union(rib(2.2 * np.cos(a), 2.2 * np.sin(a), -4.8, 0) for a in np.radians((90, 210, 330)))
    back = Shell(back.solid - both(along_y(Manifold.cylinder(6, 2.2 + PLUG_FIT, 2.2 + PLUG_FIT, 24).translate((0, 0, -5.7)), 8.6, 20.4, -14.3)), back.supports)
    return front, back, gem + both(vent), both(along_y(noz, 8.6, 20.3, -14.3))


# ---------------------------------------------------------------- hips and legs


def insert(pts, floor, top):
    """Trim plug pressed in from the front, with ribs at the middle of two sides. Returns (plug, slot)."""
    plug = ex(pts, floor, top - .8) + Manifold.hull_points(np.array([(x, y, top - .8) for x, y in pts] + [(.8 * x + .2 * np.mean([p[0] for p in pts]), .86 * y + .14 * np.mean([p[1] for p in pts]), top) for x, y in pts], float))
    for i in (0, len(pts) // 2):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
        plug += Manifold.cylinder(top - 1.6 - floor, .3, .3, 10).translate(((x0 + x1) / 2, (y0 + y1) / 2, floor))
    return plug, ex(pts, floor, 60, PLUG_FIT)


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


def pelvis_skin(top):
    m = loft((top, -10, 10, -9.6, 9.6, 2.6), (3, -9.6, 9.6, -10.8, 11, 3), (-7, -6, 6, -8.6, 9.8, 2.6), (-9.4, -4, 4, -6.5, 8, 2))
    m += loft((top, -6.4, 6.4, 5, 11.6, 1.6), (1, -5.6, 5.6, 5, 13.2, 1.8), (-12.5, -2.6, 2.6, 4, 9.6, 1.2))                  # front plate
    m += loft((top, -7, 7, -11.4, -5, 1.8), (2, -6.4, 6.4, -13, -5, 1.8), (-10.5, -3.4, 3.4, -9.4, -4, 1.4))                  # back plate
    for y in (6.2, 2.6):
        m -= box(-4.6, 4.6, y - .5, y + .5, -20, -11.6)
    trim, slot = insert([(-2.9, 7.6), (2.9, 7.6), (3.6, 2.6), (0, -4.4), (-3.6, 2.6)], 8.4, 14)
    m -= slot
    m ^= box(-60, 60, -60, 8.2, -60, 60) + box(-7.2, 7.2, 8.2, 60, -60, 60)      # no slivers beside the hip sockets, where it stands on the bed
    return m, trim


# ---------------------------------------------------------------- arms


def pauldron():
    """Stand-in: it shows the size of a shoulder pad but has no printable plug yet."""
    top = loft((5.6, -8.6, 8.6, -4.2, 8, 2.6), (-2, -13, 13, -4.6, 14.6, 5), (-14, -11.5, 11.5, -4.6, 13.5, 4))
    m = top + loft((-11, -9, 9, -7, 9, 3), (-22, -8, 8, -7, 8, 2.5)) - shells.pad_room()
    m += union(rod(PEG_D / 2, (x, y, TOP - 6), "z", 6.6) for x, y in ARM_PORTS)
    return m, loft((-6, -9, 9, 12, 16.4, 1.5), (-10, -9.6, 9.6, 12, 16, 1.5))


def gauntlet():
    end = -FOREARM + .3
    m = loft((7, -11, 11, -11, 11, 5), (5, -11.8, 11.8, -11.8, 11.8, 5), (-9, -12.2, 12.2, -12.2, 12.2, 5), (-23, -13.4, 13.4, -12.4, 13.4, 5))
    m += loft((-23, -13.4, 13.4, -12.4, 13.4, 5), (end, -10.6, 10.6, -9.6, 10.6, 4))
    band = loft((-27, -13.6, 13.6, -12.4, 13.6, 5), (-30.5, -12.8, 12.8, -11.6, 12.8, 4.8)) - box(-6.7, 6.7, -60, 0, -5.5, 5.5)
    return shells.sleeve(m), band


def buster():
    """Arm cannon: the whole forearm, with a shroud round the elbow. Prints standing on its muzzle, with a pocket for the elbow adapter."""
    prof = [(0, 7), (10.9, 7), (11.6, 6), (12.2, -8), (11.4, -9.4), (11.4, -11), (13, -13), (13.6, -28), (13.6, -38), (11.4, -40.2), (11.4, -43),
            (14.2, -46), (14.2, -52), (12.6, -54), (8, -54), (8, -44), (0, -36)]
    b = Manifold.revolve(CrossSection([prof[::-1]]), 72).rotate((-90, 0, 0))
    b = b if b.bounding_box()[4] < 10 else b.rotate((180, 0, 0))
    for i in range(6):
        b -= chamfered(-1.5, 1.5, -36, -24, 12.4, 16, 1).rotate((0, 60 * i + 30, 0))
    return b - elbow_pocket() - elbow_bowl(-TONGUE_Y0)


# ---------------------------------------------------------------- feet


def boot():
    """Right boot and its trim, flat side inward. The ankle guards stand clear of the jaws in front and behind."""
    h, b = -ANKLE_H, FOOT_BED
    f = facet([(-14, h), (25, h), (25.6, h + 3.4), (-14.6, h + 3.4)], b, 12, .8, 1.5)
    f += facet([(-14, h + 1), (-13, -11.5), (10, -11.5), (22, -15), (24.5, h + 1)], b, 11, .8, 3)
    f += facet([(9.9, -18), (9.9, -4.2), (12.8, -4.2), (21.5, -14.6), (21.5, -18)], b, 8, .8, 2.4)
    f += facet([(-9.9, -18), (-14.2, -18), (-15, -9.5), (-13, -4.2), (-9.9, -4.2)], b, 8, .8, 2.4)
    trim = facet([(15, h - .01), (27.4, h - .01), (27.4, h + 4.4), (19, h + 7.4), (15, h + 7.4)], b, 12.4, .8, 2.6)
    return f + up(cup_end(16, floor=b, slim=2.0)), trim - f


# ---------------------------------------------------------------- the set


def build():
    front, back, gems, thrusters = torso()
    skin, thigh_trim = thigh_skin()
    thigh_f, thigh_b = shells.thigh(skin)
    skin, shin_trim = shin_skin(LEG)
    shin_f, shin_b = shells.shin(skin)
    skin, hip_trim = pelvis_skin(HIPS_TOP)
    hip_f, hip_b = shells.hips(skin, thigh_f.solid + thigh_b.solid + thigh_trim)
    pad, pad_trim = pauldron()
    sleeve, band = gauntlet()
    foot, toe = boot()
    helmet, face, eyes, crest = hero_head.hero()
    return ArmorSet("hero", "Hero", worn={
        "chest": [Part("chest_front", front.solid, pull=(0, 0, 1), lay="headfirst", supports=front.supports),
                  Part("chest_gem_and_vents", gems, "trim", pull=(0, 0, 1.5))],
        "chest_back": [Part("chest_back", back.solid, pull=(0, 0, -1), lay="headfirst", supports=back.supports),
                       Part("chest_thrusters", thrusters, "trim", pull=(0, -.5, -1), lay="stand")],
        "pelvis": [Part("pelvis_front", hip_f.solid, pull=(0, 0, .8), lay="headfirst", supports=hip_f.supports),
                   Part("pelvis_back", hip_b.solid, pull=(0, 0, -.8), lay="headfirst", supports=hip_b.supports),
                   Part("pelvis_trim", hip_trim, "trim", pull=(0, 0, 1.25))],
        "thigh": [Part("thigh_front", thigh_f.solid, pull=(0, 0, .8), lay="stand", supports=thigh_f.supports, side="left"),
                  Part("thigh_back", thigh_b.solid, pull=(0, 0, -.8), lay="stand", supports=thigh_b.supports, side="left"),
                  Part("thigh_trim", thigh_trim, "trim", pull=(0, 0, 1.25), side="left")],
        "shin": [Part("shin_front", shin_f.solid, pull=(0, 0, .8), lay="headfirst", supports=shin_f.supports),
                 Part("shin_back", shin_b.solid, pull=(0, 0, -.8), lay="headfirst", supports=shin_b.supports),
                 Part("shin_trim", shin_trim, "trim", pull=(0, 0, 1.25))],
        "upper_arm": [Part("pauldron", pad, pull=(0, 0, 1), overlay=("trim", pad_trim), printable=False)],
        "forearm": [Part("gauntlet", sleeve, pull=(0, -1.6, 0), lay="stand", overlay=("trim", band))],
    }, ends=[
        End("head", "hero", "Hero", [Part("head_helmet", helmet), Part("head_face", face, "face", pull=(0, 0, 1.1)),
                                     Part("head_eyes", eyes, "trim", pull=(0, 0, .55)), Part("head_crest", crest, "trim", pull=(0, .35, .8))], nod=(-25, 25)),
        End("foot", "boot", "Boot", [Part("boot", foot + toe, side="right", overlay=("trim", toe))]),
        End("fore", "buster", "Buster", [Part("buster", buster(), pull=(0, -1.4, 0), lay="stand")],
            hidden=[Part("elbow_adapter", elbow_adapter(), "bone")], whole_arm=True, bend_back=BACK_BEND),
    ])
