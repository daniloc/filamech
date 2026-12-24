"""Turns the plates in prints/plates.toml into 3MF files with Bambu Studio's command line. Nothing is sent to a printer."""
import json
import os
import re
import subprocess
import tempfile
import tomllib
import zipfile
from pathlib import Path

from . import ball_ties, contact
from .solids import read_stl, write_stl
from .build import ROOT, STL

STUDIO = Path(os.environ.get("BAMBU_STUDIO", "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"))
FILAMENTS = {"petg": "filament_petg_hf.json", "pla": "filament_pla_basic.json"}
PROFILES, PLATES = ROOT / "prints" / "profiles", ROOT / "out" / "plates"


def plates():
    return tomllib.loads((ROOT / "prints" / "plates.toml").read_text())


def files(plate):
    """STL paths for a plate, repeated for 'name x2'."""
    out = []
    for entry in plate["parts"]:
        name, _, n = entry.partition(" x")
        path = STL / f"{name}.stl"
        if not path.exists():
            raise SystemExit(f"{name} isn't built. Run `armature build`, or fix its name in prints/plates.toml.")
        out += [path] * int(n or 1)
    return out


def prepared_files(plate, directory, height):
    """Preserve one STL per part, putting print-only changes in the work folder."""
    paths = files(plate)
    prepared = {}
    ties = plate.get("ball_ties") and plate.get("filament", "").startswith("pla")
    for path in dict.fromkeys(paths):
        mesh = read_stl(path)
        contact.require(path.name, mesh)
        if ties and ball_ties.anchors(path.stem):
            dest = directory / str(len(prepared)) / path.name
            dest.parent.mkdir()
            write_stl(ball_ties.attach(path.stem, mesh, height), dest)
            contact.require(path.name, read_stl(dest))
            prepared[path] = dest
        else:
            prepared[path] = path
    if "object_names" not in plate:
        return [prepared[p] for p in paths]
    # Distinct input names make repeated copies identifiable in the skip UI.
    named = []
    for path, label in zip(paths, plate["object_names"], strict=True):
        if not label or Path(label).name != label:
            raise ValueError("Invalid part label")
        dest = directory / (label + ".stl")
        with dest.open("xb") as f:
            f.write(prepared[path].read_bytes())
        named.append(dest)
    return named


def cut(name, plate, *, machine_profile=None, process_profile=None, filament_profile=None):
    """Slice one plate. Returns (minutes, grams)."""
    if not STUDIO.exists():
        raise SystemExit(f"Bambu Studio isn't at {STUDIO}. Set BAMBU_STUDIO to its program file.")
    machine_profile = machine_profile or PROFILES / "machine_a1_0.4.json"
    process_profile = process_profile or PROFILES / "process_{:.2f}.json".format(plate.get("layer", .2))
    PLATES.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        process = json.loads(process_profile.read_text())
        process |= {"wall_loops": str(plate.get("walls", process["wall_loops"])), "sparse_infill_density": plate.get("infill", process["sparse_infill_density"])}
        process |= plate.get("process", {})       # any other Bambu Studio process setting, by its own name
        paths = prepared_files(plate, Path(tmp), float(process["initial_layer_print_height"]))
        filament_profile = filament_profile or PROFILES / FILAMENTS[plate.get("filament", "petg")]
        if plate.get("brim"):       # a peel-off rim round each part, for filament that lets go of the bed
            process |= {"brim_type": "outer_only", "brim_width": str(plate["brim"]), "brim_object_gap": "0.1"}
        (Path(tmp) / "process.json").write_text(json.dumps(process))
        run = subprocess.run(
            [STUDIO, "--datadir", tmp, "--load-settings", f"{machine_profile};{Path(tmp) / 'process.json'}",
             "--load-filaments", filament_profile, "--curr-bed-type", "Textured PEI Plate", "--orient", "0", "--arrange", "1",
             "--slice", "0", "--export-3mf", f"{name}.3mf", "--outputdir", tmp, *paths],
            cwd=tmp, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        made = Path(tmp) / f"{name}.3mf"
        if run.returncode or not made.exists():
            raise SystemExit(f"{name}: Bambu Studio failed ({run.returncode})\n{(run.stdout + run.stderr)[-800:]}")
        info = zipfile.ZipFile(made).read("Metadata/slice_info.config").decode()
        get = lambda key: re.search(rf'key="{key}" value="([^"]*)"', info).group(1)
        if get("outside") != "false" or get("support_used") != "false":
            raise SystemExit(f"{name}: off the plate, or the slicer added supports")
        (PLATES / made.name).write_bytes(made.read_bytes())
    return round(int(get("prediction")) / 60), float(get("weight"))
