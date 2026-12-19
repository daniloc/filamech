"""Does a part someone else made fit the system? `armature check your.stl --as thigh`.

The STL is a piece of armor for one site, at printed size, modelled around that bone's own STL from out/stl/skeleton/
(paired parts for the left side). It takes the place of the Envelope set's armor there, and the project's own fit tests run
on the result: it has to seat on its bone, leave the joints their travel, clear the armor next to it and print without supports.
"""
import dataclasses
import json
import os
import subprocess
import sys

from .build import ROOT
from .joint import BED
from .parts import LAY, SITES, TURN, Part
from .scale import S
from .solids import read_stl

ENV = "ARMATURE_CHECK"
PAIRED = {"upper_arm", "forearm", "thigh", "shin"}
LAYS = {"chest": "headfirst", "chest_back": "headfirst", "pelvis": "headfirst", "upper_arm": "stand", "forearm": "stand", "thigh": "stand", "shin": "headfirst"}


def placed(path, site):
    """The STL as a solid in the frame the armor sets use, in design units."""
    m = read_stl(path).scale(1 / S).translate((0, 0, BED))        # a bone's STL sits lifted onto the bed
    turn = TURN.get(site)
    return m.rotate(tuple(-a for a in turn)) if turn else m


def custom_set():
    """The Envelope set with the part under test in place of its own armor at one site; None when nothing is being checked."""
    if ENV not in os.environ:
        return None
    from . import sets
    ask = json.loads(os.environ[ENV])
    site, base = ask["site"], sets.load("sleek")
    part = Part("yourpart", placed(ask["file"], site), lay=ask["lay"], side="left" if site in PAIRED else None)
    return dataclasses.replace(base, key="custom", label="Your part", worn={**base.worn, site: [part]})


def run(path, site, lay=None):
    """Run the fit tests on the part. Returns (passed, report)."""
    if site not in SITES:
        raise SystemExit(f"No such site: {site}. There are: {', '.join(SITES)}")
    lay = lay or LAYS[site]
    if lay not in LAY:
        raise SystemExit(f"No such way to lie: {lay}. There are: {', '.join(LAY)}")
    solid = read_stl(path)
    if solid.is_empty():
        raise SystemExit(f"{path} isn't a closed solid. It has to be watertight.")
    env = {**os.environ, ENV: json.dumps({"file": str(path), "site": site, "lay": lay})}
    done = subprocess.run([sys.executable, "-m", "pytest", str(ROOT / "tests" / "test_fit.py"), "-q", "--no-header", "-p", "no:cacheprovider", "--tb=line",
                           "-k", "custom and (not test_prints or yourpart)"], cwd=ROOT, env=env, capture_output=True, text=True)
    lines = [l for l in done.stdout.splitlines() if l.strip()]
    names = [l.split("::", 1)[1].split(" - ")[0] for l in lines if l.startswith("FAILED")]
    why = list(dict.fromkeys(l.split("Error: ", 1)[1] for l in lines if "Error: " in l and not l.startswith("FAILED")))      # what touched, or which pose
    size = solid.bounding_box()
    report = [f"{path}: as {SITES[site].lower()} armor, printed {lay}", f"  size {size[3] - size[0]:.1f} x {size[4] - size[1]:.1f} x {size[5] - size[2]:.1f} mm, {len(solid.decompose())} body"]
    report += [f"  FAILED {n}" for n in names]
    if why:
        report.append("  where: " + "; ".join(why))
    report.append("  " + (lines[-1] if lines else "no tests ran"))
    report.append("  It fits." if done.returncode == 0 else "  It doesn't fit yet. The test names say what was asked; tests/test_fit.py has each one.")
    return done.returncode == 0, "\n".join(report)
