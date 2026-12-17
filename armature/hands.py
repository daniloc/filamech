"""Hands. Anything can be a hand: model it onto wrist_shaft(), or leave a wrist_pocket() in it and press in a
printed wrist_adapter(). Right hands are modelled: +x is the thumb side, +z the back of the hand."""
from .skeleton import PORT_D, PORT_FIT, SHAFT_FLAT, wrist_shaft
from .solids import box, hull, prism, rod, soft


def on_flat(m):
    return m ^ box(-60, 60, -80, 40, -SHAFT_FLAT, 60)


def cuff():
    return hull(soft(-5, 5, -2, -.3, -4, 5, .5), soft(-6.5, 6.5, -5, -3, -4, 7, .8))


def fist():
    h = cuff() + hull(soft(-6.4, 7, -6, -3.5, -1, 7.4), soft(-7.8, 7.8, -14.6, -10, .5, 8.4))
    for i, tip in enumerate((-16.6, -17.8, -18.2, -17.4)):     # little finger to index
        x = -5.85 + 3.9 * i
        a, b = x - 1.8, x + 1.8
        h += hull(soft(a, b, tip, -12.5, 3.5, 8.2), soft(a, b, tip - .2, -13.2, -1, 2.5))     # knuckle down to the fold
        h += hull(soft(a, b, tip + .2, -13.4, -4, 0), soft(a + .1, b - .1, -9, -6.2, -4, -.9))   # fingertip back up the palm
    h += hull(soft(5.6, 9.6, -7.5, -4, -2.5, 4.5), soft(7.4, 11, -11.5, -8, -4, 2.5)) + hull(soft(7.4, 11, -11.5, -8, -4, 2.5), soft(7.2, 10.2, -16, -13, -4, .6))
    h += prism([(-4.4, -5.6), (4.8, -5.6), (6, -8), (5.2, -12.2), (-5, -12.2), (-5.8, -8)], 6, 9.3)   # knuckle guard
    h = on_flat(h) - rod(PORT_D / 2 + PORT_FIT / 2, (-20, -10.4, 2.1), "x", 40)
    return h + wrist_shaft()


def open_hand():
    h = cuff() + hull(soft(-6.2, 6.6, -6, -3.5, -4, 5.6), soft(-7.6, 7.6, -15.5, -12, -4, 4.4))
    for x, ang, size in ((-5.8, -9, .8), (-2, -3, .95), (1.95, 2, 1), (5.8, 8, .9)):
        w, L = 1.75, 6.2 * size
        f = hull(soft(-w, w, -L, 1.5, -4, 3.4), soft(-w, w, -L - 1, -L + 1.5, -4, 3))
        f += hull(soft(-w + .1, w - .1, -2 * L + .2, -L - .8, -4, 2.6), soft(-w + .3, w - .3, -2.75 * L, -2 * L, -4, 1.6))
        h += f.rotate((0, 0, ang)).translate((x, -15, 0))
    th = hull(soft(-2, 2, -6, 2, -4, 3.4), soft(-1.8, 1.8, -8, -5, -4, 2.8)) + hull(soft(-1.8, 1.8, -9.6, -7.4, -4, 2.6), soft(-1.5, 1.5, -13, -10, -4, 1.4))
    h += th.rotate((0, 0, 38)).translate((6.2, -6.5, 0))
    h += prism([(-4.6, -5.4), (4.8, -5.4), (6, -8), (5.2, -13), (-5.2, -13), (-6, -8)], 3, 6.6)
    return on_flat(h) + wrist_shaft()


# key: (label, build)
HANDS = {"fist": ("Fist", fist), "open": ("Open hand", open_hand)}
