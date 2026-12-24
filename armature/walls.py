"""Walls too narrow for the slicer to lay down, in printed mm, on a part as it lies on the bed.

Bambu Studio's Classic walls leave out anything narrower than one 0.42 line (measured with a tapered wall, 2026-12-22).
Arachne squeezes a line in, but a downloaded kit can be sliced either way, so shapes have to work for Classic.
A sharp corner always has a little that is too narrow. That only rounds the corner, so it counts as a wall when
the strip is long, and tall enough to leave an opening you could see.
"""
from dataclasses import dataclass, replace

import numpy as np
from manifold3d import JoinType

from .scale import S

NARROW = .44          # one line, and a little for the mesh
LAYER = .2
LONG = 2.             # mm along the wall. The slicer filled the 1.4 mm ones it was tried on
TWO_LINES = .8       # what the editor keeps to, so nobody meets the refusal
DEEP = .06            # mm of width, on average. Less is a sliver of mesh
TALL = .4             # mm up the wall, two layers
PANEL = 2.5           # mm. A strip this tall is refused even at an edge: the panel itself is too thin


class ThinWall(ValueError):
    pass


@dataclass(frozen=True)
class Strip:
    at: tuple         # x, y, z of its middle, z above the bed
    long: float
    tall: float
    hole: bool        # there is wall below and above, so this leaves an opening. If not, it is a ragged edge


def _printed(layer, width):
    """What is left of a layer once everything narrower than width is gone."""
    return layer.offset(-width/2, JoinType.Round, quality=24).offset(width/2 + .03, JoinType.Round, quality=24)


def _narrow(layer, width):
    """The walls of one layer narrower than width: (patch, length).

    The tapering edge of something solid prints, a little blunter. A wall has nothing solid along its side.
    """
    wide = _printed(layer, width)
    for patch in (layer - wide).decompose():
        length = _length(patch)
        if patch.area() > max(.05, DEEP*length):
            beside = (patch.offset(.08, JoinType.Round) ^ wide).area() / .08
            if beside < length/2:
                yield patch, length


def _length(patch):
    """Half the way round a strip is close to its length, bent or straight."""
    return sum(np.linalg.norm(np.diff(np.vstack((r, r[:1])), axis=0), axis=1).sum() for r in patch.to_polygons()) / 2


@dataclass
class _Run:
    """A narrow strip followed up through the layers, from where it first pinches to where it ends."""
    first: object     # its patch on the lowest layer, and on the highest so far
    last: object
    z0: float
    z1: float
    long: float = 0
    layers: int = 0   # how many of them are long enough to matter
    at: tuple = ()


def strips(body, width=NARROW, long=LONG, tall=TALL):
    """Every wall narrower than width, tallest first. By default, those the slicer would leave out."""
    low, top = body.bounding_box()[2::3]
    going, runs = [], []
    for z in np.arange(low + LAYER/2, top, LAYER):
        here = []
        for patch, length in _narrow(body.slice(z), width):
            near = patch.offset(.3)
            below = [r for r in going if not (r.last ^ near).is_empty()]
            run = max(below, key=lambda r: (r.layers, r.z1-r.z0), default=None)
            if run is None or any(run is r for r in here):       # new, or a strip that forked
                run = _Run(patch, patch, z, z)
                runs.append(run)
            run.last, run.z1 = patch, z
            if length >= long:
                run.layers += 1
            if length > run.long:
                x0, y0, x1, y1 = patch.bounds()
                run.long, run.at = length, ((x0+x1)/2, (y0+y1)/2, z-low)
            here.append(run)
        going = here

    def solid(patch, z):
        return low < z < top and (patch.offset(.1) ^ _printed(body.slice(z), width)).area() > patch.area()/2

    return sorted((Strip(r.at, r.long, r.layers*LAYER, solid(r.first, r.z0-LAYER) and solid(r.last, r.z1+LAYER))
                   for r in runs if r.layers*LAYER > tall-.01), key=lambda s: -s.tall)


def openings(body, width=NARROW):
    """The strips that matter: holes, and panels too thin all over. The rest are ragged edges."""
    return [s for s in strips(body, width) if s.hole or s.tall >= PANEL]


def require(name, body):
    """Refuse a print with a wall the slicer would leave open. Pass it without its snap-off supports."""
    for s in openings(body):
        raise ThinWall(f"{name} has a wall too thin to print, {s.long:.1f} mm long and {s.tall:.1f} mm tall, "
                       f"{s.at[2]:.0f} mm above the bed. Make that part of the outline larger.")


def require_part(part, hand="", *, label=None):
    """Check the permanent panel in its print orientation, without breakaway webs."""
    solid = replace(part, supports=None).print_for(hand).scale(S)
    require(label or part.name, solid)
    if part.name != "chest_front":
        return

    # A single lost layer at the shoulder can open a hole shorter than
    # the general strip thresholds. A two-line path must still join the
    # shoulders across the front after eroding half its width per side.
    bed = solid.bounding_box()[2]
    for i in range(50, 81):  # 2.5–4 mm above the bed, sampled every 0.05 mm
        height = i / 20
        section = solid.slice(bed + height).offset(-TWO_LINES / 2)
        if len(section.decompose()) != 1:
            raise ThinWall(f"Chest wall too thin beside shoulder at {height:.2f} mm above the bed")
