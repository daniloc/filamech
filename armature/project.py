"""Writes a Bambu Studio project: parts laid out one color to a plate, with the settings already chosen.

This doesn't need Bambu Studio. It starts from the same A1 profiles as `armature slice`. The settings that matter to
armor are also written on every part, so they stay when someone picks a different Bambu printer.
"""
import io
import json
import math
import zipfile
from typing import NamedTuple
from xml.sax.saxutils import quoteattr

import numpy as np
from manifold3d import Manifold

from .build import ROOT

PROFILES = ROOT / "prints" / "profiles"
STUDIO_VERSION = "02.08.02.61"            # the version our profiles came from
BED, MARGIN, GAP = 256., 10., 5.          # mm. The A1, P1 and X1 beds are the same size
STRIDE = BED * 1.2                        # Studio puts plates this far apart
LAYER, FINE = "0.2", "0.12"               # fine is for faces and trim
# Arachne squeezes a line into walls that Classic leaves out. Parts stand on their own feet, so no brims.
ARMOR = {"wall_generator": "arachne", "wall_loops": "2", "sparse_infill_density": "10%",
         "sparse_infill_pattern": "gyroid", "enable_support": "0", "brim_type": "no_brim"}


class Item(NamedTuple):
    name: str
    body: Manifold       # printed mm, as it lies on the bed
    color: str           # "#rrggbb"
    fine: bool = False


def _rows(sizes, across, room):
    """Rows no wider than across, largest parts first."""
    plates = []
    x = y = row = 0
    for i in sorted(range(len(sizes)), key=lambda i: -sizes[i][1]):
        w, d = sizes[i]
        if x and x + w > across:
            x, y, row = 0, y + row + GAP, 0
        if not plates or y + d > room:
            plates.append({})
            x = y = row = 0
        plates[-1][i] = (x + w/2, y + d/2)
        x, row = x + w + GAP, max(row, d)
    return plates


def arrange(sizes):
    """Pack rectangles onto as few plates as rows allow: [{index: (x, y) of its middle}]. Then keep them in a tight
    block, which saves travel, stays off the cooler edges and often suits a smaller bed too."""
    room = BED - 2*MARGIN
    if any(max(size) > room for size in sizes):
        raise ValueError("part is larger than the plate")
    def spread(plates):
        return len(plates), max(max(at[k] + sizes[i][k]/2 for i, at in p.items()) for p in plates for k in (0, 1))
    plates = min((_rows(sizes, across, room) for across in np.arange(room, 30, -5)), key=spread)
    for plate in plates:                  # in the middle of the bed
        lo = [min(at[k] - sizes[i][k]/2 for i, at in plate.items()) for k in (0, 1)]
        hi = [max(at[k] + sizes[i][k]/2 for i, at in plate.items()) for k in (0, 1)]
        for i, at in plate.items():
            plate[i] = tuple(at[k] + BED/2 - (lo[k] + hi[k])/2 for k in (0, 1))
    return plates


def _settings(colors):
    """The whole project's settings. Anything left out is Studio's default."""
    read = lambda name: json.loads((PROFILES / f"{name}.json").read_text())
    machine, process, filament = read("machine_a1_0.4"), read("process_0.20"), read("filament_pla_basic")
    about = {"name", "from", "type", "inherits", "instantiation", "setting_id", "filament_id", "description",
             "compatible_printers"}
    out = {k: v for d in (machine, process) for k, v in d.items() if k not in about}
    n = len(colors)
    out |= {k: v*n if isinstance(v, list) else v for k, v in filament.items() if k not in about}
    changed = [*ARMOR, "outer_wall_speed", "initial_layer_speed", "initial_layer_infill_speed",
               "skin_infill_density", "skeleton_infill_density"]
    return out | ARMOR | {
        "name": "project_settings", "from": "project", "version": STUDIO_VERSION, "layer_height": LAYER,
        "printer_settings_id": machine["name"], "print_settings_id": "0.20mm Standard @BBL A1",
        "print_compatible_printers": [machine["name"]],
        "filament_settings_id": [filament["name"]]*n, "filament_ids": [filament["filament_id"]]*n,
        "filament_colour": colors, "filament_self_index": [str(i+1) for i in range(n)],
        "different_settings_to_system": [";".join(sorted(changed)), *[""]*(n+1)], "inherits_group": [""]*(n+2),
        "curr_bed_type": "Textured PEI Plate",
        "flush_volumes_matrix": ["0" if i == j else "280" for i in range(n) for j in range(n)],
        "flush_volumes_vector": ["140"]*2*n}


