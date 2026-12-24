"""Writes the STLs and the viewer's data."""
import base64
import json
from pathlib import Path

import numpy as np

from . import catalog, connectors, contact, joint, reach, rings, sets
from . import skeleton as K
from .parts import SITES, TURN
from .solids import write_stl

ROOT = Path(__file__).resolve().parent.parent
STL, VIEWER, FORGE = ROOT / "out" / "stl", ROOT / "viewer", ROOT / "forge"


def stls():
    files = catalog.printables()
    for name, mesh in files.items():
        contact.require(name, mesh)
    files |= catalog.cutters()
    for name, m in files.items():
        path = STL / f"{name}.stl"
        path.parent.mkdir(parents=True, exist_ok=True)
        write_stl(m, path)
    for old in STL.glob("*/*.stl"):             # a renamed part must not leave a stale file behind to be printed
        if f"{old.parent.name}/{old.stem}" not in files:
            old.unlink()
    return files


# ---------------------------------------------------------------- viewer


def _pack(m):
    mesh = m.to_mesh()
    v = np.round(mesh.vert_properties[:, :3] * 400).astype("<i2")
    assert len(v) < 65536, "too many points for the viewer's 16 bit indices"
    f = mesh.tri_verts.astype("<u2")
    return {"v": base64.b64encode(v.tobytes()).decode(), "f": base64.b64encode(f.tobytes()).decode()}


def _turned(vector, degrees):
    out = np.array(vector, float)
    for axis, a in enumerate(np.radians(degrees)):
        i, j = (axis + 1) % 3, (axis + 2) % 3
        out[i], out[j] = out[i] * np.cos(a) - out[j] * np.sin(a), out[i] * np.sin(a) + out[j] * np.cos(a)
    return [round(float(v), 3) for v in out]


def _pieces(parts, turn=(0, 0, 0)):
    """One entry per printed part: its color, how it moves with the pull-apart slider, and its mesh."""
    out = []
    for p in parts:
        shown = [(p.color, p.solid - p.overlay[1]), p.overlay] if p.overlay else [(p.color, p.solid)]
        out += [{"m": color, "d": _turned(p.pull, turn), **_pack(m.rotate(turn))} for color, m in shown]
    return out


def _end(e, set_key=None):
    return {"label": e.label, "set": set_key, "pieces": _pieces(e.hidden + e.parts), "wholeArm": e.whole_arm, "bendBack": e.bend_back, "nod": e.nod}


def viewer_data():
    from .profiles import editor_data
    ends = {"hand": {e.key: _end(e) for e in catalog.hands()}, "head": {}, "fore": {}, "foot": {}}
    armor = {}
    for s in sets.all_sets():
        for e in s.ends:
            ends[e.kind][e.key] = _end(e, s.key)
        armor[s.key] = {"label": s.label, "limits": s.limits, "ends": {k: s.end(k).key for k in ("head", "fore", "foot")},
                        "worn": {site: _pieces(parts, TURN.get(site, (0, 0, 0))) for site, parts in s.worn.items()}}
    ends["fore"] |= {e.key: _end(e) for e in rings.arms()}
    return {
        "bones": {k: {"label": label, "ports": ports, "n": n, "side": front, **_pack(catalog.bone(k))} for k, (label, _, ports, n, front) in K.BONES.items()},
        "extras": {"reactor": _pack(K.reactor(True))},
        "profiles": editor_data(),
        "sites": SITES, "sets": armor, "ends": ends, "limits": reach.side_limits(),
        "dims": dict(
            LEG=K.LEG, UPPER_ARM=K.UPPER_ARM, FOREARM=K.FOREARM, SHOULDER_X=K.CHEST_W / 2 + K.NECK_STEM, SHOULDER_Y=K.SHOULDER_Y, HIP_X=K.HIP_X,
            WAIST_Y=K.WAIST_Y, NECK_Y=K.NECK_Y, SHAFT_FLAT=K.SHAFT_FLAT, FOOT_BED=K.FOOT_BED, HEAD_BED=K.HEAD_BED, TOP=joint.TOP, BED=joint.BED,
            POST_Z=K.POST_Z, BORE_Z=K.BORE_Z, BACK_BEND=reach.BACK_BEND, KNEE_BACK=reach.KNEE_BACK, WAIST_MAX=K.WAIST_MAX,
            WAIST_STEP=360 / K.WAIST_CLICKS, WRIST_STEP=360 / K.WRIST_CLICKS)}


def viewer():
    path = VIEWER / "parts.js"
    path.write_text("window.ARMATURE=" + json.dumps(viewer_data(), separators=(",", ":")) + ";\n")
    return path


def forge():
    """The fixed shapes the cannon forge works around, as rings.py makes a ring arm: what the bone and the elbow need cut out of the sleeve,
    its crush ribs at full length, the muzzle's lock post in place, an arm to try it on, and the sizes the page must agree with."""
    from .scale import S
    from .solids import box
    sleek = sets.load("sleek")
    post = K.lock_post() ^ box(-9, 9, -1, 9, -9, 9)             # rooted 1 deep, so a bore can come within a wall of the wrist
    data = {"cutter": _pack((reach.elbow_bowl(rings.STOP) + rings.hole(rings.STACK_END - 1, 0)).simplify(.02)),
            "ribs": _pack(rings.ribs(rings.STACK_END - 2, 0)), "post": _pack(post.translate((0, rings.WRIST, 0))),
            "bone": _pack(catalog.bone("forearm")), "arm": _pack(catalog.bone("upper_arm")), "pad": _pack(sleek.on("upper_arm")), "upperArm": K.UPPER_ARM,
            "contact": dict(depths=contact.BASE, fraction=contact.FRACTION, rate=contact.AREA_PER_MM, ramp=contact.FULL_HEIGHT,
                            hole=rings.hole(0, 1).volume(), post=K.LOCK_LEN),
            "dims": dict(S=S, RIM=rings.TOP_OF_STACK, WRIST=rings.WRIST, STACK_END=rings.STACK_END, SKIRT=rings.SKIRT, STOP=rings.STOP, BOWL=reach.SHROUD_R,
                         HOLE=round(float(np.hypot(rings.HOLE_X - rings.HOLE_R, rings.HOLE_Z - rings.HOLE_R)) + rings.HOLE_R, 3))}     # the bone hole's farthest corner
    path = FORGE / "parts.js"
    path.write_text("window.FORGE=" + json.dumps(data, separators=(",", ":")) + ";\n")
    return path
