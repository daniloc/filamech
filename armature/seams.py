"""Where the printer starts each wall loop. A column of starts is a line of butt joints, so it must not sit where a part bends.
Read from a sliced plate, because the slicer turns each part as it likes when it arranges them."""
import re
import zipfile

import numpy as np

from . import slicing
from .build import STL
from .solids import read_stl


def on_plate(name):
    """Wall-loop starts of every object on a sliced plate in out/plates, as the slicer really turned and placed it:
    a list of (stl name, rows of (layer height, x, y, is it the outer wall)) in the STL's own millimetres."""
    z = zipfile.ZipFile(slicing.PLATES / f"{name}.3mf")
    names = dict(re.findall(r'<object id="(\d+)">\s*<metadata key="name" value="([^"]*)"', z.read("Metadata/model_settings.config").decode()))
    items = []
    for i, t in re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]*)"', z.read("3D/3dmodel.model").decode()):
        m = [float(v) for v in t.split()]
        items.append((names[i], np.array([[m[0], m[3]], [m[1], m[4]]]), np.array([m[9], m[10]])))
    obj, feature, x, y, h, was = None, None, None, None, 0.0, False
    found, seen = {}, {}
    for line in z.read("Metadata/plate_1.gcode").decode().splitlines():
        if line.startswith("; start printing object"):
            obj = int(line.split(":")[1])
        elif line.startswith("; stop printing object"):
            obj = None
        elif line.startswith("; FEATURE:"):
            feature = line[10:].strip()
        elif line.startswith("; Z_HEIGHT:"):
            h = float(line.split(":")[1])
        elif line.startswith("G1 "):
            mx, my, me = (re.search(rf" {k}(-?[\d.]+)", line) for k in "XYE")
            lays = bool(me and float(me.group(1)) > 0 and (mx or my))
            wall = feature in ("Inner wall", "Outer wall")
            if lays and not was and wall and x is not None and obj:
                found.setdefault(obj, []).append((h, x, y, feature == "Outer wall"))
            x, y = float(mx.group(1)) if mx else x, float(my.group(1)) if my else y
            if lays and wall and obj:
                seen.setdefault(obj, []).append((x, y))
            was = lays
    boxes = {label: read_stl(STL / kind / label).bounding_box() for label in {i[0] for i in items} for kind in ("skeleton", "hands", "extras", "coupons") if (STL / kind / label).exists()}
    out = []
    for o in sorted(found):       # each object is the item whose outline its walls fill
        walls = np.array(seen[o])

        def miss(item):
            label, turn, at = item
            back, box = (walls - at) @ turn, boxes[label]
            return np.abs(np.concatenate([back.min(0), back.max(0)]) - (box[0], box[1], box[3], box[4])).max()
        label, turn, at = best = min(items, key=miss)
        if miss(best) > 1:
            raise SystemExit(f"{name}: can't tell which part object {o} is")
        rows = np.array(found[o])
        out.append((label, np.column_stack([rows[:, 0], (rows[:, 1:3] - at) @ turn, rows[:, 3]])))      # plate -> the STL's frame
    return out


def stack(rows, zone, within=1.0):
    """The worst column of outer-wall starts inside zone(x, y): (layers that start a wall within reach of one spot, layers in all, the spot)."""
    layers = len(set(rows[:, 0]))
    pts = rows[(rows[:, 3] > 0) & np.array([zone(x, y) for x, y in rows[:, 1:3]], bool)]
    best = (0, layers, None)
    for p in pts:
        n = len(set(pts[np.hypot(pts[:, 1] - p[1], pts[:, 2] - p[2]) < within, 0]))
        if n > best[0]:
            best = (n, layers, (round(float(p[1]), 1), round(float(p[2]), 1)))
    return best
