"""Where the printer starts each wall loop. A column of starts is a line of butt joints, so it must not sit where a part bends most."""
import re
import zipfile

import numpy as np

from . import slicing
from .build import STL
from .solids import read_stl


def starts(part, **plate):
    """Slice one part alone and return its wall-loop starts as rows of (layer height, x, y), in the STL's own millimetres."""
    slicing.cut("_seams", {"filament": "pla", "parts": [part], **plate})
    made = slicing.PLATES / "_seams.3mf"
    z = zipfile.ZipFile(made)
    lines = z.read(next(n for n in z.namelist() if n.endswith(".gcode"))).decode().splitlines()
    made.unlink()
    out, walls, feature, x, y, h, was = [], [], None, None, None, 0.0, False
    for line in lines:
        if line.startswith("; FEATURE:"):
            feature = line[10:].strip()
        elif line.startswith("; Z_HEIGHT:"):
            h = float(line.split(":")[1])
        elif line.startswith("G1 "):
            mx, my, me = (re.search(rf" {k}(-?[\d.]+)", line) for k in "XYE")
            lays = bool(me and float(me.group(1)) > 0 and (mx or my))
            wall = feature in ("Inner wall", "Outer wall")
            if lays and not was and wall and x is not None:
                out.append((h, x, y))
            x, y = float(mx.group(1)) if mx else x, float(my.group(1)) if my else y
            if lays and wall:
                walls.append((x, y))
            was = lays
    box, walls = read_stl(STL / f"{part}.stl").bounding_box(), np.array(walls)
    shift = (walls.min(0) + walls.max(0)) / 2 - ((box[0] + box[3]) / 2, (box[1] + box[4]) / 2)      # a part alone is printed unturned
    return np.array([(h, x - shift[0], y - shift[1]) for h, x, y in out])


def near(found, x, y, within):
    """(layers with a start within reach of a point, layers in all)."""
    d = np.hypot(found[:, 1] - x, found[:, 2] - y)
    return len(set(found[d < within, 0])), len(set(found[:, 0]))
