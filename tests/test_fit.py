"""Does everything still move, seat and print? These run for every armor set in armature/sets, so a new set is covered as it is added.

Tolerances are overlap volumes in mm3. A failure names the pose: look there first.
"""
import dataclasses

import pytest
from manifold3d import Manifold

from armature import catalog, connectors, contact, joint, rings, sets, walls
from armature import skeleton as K
from armature.fit import Figure, bone, overlap, printability, squeeze, tilt_limit, tip_gaps
from armature.joint import ball_end, cup_end
from armature.reach import KNEE_BACK
from armature.scale import S, real

CLEAR = 0.3            # surfaces brushing; nothing you could feel
BRUSH = 1.5            # touching at the very end of a range
RIBS = 4.5             # crush ribs biting on purpose (they are a real 0.3 mm, so larger in design units)

FIGURES = {s.key: Figure(s) for s in sets.all_sets()}


@pytest.fixture(params=FIGURES, scope="module")
def fig(request):
    return FIGURES[request.param]


def ends(kind):
    return [pytest.param(FIGURES[s.key], e, id=e.key) for s in sets.all_sets() for e in s.ends if e.kind == kind]


# ---------------------------------------------------------------- bare skeleton


@pytest.mark.parametrize("raised", [0, 10, 45, 90, 135, 180])
def test_shoulder_is_free(raised):
    at = (K.CHEST_W / 2 + K.NECK_STEM, K.SHOULDER_Y, 0)
    for forward in (0, 45, 90, 180, 270):
        arm = bone("upper_arm").rotate((0, 90, 0)).rotate((0, 0, raised)).rotate((-forward, 0, 0)).translate(at)
        assert overlap(arm, bone("chest")) < squeeze() + CLEAR, f"forward {forward}"


@pytest.mark.parametrize("out", [0, 45, 90])
def test_hip_is_free(out):
    for kicked in (-90, 0, 90, 135):
        leg = bone("thigh").rotate((0, 90, 0)).rotate((0, 0, out)).rotate((-kicked, 0, 0)).translate((K.HIP_X, 0, 0))
        assert overlap(leg, bone("pelvis")) < squeeze() + CLEAR, f"kicked {kicked}"


def waist(turn, lift):
    chest = bone("chest").translate((0, 0, -K.BORE_Z)).rotate((0, turn, 0)).translate((0, lift, K.BORE_Z))
    return overlap(chest, bone("pelvis").translate((0, -K.WAIST_Y, K.BORE_Z - K.POST_Z)))


def test_waist_clicks_locks_and_releases():
    step = 360 // K.WAIST_CLICKS
    assert all(waist(a, 0) < CLEAR for a in range(0, K.WAIST_MAX + 1, step)), "binds while turning"
    assert all(waist(a, 1) > 3 for a in range(0, K.WAIST_MAX + 1, step)), "chest lifts off while in use"
    press = (K.WAIST_BUMP_H - K.WAIST_AIR) * S
    assert .2 <= press <= .31, "between clicks the bump must press the wall enough to drag, and not so much the lugs crack"
    assert all(waist(90, d) < CLEAR for d in (0, 1, 2, 5, 10, 14)), "can't be taken apart at a quarter turn"
    assert len(K.WAIST_ROWS) == 2 and all(K.LUG_Y0 < y < K.LUG_Y1 for y in K.WAIST_ROWS), "each lug carries two bumps"
    assert K.WAIST_DIMPLE_H * S <= press + .001, "a clicked bump must reach the bottom of its dimple, or the waist has play at rest"


def test_wrist_clicks_and_holds():
    forearm, hand = bone("forearm").translate((0, K.FOREARM, 0)), K.wrist_shaft()
    at = lambda turn, out: overlap(forearm, hand.rotate((0, turn, 0)).translate((0, -out, 0)))
    assert all(at(a, 0) < .05 for a in range(0, 360, 30)), "bumps miss their dimples"
    assert at(15, 0) > .1, "no click between stops"
    assert at(0, 1) > .3, "pulls straight out"


