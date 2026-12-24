"""Single test socket with independent finger tips and removable webs."""
from armature import catalog, fit, joint, skeleton
from armature.scale import S
from armature.solids import box, read_stl, write_stl
from studies.shoulder import four_finger as trial


def test_four_separate_tips_with_original_keyhole_and_grip():
    part = trial.socket()
    assert len(part.decompose()) == 1
    tips = (part ^ box(-9, 9, -4, 5, -8, 8)).decompose()
    assert len(tips) == 4 and all(t.volume() > 10 for t in tips)
    stock = skeleton.up(joint.coupons()[1]).scale(S)
    removed = stock - part
    assert removed.volume() > 0 and (part - stock).volume() < 1e-6
    assert removed.bounding_box()[1] >= -5.001
    for tip in tips:
        # Every finger keeps a portion of the full-thickness retaining lip.
        assert tip.bounding_box()[4] > 2.29


def test_socket_with_tabs_is_one_print(tmp_path):
    path = tmp_path / 'socket.stl'
    write_stl(trial.coupon(), path)
    m = read_stl(path)
    assert len(m.decompose()) == 1
    assert fit.printability(m) == (0, [])
    # Each tab has three little contacts on each side of its web.
    for z in (3.1, 3.7):
        assert len([p for p in m.slice(z).decompose() if .4 < p.area() < .5]) == 6


def test_breakaway_has_four_narrow_contacts_outside_ball_sweep(tmp_path):
    part = trial.breakaway()
    socket = trial.socket()
    assert (socket - part).volume() < 1e-6
    extra = part - socket
    assert len(extra.decompose()) == 4
    for pad in extra.decompose():
        x0, _, z0, x1, _, z1 = pad.bounding_box()
        assert x0 > 4.1 or x1 < -4.1
        assert trial.MID-.401 < z0 < z1 < trial.MID+.401
    a, b = (extra.slice(trial.MID + d) for d in (-.1, .1))
    assert len((a ^ b).decompose()) == 4
    assert abs((a ^ b).area() - 4*.84*.22) < 1e-5
    path = tmp_path / 'breakaway.stl'
    write_stl(part, path)
    m = read_stl(path)
    assert len(m.decompose()) == 1
    assert fit.printability(m) == (0, [])


def test_r4_limb_cups_match_coupon_and_preserve_mounts_and_distal_ends(tmp_path):
    reference = trial.breakaway()
    cup = box(-8, 8, -5.01, 4, -5, 5)
    for name in ("upper_arm", "forearm", "thigh", "shin"):
        stock = skeleton.BONES[name][1]().scale(S)
        part = trial.breakaway(stock)
        assert ((part - reference) ^ cup).volume() < 1e-6
        assert ((reference - part) ^ cup).volume() < 1e-6
        assert ((stock - part) - cup).volume() < 1e-6
        assert ((part - stock) - cup).volume() < 1e-6
        path = tmp_path / (name + ".stl")
        write_stl(part, path)
        m = read_stl(path)
        assert len(m.decompose()) == 1
        assert fit.printability(m) == (0, [])


def test_r5_joins_each_pair_at_the_root_and_keeps_the_r4_tips(tmp_path):
    control, braced = trial.socket(), trial.socket(braced=True)
    webs = braced - control
    assert (control - braced).volume() < 1e-6
    assert len(webs.decompose()) == 2
    # Only restore stock material behind the ball. A slightly oversize
    # vertical cylinder bounds the sphere, and +Y insertion is farther away.
    keep_out = trial.rod(joint.R*S + .15, (0, 0, -5), "z", 10, 144)
    assert (webs ^ keep_out).volume() < 1e-6
    assert webs.bounding_box()[4] < -2
    tips = braced ^ box(-9, 9, -2, 5, -8, 8)
    assert len(tips.decompose()) == 4
    assert all(t.bounding_box()[4] > 2.29 for t in tips.decompose())
    for name in ("upper_arm", "forearm", "thigh", "shin"):
        stock = skeleton.BONES[name][1]().scale(S)
        r4 = trial.breakaway(stock)
        r5 = trial.breakaway(stock, braced=True)
        assert (r4 - r5).volume() < 1e-6
        assert ((r5 - r4) - stock).volume() < 1e-6
        assert ((r5 - r4) - webs).volume() < 1e-6
        assert (webs - (r5 - r4)).volume() < 1e-6
        path = tmp_path / (name + ".stl")
        write_stl(r5, path)
        mesh = read_stl(path)
        assert len(mesh.decompose()) == 1
        assert fit.printability(mesh) == (0, [])


def test_production_bones_match_r5_with_contacts_only_for_printing():
    parts = catalog.printables()
    for name, (_, make, *_) in skeleton.BONES.items():
        stock = make().scale(S)
        limb = name in ("upper_arm", "forearm", "thigh", "shin")
        assembled = trial.socket(stock, braced=True) if limb else stock
        printed = trial.breakaway(stock, braced=True) if limb else stock
        for actual, expected in [(catalog.bone(name).scale(S), assembled),
                                 (parts["skeleton/" + name], printed)]:
            assert (actual - expected).volume() < 1e-6
            assert (expected - actual).volume() < 1e-6
