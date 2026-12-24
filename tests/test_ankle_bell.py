"""The side of the ankle needs a continuous wall underneath the seam cover."""
from armature import fit, sets, skeleton
from armature.scale import real
from armature.sets import sleek
from armature.solids import box
from studies.maintenance import plate


def check_ankle_wall(armor):
    # Probe the rear shell alone so the front overlap cannot mask a missing wall.
    back = next(p.solid for p in armor.worn["shin"] if p.name == "shin_back")
    y = -skeleton.LEG
    wall = box(11.2, 11.2 + real(.84), y + real(.1), y + real(2), -1.2, -.7)
    assert (wall + wall.mirror((1, 0, 0)) - back).volume() < 1e-5, armor.key


def test_stock_ankle_walls():
    for armor in [sets.load("hero"), sets.load("sleek"), sleek.build(gem=True)]:
        check_ankle_wall(armor)


def test_maintenance_bell():
    for hand, armor in plate.sets(bell=True):
        check_ankle_wall(armor)
        front, back = armor.worn["shin"]
        assert fit.overlap(front.solid, back.solid) < .01
        fig = fit.Figure(armor)
        assert fig.shin.bounding_box()[0] > -skeleton.HIP_X
        for pitch, roll in ((-27, 0), (0, 0), (27, 0), (0, -30), (0, 30)):
            assert fig.ankle(armor.end("foot"), pitch, roll) < 1.5, (hand, pitch, roll)
        for panel in armor.worn["shin"]:
            mesh = panel.print_for(hand)
            assert len(mesh.decompose()) == 1
            assert fit.printability(mesh, real(.24)) == (0, [])
