"""The designer uses the same limits as the stock armor. Check corners of the slider ranges and mixed kits."""
import io
import json
import zipfile
from dataclasses import replace

import pytest

from armature import armory, ridge, sets
from armature.fit import Figure, bone, overlap, printability
from armature.parts import TURN
from armature.scale import S
from armature.solids import read_stl

SITES = ("chest", "chest_back", "upper_arm", "forearm", "thigh", "shin")
SIZES = [(0, 0, 3), (10, 10, 0), (10, 0, 2), (0, 10, 3), (6, 5, 2)]


@pytest.mark.parametrize("width,depth,vents", SIZES)
@pytest.mark.parametrize("site", SITES)
def test_printable(site, width, depth, vents):
    p = ridge.parts(site, width, depth, vents, site == "chest")[0]
    mounted = p.solid.rotate(TURN.get(site, (0, 0, 0)))
    assert overlap(mounted, bone("chest" if site == "chest_back" else site)) < 4.5
    assert len(p.solid.decompose()) == 1
    m = next(iter(p.prints().values())).scale(S)
    assert len(m.decompose()) == 1
    assert printability(m) == (0, [])


@pytest.mark.parametrize("base", ["sleek", "hero"])
@pytest.mark.parametrize("mix", ["all", "limbs", "body", "alternating", "opposite"])
def test_largest_parts_in_motion(base, mix):
    stock = sets.load(base)
    custom = {k: ridge.parts(k, 10, 10, 0) for k in SITES}
    if mix == "limbs":
        for site in ("chest", "chest_back"):
            del custom[site]
    elif mix == "body":
        for site in ("upper_arm", "forearm", "thigh", "shin"):
            del custom[site]
        custom["upper_arm"] = sets.load("sleek").worn["upper_arm"]
    elif mix == "alternating":
        for site in ("chest", "forearm", "shin"):
            del custom[site]
    elif mix == "opposite":
        for site in ("chest_back", "thigh"):
            del custom[site]
        custom["upper_arm"] = sets.load("sleek").worn["upper_arm"]
    fig = Figure(replace(stock, worn=stock.worn | custom))
    assert overlap(fig.armor.on("chest"), fig.armor.on("chest_back")) < .01
    for raise_by in (0, 45, 75, 90, 100):
        for forward in range(0, 360, 45):
            assert fig.arm(raise_by, forward, padded=True) < .3
    for bend in (-25, 0, 45, 75, 90):
        assert fig.elbow(fig.armor.on("forearm"), bend, 90, 0, padded=True) < .3
    for out in (0, 45, 90):
        for kick in (-60, -30, 0, 30, 60, 90, 100):
            assert max(fig.leg(out, kick)) < .3
    for bend in (-10, 0, 30, 60, 90):
        for twist in (0, 30):
            assert fig.knee(bend, twist) < .3
    for pitch, roll in ((-27, 0), (27, 0), (0, 30), (0, -30)):
        assert fig.ankle(stock.end("foot"), pitch, roll) < 1.5
    for nod in (-25, 0, 25):
        assert fig.head(stock.end("head"), nod=nod) < 1.5


def test_print_bundle(tmp_path):
    slots = {k: ["sleek", 6, 5, 2, 1, 0] for k in armory.SLOTS}
    slots["upper_armR"] = ["ridge", 2, 10, 3, 0, 1]
    slots["chest"] = ["hero", 6, 5, 2, 0, 0]
    slots["shinL"] = ["bare", 2, 2, 2, 1, 2]
    design = dict(version=1, palette=["#112233", "#abcdff", "#998877", "#000000", "#ffffff"], slots=slots)
    with zipfile.ZipFile(io.BytesIO(armory.kit(design, list(slots)))) as archive:
        assert json.loads(archive.read("design.json")) == design
        assert not any("shinL" in k for k in archive.namelist())
        assert len([k for k in archive.namelist() if k.startswith("trim-998877/chest-")]) == 3
        for name in archive.namelist():
            if name.endswith(".stl"):
                m = read_stl(archive.extract(name, tmp_path))
                assert not m.is_empty() and len(m.decompose()) == 1, name
                assert m.bounding_box()[2] == pytest.approx(0, abs=.0001)
        actual = read_stl(tmp_path / "secondary-abcdff/upper_armR-shoulder.stl")
        expected = ridge.parts("upper_arm", 2, 10, 3)[0].prints()["shoulder_right"].scale(S)
        assert actual.volume() == pytest.approx(expected.volume(), rel=1e-5)
        assert actual.bounding_box()[:2] == pytest.approx(expected.bounding_box()[:2])


def test_rejects_invalid_and_display_only_parts():
    for bad in (("hero", 6, 5, 2, 0, 0), ("ridge", 11, 2, 2, 0, 0), ("ridge", 0, 0, 200, 0, 0)):
        with pytest.raises(ValueError):
            armory.preview("upper_armL", bad)


@pytest.mark.parametrize("mark", ["01", "23", "45", "67", "89"])
def test_shoulder_engraving_reads_from_both_sides(mark):
    spec = ["ridge", 0, 0, 3, 0, 0, mark]
    left = armory.resolve("upper_armL", spec)[0]
    right = armory.resolve("upper_armR", spec)[0]
    plain = ridge.parts("upper_arm", 0, 0, 0)[0].solid
    # The asymmetric shoulder is mirrored. Its lettering, centered at x=1, is not.
    a = plain - left.solid
    b = (plain - right.solid).mirror((1, 0, 0)).translate((2, 0, 0))
    assert a.volume() > 1 and (a - b).volume() < .001 and (b - a).volume() < .001
    for p, side in [(left, "left"), (right, "right")]:
        shape = p.prints()[f"shoulder_{side}"].scale(S)
        assert len(shape.decompose()) == 1 and printability(shape) == (0, [])
