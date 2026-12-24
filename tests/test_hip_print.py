"""The waist edge of each hip half is the print bed."""
import pytest

from armature import fit, sets
from armature.leg_profiles import PROFILES, parts
from armature.scale import S
from armature.sets import sleek
from armature.solids import box


def test_growing_floating_sliver_cannot_support_itself():
    # One solid with a thin toe hanging from a bridge. The first layer of
    # the toe cannot take a nozzle line, but the next layer can.
    post = box(0, 1, 0, 1, 0, 2)
    roof = box(0, 4, 0, 1, 1.6, 2)
    toe = box(3, 3.2, 0, 1, .4, 1) + box(3, 4, 0, 1, .6, 2)
    floating, starts = fit.printability(post + roof + toe)
    assert not floating and starts == [.7]


@pytest.mark.parametrize("style", ["hero", "sleek", "gem", "edited", "edited_gem"])
def test_waist_grows_from_one_printed_foot(style):
    if style.startswith("edited"):
        profile = PROFILES["pelvis"]
        values = [hi for _, hi in profile.limits[:9]] + [20]*3 + [0, 1, 0]
        pair = parts("pelvis", values, style == "edited_gem")
    else:
        armor = sleek.build(gem=True) if style == "gem" else sets.load(style)
        pair = armor.worn["pelvis"][:2]
    for p in pair:
        m = p.print_for("").scale(S)
        bed = m.bounding_box()[2]
        # The plug web starts at 2 mm. Until then, no other island belongs
        # here, even if the first few slices are narrower than a nozzle.
        for layer in (.12, .20, .24):
            for i in range(int(2 / layer)):
                z = bed + (i + .5)*layer
                assert len(m.slice(z).decompose()) == 1, (p.name, layer, z-bed)
