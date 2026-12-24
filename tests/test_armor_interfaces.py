"""Fit checks from the first printed custom gem kit, in the mounted frames."""
import numpy as np
import pytest

from armature import armory, plugs, sets, shells
from armature.fit import Figure, bone, overlap
from armature.scale import S, real
from armature.skeleton import ARM_PORTS, LEG_PORTS, TOP
from armature.solids import box


@pytest.mark.parametrize("style", ["sleek", "gem", "ridge", "hero"])
def test_gauntlet_has_two_separated_bands_of_contact(style):
    spec = [style, 5, 5, 0, 1, 0]
    if style == "gem":
        spec += [134, 134, 145, 183, 161, 166, 0, 78, 152, 40, 40, 40, 0, 1, 0]
    sleeve = armory.resolve("forearmL", spec)[0].solid
    arm = bone("forearm")
    contact = (arm ^ sleeve).decompose()
    assert len(contact) == 8
    for patch in contact:
        x, y, z, right, high, front = patch.bounding_box()
        assert .16 < (right-x)*S < .20
        assert 1.5 < (high-y)*S < 2.2
        assert -34 < y < high < -20
        assert z*front > 0
    for slide in range(0, 24, 2):
        assert overlap(arm, sleeve.translate((0, -slide, 0))) < 4.5


@pytest.mark.parametrize("style", ["sleek", "gem", "ridge"])
def test_shoulder_plug_foot_and_flexure(style):
    part = armory.resolve("upper_armL", [style, 5, 5, 0, 1, 0])[0]
    pad = part.solid
    y, root = ARM_PORTS[0][1], TOP+.2
    def width(z):
        return pad.ray_cast((0, y, z), (5, y, z))[0].position[0]
    assert width(root+real(.45)) > plugs.PLUG_R+real(.4)
    assert width(root-.1) == pytest.approx(plugs.PLUG_R)
    # The split starts with a rounded end. The rib begins well past it.
    assert 0 < width(root-plugs.SLOT_FROM-.05) < plugs.SLOT/2
    assert width(root-real(2)) == pytest.approx(plugs.SLOT/2)
    contact = (bone("upper_arm") ^ pad).decompose()
    assert len(contact) == 2
    for patch in contact:
        assert (root-patch.bounding_box()[5])*S >= 3.6


@pytest.mark.parametrize("style", ["sleek", "gem", "hero", "ridge"])
def test_torso_covers_clear_the_back_and_the_ribs(style):
    front, back = [armory.resolve(site, [style, 5, 5, 0, 1, 0])[0].solid
                   for site in ("chest", "chest_back")]
    # Measure against the real rounded wedge, which projects beyond the
    # straight line from the waist to the upper chest.
    ribs = bone("chest") ^ box(-22, 22, 1, 23, -10, 10)
    assert back.min_gap(ribs, 1)*S > .33
    for slide in np.arange(0, 3.1, .5):
        assert front.min_gap(back.translate((0, 0, -slide)), 1)*S > .2
    for side in (-1, 1):
        for y in (2, 8, 15):
            z = shells.TORSO_SEAM[1] - real(1.5)
            outer, inner = front.ray_cast((side*25, y, z), (0, y, z))
            assert abs(outer.position[0]-inner.position[0])*S == pytest.approx(.6)


def test_nodding_with_head_turned_clears_shoulder_deck():
    armor = sets.load("sleek")
    fig = Figure(armor)
    for nod in (-25, 25):
        for turn in range(0, 181, 15):
            assert fig.head(armor.end("head"), nod=nod, turn=turn) < .01


@pytest.mark.parametrize("site,style", [
    ("upper_armL", "sleek"), ("upper_armL", "gem"), ("upper_armL", "ridge"),
    ("thighL", "sleek"), ("thighL", "gem"), ("thighL", "ridge"), ("thighL", "hero"),
])
def test_low_plugs_print_on_both_prongs_without_a_web(site, style):
    shoulder = site == "upper_armL"
    part = armory.resolve(site, [style, 5, 5, 0, 1, 0])[0 if shoulder else 1]
    y = ARM_PORTS[0][1] if shoulder else LEG_PORTS[1][1]
    bed = y - plugs.FLAT
    assert part.solid.bounding_box()[1] == pytest.approx(bed)
    axis = 0 if shoulder else shells.MID
    assert (part.supports ^ box(axis-3, axis+3, bed-.1, y, -5, 5)).is_empty()
    for hand in ("left", "right"):
        printed = part.print_for(hand)
        assert printed.bounding_box()[2] == pytest.approx(bed)
        center = axis if hand == "left" else -axis
        # Across the first layer through the middle of the bone, only
        # the two feet should print. No brim or tooth can bridge the slot.
        station = box(center-3, center+3, -2, 2, bed-.1, bed+real(.2))
        feet = sorted(p.bounding_box() for p in (printed ^ station).decompose())
        assert len(feet) == 2
        assert (feet[1][0]-feet[0][3])*S == pytest.approx(.6)
        for x, low, z, right, high, _ in feet:
            assert z == pytest.approx(bed)
            assert (right-x)*S > .6 and high-low == pytest.approx(4)


@pytest.mark.parametrize("style", ["sleek", "gem", "hero"])
def test_rear_shoulder_wall_is_wide_enough_to_print(style):
    """Three layers of it had no plastic: the wall was 0.33 between the bone's fitting room and the arm's swing."""
    part, = [p for p in armory.resolve("chest_back", [style, 5, 5, 0, 1, 0]) if p.color == "armor"]
    solid = part.solid.rotate((90, 0, 0)).scale(S)       # layers are now square to z
    for up in np.arange(10, 13, .2):
        layer = solid.slice(shells.TORSO_TOP*S - up)
        thin = layer - layer.offset(-.22).offset(.24)
        lost = [q.area() for q in thin.decompose()
                if q.area() > .05 and max(abs(q.bounds()[0]), abs(q.bounds()[2])) > 9]       # smaller specks are corners
        assert sum(lost) < .1, f"{up:.1f} mm above the bed, {sum(lost):.2f} mm2 is narrower than a line"
