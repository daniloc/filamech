"""The insides of the armor: joint clearances, plugs and snap-off supports, for any outside shape.

A set draws a solid skin and passes it here. What comes back fits the skeleton, clears the joints and prints
without slicer supports. Pairs come back as Shell(solid, supports) for front and back.

Frames: x to the figure's left, y up, z forward. Torso: y = 0 at the waist joint. Hips: between the hip balls.
Thigh: the hip ball. Shin: the knee ball. Sleeve: the elbow ball. Pad: the shoulder ball, in the arm bone's own frame.
"""
from typing import NamedTuple

import numpy as np
from manifold3d import CrossSection, Manifold

from .joint import BED, BONE_W, RO, TOP, cup_end
from .plugs import brim, plug
from .reach import elbow_bowl, elbow_sweep, hip_sweep, shoulder_socket, swept
from .skeleton import (ARM_PORTS, CHEST_PORTS, CHEST_W, FOREARM, HEAD_BED, HIP_X, LEG, LEG_PORTS, NECK_STEM, 
                       SHOULDER_Y, WAIST_HALF, WEDGE_Y1, CHEST_Y1, chest_space, pelvis_outline)
from .skeleton import thigh as thigh_bone
from .scale import real
from .solids import both, box, ex, mirrored, rod, union

GAP = .15                       # each leg shell stops this far from its seam
PLUG_FIT = .12                  # gap round a pressed-in trim piece
TIP_GAP = 1.2                   # between two plugs that have to share a port
MID = (BED + TOP) / 2           # middle of a bone's thickness
TORSO_TOP = 42.4                # torso shells are cut flat here, which is the face they print on
TORSO_SEAM = (-.6, -1.0)        # where the torso's front stops and its back starts
HIPS_TOP = 10.5
THIGH_LOW = -31.0               # thigh armor stops here, clear of the knee
PAD_LOW = -21.6                 # and a shoulder pad here, clear of the elbow
JAW_ROOM, JAW_TOP = 9.6, 11.2   # inside a head the neck jaws need this half width free, up to this far above the ball


class Shell(NamedTuple):
    solid: Manifold
    supports: Manifold          # webs and brims that snap off; they belong in the STL but not in the picture


def rod_y(r, y0, y1, n=64):
    return Manifold.cylinder(y1 - y0, r, r, n).rotate((-90, 0, 0)).translate((0, y0, 0))


LIP, LIP_AIR, LIP_OVER, LIP_ROOT = real(.6), real(.15), real(1.6), real(1.2)   # the lip that hides a seam: thickness, air under it, how far it laps, how much of it is fused on


def _wider(m, d):
    return m + m.translate((d, 0, 0)) + m.translate((-d, 0, 0))


def lip(skin, shell, seam):
    """A raised lip along the sides of the front shell that laps over the edge of the back one, so the seam reads as
    one plate over another and not as a gap. skin: the set's solid shape; shell: the same, hollowed, before it is split.
    The walls are too thin to halve, so the lip stands proud. It keeps clear of the back shell all the way on."""
    z0, z1, edge = seam - LIP_OVER, seam + GAP + LIP_ROOT, seam + GAP
    slab = lambda a, b: box(-90, 90, -90, 90, a, b)
    def passing(d):      # the skin grown by d, everywhere it is while the back shell slides out of the lip
        m = _wider(skin, d) ^ slab(-90, edge)
        return union(m.translate((0, 0, -k * LIP_OVER / 4)) for k in range(5))
    near = _wider(shell, LIP_AIR + LIP + real(.4))                      # only where there is a wall to cover
    over = ((passing(LIP_AIR + LIP) - passing(LIP_AIR)) ^ slab(z0, edge)) ^ near
    root = (_wider(shell, LIP_AIR + LIP) - (skin.translate((.3, 0, 0)) ^ skin.translate((-.3, 0, 0)))) ^ slab(seam, z1)
    return over + root


