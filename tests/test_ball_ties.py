"""Each ball must stay attached to its own skippable part on the first layer."""
import pytest

from armature import ball_ties, catalog, fit, slicing
from armature.scale import S
from armature.solids import box, read_stl, rod, union, write_stl
from studies.shoulder import x1c_batch


@pytest.mark.parametrize("name,count", [
    ("chest", 3), ("pelvis", 2), ("thigh", 1), ("shin", 1), ("upper_arm", 1),
])
def test_tie_connects_at_bed_only(name, count):
    part = catalog.bone(name, supports=True).scale(S)
    z = part.bounding_box()[2]
    assert len(part.slice(z + .1).decompose()) == 1 + count
    tied = ball_ties.attach(name, part)
    assert len(tied.slice(z + .1).decompose()) == 1
    assert len(tied.decompose()) == 1
    extra = tied - part
    assert extra.volume() > 0
    assert fit.printability(tied) == (0, [])
    assert tied.bounding_box() == pytest.approx(part.bounding_box())

    # Only the sacrificial grips may rise above the original single layer.
    grip = ball_ties._tie(.2).trim_by_plane((0, 0, 1), .2)
    grips = union(grip.rotate((0, 0, angle)).translate((x, y, z))
                  for x, y, angle in ball_ties.anchors(name))
    assert len(grips.decompose()) == count
    assert (grips - extra).volume() < 1e-7
    assert grips.min_gap(part, 1) >= .5
    assert (extra - grips).bounding_box()[5] <= z + .20001


@pytest.mark.parametrize("height", [.2, .24])
def test_grip_rises_sideways_from_the_original_pad(height):
    original = box(0, 7.2, -1, 1, 0, height) + rod(1.65, (4.15, 2, 0), "z", height)
    tie = ball_ties._tie(height)
    assert (original - tie).volume() < 1e-7
    added = tie - original
    assert added.bounding_box()[2] == pytest.approx(height)
    assert added.bounding_box()[5] == pytest.approx(height + 1.6)
    for dz in (.001, .1, .7, 1.5):
        section = added.slice(height + dz)
        assert section.bounds() == pytest.approx((3.25, 1.55 + dz, 4.85, 3 + dz))
    assert (added.slice(height + .001) - original.slice(height / 2)).is_empty()


def test_pla_copy_only(tmp_path):
    p = tmp_path / "thigh.stl"
    write_stl(catalog.bone("thigh", supports=True).scale(S), p)
    original = p.read_bytes()
    plate = slicing.plates()["figure_bones"] | {"parts": [str(p.with_suffix(""))]}
    tied, = slicing.prepared_files(plate, tmp_path, .2)
    assert len(read_stl(tied).slice(.1).decompose()) == 1
    assert slicing.prepared_files(plate | {"filament": "petg"}, tmp_path, .2) == [p]
    assert p.read_bytes() == original


def test_x1c_skippable_parts(monkeypatch, tmp_path):
    monkeypatch.setattr(slicing, "STL", tmp_path)
    for entry in slicing.plates()["figure_bones"]["parts"]:
        path = tmp_path / (entry.split()[0] + ".stl")
        path.parent.mkdir(exist_ok=True)
        path.touch()
    for shade in x1c_batch.COLORS:
        plate = x1c_batch.batch(shade)
        names = plate["object_names"]
        assert len(names) == len(set(names)) == 26
        assert sum(len(ball_ties.anchors(n.split("-")[2])) for n in names) == 22
        assert plate["process"]["exclude_object"] == "1"
