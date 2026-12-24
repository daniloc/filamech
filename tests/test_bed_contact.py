"""A brim that stays on the bed cannot hold a part through a pinprick."""
import pytest

from armature import contact, fit, slicing
from armature.scale import S
from armature.solids import box, write_stl
from studies.maintenance import plate


def narrow():
    return (box(-9, 9, -9, 9, 0, .2) + box(-1, 1, -1, 1, .2, 1)
            + box(-5, 5, -5, 5, 1, 30))


def test_brim_cannot_hide_a_narrow_attachment():
    part = narrow().translate((10, 5, -7))
    report = contact.measure(part)
    assert report.foot == pytest.approx(324)
    assert report.attached == pytest.approx(4)
    assert report.required == pytest.approx(30)
    with pytest.raises(contact.WeakContact, match="continuous bed contact"):
        contact.require("bad", part)


def test_check_each_body_and_allow_small_inserts():
    contact.require("insert", box(0, 2, 0, 2, 0, 3))
    with pytest.raises(contact.WeakContact):
        contact.require("pair", box(12, 60, 0, 50, 0, 20) + narrow())
    with pytest.raises(contact.WeakContact):
        contact.require("loose", box(0, 5, 0, 5, 0, 3) + box(8, 10, 0, 2, .4, 3))


def test_broad_top_also_needs_a_proportional_foot():
    part = box(0, 5, 0, 5, 0, 2) + box(0, 20, 0, 20, 2, 5)
    assert contact.measure(part).required == pytest.approx(100)
    with pytest.raises(contact.WeakContact):
        contact.require("top heavy", part)


def test_slice_stops_before_studio_for_an_old_stl(tmp_path, monkeypatch):
    path = tmp_path / "old.stl"
    write_stl(narrow(), path)
    monkeypatch.setattr(slicing, "STUDIO", tmp_path)
    with pytest.raises(contact.WeakContact, match="old.stl"):
        slicing.cut("old", {"parts": [str(path.with_suffix(""))]})


def test_maintenance_faces_and_knee_motion():
    for hand, armor in plate.sets(bell=True):
        fig = fit.Figure(armor)
        for bend in (-10, 0, 30, 60, 90):
            for twist in (-30, 0, 30):
                assert fig.knee(bend, twist) < .3, (hand, bend, twist)
        for part in armor.parts():
            printed = part.print_for(hand).scale(S)
            contact.require(part.name, printed)
            if part.name in ("shin_front", "shin_back"):
                # Inspect the shell itself, with the brim and support webs removed.
                bare = part.marked(hand).rotate((-90, 0, 0)).scale(S)
                assert contact.measure(bare).attached > (58 if part.name == "shin_front" else 37)


@pytest.mark.parametrize("height", [14, 48, 90])
@pytest.mark.parametrize("gem", [True, False])
def test_wide_visor_keeps_two_broad_feet(height, gem):
    from armature.end_profiles import PROFILES, parts

    _, insert = parts("head", PROFILES["head"].defaults + [0, 192, height, 8, 18], gem)
    mesh = insert.print_for("").scale(S)
    contact.require("wide visor", mesh)
    assert len(mesh.slice(mesh.bounding_box()[2]+.1).decompose()) == 2