# ---------------------------------------------------------------- armor


def test_shells_seat_on_their_bones(fig):
    for site, name in (("chest", "chest"), ("chest_back", "chest"), ("pelvis", "pelvis"), ("thigh", "thigh"), ("shin", "shin"), ("forearm", "forearm"), ("upper_arm", "upper_arm")):
        assert overlap(fig.armor.on(site), bone(name)) < RIBS, site


def test_shells_do_not_overlap_each_other(fig):
    for site, parts in fig.armor.worn.items():
        shells = [p for p in parts if p.color == "armor"]
        for a, b in zip(shells, shells[1:]):
            assert overlap(a.solid, b.solid) < .01, f"{a.name} and {b.name}"
    assert overlap(fig.armor.on("chest"), fig.armor.on("chest_back")) < .01


def test_plugs_never_meet(fig):
    """For shells split into <site>_front and <site>_back, as the sets here are."""
    part = {p.name: p.solid for p in fig.armor.parts()}
    pair = lambda name: (part[f"{name}_front"], part[f"{name}_back"]) if {f"{name}_front", f"{name}_back"} <= set(part) else None
    if pair("pelvis"):
        gaps = tip_gaps(*pair("pelvis"), K.PELVIS_PORTS)
        assert len(gaps) == 1 and gaps[0] > 1.0, f"pelvis: {gaps}"
    for name, ports in (("chest", K.CHEST_PORTS), ("thigh", K.LEG_PORTS), ("shin", K.LEG_PORTS)):
        if pair(name):
            assert not tip_gaps(*pair(name), ports), f"two {name} plugs share a hole"


@pytest.mark.parametrize("raised", [0, 15, 30, 45, 60, 75, 90, 100, 135, 180])
def test_arm_swings_past_the_torso(fig, raised):
    for forward in range(0, 360, 45):
        assert fig.arm(raised, forward, padded=False) < CLEAR, f"bare arm, forward {forward}"
        if raised <= fig.armor.limits["arm_raise"]:
            assert fig.arm(raised, forward, padded=True) < CLEAR, f"with its pad, forward {forward}"


@pytest.mark.parametrize("out", [0, 45, 90])
def test_leg_kicks_past_the_hips_and_torso(fig, out):
    for kicked in (-60, -30, 0, 30, 60, 90, 100, 120):
        hips, torso = fig.leg(out, kicked)
        assert hips < CLEAR, f"hips, kicked {kicked}"
        assert kicked > 100 or torso < CLEAR, f"torso, kicked {kicked}"


def test_legs_clear_each_other(fig):
    for m in (fig.thigh, fig.shin):
        assert overlap(m.translate((K.HIP_X, 0, 0)), m.mirror((1, 0, 0)).translate((-K.HIP_X, 0, 0))) < CLEAR


@pytest.mark.parametrize("turn", [0, 30, K.WAIST_MAX])
def test_waist_turns_over_the_hips(fig, turn):
    assert overlap(fig.torso_over_hips(turn), fig.hips) < CLEAR


@pytest.mark.parametrize("bend", [-KNEE_BACK, 0, 30, 60, 90])
def test_knee_bends(fig, bend):
    for twist in (0, 30):
        assert fig.knee(bend, twist) < CLEAR, f"twist {twist}"


@pytest.mark.parametrize("fig,foot", ends("foot"))
def test_ankle_moves(fig, foot):
    roll = fig.armor.limits["ankle_roll"]
    for pitch, r in ((-27, 0), (-15, 0), (0, 0), (15, 0), (27, 0), (0, -roll), (0, roll)):
        assert fig.ankle(foot, pitch, r) < BRUSH, f"pitch {pitch}, roll {r}"


