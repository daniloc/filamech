"""Build and inspect one shoulder screening plate. No shared parts are changed."""
import json
import zipfile
from xml.etree import ElementTree as ET

from armature import fit, seams, slicing
from armature.scale import S
from armature.solids import read_stl, write_stl
from .parts import TRIALS, entry, textured_entry, trial, ball_handle

NAME = "Shoulder-R1"
OUTPUT = slicing.PLATES.parent / NAME


def build():
    OUTPUT.mkdir(exist_ok=True, parents=True)
    objects = {f"{code}-arm-{i}dot": trial(code) for i,code in enumerate(TRIALS)}
    objects["reference-ball"] = ball_handle()
    report = {}
    for label,solid in objects.items():
        path = OUTPUT / (label+".stl")
        write_stl(solid.scale(S), path)
        mesh = read_stl(path)
        assert not mesh.is_empty() and mesh.volume()>0 and len(mesh.decompose())==1, label
        assert fit.printability(mesh)==(0,[]), label
        if label != "reference-ball":
            report[path.name] = {
                "entry": entry(solid),
                "dimpled": [textured_entry(solid, tilt) for tilt in (0, 5, 10)],
            }
    settings = slicing.plates()["figure_bones"] | {"parts":[str(OUTPUT / key) for key in objects]}
    minutes, grams = slicing.cut(NAME, settings)
    with zipfile.ZipFile(slicing.PLATES / (NAME+".3mf")) as z:
        assert z.testzip() is None
        info = ET.fromstring(z.read("Metadata/slice_info.config"))
        assert len(info.findall("plate")) == 1
        assert sorted(p.get("name") for p in info.findall(".//object") if p.get("skipped")=="false") == sorted(n+".stl" for n in objects)
        config = json.loads(z.read("Metadata/project_settings.config"))
        assert config["seam_position"]=="random" and config["wall_loops"]=="6"
        print([w.get("msg") for w in info.findall(".//warning")])
        (OUTPUT/"plate.png").write_bytes(z.read("Metadata/plate_1.png"))
    for label,rows in seams.on_plate(NAME):
        if label in report:
            worst, layers, spot = seams.stack(rows, lambda x,y:-9.5<y<.5)
            report[label]["seam"] = dict(worst=worst,layers=layers,spot=spot)
            print(label, worst, layers, spot)
            assert worst<=.4*layers, label
    assert all("seam" in result for result in report.values())
    (OUTPUT/"report.json").write_text(json.dumps(report,indent=2))
    print(NAME, minutes, "min", grams, "g")


if __name__ == "__main__":
    build()
