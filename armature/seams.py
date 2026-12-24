"""Where the printer starts each wall loop. A column of starts is a line of butt joints, so it must not sit where a part bends.
Read from a sliced plate, because the slicer turns each part as it likes when it arranges them."""
import re
import zipfile
from xml.etree import ElementTree as ET

import numpy as np

from . import slicing


def _starts(lines):
    """Bambu relative extrusion, absolute XY. Speed-only lines don't end a path."""
    obj, feature, x, y, h, extruding = None, None, None, None, 0., False
    found = {}
    for line in lines:
        if line.startswith("; start printing object"):
            obj = int(line.split(":")[1])
            feature, extruding = None, False
        elif line.startswith("; stop printing object"):
            obj, extruding = None, False
        elif line.startswith("; FEATURE:"):
            feature = line[10:].strip()
        elif line.startswith("; Z_HEIGHT:"):
            h = float(line.split(":")[1])
        elif line.startswith(("G0 ", "G1 ", "G2 ", "G3 ")):
            move = dict(re.findall(r" ([XYEZ])(-?[.\d]+)", line.partition(";")[0]))
            if not move:
                continue
            travels = "X" in move or "Y" in move
            lays = travels and float(move.get("E", 0)) > 0
            if (lays and not extruding and obj is not None and x is not None and y is not None
                    and feature in ("Inner wall", "Outer wall")):
                found.setdefault(obj, []).append((h, x, y, feature == "Outer wall"))
            if "X" in move:
                x = float(move["X"])
            if "Y" in move:
                y = float(move["Y"])
            extruding = lays
    return found


def on_plate(name):
    """Return (STL name, [height, x, y, outer]) per object in its print frame.

    Use the actual instance IDs. Two copies of the same STL can be rotated
    differently, and a wall made of arcs can have very few endpoints.
    """
    with zipfile.ZipFile(slicing.PLATES / f"{name}.3mf") as z:
        config = ET.fromstring(z.read("Metadata/model_settings.config"))
        model = ET.fromstring(z.read("3D/3dmodel.model"))
        found = _starts(z.read("Metadata/plate_1.gcode").decode().splitlines())
    names = {obj.get("id"): obj.find("metadata[@key='name']").get("value")
             for obj in config.findall("object")}
    items = {}
    for node in model.findall("{*}build/{*}item"):
        mat = np.fromstring(node.get("transform"), sep=" ").reshape(4, 3)
        items.setdefault(node.get("objectid"), []).append(mat)
    poses = {}
    for instance in config.find("plate").findall("model_instance"):
        data = {m.get("key"): m.get("value") for m in instance.findall("metadata")}
        oid = data["object_id"]
        poses[int(data["identify_id"])] = (names[oid], items[oid][int(data["instance_id"])])
    out = []
    for obj, starts in sorted(found.items()):
        label, pose = poses[obj]
        rows = np.asarray(starts)
        rows[:, 1:3] = (rows[:, 1:3] - pose[3, :2]) @ np.linalg.inv(pose[:2, :2])
        out.append((label, rows))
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