@pytest.mark.parametrize("fig,arm", ends("fore"))
def test_cannon_shrouds_the_elbow_without_blocking_it(fig, arm):
    elbow_moves(fig, arm.solid(), arm.bend_back)
    adapter = connectors.elbow_adapter()
    assert overlap(adapter, arm.solid()) < CLEAR, "adapter doesn't seat"
    assert overlap(adapter.translate((0, 1, 0)), arm.solid()) > 1, "adapter isn't held in"


def test_sleeve_shrouds_the_elbow_without_blocking_it(fig):
    elbow_moves(fig, fig.armor.on("forearm"), 25)


# ---------------------------------------------------------------- arms built from rings


@pytest.mark.parametrize("arm", rings.arms(), ids=lambda e: e.key)
def test_stack_fits_its_bone(fig, arm):
    forearm = bone("forearm")
    *stack, front = arm.parts
    for p in stack:
        bite = overlap(p.solid, forearm)
        for out in (0, 3, 8, 15, 25):
            assert overlap(p.solid.translate((0, -out, 0)), forearm) < max(RIBS, bite + CLEAR), f"{p.name} jams {out} mm from home"
    assert overlap(stack[0].solid.translate((0, 1, 0)), forearm) > overlap(stack[0].solid, forearm) + .5, "nothing stops the stack sliding up"
    for a, b in zip(arm.parts, arm.parts[1:]):
        assert overlap(a.solid, b.solid) < .01, f"{a.name} and {b.name}"
    if len(arm.hidden) > 1:       # it turns on an adapter in the wrist socket
        assert overlap(front.solid, forearm) < .01
        adapter = arm.hidden[1].solid
        assert .3 < overlap(adapter, front.solid) < RIBS, "the adapter doesn't grip"
        assert overlap(adapter, forearm) < .05
    else:                         # it twist-locks into the wrist
        turned = lambda a: front.solid.translate((0, K.FOREARM, 0)).rotate((0, a, 0)).translate((0, -K.FOREARM, 0))
        way = min((1, -1), key=lambda k: overlap(turned(k * 45), forearm))
        assert overlap(turned(way * 90), forearm) < .01 and overlap(turned(way * 90).translate((0, -6, 0)), forearm) < .01, "it doesn't go on"
        assert max(overlap(turned(way * a), forearm) for a in range(30, 91, 15)) < .05, "it catches while turning"
        assert overlap(front.solid, forearm) < .5, "it jams before it is home"
        assert overlap(front.solid.translate((0, -1, 0)), forearm) > .5, "nothing holds it on"
        assert overlap(turned(-way * 20), forearm) > .3, "nothing stops it turning too far"
    elbow_moves(fig, arm.solid(), arm.bend_back)


def test_spinner_turns_freely_and_holds():
    forearm, shaft = bone("forearm").translate((0, K.FOREARM, 0)), connectors.spinner_adapter()
    assert max(overlap(forearm, shaft.rotate((0, a, 0))) for a in range(0, 360, 5)) < .01, "catches while turning"
    assert overlap(forearm, shaft.translate((0, -1, 0))) > .1, "falls out"


