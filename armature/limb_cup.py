"""R5 split and breakaway contacts for the four paired limb bones, in printed mm."""

from math import atan, degrees

from . import joint
from .scale import S
from .solids import box, rod, union

LIMBS = ("upper_arm", "forearm", "thigh", "shin")
BED = joint.BED * S
MID = BED + 3.4
HALF_GAP = .4


def _braced_split():
    """R5. A rounded stop on each side, angled forward at the outer wall.

    At each height, intersect the two cutters to leave stock material
    behind the V. The apex is in the existing central slot. Each side
    lies tangent to a circle 0.16 mm beyond the nominal 4 mm ball radius.
    """
    reach = 14
    edge = box(-reach, reach, 0, reach, MID-HALF_GAP, MID+HALF_GAP)
    edge += rod(HALF_GAP, (-reach, 0, MID), "x", 2*reach, 48)
    edge = edge.translate((0, -(joint.R*S + .16), 0)).rotate((0, 0, degrees(atan(.5))))
    return edge ^ edge.mirror((1, 0, 0))


def socket(body):
    """Leave two permanent webs at the jaw roots and four flexible tips."""
    return body - _braced_split()


def supported(body):
    """Offset half-posts meet at a narrow shear plane in the split.

    Each foot stays on its own finger after separation. Place the contacts
    outboard of the ball so a broken foot cannot ride on the detents.
    """
    feet = []
    for x, y in [(4.60, -1.30), (4.55, 1.20)]:
        feet.extend([box(x-.42, x+.42, y-.31, y+.11, MID-.5, MID),
                     box(x-.42, x+.42, y-.11, y+.31, MID, MID+.5)])
    pads = union(feet)
    return body + pads + pads.mirror((1, 0, 0))
