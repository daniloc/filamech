"""R4 uses rigid positions and interference as proxies, not a spring simulation."""
from armature import contact, fit
from armature.solids import box, union
from studies.tension import leg, leg_plate


def test_r4_print_and_capture():
    for group in ('Frame', 'Shin', 'Trim'):
        for name, mesh in leg_plate.meshes(group):
            bodies = mesh.decompose()
            assert len(bodies) == (2 if name == 'captive_knee' else 1)
            contact.require(name, mesh)
            for body in bodies:
                assert body.volume() > 0
                assert fit.printability(body) == (0, [])
    a, b = leg.thigh(), leg.shin()
    assert a.min_gap(b, 1) > .39
    for step in range(0, 91, 10):
        assert (a.rotate((0, step, 0)) ^ b).volume() < 1e-6
    for delta in [(0, 0, 2), (0, 0, -2), (0, 4, 0)]:
        assert (a.translate(delta) ^ b).volume() > .1


def test_r4_indexing_and_armor_travel():
    a, b, guard = leg.thigh().rotate((0, 90, 0)), leg.shin(), leg.guard()
    armor = union(leg.thigh_shells())
    cheek = b ^ box(0, 10, -6, 5, -5, 5)
    for angle in (0, 22.5, 45, 67.5, 90, 105, 120):
        pose = a.rotate((-angle, 0, 0))
        shell = armor.rotate((-angle, 0, 0))
        assert (pose ^ b).volume() < 1e-6
        assert (shell ^ b).volume() < 1e-6
        assert min(pose.min_gap(guard, 1), shell.min_gap(guard, 1)) > .7
        # A cheek translated .30 mm clears at each seat and meets the
        # raised land halfway to the next seat.
        overlap = (pose ^ cheek.translate((-.30, 0, 0))).volume()
        if angle % 45 == 0:
            assert overlap < 1e-6
        elif angle % 45 == 22.5:
            assert overlap > .03
    for turn in [(30, 0, 0), (-30, 0, 0), (0, 0, 30), (0, 0, -30)]:
        foot = leg.boot().translate((0, leg.L, 0)).rotate(turn).translate((0, -leg.L, 0))
        assert foot.min_gap(guard, 1) > .6


def test_r4_retention_and_pad_contact():
    guard, shin, key = leg.guard(), leg.shin(), leg.pin()
    pads = box(-7, 7, -1.06, 1.06, -5, 5)
    for step in range(19):
        moving = guard.translate((0, 0, step * .5))
        assert ((moving ^ shin) - pads).volume() < 1e-6
    assert len((guard ^ shin).decompose()) == 2
    assert key.min_gap(shin, 1) > .3
    # Split the rigid head and shaft from the flexing catches. The barb
    # sits close to the outside corner of the hole when it springs open.
    rigid = key ^ box(-7.8, 12, -24, -15, -2, 2)
    assert rigid.min_gap(guard, 1) > .25
    assert (key ^ guard).is_empty()
    # A straight lift hits the pin. A straight pull on the pin meets
    # the catches unless the two ends are squeezed together.
    assert (guard.translate((0, 0, 1)) ^ key).volume() > .1
    assert (key.translate((1, 0, 0)) ^ guard).volume() > .01
    tip = key ^ box(-11, -8, leg.AXLE, leg.AXLE+3, -1, 1)
    # The channel has a constant section along X. Both halves of the
    # barb must pass it while there is still space in the center slit.
    assert (tip - leg.bore()).volume() > .1
    squeezed = tip.translate((0, -.30, 0))
    assert (squeezed - leg.bore()).is_empty()
    assert squeezed.bounding_box()[1] - leg.AXLE > .12
    assert squeezed.min_gap(guard, 1) > .25
