"""Plugs that hold armor to the bones' 5 mm ports, and the snap-off supports they print on.

A plug lies flat while its shell prints standing up, so it bends along its layers and doesn't snap off.
Under it goes a thin web that climbs from the shell's wall at 45 degrees. The web touches only at small teeth:
bend it sideways and it comes away.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

from ball_joint import box, union

PLUG_R, FLAT, RIB = 2.4, 2.0, .3      # FLAT: the underside is cut flat this far below the middle
WEB, TOOTH, AIR, WALL_AIR = .9, .6, .2, .4   # web thickness, tooth length, gap under the plug, gap to the wall


def plug(x, y, root, tip, up, floor=None, bed=None):
    """Plug along z from the shell's inner wall (root) to its tip. up = 1 if the shell prints with +y up, -1 if upside down.
    floor or bed: y of the shell's own wall, or of the print bed, below the plug. Returns (plug, web)."""
    length, way = abs(tip - root), 1 if tip > root else -1
    p = Manifold.cylinder(length + .4, PLUG_R, PLUG_R, 40).translate((0, 0, -1)) + Manifold.cylinder(.6, PLUG_R, PLUG_R - .6, 40).translate((0, 0, length - .6))
    p ^= box(-9, 9, -9, 9, -1, length)
    ribs = union(Manifold.cylinder(length - .2, RIB, RIB, 12).translate((PLUG_R * np.cos(a), PLUG_R * np.sin(a), -1)) for a in np.radians((0, 90, 180)))
    p = (p + ribs) ^ box(-9, 9, -FLAT, 9, -2, 60)
    # web outline as (distance from the wall, depth below the plug's flat)
    far, deep = length - .3, length + .5
    below = floor if bed is None else bed
    low = deep if below is None else min(deep, abs(y - below) - FLAT)
    rest = AIR if floor is not None and low < deep else 0      # on the shell it stands on teeth; on the bed it just stands
    c = CrossSection([[(WALL_AIR, AIR), (far, AIR), (far, AIR + .8), (WALL_AIR, AIR + .8 + far - WALL_AIR)]]) ^ CrossSection([[(0, 0), (60, 0), (60, low - rest), (0, low - rest)]])
    n = max(2, round(far / 2.2))
    teeth = [(u - TOOTH / 2, -.2, TOOTH, AIR + .4) for u in np.linspace(WALL_AIR + .6, far - .3, n)]
    depths = np.arange(min(low - rest, AIR + .8 + far - WALL_AIR) - TOOTH, AIR + .4, -2.2)
    teeth += [(-.3, v, WALL_AIR + .5, TOOTH) for v in depths]
    if rest:
        wide = min(far, WALL_AIR + far + .8 + AIR - (low - rest))
        teeth += [(u - .5, low - rest - .2, 1.0, rest + .5) for u in (WALL_AIR + .5, wide - .5)]
    for u, v, w, h in teeth:
        c += CrossSection.square((w, h)).translate((u, v))
    web = Manifold.extrude(c, WEB).translate((0, 0, -WEB / 2))            # (u, v, thickness)
    web = web.transform(np.array([[0, 0, 1, 0], [0, -1, 0, -FLAT], [1, 0, 0, 0]], float))
    def place(m):
        m = m if way > 0 else m.mirror((0, 0, 1))
        return (m if up > 0 else m.mirror((0, 1, 0))).translate((x, y, root))
    return place(p), place(web)


def brim(shell, up, wide=4.0):
    """One-layer rim round the foot of a tall, narrow print. It keeps the part from tipping and peels off."""
    y = shell.bounding_box()[1 if up > 0 else 4]
    flat = shell.rotate((90 if up > 0 else -90, 0, 0)).translate((0, 0, -up * y))
    foot = flat.slice(.1)
    rim = foot.offset(wide, JoinType.Round) - foot.offset(-.15, JoinType.Round)
    return Manifold.extrude(rim, .2).translate((0, 0, up * y)).rotate((-90 if up > 0 else 90, 0, 0))
