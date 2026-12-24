"""R5 on textured PEI. One color per X1C plate, one skip ID per piece."""
from base64 import b64decode
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from armature import slicing

COLORS = {"Red": "#792B36", "Silver": "#8E9089"}


def profile(kind, name):
    base = slicing.STUDIO.parents[1] / "Resources/profiles/BBL"
    p = json.loads((base / kind / (name + ".json")).read_text())
    result = profile(kind, p["inherits"]) if p.get("inherits") else {}
    for ref in p.pop("include", []):
        result.update(profile(kind, ref))
    return result | p | {"inherits": ""}


def batch(shade):
    plate = slicing.plates()["figure_bones"]
    kit = slicing.files(plate)
    assert len(kit) == 13
    names = []
    for i in (1, 2):
        copies = Counter()
        for p in kit:
            copies[p.stem] += 1
            names.append(f"{shade}-{i}-{p.stem}-{copies[p.stem]}")
    plate.update(parts=plate["parts"] * 2, object_names=names, walls=6, infill="15%")
    plate["process"].update(filament_colour=[COLORS[shade]], print_sequence="by layer",
                            sparse_infill_pattern="gyroid", enable_support="0",
                            enable_prime_tower="0", exclude_object="1", brim_type="no_brim")
    return plate


def verify_objects(path, names):
    """Check that Studio preserved every skip target in the actual toolpath."""
    with ZipFile(path) as archive:
        config = ET.fromstring(archive.read("Metadata/slice_info.config"))
        objects = {int(o.get("identify_id")): o.get("name")
                   for o in config.findall("plate/object") if o.get("skipped") == "false"}
        if len(objects) != len(names) or set(objects.values()) != {n + ".stl" for n in names}:
            raise ValueError(f"{path}: lost individual part labels")
        masks = {}
        with archive.open("Metadata/plate_1.gcode") as lines:
            for line in lines:
                if line.startswith(b"; start printing object"):
                    obj = int(line.split()[-1])
                elif line.startswith(b"M624 "):
                    # Shared operations can have a mask covering every part.
                    mask = int.from_bytes(b64decode(line.split()[1]), "little")
                    if mask.bit_count() == 1:
                        masks.setdefault(obj, set()).add(mask)
        if (masks.keys() != objects.keys() or any(len(m) != 1 for m in masks.values())
                or len(set().union(*masks.values())) != len(names)):
            raise ValueError(f"{path}: missing or shared skip targets")


def build(shade):
    plate = batch(shade)
    name = f"Skeleton-R5-{shade}2-Ties-X1C"
    with TemporaryDirectory() as tmp:
        def save(key, values):
            path = Path(tmp) / (key + ".json")
            path.write_text(json.dumps(values))
            return path

        machine = profile("machine", "Bambu Lab X1 Carbon 0.4 nozzle")
        process = profile("process", "0.20mm Standard @BBL X1C")
        filament = profile("filament", "Bambu PLA Sparkle @BBL X1C")
        assert filament["filament_id"] == "GFA08"
        filament["default_filament_colour"] = [COLORS[shade]]
        for key, value in [("initial_layer_speed", "25"), ("initial_layer_infill_speed", "45"),
                           ("outer_wall_speed", "50"), ("bridge_speed", "25")]:
            plate["process"][key] = [value] * len(process[key])
        estimate = slicing.cut(name, plate, machine_profile=save("machine", machine),
                               process_profile=save("process", process),
                               filament_profile=save("filament", filament))
    verify_objects(slicing.PLATES / (name + ".3mf"), plate["object_names"])
    print(name, estimate, flush=True)


if __name__ == "__main__":
    for color in sys.argv[1:] or COLORS:
        build(color)
