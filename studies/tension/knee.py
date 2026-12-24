"""Isolated PIP knee, in printed mm. Both bones print flat in one locked layout.
The guard prints face down. Its two leaf springs flex in the bed plane.
"""
from manifold3d import Manifold

from armature.solids import both, box, chamfered, prism, rod

R = 4.
GAP = .4
Z = 2.8
CHEEK = 6.1
PAD = 5.32
PIN_Y = -24.5


def thigh():
    # Trim both poles at the 45-degree slope. A smooth bearing isolates
    # clamp friction from detent torque. Straight neck has its own bed land.
    ball = Manifold.sphere(R, 96) ^ box(-5, 5, -5, 5, -Z, Z)
    neck = box(-1.65, 1.65, 2.1, 9, -Z, 1.65)
    handle = chamfered(-3.6, 3.6, 7, 30, -Z, Z, 1.55)
    return ball + neck + handle - rod(1.8, (0, 25, -4), 'z', 8, 64)


def shin():
    # The gap between the legs ends in a round root. A continuous beam on
    # either side carries a full-height, uncut jaw. Stop short of the neck.
    right = prism([(2.65, 3.65), (2.65, -5), (3.95, -6.5),
                   (3.95, -16), (2.6, -17.35), (2.6, -20),
                   (5.65, -20), (5.65, -6.5), (CHEEK, -4.5),
                   (CHEEK, 2.4), (4.85, 3.65)], -Z, Z)
    heel = chamfered(-5.65, 5.65, -30, -17.5, -Z, Z, 1.4)
    fork = both(right) + heel
    fork -= rod(2.6, (0, -17.35, -4), 'z', 8, 80)
    fork -= rod(1.85, (0, PIN_Y, -4), 'z', 8, 64)
    return fork - Manifold.sphere(R + GAP, 96)


def guard():
    """Inner surface of the face plate sits on -Z. Pilot locates, ears clamp."""
    floor = -Z - 1.8
    face = chamfered(-8.65, 8.65, -28, -12, floor, -Z, 1.6)
    pilot = rod(1.6, (0, PIN_Y, -Z-.1), 'z', 2.9, 64)
    rail = prism([(6.4, -26.4), (8.65, -26.4), (8.65, 1.6),
                  (7.65, 2.6), (6.4, 2.6)], floor, 4.4)
    # A lead-in at the open end spreads each arm. A shallow catch then
    # settles behind the far edge. The flat land loads the jaw equator.
    section = [(PAD, floor), (7, floor), (7, 4.4), (6.52, 4.4),
               (5.16, 3.04), (PAD, 2.64)]
    shoe = prism(section, -1.05, 1.05).rotate((90, 0, 0))
    return face + pilot + both(rail + shoe)


def pieces():
    return {'thigh': thigh(), 'shin': shin(), 'guard': guard()}
