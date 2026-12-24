"""Poses a figure in one armor set and measures what touches what, as overlap volumes in mm3.

Zero means clear. Ribs, and the ball's own squeeze in its cup, overlap on purpose; tests allow for them by name.
"""
from functools import cached_property, lru_cache

import numpy as np
from manifold3d import JoinType

from . import joint, reach
from . import skeleton as K
from .solids import box, union


def overlap(a, b):
    return (a ^ b).volume()


@lru_cache
def bone(name):
    return K.BONES[name][1]()


@lru_cache
def squeeze():
    """Most a ball overlaps its cup when nothing else touches: the squeeze, with every bump riding out of its dimple."""
    return overlap(joint.ball_end(20, texture=False), joint.cup_end(14))


def tilt_limit(swing):
    """How far a bare joint tilts sideways at this swing, in degrees."""
    return max(0.0, float(np.interp(abs(swing), range(0, 101, 10), reach.side_limits())))


def beyond_ball(m, length):
    """A bone with a ball at (0, -length), moved so that ball is at the origin, without the ball itself."""
    return m.translate((0, length, 0)) ^ box(-60, 60, 6.3, 90, -60, 60)


class Figure:
    """One armor set on the skeleton. Solids are in the frames shells.py describes: facing front, left side."""

    def __init__(self, armor):
        self.armor = armor

    @cached_property
    def torso(self):
        return self.armor.on("chest") + self.armor.on("chest_back")

    @cached_property
    def thigh(self):
        return self.armor.on("thigh").rotate((0, 90, 0))

    @cached_property
    def thigh_bone(self):
        return bone("thigh").rotate((0, 90, 0))

    @cached_property
    def hips(self):
        return self.armor.on("pelvis")

    @cached_property
    def shin(self):
        return self.armor.on("shin")

    def torso_over_hips(self, turn=0):
        """The torso's armor in the hips' frame, with the waist turned."""
        return self.torso.translate((0, 0, -K.BORE_Z)).rotate((0, turn, 0)).translate((0, K.WAIST_Y, K.POST_Z))

    # each returns the worst overlap for a pose, in degrees

    def arm(self, raised, forward, padded):
        arm = self.armor.on("upper_arm") if padded else bone("upper_arm")
        at = (K.CHEST_W / 2 + K.NECK_STEM, K.SHOULDER_Y, 0)
        return overlap(arm.rotate((0, 90, 0)).rotate((0, 0, raised)).rotate((-forward, 0, 0)).translate(at), self.torso)

    def leg(self, out, kicked):
        """(against the hips, against the torso)"""
        leg = self.thigh.rotate((0, 0, out)).rotate((-kicked, 0, 0)).translate((K.HIP_X, 0, 0))
        return overlap(leg, self.hips), overlap(leg, self.torso_over_hips())

    def knee(self, bend, twist):
        leg = beyond_ball(self.thigh + self.thigh_bone, K.LEG)
        return overlap(leg.rotate((0, twist, 0)).rotate((-bend, 0, 0)), self.shin)

    def ankle(self, foot, pitch, roll):
        shin = (self.shin + bone("shin")).translate((0, K.LEG, 0)) - box(-60, 60, -60, 6.3, -60, 60) + self.shin.translate((0, K.LEG, 0))
        return overlap(shin.rotate((pitch, 0, 0)).rotate((0, 0, roll)), foot.solid().rotate((0, -90, 0)))

    def elbow(self, forearm, bend, twist, tilt, padded):
        arm = bone("upper_arm") + self.armor.on("upper_arm") if padded else bone("upper_arm")
        return overlap(beyond_ball(arm, K.UPPER_ARM).rotate((0, twist, 0)).rotate((0, 0, tilt)).rotate((bend, 0, 0)), forearm)

    def head(self, head, nod=0, tilt=0, turn=0):
        body = self.torso + (bone("chest") ^ box(-60, 60, -10, K.CHEST_Y1, -60, 60))
        return overlap(head.solid().rotate((0, turn, 0)).rotate((0, 0, tilt)).rotate((nod, 0, 0)).translate((0, K.NECK_Y, 0)), body)


def tip_gaps(front, back, ports):
    """Distance between front and back plugs, for every port that both of them use."""
    out = []
    for x, y in ports:
        hole = box(x - 2.6, x + 2.6, y - 2.6, y + 2.6, joint.BED + .8, joint.TOP - .6)
        f, b = front ^ hole, back ^ hole
        if not f.is_empty() and not b.is_empty():
            out.append(f.min_gap(b, 20))
    return out


def printability(m, layer=0.2):
    """(how many separate pieces don't touch the bed, heights where something starts in mid-air)"""
    low = m.bounding_box()[2]
    floating = sum(p.bounding_box()[2] > low + .01 for p in m.decompose())
    z, top = low + layer / 2, m.bounding_box()[5]
    below, islands = m.slice(z), []
    while z + layer < top:
        z += layer
        here = m.slice(z)
        supported = here
        for piece in here.decompose():
            if (piece ^ below).area() >= 1e-4:
                continue
            # A floating sliver may be too small for a line now and widen
            # into an island later. Never credit it as a base for the next slice.
            if piece.area() <= .05 or piece.offset(-.2, JoinType.Round).is_empty():
                supported = supported - piece
            else:
                islands.append(round(z - low, 1))
        below = supported
    return floating, islands
