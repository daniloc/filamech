"""Plugs that hold armor to the bones' 5 mm ports, and the snap-off supports they print on.

A plug lies flat while its shell prints standing up, so it bends along its layers and doesn't snap off.
It is split into two prongs that squeeze together as it goes into its port.
Under it goes a thin web that climbs from the shell's wall at 45 degrees. The web touches only at small teeth:
twist it by the tab past the plug's tip and it comes away.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

from .scale import S, real
from .solids import box, hull, union

PLUG_R, FLAT = 2.4, 2.0                     # FLAT: the underside is cut flat this far below the middle
RIB = real(.3)                              # each prong carries a rib that stands this proud
SLOT, SLOT_FROM = real(.6), real(1.0)       # the plug is split into two prongs from this far out, so it squeezes into its port
WEB, CAP, TOOTH, AIR, WALL_AIR = real(.9), real(1.5), real(.4), real(.2), real(.4)   # web and its wider top, tooth length, gap under the plug, gap to the wall
HANDLE, GRIP = real(4.0), real(2.0)         # a tab past the plug's tip to twist the web off by


def _outline(points):
    c = CrossSection([points])
    return c if c.area() > 0 else CrossSection([points[::-1]])


def _slab(c, thick):
    return Manifold.extrude(c, thick).translate((0, 0, -thick / 2))


def plug(x, y, root, tip, up, floor=None, bed=None, handle=True):
    """Plug along z from the shell's inner wall (root) to its tip. up = 1 if the shell prints with +y up, -1 if upside down.
    floor or bed: y of the shell's own wall, or of the print bed, below the plug. Returns (plug, web)."""
    length, way = abs(tip - root), 1 if tip > root else -1
    p = Manifold.cylinder(length + .4, PLUG_R, PLUG_R, 40).translate((0, 0, -1)) + Manifold.cylinder(.6, PLUG_R, PLUG_R - .6, 40).translate((0, 0, length - .6))
    p ^= box(-9, 9, -9, 9, -1, length)
    z0 = SLOT_FROM + real(1.5)                # the ribs start where the prongs can give
    p += union(Manifold.cylinder(length - real(.6) - z0, RIB, RIB, 12).translate((k * PLUG_R, 0, z0)) for k in (1, -1))
    p = (p ^ box(-9, 9, -FLAT, 9, -2, 60)) - box(-SLOT / 2, SLOT / 2, -9, 9, SLOT_FROM, 60)
    # web outline as (distance from the wall, depth below the plug's flat)
    far, deep, e = length - real(.3), length + real(.5), real(2.0)       # e: how deep the web is at the tip, where the tab grows from
    below = floor if bed is None else bed
    low = deep if below is None else min(deep, abs(y - below) - FLAT)
    rest = AIR if floor is not None and low < deep else 0      # on the shell it stands on teeth; on the bed it just stands
    keep = CrossSection.square((80, 80 + low - rest)).translate((-10, -80))
    c = _outline([(WALL_AIR, AIR), (far, AIR), (far, AIR + e), (WALL_AIR, AIR + e + far - WALL_AIR)])
    if handle:    # rises at 45 degrees past the tip, so it prints, and ends in a taller grip
        c += _outline([(far, AIR + e), (far + HANDLE, AIR + e - HANDLE), (far + HANDLE, AIR + real(.6) - HANDLE - GRIP), (far + real(.6), AIR), (far, AIR)])
    c ^= keep
    depths = np.arange(min(low - rest, AIR + e + far - WALL_AIR) - TOOTH, AIR + real(.4), -real(2.2))
    teeth = [(-real(.3), v, WALL_AIR + real(.5), TOOTH) for v in depths]
    if rest:
        wide = min(far, WALL_AIR + far + e + AIR - (low - rest))
        teeth += [(u - real(.5), low - rest - real(.2), real(1.0), rest + real(.5)) for u in (WALL_AIR + real(.5), wide - real(.5))]
    for u, v, w, h in teeth:
        c += CrossSection.square((w, h)).translate((u, v))
    web = _slab(c, WEB)
    # under the plug the web widens to carry both prongs, and touches them only at teeth
    band = lambda v0, v1, t: _slab(CrossSection.square((far - WALL_AIR, v1 - v0)).translate((WALL_AIR, v0)), t)
    web += hull(band(AIR, AIR + real(.3), CAP), band(AIR + real(.3), AIR + real(.3) + (CAP - WEB) / 2, WEB)) ^ _slab(keep, 60)
    n = max(2, round(far * S / 2.2))
    web += union(_slab(CrossSection.square((TOOTH, AIR + real(.3))).translate((u - TOOTH / 2, -real(.2))), CAP) for u in np.linspace(WALL_AIR + real(.6), far - real(.3), n))
    web = web.transform(np.array([[0, 0, 1, 0], [0, -1, 0, -FLAT], [1, 0, 0, 0]], float))
    def place(m):
        m = m if way > 0 else m.mirror((0, 0, 1))
        return (m if up > 0 else m.mirror((0, 1, 0))).translate((x, y, root))
    return place(p), place(web)


def brim(shell, up, wide=real(4.0)):
    """One-layer rim round the foot of a tall, narrow print. It keeps the part from tipping and peels off."""
    y = shell.bounding_box()[1 if up > 0 else 4]
    flat = shell.rotate((90 if up > 0 else -90, 0, 0)).translate((0, 0, -up * y))
    foot = flat.slice(real(.1))
    rim = foot.offset(wide, JoinType.Round) - foot.offset(-.15, JoinType.Round)
    return Manifold.extrude(rim, real(.2)).translate((0, 0, up * y)).rotate((-90 if up > 0 else 90, 0, 0))
