"""Adapters and cutters that turn any other print into a hand or a forearm. See docs/SYSTEM.md."""
from .joint import BED, BONE_W, TOP, cup_end
from .skeleton import SHAFT_BUMP_H, SHAFT_FLAT, SPIN_BUMP_H, up, wrist_shaft
from .solids import box, chamfered, prism, rod, union

ADAPT_W, ADAPT_LEN, ADAPT_FIT, ADAPT_RIB = 8.0, 10.0, 0.08, 0.22
TONGUE_Y0, TONGUE_LEN, TONGUE_FIT, RIDGE = 11.3, 17.0, 0.12, 0.5


def wrist_adapter(bump=SHAFT_BUMP_H):
    """Wrist shaft with a flat tongue that presses into a pocket in any other print. Ribs down its sides make it bite."""
    f = SHAFT_FLAT
    tongue = chamfered(-ADAPT_W / 2, ADAPT_W / 2, -ADAPT_LEN, 0, -f, f, .8)          # stops level with the wrist, so the print sits flush
    tongue += union(rod(ADAPT_RIB, (k * ADAPT_W / 2, 1 - ADAPT_LEN, z), "y", ADAPT_LEN - 1.5, 12) for k in (1, -1) for z in (-1.2, 1.2))
    return wrist_shaft(bump) - box(-9, 9, -9, -1, -9, 9) - box(-9, 9, -9, 0, f, 9) + tongue


def spinner_adapter():
    """The same, for something that should spin freely, such as a drill."""
    return wrist_adapter(SPIN_BUMP_H)


def wrist_pocket():
    """Cutter: subtract from any model, with the top of the model at y = 0."""
    f, g = SHAFT_FLAT + ADAPT_FIT, ADAPT_W / 2 + ADAPT_FIT
    return box(-g, g, -ADAPT_LEN - .5, 1, -f, f)


def elbow_adapter():
    """Cup for the elbow ball on a split tongue. A ridge on each leg hooks into the pocket for good."""
    h, end = BONE_W / 2, -TONGUE_Y0 - TONGUE_LEN
    a = up(cup_end(TONGUE_Y0 + 4)) + chamfered(-h, h, end, -TONGUE_Y0, BED, TOP, 1)
    y = end + 2.5
    a += prism([(-h - RIDGE, y + 1.6), (-h, y), (h, y), (h + RIDGE, y + 1.6), (h, y + 2), (-h, y + 2)], BED, TOP)
    return a - box(-.8, .8, end - 1, -TONGUE_Y0 - 3, -9, 9)


def elbow_pocket():
    """Cutter: subtract from any model whose top face is at y = -TONGUE_Y0."""
    f = TONGUE_FIT
    h, end = BONE_W / 2 + f, -TONGUE_Y0 - TONGUE_LEN
    y = end + 2.5
    c = box(-h, h, end - .5, -TONGUE_Y0 + 1, BED - f, TOP + f)
    g = h + RIDGE
    return c + prism([(-g, y + 1.8), (-h, y - .4), (h, y - .4), (g, y + 1.8), (g, y + 2), (h, y + 2.3), (-h, y + 2.3), (-g, y + 2)], BED - f, TOP + f)