def split(solid, seam):
    return solid ^ box(-60, 60, -90, 60, seam + GAP, 60), solid ^ box(-60, 60, -90, 60, -60, seam - GAP)


def torso(front, back):
    """Front and back from two skins. Both have all three plugs, whose tips meet inside the chest's ports."""
    g = .35
    sil = lambda z0, z1: ex(mirrored([(WAIST_HALF, -5), (WAIST_HALF, 0), (CHEST_W / 2, WEDGE_Y1), (CHEST_W / 2, SHOULDER_Y + 5), (6, CHEST_Y1)]), z0, z1, g)
    def bones(z0, z1, neck0, neck1):      # the shoulder and neck stems, opened toward the side each shell slides in from
        return union([box(-17.4, 17.4, SHOULDER_Y - 5.35, SHOULDER_Y + 5.35, z0, z1), box(-30, 30, SHOULDER_Y - 3.1, SHOULDER_Y + 3.1, neck0, neck1), box(-5.4, 5.4, 34, 60, z0, z1)])
    arms = both(shoulder_socket(CHEST_W / 2 + NECK_STEM, SHOULDER_Y))
    keep = box(-60, 60, 0, TORSO_TOP, -60, 60)
    f = (front ^ keep) - chest_space() - bones(-60, TOP + g, -60, 3.0) - arms
    k = (back ^ keep) - sil(BED - .3, 60) - bones(BED - .3, 60, BED - .3, 60) - arms
    # each plug's web runs toward the flat top, which is the bed; above the outer pair it meets the shell's own roof
    roof = lambda x: None if x == 0 else CHEST_Y1 + g - (abs(x) + .5 - 6) * .4
    webs = []
    for root, tip in ((TOP + g, MID + TIP_GAP / 2), (BED - .3, MID - TIP_GAP / 2)):
        made = [plug(x, y, root, tip, -1, roof(x)) for x, y in CHEST_PORTS]
        webs.append(union(w for _, w in made))
        if root > 0: f += union(q for q, _ in made)
        else: k += union(q for q, _ in made)
    return Shell(f, webs[0]), Shell(k, webs[1])


def thigh(m):
    """Front and back of the left thigh, drawn facing front. They stand on their lower ends to print."""
    # room inside: the bone, and the cup with its jaws opening front to back
    skin = m
    bowl = Manifold.extrude(CrossSection([[(-5.3, -11.6), (5.3, -11.6), (9.4, -7.5), (9.4, 30), (-9.4, 30), (-9.4, -7.5)]]), 60 + TOP + .4)     # (z, y) outline
    cuts = box(BED - .3, TOP + .3, -60, 0, -5.3, 5.3) + bowl.rotate((0, 90, 0)).mirror((0, 0, 1)).translate((-60, 0, 0)) + hip_sweep()
    m -= cuts
    f, b = split(m, 0)
    f += lip(skin, m, 0) - cuts
    (pf, wf), (pb, wb) = plug(MID, LEG_PORTS[0][1], 5.3, -4.8, 1, bed=THIGH_LOW), plug(MID, LEG_PORTS[1][1], -5.3, 4.8, 1, bed=THIGH_LOW)
    return Shell(f + pf, wf + brim(f, 1)), Shell(b + pb, wb + brim(b, 1))