def test_reactor_screws_home_and_holds():
    chest = bone("chest")
    lead = K.THREAD_STARTS * K.THREAD_PITCH
    high = (K._core_top() - K.BED - K.REACTOR_FLOOR) * S
    assert high > 5.5, "the core is meant to be tall"
    assert overlap(K.reactor(True), K._slope_frame(K.box(-30, 30, -30, 30, 0, 30))) < 1e-6, "the core's top shows above the chest's front, where it catches"
    assert max(overlap(K.reactor(True, a), chest) for a in range(330, 721, 30)) < .01, "it catches before the last turn"
    assert overlap(K.reactor(True), chest) < 6.5, "the snug band at the top presses too hard"
    assert overlap(K.reactor(True), chest) > 1, "it isn't snug when home"
    assert overlap(K.reactor(True).translate((0, 0, .5 * lead / K.THREAD_STARTS)), chest) > 1, "it pulls straight out"
    assert overlap(K.reactor(True).translate((0, 0, -.5)), chest) > 1, "nothing stops it going too far"
    assert (K.reactor(True) - K.chest_space()).volume() < .01, "it stands proud of the chest, where armor goes"
    solid = chest + K.reactor_seat()
    r = K.REACTOR_R + K.THREAD + K.REACTOR_FIT + real(.6)
    low = K.BED + K.GROOVE_D + .1        # above the back's panel lines
    inside = Manifold.cylinder(K.TOP - 1 - low, r, r, 48).translate((*K.REACTOR_AT, low))      # up to just under the low end of the slope, past the socket's middle
    assert (inside - solid).volume() < .05, "the wall round the core is under 0.6, or it breaks into the waist socket or a port"


def test_reactor_grip_ramps_in_and_clears_the_rim():
    chest = bone("chest")
    turns = [180, 135, 90, 60, 30, 15, 0]
    engagement = [overlap(K.reactor(True, angle), chest) for angle in turns]
    assert engagement == sorted(engagement)
    assert engagement[2] < 2, "the old square step caught on the way in"
    assert 1 < engagement[-1] < 3, "keep a snug band without binding at the stop"
    top = K._core_top()
    rim = K.reactor(True) ^ K.box(-20, 20, 0, 40, top - real(.1), top + 1)
    assert overlap(rim, chest) < .001, "driver rim rubs the seat"
    assert printability(K.reactor().scale(S)) == (0, [])


def elbow_moves(fig, forearm, back):
    for bend in (-back, 0, 20, 45, 75, 90):
        for twist in (0, 45, 90):
            for side in (-1, 0, 1):
                assert fig.elbow(forearm, bend, twist, side * tilt_limit(bend), padded=False) < CLEAR, f"bend {bend}, twist {twist}, tilt {side}"
        assert fig.elbow(forearm, bend, 90, 0, padded=True) < CLEAR, f"with its pad, bend {bend}"


@pytest.mark.parametrize("fig,head", ends("head"))
def test_head_looks_around(fig, head):
    low, high = head.nod
    for pose in [dict(nod=a) for a in (low, -15, 0, 15, high)] + [dict(turn=a) for a in (45, 90, 180)] + [dict(tilt=a) for a in (-20, 20)] + [dict(nod=15, turn=45)]:
        assert fig.head(head, **pose) < BRUSH, pose


# ---------------------------------------------------------------- printing

PRINTS = catalog.printables()


@pytest.mark.parametrize("name", PRINTS)
def test_prints_without_slicer_supports(name):
    contact.require(name, PRINTS[name])
    floating, islands = printability(PRINTS[name])
    assert not floating, f"{floating} pieces hang above the bed"
    assert not islands, f"something starts in mid-air at {islands} mm"


def test_armor_walls_are_wide_enough_to_print(fig):
    """Without the snap-off webs. A part being checked with `armature check` comes through here too."""
    for parts in fig.armor.worn.values():
        for p in parts:
            if p.printable and p.color == "armor":
                walls.require(p.name, dataclasses.replace(p, supports=None).print_for(p.side or "").scale(S))


def test_joint_grip_is_the_proven_one():
    """An 8 mm ball squeezed 0.30 mm a side by jaws 1.47 mm thick, with 0.40 mm bumps: the two-groove cup of 2026-12-18,
    which worked in PLA and PETG. Print a coupon before changing this on purpose."""
    assert (joint.SQUEEZE, joint.JAW, joint.BUMP_H) == (real(.30), real(1.47), real(.40)) and joint.BALL_D * S == 8.0
    ball, cup = ball_end(20), cup_end(14)
    assert 60 < overlap(ball, cup) < 80
    assert overlap(ball.translate((3, 0, 0)), cup) > 5, "nothing holds the ball in"
