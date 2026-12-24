"""Isolated print-in-place coupon. Geometric checks, no friction model."""
from studies.tension import knee
from armature import contact, fit
from armature.solids import box


def test_tension_coupon():
    a, b, guard = knee.pieces().values()
    assert len((a+b).decompose()) == 2
    for name, mesh in knee.pieces().items():
        assert len(mesh.decompose()) == 1
        assert fit.printability(mesh) == (0, [])
        contact.require(name, mesh)
    # Ball is blocked in both normal directions and through the mouth.
    for delta in [(0, 0, 2), (0, 0, -2), (0, 4, 0)]:
        assert (a.translate(delta) ^ b).volume() > .1
    for bend in range(-90, 91, 10):
        pose = a.rotate((bend, 0, 0))
        assert pose.min_gap(b, 1) > .39
        assert pose.min_gap(guard, 2) > 1.25


def test_guard_seating():
    a, b, guard = knee.pieces().values()
    # Only the spring pads should interfere on a straight press.
    pads = box(-7, 7, -1.06, 1.06, -6, 6)
    for step in range(41):
        at = guard.translate((0, 0, -step/5))
        assert (at ^ a).volume() < 1e-6
        assert ((at ^ b) - pads).volume() < 1e-6
    patches = (guard ^ b).decompose()
    assert len(patches) == 2 and all(p.volume() > 8 for p in patches)
    # Offset a rigid cheek until the bearing first touches the ball.
    cheek = b ^ box(0, 9, -5, 5, -4, 4)
    assert (cheek.translate((-.39, 0, 0)) ^ a).volume() < 1e-6
    assert (cheek.translate((-.42, 0, 0)) ^ a).volume() > 0
    assert knee.CHEEK - knee.PAD - knee.GAP > .3
