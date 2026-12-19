"""Local designer endpoints for armature view. Preview and print resolve the same Part objects."""
import io
import json
import re
import zipfile
from dataclasses import replace
from functools import lru_cache
from http.server import SimpleHTTPRequestHandler
from threading import Lock

from . import build, profiles, ridge, sets
from .parts import SITES
from .scale import S
from .sets import sleek
from .solids import stl_bytes

PAIR = ("upper_arm", "forearm", "thigh", "shin", "foot")
SLOTS = {site + side: (site, side) for site in ("head", *SITES, "foot")
         for side in (("L", "R") if site in PAIR else ("",))}
PAINTS = ("primary", "secondary", "trim", "frame", "face")
_lock = Lock()


def resolve(slot, spec):
    """Read a slot's six kit settings, optional outline, and optional Ridge number."""
    site, side = SLOTS[slot]
    if len(spec) < 6:
        raise ValueError("incomplete armor specification")
    style, width, depth, vents, window, paint = spec[:6]
    outline = spec[6:]
    mark = ""
    if outline and isinstance(outline[-1], str):
        mark, outline = outline[-1], outline[:-1]
        if site != "upper_arm" or not re.fullmatch(r"[0-9]{1,2}", mark):
            raise ValueError("invalid shoulder number")
    if outline and len(outline) != len(sleek.PROFILE) and not (site == "forearm" and len(outline) == 6):
        raise ValueError("invalid outline")
    for value, high in zip((width, depth, vents, window, paint), (10, 10, 3, 1, len(PAINTS) - 1)):
        if type(value) is not int or not 0 <= value <= high:
            raise ValueError("slider out of range")
    if outline and style in ("sleek", "gem"):
        if site != "forearm":
            _, constructor = profiles.editors()[site]
            return constructor(site, outline, gem=style == "gem")
        sleeve = sets.load("sleek").worn["forearm"][0]
        return [replace(sleeve, solid=sleek.gauntlet(outline, gem=style == "gem"))]
    if style == "bare" and site in SITES:
        return []
    if style == "ridge" and site in SITES and site != "pelvis":
        return ridge.parts(site, width, depth, vents, site == "chest" and window, mark, bool(mark and side == "R"))
    if style not in ("sleek", "gem", "hero"):
        raise ValueError("unknown armor")
    armor = sleek.build(gem=True) if style == "gem" else sets.load(style)
    parts = armor.worn[site] if site in SITES else armor.end(site).parts
    if not all(p.printable for p in parts):
        raise ValueError("illustration only")
    return parts


@lru_cache(maxsize=96)
def preview(slot, spec):
    # Color overlays on single prints are for the viewer only. Show actual filament boundaries here.
    return json.dumps([dict(m=p.color, d=p.pull, **build._pack(p.solid)) for p in resolve(slot, spec)]).encode()


def kit(design, selected):
    palette, slots = design["palette"], design["slots"]
    if (design["version"] != 1 or set(slots) != set(SLOTS) or not isinstance(palette, list)
            or len(palette) != len(PAINTS) or not all(re.fullmatch(r"#[\da-fA-F]{6}", c) for c in palette)):
        raise ValueError("invalid design")
    if not isinstance(selected, list) or not selected or not set(selected) <= SLOTS.keys():
        raise ValueError("unknown selection")
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=2) as archive:
        for slot in dict.fromkeys(selected):
            spec = slots[slot]
            _, side = SLOTS[slot]
            hand = {"L": "left", "R": "right", "": ""}[side]
            for p in resolve(slot, spec):
                name = p.name + ("_" + hand if p.side else "")
                shape = p.prints()[name].scale(S)
                idx = spec[5] if p.color == "armor" else PAINTS.index(p.color)
                folder = f"{PAINTS[idx]}-{palette[idx][1:]}"
                # Hero's trim groups can contain several loose inserts in one source file.
                bodies = shape.decompose()
                for i, body in enumerate(bodies, start=1):
                    suffix = f"-{i}" if len(bodies) > 1 else ""
                    archive.writestr(f"{folder}/{slot}-{p.name}{suffix}.stl", stl_bytes(body))
        if not archive.namelist():
            raise ValueError("no parts")
        archive.writestr("design.json", json.dumps(design, indent=2))
        archive.writestr("PRINT.txt", "Mech Armature / Armory\n\nUse with figure_bones. This ZIP contains armor only.\n"
                         "One copy per STL. Print as oriented, 100% scale, in mm. Keep slicer supports off.\n"
                         "PLA, 2 walls, 10% gyroid, 0.20 mm layers (0.12 mm for fine details).\n"
                         "Remove modeled webs and brims before fitting. Test one part first.\n"
                         "Open design.json in the Armory to edit the whole build. Folder colors are filament suggestions.\n")
    return out.getvalue()


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        if self.path not in ("/armory/preview", "/armory/kit"):
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 8192 or self.headers.get_content_type() != "application/json":
                raise ValueError("expected JSON")
            data = json.loads(self.rfile.read(size))
            # Avoid constructing the same expensive set on several first requests.
            with _lock:
                if self.path == "/armory/preview":
                    body, mime = preview(data["slot"], tuple(data["spec"])), "application/json"
                else:
                    body, mime = kit(data["design"], data["selected"]), "application/zip"
        except (KeyError, TypeError, ValueError, RecursionError):
            self.send_error(400, "Invalid armor design")
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
