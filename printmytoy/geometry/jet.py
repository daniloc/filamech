"""Decorative engine cap. All section dimensions here are printed millimetres."""
import numpy as np

from armature import rings
from armature.scale import real
from armature.sets.sleek import _close_rings
from . import wrist

DEFAULT = dict(profile='round', width=27.6, bell=14.6, length=22)


def _outline(profile, angles):
    """Scale a unit radius to the flats. Round the four corners of the square."""
    if profile == 'round':
        return np.ones_like(angles)
    n = {'square': 4, 'hex': 6, 'octagon': 8}[profile]
    half = np.pi/n
    a = np.abs((angles + half) % (2*half) - half)
    if n != 4:
        return 1 / np.cos(a)
    corner = .20
    center = 1 - corner
    along = center*(np.cos(a) + np.sin(a))
    arc = along + np.sqrt(np.maximum(0, along**2 + corner**2 - 2*center**2))
    return np.where(np.tan(a) <= center, 1 / np.cos(a), arc)


def _sections(profile, width, bell, length, *, accelerator=False):
    """From the blind center out across both lips and up to the wrist.

    The section doubles back twice on its way to the seat. Both rims start
    flat on the bed. The gap between them closes with two opposing slopes.
    """
    r, b, length = width/2, bell/2, float(length)
    count = {'round': 16, 'square': 16, 'hex': 12, 'octagon': 16}[profile]
    angles = np.linspace(0, 2*np.pi, count*10, endpoint=False)
    outline = _outline(profile, angles)
    vanes = np.tile([1, .88, .36, 0, 0, 0, 0, 0, 0, .08], count)
    sections = []

    def section(h, radius, *, vane_depth=0):
        radial = real(radius * outline - vane_depth * vanes)
        y = rings.WRIST + real(h-length)
        sections.append(np.column_stack((radial*np.cos(angles), np.full(len(angles), y),
                                         radial*np.sin(angles))))

    # The inner bell rolls outward at the mouth and narrows inside the cowl.
    # A straight socket gives the plug a short gripping land. The steeper
    # taper behind it stops the insert flush and supports the blind roof.
    section(3.35, b-2.50)
    section(2.35, b-1.80)
    section(.65, b-1.80)
    section(0, b-1.38)
    section(0, b-.23)
    section(.45, b)
    section(1, b-.04)
    section(2.4, b-.73)
    section(3.3, b-1)
    inner, outer = b-1, r-2.3
    section(3.3 + .72*(outer-inner), (inner+outer)/2)
    if accelerator:
        # Four field coils joined by axial rails. Keep the mouth and plug
        # seat common, then fold the outside in three times. Use fractions
        # of pitch so the valleys deepen on a longer cap and the return
        # slope stays below 45 degrees even at rounded square corners.
        section(3.3, outer)
        section(.55, outer)
        section(0, outer+.15)
        section(0, r-.2)
        section(.55, r)
        # The face recess closes at a slope. Let its outer wall build
        # up before cutting the first deep valley on long barrels.
        lip = 4.8
        section(lip, r)
        rails = 6 if profile == 'hex' else 4
        phase = np.abs((angles*rails/(2*np.pi)+.5) % 1 - .5)
        recess = np.clip((phase-.055)/.065, 0, 1)
        pitch = (length-lip-1)/3
        for i in range(3):
            start = lip + i*pitch
            for t, depth in [(.09, .32), (.31, .32), (.76, 0), (1, 0)]:
                section(start+t*pitch, r-depth*pitch*recess)
        section(length, r-1.4)
        tip = (0, rings.WRIST + real(3.35 + 1.36*(b-2.50) - length), 0)
        return sections, tip, (0, rings.WRIST, 0)
    # Short stationary vanes grow from the inside wall after the bed lip.
    section(3.3, outer, vane_depth=1.15)
    section(2.35, r-2.24, vane_depth=1.08)
    section(1.25, r-2.12, vane_depth=.42)
    section(.5, r-2)
    section(0, r-1.72)
    section(0, r-.25)
    section(.5, r)
    section(1.2, r)
    section(1.72, r-.10)
    section(2.15, r-.52)
    # The outside follows the same continuous profile from the lip to the wrist.
    for t, scale in [(.15, .96), (.22, .94), (.32, .91), (.46, .842), (.56, .799),
                     (.64, .775), (.70, .77), (.76, .779), (.84, .821), (.87, .83),
                     (.925, .83), (.97, .799), (1, .747)]:
        section(length*t, r*scale)
    tip = (0, rings.WRIST + real(3.35 + 1.36*(b-2.50) - length), 0)
    return sections, tip, (0, rings.WRIST, 0)


def cannon(**settings):
    body = _close_rings(*_sections(**settings))
    return wrist.attach(body)


def _plug_sections(profile, width, bell, length):
    """Print the flat face down, with a tapered lead on the insertion end."""
    n = 6 if profile == 'hex' else 4
    angles = np.linspace(0, 2*np.pi, 40*n, endpoint=False)
    outline = _outline(profile, angles)
    phase = (angles + np.pi/n) % (2*np.pi/n) - np.pi/n
    # Nominal radial clearance 0.15 mm. Only the narrow crush lands have
    # interference (0.05 mm), leaving room between them for displaced plastic.
    grip = np.maximum(0, 1 - np.abs(phase)/.24)
    front = rings.WRIST - real(length)
    rows = []
    # The first layer prints a center and a 0.90 mm border. Both banks of
    # the 0.64 mm V-groove grow together over 0.45 mm, even at square corners.
    border = 1.85 + .90
    for h, inset, relief in [(0, border+.64, 0), (.45, border+.32, 0), (0, border, 0),
                             (0, 1.85, 0), (.27, 1.69, 0), (.58, 1.95, .14),
                             (.85, 1.95, .20), (2.0, 1.95, .20), (2.4, 1.95, 0),
                             (2.55, 1.95, 0), (2.80, 2.16, 0)]:
        radial = real((bell/2-inset)*outline + relief*grip)
        rows.append(np.column_stack((radial*np.cos(angles), np.full(len(angles), front+real(h)),
                                     radial*np.sin(angles))))
    return rows, (0, front, 0), (0, front+real(2.8), 0)


def plug(**settings):
    return _close_rings(*_plug_sections(**settings))


def motion(body, settings, *, insert=False, accelerator=False):
    """Displacements per mm for the editor. The section coordinates are affine
    in all three controls. Map them to the final solid after the post union,
    which can reorder and discard vertices. The lock itself never moves.
    """
    def points(**values):
        sections, tip, seat = (_plug_sections(**values) if insert else
                               _sections(**values, accelerator=accelerator))
        return np.vstack([*sections, tip, seat])

    start = points(**settings)
    shifts = np.hstack([points(**{**settings, key: settings[key]+1}) - start
                        for key in ('width', 'bell', 'length')])
    lookup = {p.tobytes(): i for i,p in enumerate(start.astype('<f4'))}
    vertices = body.to_mesh().vert_properties[:, :3].astype('<f4')
    result = np.zeros((len(vertices), 9), dtype='<f4')
    for i, vertex in enumerate(vertices):
        index = lookup.get(vertex.tobytes())
        if index is not None:
            result[i] = shifts[index]
    return result