def shin(m):
    """Front and back of a shin, shrouding the knee and the ankle. They stand upside down to print."""
    length = LEG
    m -= box(-5.3, 5.3, -60, 0, BED - .3, TOP + .3) + rod_y(9.6, -5, 40) + Manifold.cylinder(4.4, 5.2, 9.6, 64).rotate((-90, 0, 0)).translate((0, -9.4, 0)) + elbow_sweep().mirror((0, 0, 1))
    m -= Manifold.sphere(11.2, 64).translate((0, -length, 0)) + rod_y(10.9, -length - 20, -length)
    # behind the kneecap the wall runs on to the foot of the front plug's web, sloped so it prints
    m += Manifold.hull_points(np.array([(x, y, z) for x in (-2.4, 2.4) for y, z in ((-9.6, TOP + .3), (-5.2, TOP + .3), (-.8, 9.7), (-.8, 10.4), (-9.6, 10.4))], float))
    f, b = split(m, MID)
    # the rims taper to points round the knee's opening; cut them back to where there is enough to stand on
    f, b = f ^ box(-60, 60, -90, 5.2, -60, 60), b ^ box(-60, 60, -90, 3, -60, 60)
    (pf, wf), (pb, wb) = plug(0, LEG_PORTS[0][1], TOP + .3, BED + .2, -1), plug(0, LEG_PORTS[1][1], BED - .3, TOP - .2, -1)
    return Shell(f + pf, wf + brim(f, -1)), Shell(b + pb, wb + brim(b, -1))


def hips(m, thigh_armor):
    """Front and back of the hips. thigh_armor is everything worn on the left thigh; its whole range is kept clear."""
    leg = thigh_bone().rotate((0, 90, 0))
    room = swept(thigh_armor, range(0, 91, 5)) + swept(leg, range(0, 91, 5))
    m -= ex(pelvis_outline(), BED - .3, TOP + .3, .3)
    m -= box(-6.6, 6.6, -5.35, 5.35, BED - .3, TOP + .3) + box(-30, 30, -3.1, 3.1, BED - .3, 3)                            # hip stems and necks
    s = room.translate((HIP_X, 0, 0))
    m -= s + s.mirror((1, 0, 0))
    m -= Manifold.hull_points(np.array([(x, y, z) for x in (-6.6, 6.6) for y, z in ((-5.2, TOP + .3), (-5.2, BED - .3), (-10.6, MID))], float))       # 45 degree ceiling under the hips
    f, b = split(m, MID)
    (pf, wf), (pb, wb) = plug(0, 0, TOP + .3, MID + TIP_GAP / 2, -1), plug(0, 0, BED - .3, MID - TIP_GAP / 2, -1)
    return Shell(f + pf, wf), Shell(b + pb, wb)


def sleeve(m):
    """Forearm armor: slides up from the wrist before the hand goes in, and shrouds the elbow. Prints on its wrist end."""
    end = -FOREARM + .3
    m = m - (elbow_bowl(-9) + box(-6.7, 6.7, -60, 0, -5.5, 5.5))
    return m + union(rod(.35, (k * 6.7, end + 2, z), "y", 12, 12) for k in (1, -1) for z in (-3, 3))     # crush ribs grip the bone


def pad_room():
    """Cutter for a shoulder pad that slides on from outside: the arm bone, and its cup with the jaws open."""
    slot = lambda y0, y1, half: box(-half, half, y0, y1, -60, TOP + .2)
    return slot(-60, 60, BONE_W / 2 + .3) + slot(-12, 30, RO + .5)


def pad(m):
    """Shoulder pad with a full-depth plug. Stands on its lower end to print."""
    p, web = plug(0, ARM_PORTS[0][1], TOP + .2, -4.6, 1, bed=PAD_LOW)
    return Shell(m - pad_room() + p, web)


def neck_socket():
    """Neck cup opening down, ball at the origin. A nape plate, split down the middle, rides on the two
    jaws: it hides the ball from behind and opens with them. It stops the head tipping back past about 30 degrees."""
    c = cup_end(17, floor=HEAD_BED, slim=2.0, back=False).rotate((0, 0, -90))
    for k in (1, -1):
        edge = lambda y, z: [(k * x, yy, z) for x, yy in ((.5, y), (6, y), (7.5, y + 1.6), (7.5, 3.4), (6.5, 4.5), (.5, 4.5))]
        c += Manifold.hull_points(np.array(edge(-5.6, HEAD_BED) + edge(-3.4, -6.4), float))
    return c
