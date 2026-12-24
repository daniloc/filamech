"""Printed visor apertures and their mating inserts, in the helmet's XY plane."""

from manifold3d import CrossSection, JoinType, Manifold

from .joint import TOP
from .scale import real
from .shells import PLUG_FIT
from .skeleton import HEAD_BED
from .solids import box, ex, union

# Shape, width, height, vertical offset from the stock eye line, stroke.
# Dimensions in the recipe are printed tenths of a millimetre.
DEFAULT = (0, 144, 48, 0, 18)
SHAPES = ("Capsule", "X", "Cross", "T")
LIMITS = ((0, 3), (90, 192), (14, 90), (-35, 35), (12, 32))
SYMBOL_WIDTH, SYMBOL_HEIGHT = 160, 46
HALF_WINDOW = 56
BACK = 8.6


def editor_data():
    return dict(defaults=DEFAULT, names=SHAPES, limits=LIMITS, symbolWidth=SYMBOL_WIDTH,
                symbolHeight=SYMBOL_HEIGHT, halfWindow=HALF_WINDOW)


def validate(values):
    if len(values) != len(DEFAULT) or any(type(v) is not int or not lo <= v <= hi
                                          for v, (lo, hi) in zip(values, LIMITS)):
        raise ValueError("invalid visor")
    kind, width, height, offset, stroke = values
    if height + 2*abs(offset) > 2*HALF_WINDOW:
        raise ValueError("visor outside face")
    if kind and (width > SYMBOL_WIDTH or height < SYMBOL_HEIGHT or stroke*5 > height*2):
        raise ValueError("invalid visor stroke or span")


def _outline(values):
    """Return the aperture, four rib centers and the depth of the wrap at each temple."""
    kind, width, height, offset, stroke = values
    w, h, r = (real(n/20) for n in (width, height, stroke))
    y = 10 + real(offset/10)
    drop = 0
    signs = (-1, 1)
    if kind == 0:
        # Wide lenses land on two flat feet. Keep the corner radii clear
        # of the ramps leading up to the short bridge across the neck.
        drop = max(0, (w-10.8)*1.5)
        # Ease the corner radius down before the flat back starts to wrap.
        radius = min(h, w-6-drop-.4 + max(0, 10.8-w)*2)
        disc = CrossSection.circle(radius, 48)
        hole = CrossSection.batch_hull([disc.translate((i*(w-radius), j*(h-radius)))
                                        for i in signs for j in signs])
        col = hole.offset(-PLUG_FIT, JoinType.Miter) ^ CrossSection.square((.02, 60), True).translate((2.6, 0))
        _, low, _, high = col.bounds()
        ribs = [(i*2.6, v) for i in signs for v in (low, high)]
    elif kind == 1:
        disc = CrossSection.circle(r, 32)
        a, b = w-r, h-r
        def diagonal(s):
            return CrossSection.batch_hull([disc.translate((i*a, i*s*b)) for i in signs])
        hole = diagonal(1) + diagonal(-1)
        ribs = [(i*a, j*(h-PLUG_FIT)) for i in signs for j in signs]
    else:
        # A vertical stem and one horizontal bar, centered or lifted to the top.
        bar = 0 if kind == 2 else h-r
        hole = CrossSection.square((2*r, 2*h), True) + CrossSection.square((2*w, 2*r), True).translate((0, bar))
        ribs = [(i*(w+r)/2, bar+j*(r-PLUG_FIT)) for i in signs for j in signs]
    return hole.translate((0, y)), [(x, v+y) for x, v in ribs], drop


def _floor(drop):
    # Intersection with this prism cuts the same seat into the helmet and
    # insert. A straight pull along +Z releases even the widest lens.
    z = BACK-drop
    # On wrapped lenses, start each 45° ramp at the edge of the flat
    # neck vault. This adds 0.67 mm to each foot without changing the
    # temple depth or the visible outline. Cut the matching seat with it.
    half = 5
    path = [(-40, z), (-half-drop, z), (-half, BACK), (half, BACK), (half+drop, z), (40, z),
            (40, 50), (-40, 50)]
    return ex(path, -40, 40).rotate((90, 0, 0))


def push_slot(values):
    """A tool channel up the inside of the chin, in front of the neck cup.

    Its stop tracks the eye line. A blunt pin can enter from below and
    rock forward through the seat at the middle of every lens, even an X.
    Stop at the back plane so the aperture itself and its ribs stay intact.
    """
    center = 10 + real(values[3]/10)
    half = real(1)
    return box(-half, half, -2, center+real(.5), TOP+real(.5), BACK)


def fitted(mask, values, hollow):
    hole, ribs, drop = _outline(values)
    floor = _floor(drop)
    def prism(section):
        return Manifold.extrude(section, 60).translate((0, 0, HEAD_BED))
    # Keep a solid rim even on a narrow helmet. Taper it toward the back
    # so a wide visor doesn't leave a ledge all the way down to the bed.
    rim = prism(hole.offset(real(.8), JoinType.Round))
    taper = ex([(-9, HEAD_BED), (9, HEAD_BED), (28, 12), (-28, 12)], -40, 40).rotate((90, 0, 0))
    seat = (rim ^ taper) - floor.translate((0, 0, 2.85))
    shell = hollow(mask + seat)
    pocket = prism(hole) ^ floor
    insert = prism(hole.offset(-PLUG_FIT, JoinType.Miter)) ^ floor
    lens = insert ^ shell.translate((0, 0, -.75))
    pegs = union(Manifold.cylinder(2.0, .3, .3, 12).translate((x, y, BACK)) for x, y in ribs)
    return shell - pocket - push_slot(values), lens + pegs
