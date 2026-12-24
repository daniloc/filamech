"""The Bambu Studio project in every kit: one color to a plate, everything on the bed, settings chosen."""
import io
import json
import xml.etree.ElementTree as ET
import zipfile

import pytest

from armature import armory, project
from armature.solids import box

CORE = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
PALETTE = ["#d6dedb", "#728285", "#174257", "#414a50", "#F6F4E8"]


def opened(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    model = ET.fromstring(z.read("3D/3dmodel.model"))
    config = ET.fromstring(z.read("Metadata/model_settings.config"))
    return model, config, json.loads(z.read("Metadata/project_settings.config"))


def values(node):
    return {m.get("key"): m.get("value") for m in node.findall("metadata")}


def kit(style, paint=lambda site: 0):
    slots = {slot: ["sleek" if site == "upper_arm" else style, 5, 5, 2, 1, paint(site)]
             for slot, (site, _) in armory.SLOTS.items()}
    return zipfile.ZipFile(io.BytesIO(armory.kit(dict(version=1, palette=PALETTE, slots=slots), list(slots))))


def test_a_kit_opens_as_one_plate_per_color():
    archive = kit("hero", lambda site: int(site == "thigh"))
    model, config, settings = opened(archive.read("armor.3mf"))
    stls = [n for n in archive.namelist() if n.endswith(".stl")]
    parts = {o.get("id"): values(o) for o in config.findall("object")}
    assert sorted(p["name"] for p in parts.values()) == sorted(n.split("/")[1][:-4] for n in stls)
    assert settings["filament_colour"] == ["#d6dedb", "#728285", "#174257", "#f6f4e8"]
    plates = config.findall("plate")
    assert [values(p)["plater_name"] for p in plates] == ["primary", "secondary", "trim", "face"]
    for i, plate in enumerate(plates):
        on = [parts[values(m)["object_id"]] for m in plate.findall("model_instance")]
        assert {p["extruder"] for p in on} == {str(i+1)}
        assert {p["layer_height"] for p in on} == {"0.2" if i < 2 else "0.12"}
        assert all(p[k] == v for p in on for k, v in project.ARMOR.items())
    assert len(model.find(CORE + "build")) == len(stls)


def test_paints_in_one_filament_share_a_plate():
    red = project.Item("a", box(0, 9, 0, 9, 0, 9), "#ff0000")
    _, config, settings = opened(project.write([red, red._replace(name="b")], {"#ff0000": "primary + trim"}))
    assert settings["filament_colour"] == ["#ff0000"] and len(config.findall("plate")) == 1


def test_a_full_plate_spills_onto_the_next():
    sizes = [(70, 60)]*9 + [(20, 20)]*30
    plates = project.arrange(sizes)
    assert len(plates) == 2 and sorted(i for p in plates for i in p) == list(range(39))
    for plate in plates:
        boxes = [(x-sizes[i][0]/2, y-sizes[i][1]/2, x+sizes[i][0]/2, y+sizes[i][1]/2) for i, (x, y) in plate.items()]
        assert all(min(b) >= project.MARGIN-.01 and max(b) <= project.BED-project.MARGIN+.01 for b in boxes)
        for i, a in enumerate(boxes):
            assert all(a[0] >= b[2]+4.99 or b[0] >= a[2]+4.99 or a[1] >= b[3]+4.99 or b[1] >= a[3]+4.99 for b in boxes[:i])
    with pytest.raises(ValueError):
        project.arrange([(300, 10)])


def test_one_value_per_spool():
    one, three = project._settings(["#000000"]), project._settings(["#000000", "#111111", "#222222"])
    assert len(three["nozzle_temperature"]) == 3*len(one["nozzle_temperature"])
    assert len(three["flush_volumes_matrix"]) == 9
