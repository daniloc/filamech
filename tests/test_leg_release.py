"""Service both halves with the same straight-ended 2 mm hex key."""
from math import cos, radians, sin, sqrt, tan

import pytest

from armature import catalog, sets, shells, skeleton
from armature.scale import S
from armature.sets import sleek
from armature.solids import box, rod
from studies.maintenance import plate


def check_pair(armor, site, hand):
    thigh = site == "thigh"
    front, rear = [p.marked(hand).scale(S) for p in armor.worn[site][:2]]
    bone = catalog.bone(site).scale(S)
    if thigh:
        bone = bone.rotate((0, 90, 0))
    # Work in a left-leg frame, including the off-centre thigh port.
    if hand == "right":
        front, rear = [m.mirror((1, 0, 0)) for m in (front, rear)]
    seam = 0 if thigh else shells.MID*S
    y = skeleton.LEG_PORTS[0][1]*S
    inner = (skeleton.TOP+.3 if thigh else 5.3)*S
    stop = inner + .9
    # Insertion corridor at any clocking. The stop is solid, and the
    # key has a bearing surface on both panels just beyond the stop.
    for sign in ([1] if thigh else [1, -1]):
        f, b = (front, rear) if sign == 1 else (front.mirror((1, 0, 0)), rear.mirror((1, 0, 0)))
        key = rod(2/sqrt(3), (stop+.05, y, seam+1.2), "x", 20, 96)
        assert key.min_gap(f, 1) > .04
        assert key.min_gap(b, 1) > .13
        for m, x0, x1, z0, z1 in [
                (f, inner+.01, stop-.01, .2, 2.5),
                (f, stop, stop+1.2, 2.51, 3.3),
                (b, stop, stop+1.2, -.9, -.11)]:
            seat = box(x0, x1, y-.8, y+.8, seam+z0, seam+z1)
            assert (seat-m).volume() < 1e-5, (site, hand, sign)
        # Rock the short end about the rear edge. Put one hex corner on
        # the fulcrum and let the opposite corner lift the front panel.
        pivot = b.ray_cast((25, y, seam-.11), (0, y, seam-.11))[0].position[0] + .04
        r, x0 = 2/sqrt(3), stop+.05
        for deg in range(0, 26, 5):
            a = radians(deg)
            rise = (pivot-x0)*tan(a)
            key = rod(r, (0, 0, 0), "x", 16, 6).rotate((0, deg, 0))
            key = key.translate((x0+r*sin(a), y, seam-.1+rise+r*cos(a)))
            lift = max(0, rise+2*r*cos(a)-2.6)
            assert (key ^ b).volume() < 1e-6
            assert (key ^ f.translate((0, 0, lift))).volume() < 1e-6
        assert lift > .3
    # With the front removed, the lower hole leads to both rear prongs.
    x = shells.MID*S if thigh else 0
    y = skeleton.LEG_PORTS[1][1]*S
    punch = rod(2/sqrt(3), (x, y, 0), "z", 20, 6)
    assert punch.min_gap(bone, 1) > .5
    tips = (punch ^ rear).decompose()
    assert len(tips) == 2 and all(t.volume() > 1 for t in tips)


@pytest.mark.parametrize('style', ['sleek', 'hero', 'gem', 'maintenance'])
def test_leg_release(style):
    if style == 'maintenance':
        pairs = plate.sets()
    else:
        armor = sleek.build(gem=True) if style == 'gem' else sets.load(style)
        pairs = [(hand, armor) for hand in ('left', 'right')]
    for hand, armor in pairs:
        for site in ('thigh', 'shin'):
            check_pair(armor, site, hand)
