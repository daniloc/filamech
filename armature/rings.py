"""Arms built as a stack: rings slide up the forearm bone from the wrist, and a muzzle that twist-locks into the wrist keeps them on.

Any outside shape works. Draw it solid in the elbow's frame (ball at the origin, the arm running toward -y) and pass it
to elbow_ring(), ring(), twist_muzzle(), muzzle() or drop it on a wrist shaft of your own. Each ring can be its own color or material.
"""
from functools import lru_cache

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

from .connectors import spinner_adapter, wrist_pocket
from .parts import End, Part
from .reach import BACK_BEND, elbow_bowl
from .skeleton import FOREARM, forearm, lock_post
from .scale import real
from .solids import box, hull, rod, union

TOP_OF_STACK = 7.0                 # the elbow ring's rim
WRIST = -FOREARM                   # the bone ends here; the muzzle sits on it
STACK_END = WRIST + real(.3)       # rings stop this far short, so a muzzle on a shaft can turn
STOP = -4.3                        # the elbow ring's floor. Pushed up half a millimetre, it meets the flare of the cup
SKIRT = -21.5                      # the elbow ring reaches at least down to here, where the bone is wide enough to steady it
HOLE_X, HOLE_Z, HOLE_R = 6.5 + real(.25), 5.3 + real(.2), 1.7
RIB = real(.35)                    # crush ribs stand this far into the gap


def hole(y0, y1):
    """Cutter for the bone, rounded to match its edges so that slim rings keep their wall."""
    c = CrossSection.square((2 * (HOLE_X - HOLE_R), 2 * (HOLE_Z - HOLE_R)), True).offset(HOLE_R, JoinType.Round, 2, 32)
    return Manifold.extrude(c, y1 - y0).rotate((-90, 0, 0)).translate((0, y0, 0))


def ribs(y0, y1):
    """They bite where the bone is at its full width."""
    top = min(y1 - .6, -19.0)
    return union(rod(RIB, (k * HOLE_X, y0 + .6, z), "y", top - y0 - .6, 12) for k in (1, -1) for z in (-2.5, 2.5))


def ring(m):
    """Any ring below the elbow. It may start anywhere under SKIRT and end at STACK_END."""
    y0, y1 = m.bounding_box()[1], m.bounding_box()[4]
    assert STACK_END - .01 <= y0 and y1 <= SKIRT + .01, "a ring has to sit between SKIRT and STACK_END"
    return m - hole(y0 - 1, y1 + 1) + ribs(y0, y1)


def elbow_ring(m):
    """The first ring: wraps the elbow without blocking it, and stops the stack sliding up."""
    y0 = m.bounding_box()[1]
    assert STACK_END - .01 <= y0 <= SKIRT, "the elbow ring has to reach down to SKIRT"
    return m - elbow_bowl(STOP) - hole(y0 - 1, 0) + ribs(y0, 0)


def twist_muzzle(m):
    """A muzzle that locks into the wrist: push it on turned a quarter, then twist. Draw it with its back face at WRIST.
    Prints standing on its front, with the post pointing up."""
    return m + lock_post().translate((0, WRIST, 0))


def muzzle(m):
    """Anything that turns where the hand would, on a wrist adapter. Prints standing on the face that meets the rings."""
    return m - wrist_pocket().translate((0, WRIST, 0))


# ---------------------------------------------------------------- an example: Brick in three colors, and a drill


def block(y0, y1, half, c=1.0, r=3.0):
    """Rounded square bar along the arm with chamfered ends."""
    at = lambda h, a, b: Manifold.extrude(CrossSection.square((2 * (h - r), 2 * (h - r)), True).offset(r, JoinType.Round, 2, 48), b - a).rotate((-90, 0, 0)).translate((0, a, 0))
    return hull(at(half, y0 + c, y1 - c), at(half - c, y0, y1))


def brick_muzzle():
    low = WRIST - 20
    m = block(low, WRIST - 2, 12.4, 1.8) + block(WRIST - 3, WRIST, 10.6, .01)
    return twist_muzzle(m - block(low - 5, low + 7.5, 6.4, .01, 2))


def drill():
    """Six-sided screw with a blunt tip."""
    side = CrossSection([[(12 * np.cos(a), 12 * np.sin(a)) for a in np.radians(range(0, 360, 60))]]).offset(-1, JoinType.Miter).offset(1, JoinType.Round, 2, 24)
    screw = Manifold.extrude(side, 25, 60, 150, (.14, .14)).rotate((90, 0, 0)).translate((0, WRIST - 4, 0))
    collar = hull(rod(12.6, (0, WRIST - 3.4, 0), "y", 3.4, 96), rod(11.6, (0, WRIST - 4.4, 0), "y", 4.4, 96))
    return muzzle(collar + screw)


@lru_cache
def arms():
    """Example arms, shown in the viewer and measured by the tests."""
    stack = [Part("elbow_block", elbow_ring(block(-22, TOP_OF_STACK, 12.4)), pull=(0, -.35, 0), lay="stand"),
             Part("stripe", ring(block(-25, -22, 11.2, .01)), "bone", pull=(0, -.8, 0), lay="stand"),
             Part("front_block", ring(block(STACK_END, -25, 13)), pull=(0, -1.25, 0), lay="stand")]
    bone = Part("bone", forearm(), "bone")
    at = lambda m: m.translate((0, WRIST, 0))
    return [End("fore", "stack_brick", "Brick in three pieces", stack + [Part("muzzle", brick_muzzle(), "trim", pull=(0, -2.1, 0), lay="stand")],
                hidden=[bone], whole_arm=True, bend_back=BACK_BEND),
            End("fore", "stack_drill", "Brick with a spinning drill", stack + [Part("drill", drill(), "trim", pull=(0, -2.1, 0), lay="headfirst")],
                hidden=[bone, Part("spinner_adapter", at(spinner_adapter()), "bone", pull=(0, -1.65, 0))], whole_arm=True, bend_back=BACK_BEND)]
