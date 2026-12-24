"""R4 left leg. Printed mm, knee at origin, +Z forward, +Y up.
Print the thigh flat, then roll it +90 degrees about the straight leg
before fitting the hip or armor. Production connectors stay unmodified.
"""
from functools import lru_cache
from math import sqrt
from manifold3d import Manifold
from armature import catalog, joint, skeleton as K
from armature.scale import S
from armature.solids import both, box, chamfered, ex, hull, prism, rod, union
from studies.maintenance import plate

L = K.LEG*S
LO, HI = joint.BED*S, joint.TOP*S
AXLE = -19.65
R = 4.
TRACK = 2.55
X = sqrt(R**2-TRACK**2)/R
Y = TRACK/R
CHEEK, PAD = 6.1, 5.32


def track(radius, distance):
    return union(Manifold.sphere(radius, 36).translate((X*distance, s*Y*distance, 0))
                 for s in (-1, 1))


@lru_cache(None)
def thigh(supports=False):
    # Two lines of pits around the working hinge axis. In the print
    # position four more pits face the jaw bumps to keep them separate.
    pair = both(track(1.18, 4.77))
    # Roll the pits around the print Z axis, which becomes X in wear.
    seated = pair.rotate((0, -90, 0))
    pits = union(seated.rotate((0, 0, d)) for d in range(0, 180, 45)) + both(track(1.30,4.77))
    # Carry the lower hemisphere to the bed on a 45 degree tangent.
    r = R/sqrt(2)
    land = Manifold.cylinder(-LO-r, 2*r+LO, r, 96).translate((0,0,LO))
    ball = (Manifold.sphere(R, 96) + land - pits) ^ box(-6,6,-6,6,LO,-LO)
    stock = catalog.bone('thigh', supports=supports).scale(S).translate((0,L,0))
    stem = stock ^ box(-12,12,3.65,40,-8,8)
    return ball + stem + box(-1.54,1.54,2.75,4.1,-1.54,1.54)


def bore():
    # Low, chamfered cross-pin channel. Roof is one short bridge.
    return ex([(-1.72,-.45),(-.72,-1.45),(.72,-1.45),(1.72,-.45),
               (1.72,.45),(.72,1.45),(-.72,1.45),(-1.72,.45)],-15,15).transform(
                   ((0,0,1,0),(1,0,0,AXLE),(0,1,0,0)))


@lru_cache(None)
def shin():
    # The two jaws are linked only at the rounded root above the pin.
    jaw = ex([(2.63,3.52),(2.63,-4.9),(3.95,-6.4),(3.95,-13.3),
              (2.45,-14.8),(2.45,-19),(5.65,-19),(5.65,-6.5),
              (CHEEK,-4.5),(CHEEK,2.35),(4.93,3.52)], LO, HI)
    yoke = chamfered(-5.65,5.65,-22.6,-14.95,LO,HI,1.1)
    fork = both(jaw) + yoke - rod(2.45,(0,-14.8,-5),'z',10,64)
    cavity = Manifold.sphere(4.4,96) + rod(3.16,(0,0,-5),'z',10,96)
    bumps = track(.76,4.53).translate((.43,0,0))
    ankle = catalog.bone('shin').scale(S) ^ box(-8,8,-40,-21.6,-5,5)
    return (fork - cavity + both(bumps) + ankle) - bore()


@lru_cache(None)
def kit():
    return next(iter(plate.sets()))[1]


def thigh_shells():
    return [p.solid.scale(S).translate((0,L,0)) for p in kit().worn['thigh']]


def boot():
    return kit().end('foot').solid().scale(S).mirror((0,0,1)).rotate((0,-90,0)).translate((0,-L,0))


@lru_cache(None)
def pin():
    """Through key. Flat print, two long tines squeeze in Y. Press from outside."""
    # Widths below are half widths. A diamond shoulder fits the peaked bore.
    bar = ex([(-1.33,-.36),(-.87,-.82),(.87,-.82),(1.33,-.36),
              (1.33,.36),(.87,.82),(-.87,.82),(-1.33,.36)],-9.8,9.1).transform(
                  ((0,0,1,0),(1,0,0,0),(0,1,0,0)))
    head = chamfered(8.77,10.47,-2.5,2.5,-.82,1.15,.45)
    catch = ex([(-10.18,.45),(-10.18,1.02),(-9.2,1.98),
                (-8.88,1.98),(-8.78,1.33),(-7.95,.5)],-.82,.48)
    # Keep the bottom edge within the chamfered slot when compressed.
    catch ^= ex([(0,-.82),(1.53,-.82),(1.98,-.37),(1.98,.48),(0,.48)],
                -11,-7).transform(((0,0,1,0),(1,0,0,0),(0,1,0,0)))
    slit = box(-12,1,-.43,.43,-2,2) + rod(.43,(1,0,-2),'z',4)
    return (bar + head + catch + catch.mirror((0,1,0)) - slit).translate((0,AXLE,0))


@lru_cache(None)
def guard():
    """Front down on bed. Split greave with a floating central knee shield.
    Only the pads can touch the jaws. The cross pin anchors the solid heel.
    """
    face = 6.8
    # Toe of the shell has flared sides and a cropped arch over the boot.
    plate_face = chamfered(-8.5,8.5,-23.4,-12.8,HI,face,1.8)
    tongue = prism([(-5.05,-14),(5.05,-14),(5.05,-1.4),(3.55,.1),
                    (-3.55,.1),(-5.05,-1.4)],4.78,face)
    apron = chamfered(-6.6,6.6,-26,-19,5.1,face,1.6)
    side = prism([(6.4,-22.4),(7.4,-22.4),(8.5,-21.3),(8.5,1.1),
                  (7.1,2.5),(6.4,2.5)],-4.9,face)
    # Seat the clamp body on the outside of the heel. Leave the spring
    # arms independent from the projecting knee shield.
    stop = box(5.94,7,-21.8,-15.6,-3.95,HI+.5)
    # Flat squeezing lands, a shallow return and a lead-in for pressing on.
    shoe = ex([(PAD,face),(7,face),(7,-4.9),(6.45,-4.9),(5.2,-3.65),
               (PAD,-3.32)],-1.05,1.05).rotate((90,0,0))
    shell = plate_face + tongue + apron + both(side + stop + shoe)
    # Service hatch and vents open to the plate. Tapered bottoms avoid
    # roofing wide blind pockets on the first few layers.
    def groove(x,y,w):
        return hull(box(x-w,x+w,y-.52,y+.52,face,face+.2),
                    box(x-w+.44,x+w-.44,y-.08,y+.08,face-.44,face))
    for y in (-21.4,-19.5,-17.6):
        shell -= groove(0,y,3.8)
    shell -= groove(0,-4,2.7)
    return shell - bore()
