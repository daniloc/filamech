"""Local designer endpoints for armature view. Preview and print resolve the same Part objects."""
import io
import json
import re
import zipfile
from dataclasses import replace
from functools import lru_cache
from http.server import SimpleHTTPRequestHandler
from threading import Lock

from . import build, contact, profiles, project, ridge, sets, walls
from .parts import SITES
from .scale import S
from .sets import sleek
from .solids import stl_bytes

PAIR = ("upper_arm", "forearm", "thigh", "shin", "foot")
SLOTS = {site + side: (site, side) for site in ("head", *SITES, "foot")
         for side in (("L", "R") if site in PAIR else ("",))}
HANDS = {"L": "left", "R": "right", "": ""}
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
    sizes = {"head": (15, 20), "shin": (15, 30), "foot": (1, 15), "forearm": (6, 15)}.get(site, (15,))
    if outline and len(outline) not in sizes:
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
    hand = HANDS[SLOTS[slot][1]]
    def model(part):
        # The scene mirrors the whole limb. Undo that reflection here so
        # both the assembled model and the print read the same way.
        body = part.marked(hand)
        return body.mirror((1, 0, 0)) if part.mirrored(hand) else body
    return json.dumps([dict(m=p.color, d=p.pull, **build._pack(model(p))) for p in resolve(slot, spec)]).encode()


def kit(design, selected):
    palette, slots = design["palette"], design["slots"]
    if (design["version"] != 1 or set(slots) != set(SLOTS) or not isinstance(palette, list)
            or len(palette) != len(PAINTS) or not all(re.fullmatch(r"#[\da-fA-F]{6}", c) for c in palette)):
        raise ValueError("invalid design")
    if not isinstance(selected, list) or not selected or not set(selected) <= SLOTS.keys():
        raise ValueError("unknown selection")
    out, laid = io.BytesIO(), []
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=2) as archive:
        for slot in dict.fromkeys(selected):
            spec = slots[slot]
            _, side = SLOTS[slot]
            hand = HANDS[side]
            for p in resolve(slot, spec):
                shape = p.print_for(hand).scale(S)
                # Webs snap off, so judge only what stays on the figure. Inserts are solid.
                if p.color != "trim":
                    walls.require_part(p, hand, label=f"{slot} {p.name}")
                idx = spec[5] if p.color == "armor" else PAINTS.index(p.color)
                folder = f"{PAINTS[idx]}-{palette[idx][1:]}"
                # Hero's trim groups can contain several loose inserts in one source file.
                bodies = shape.decompose()
                for i, body in enumerate(bodies, start=1):
                    suffix = f"-{i}" if len(bodies) > 1 else ""
                    filename = f"{folder}/{slot}-{p.name}{suffix}.stl"
                    contact.require(filename, body)
                    archive.writestr(filename, stl_bytes(body))
                    laid.append(project.Item(f"{slot}-{p.name}{suffix}", body, palette[idx].lower(), p.color != "armor"))
        if not laid:
            raise ValueError("no parts")
        names = {}             # two paints may share a filament, and then they share a plate
        for paint, color in zip(PAINTS, palette):
            names.setdefault(color.lower(), []).append(paint)
        archive.writestr("armor.3mf", project.write(laid, {c: " + ".join(n) for c, n in names.items()}))
        archive.writestr("design.json", json.dumps(design, indent=2))
        archive.writestr("PRINT.txt", "Mech Armature / Armory\n\nUse with figure_bones. This ZIP contains armor only.\n"
                         "For a display skeleton, PLA gives the best finish, but joints can lose holding strength over time.\n"
                         "For a heavy-play skeleton, PETG looks plainer but grips better.\n"
                         "PLA and PETG both work well for armor. Pick a color for each part.\n\n"
                         "Bambu printer: open armor.3mf in Bambu Studio. Each color has its own plate and the settings are chosen.\n"
                         "It is set up for an A1 and PLA. For another printer, choose it in Studio, then slice.\n\n"
                         "Any other printer: use the STLs, one copy of each. Print as oriented, 100% scale, in mm.\n"
                         "Keep slicer supports and brims off. PLA, 0.4 mm nozzle, 2 walls, 10% gyroid, 0.20 mm layers\n"
                         "(0.12 mm for faces and trim). Use Arachne walls if your slicer has them.\n\n"
                         "Remove modeled webs and feet before fitting. Test one part first.\n"
                         "Fit the back first. Use matching front and rear prints for the torso and each lower leg.\n"
                         "To release an Envelope visor, take off the helmet and push from the slot inside the chin.\n"
                         "Read the recessed marks from inside, or under each boot. L/R are the figure's left/right.\n"
                         "F/B mean front/back. LF is left front and RB is right back.\n"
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
        except (contact.WeakContact, walls.ThinWall) as exc:
            body, mime = str(exc).encode(), "text/plain; charset=utf-8"
            self.send_response(422)
        except (KeyError, TypeError, ValueError, RecursionError):
            self.send_error(400, "Invalid armor design")
            return
        else:
            self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