def _mesh(body):
    m = body.to_mesh()
    points = "".join(f'<vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>' for x, y, z in m.vert_properties[:, :3].tolist())
    faces = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.tri_verts.tolist())
    return f"<mesh><vertices>{points}</vertices><triangles>{faces}</triangles></mesh>"


def write(items, colors):
    """The bytes of a .3mf. colors: {"#rrggbb": plate name}, in the order the plates should come."""
    used = [c for c in colors if any(i.color == c for i in items)]
    meta = lambda key, value: f"<metadata key={quoteattr(key)} value={quoteattr(str(value))}/>"
    plates = []                                         # (color, {index into items: middle})
    for color in used:
        mine = [i for i, item in enumerate(items) if item.color == color]
        boxes = [items[i].body.bounding_box() for i in mine]
        for plate in arrange([(b[3]-b[0], b[4]-b[1]) for b in boxes]):
            plates.append((color, {mine[k]: at for k, at in plate.items()}))
    columns = math.ceil(math.sqrt(len(plates)))
    objects, placed, described, listed = [], [], [], []
    for n, (color, plate) in enumerate(plates):
        spool, on_plate = used.index(color) + 1, []
        for i, (x, y) in plate.items():
            item, mesh, whole = items[i], 2*i + 1, 2*i + 2
            b = item.body.bounding_box()
            body = item.body.translate((-(b[0]+b[3])/2, -(b[1]+b[4])/2, -b[2]))
            x, y = x + n % columns * STRIDE, y - n // columns * STRIDE
            objects.append(f'<object id="{mesh}" type="model">{_mesh(body)}</object><object id="{whole}" type="model">'
                           f'<components><component objectid="{mesh}"/></components></object>')
            placed.append(f'<item objectid="{whole}" transform="1 0 0 0 1 0 0 0 1 {x:.4f} {y:.4f} 0" printable="1"/>')
            settings = ARMOR | {"layer_height": FINE if item.fine else LAYER}
            described.append(f'<object id="{whole}">{meta("name", item.name)}{meta("extruder", spool)}'
                             + "".join(meta(*s) for s in settings.items())
                             + f'<part id="{mesh}" subtype="normal_part">{meta("name", item.name)}</part></object>')
            on_plate.append(f'<model_instance>{meta("object_id", whole)}{meta("instance_id", 0)}'
                            f'{meta("identify_id", 100+i)}</model_instance>')
        listed.append(f'<plate>{meta("plater_id", n+1)}{meta("plater_name", colors[color])}{meta("locked", "false")}'
                      + "".join(on_plate) + "</plate>")
    head = '<?xml version="1.0" encoding="UTF-8"?>\n'
    rels = "http://schemas.openxmlformats.org/package/2006"
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=2) as z:
        z.writestr("[Content_Types].xml", head + f'<Types xmlns="{rels}/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", head + f'<Relationships xmlns="{rels}/relationships"><Relationship Target="/3D/3dmodel.model" '
                   'Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", head + '<model unit="millimeter" xml:lang="en-US" '
                   'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
                   'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">'
                   f'<metadata name="Application">BambuStudio-{STUDIO_VERSION}</metadata>'
                   '<metadata name="BambuStudio:3mfVersion">1</metadata>'
                   f'<resources>{"".join(objects)}</resources><build>{"".join(placed)}</build></model>')
        z.writestr("Metadata/project_settings.config", json.dumps(_settings(used), indent=1))
        z.writestr("Metadata/model_settings.config", head + f'<config>{"".join(described + listed)}</config>')
    return out.getvalue()
