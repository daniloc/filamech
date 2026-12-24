"""Read the grooves in the final STL, including after mirroring and bed placement."""
import io
import zipfile

import pytest
from manifold3d import CrossSection

from armature import armory, labels
from armature.parts import LAY
from armature.scale import S, real
from armature.solids import box, read_stl

# Independent samples on the stems, openings and bars, viewed from inside.
GLYPHS = {
    "L": "100 100 100 100 111",
    "R": "111 101 111 110 101",
    "F": "111 100 110 100 100",
    "B": "111 101 111 101 111",
}


def check_code(body, code):
    section = body.slice(-real(.2))
    point = CrossSection.square((.03, .03), True)
    for i, letter in enumerate(code):
        center = (i-(len(code)-1)/2)*5.5
        rows = []
        for y in (2.4, 1.25, 0, -1.05, -2.4):
            rows.append("".join("1" if (section ^ point.translate((center+x, y))).is_empty() else "0"
                                for x in (-1.25, 0, 1.25)))
        assert " ".join(rows) == GLYPHS[letter], code
        # Solid behind every stroke, including both counters of B.
        wall = box(center-1.65, center+1.65, -3.2, 3.2, -real(1), -real(.41))
        assert (wall-body).volume() < .0001


@pytest.mark.parametrize("style", ["sleek", "gem", "hero", "ridge"])
def test_codes_in_printed_kit(tmp_path, style):
    slots = {slot: [style, 5, 5, 2, 1, 0] for slot in armory.SLOTS}
    if style == "hero":
        for side in "LR":
            slots["upper_arm"+side][0] = "sleek"  # display-only Hero shoulder
    if style == "ridge":
        for slot in ("pelvis", "head", "footL", "footR"):
            slots[slot][0] = "sleek"
    if style == "gem":
        from armature.leg_profiles import PROFILES
        front = PROFILES["shin"].defaults.copy()
        rear = front.copy()
        rear[0] = 233
        for side in "LR":
            slots["shin"+side] += front + rear
    design = dict(version=1, palette=["#112233"]*5, slots=slots)
    selected = [slot for slot in slots if slot != "head"]
    with zipfile.ZipFile(io.BytesIO(armory.kit(design, selected))) as archive:
        seen = []
        for slot in selected:
            side = armory.SLOTS[slot][1]
            for part in armory.resolve(slot, slots[slot]):
                if part.color != "armor":
                    continue
                filename = f"primary-112233/{slot}-{part.name}.stl"
                printed = read_stl(archive.extract(filename, tmp_path))
                assert len(printed.decompose()) == 1
                # Restore the mounted coordinates without reversing handedness.
                angle = LAY[part.lay][0]
                bed = part.solid.rotate((angle, 0, 0)).bounding_box()[2]
                body = printed.scale(1/S).translate((0, 0, bed)).rotate((-angle, 0, 0))
                x, y, z = labels.WALL[part.name]
                if side == "R" and slot.startswith("thigh"):
                    x = -x
                body = body.translate((-x, -y, -z))
                if part.name == "boot":
                    body = body.rotate((-90, 0, 0))
                elif z > 0:
                    body = body.rotate((0, 180, 0))
                face = {"front": "F", "back": "B"}.get(part.name.split("_")[-1], "")
                check_code(body, side+face)
                seen.append(side+face)
        assert sorted(seen) == sorted(["LF", "LB", "RF", "RB"]*2 + ["L", "R"]*3 + ["F", "B"]*2)
