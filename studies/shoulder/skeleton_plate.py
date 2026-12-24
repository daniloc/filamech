"""Build local A1 silk skeleton plates, or reproduce the R4 control. No printer connection."""
import argparse
from collections import Counter
import json
from pathlib import Path
import zipfile
from xml.etree import ElementTree as ET

from unittest.mock import patch

from armature import catalog, fit, joint, seams, skeleton, slicing
from armature.limb_cup import LIMBS
from armature.scale import S
from armature.solids import read_stl, write_stl
from .four_finger import breakaway

COLORS = {"Red": "#C52C18", "Black": "#000000", "Teal": "#008080"}


def silk_profile(out, color):
    base = slicing.STUDIO.parents[1] / "Resources/profiles/BBL/filament"
    def load(name):
        data = json.loads((base / (name + ".json")).read_text())
        return (load(data["inherits"]) if data.get("inherits") else {}) | data
    profile = load("Generic PLA Silk @BBL A1")
    assert profile["filament_id"] == "GFL96"
    path = out / "pla2.json"
    path.write_text(json.dumps(profile | dict(inherits="", default_filament_colour=[color])))
    return str(path)


def build(shade="Teal", *, r4=False):
    name = "Skeleton-R4-PLA2" if r4 else f"Skeleton-R5-{shade}"
    color = COLORS[shade]
    out = slicing.PLATES.parent / name
    out.mkdir(parents=True, exist_ok=True)
    plate = slicing.plates()["figure_bones"]
    if r4:
        plate["ball_ties"] = False  # reproduce the original control
    files = slicing.files(plate)
    for limb in LIMBS:
        path = out / (limb + ".stl")
        if r4:
            part = breakaway(skeleton.BONES[limb][1]().scale(S))
        else:
            part = catalog.bone(limb, supports=True).scale(S)
        write_stl(part, path)
        files = [path if p.stem == limb else p for p in files]
    assert len(files) == 13 and all(files.count(out / (n + ".stl")) == 2 for n in LIMBS)
    for path in set(files):
        mesh = read_stl(path)
        assert mesh.volume() > 0 and len(mesh.decompose()) == 1, path
        assert abs(mesh.bounding_box()[2]) < .001 and fit.printability(mesh) == (0, []), path
    plate.update(parts=[str(p.with_suffix("")) for p in files], filament="pla2")
    plate["process"].update(filament_colour=[color], wall_generator="arachne",
                            outer_wall_speed=["50"], bridge_speed=["25"])
    with patch.dict(slicing.FILAMENTS, pla2=silk_profile(out, color)):
        minutes, grams = slicing.cut(name, plate)
    with zipfile.ZipFile(slicing.PLATES / (name + ".3mf")) as z:
        assert z.testzip() is None
        info = ET.fromstring(z.read("Metadata/slice_info.config"))
        assert len(info.findall("plate")) == 1
        assert Counter(o.get("name") for o in info.findall(".//object") if o.get("skipped") == "false") == Counter(p.name for p in files)
        cfg = json.loads(z.read("Metadata/project_settings.config"))
        assert cfg["filament_ids"] == ["GFL96"] and cfg["filament_colour"] == [color]
        assert cfg["printer_model"] == "Bambu Lab A1" and cfg["nozzle_diameter"] == ["0.4"]
        assert cfg["seam_position"] == "random" and cfg["wall_loops"] == "6"
        assert cfg["layer_height"] == cfg["initial_layer_print_height"] == "0.2"
        assert cfg["wall_generator"] == "arachne" and cfg["enable_support"] == "0"
        (out / "plate.png").write_bytes(z.read("Metadata/plate_1.png"))
        print(name, minutes, "min", grams, "g", [w.get("msg") for w in info.findall(".//warning")])
    report = []
    for label, rows in seams.on_plate(name):
        if Path(label).stem not in LIMBS:
            continue
        worst, layers, _ = seams.stack(rows, lambda x, y: -joint.SLOT_BACK*S-2 < y < .5)
        assert worst <= .4 * layers, (label, worst, layers)
        report.append(dict(name=label, worst=worst, layers=layers))
    assert len(report) == 8
    (out / "seams.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("colors", nargs="*", help="Red, Black or Teal")
    parser.add_argument("--r4", action="store_true", help="Reproduce the teal R4 control")
    args = parser.parse_args()
    if args.r4 and args.colors or any(c not in COLORS for c in args.colors):
        parser.error("Use --r4 alone or list R5 colors from Red, Black, Teal")
    for shade in args.colors or ["Teal"]:
        build(shade, r4=args.r4)
