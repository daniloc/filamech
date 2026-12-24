"""No wall may be too thin for the slicer: not in a set, and not in anything the Armory will hand out."""
import random
from dataclasses import replace

import pytest

from armature import armory, catalog, profiles, sets, shells, skeleton, walls
from armature.scale import S
from armature.sets import sleek
from armature.solids import box


def bare(part, hand=""):
    return replace(part, supports=None).print_for(hand).scale(S)


def wall(width, z0, z1):
    """A wall 1 mm thick and 10 tall between two posts, narrowed to width from z0 to z1."""
    posts = box(-8, -5, -2, 2, 0, 10) + box(5, 8, -2, 2, 0, 10)
    return posts + (box(-5, 5, -.5, .5, 0, 10) - box(-5, 5, -.5 + width, .5, z0, z1))


def test_a_gap_in_a_wall_is_refused():
    walls.require("sound", wall(.5, 4, 5))
    with pytest.raises(walls.ThinWall, match="4 mm above the bed|5 mm above the bed"):
        walls.require("pinched", wall(.35, 4, 5))
    with pytest.raises(walls.ThinWall):
        walls.require("thin all the way up", wall(.35, 0, 10))


@pytest.mark.parametrize("name,part", [(f"{s.key}/{p.name}", p) for s in sets.all_sets() for p in s.parts()
                                       if p.printable and p.color != "trim"])
def test_every_piece_of_a_set_has_walls_the_slicer_fills(name, part):
    walls.require(name, bare(part, part.side or ""))


@pytest.mark.parametrize("site", ["chest", "chest_back", "pelvis", "upper_arm", "forearm", "thigh", "shin", "head"])
def test_extreme_outlines_keep_their_walls(site):
    r, tried = random.Random(site), 0
    limits = sleek.LIMITS if site == "forearm" else profiles.editors()[site][0].limits
    for _ in range(200):
        values = [r.choice((lo, hi, r.randint(lo, hi))) for lo, hi in limits]
        values[9:12] = values[9:10]*3
        side = "L" if site in armory.PAIR else ""
        try:
            parts = armory.resolve(site + side, [r.choice(("sleek", "gem")), 5, 5, 0, 1, 0, *values])
        except ValueError:
            continue             # the editor won't draw it either
        for p in parts:
            if p.color == "armor":
                walls.require(p.name, bare(p, "left" if side else ""))
        tried += 1
        if tried == 4:
            return
    pytest.fail("no outline was accepted")


# Where a joint or a seam lip leaves less than two lines, whatever the outline does. The slicer still fills these.
SHARED = {"chest_front": .45, "chest_back": .65, "thigh_front": .55, "shin_front": .55}


def controls(site):
    """Every slider and outline handle at both ends of its range, one at a time, then every width and depth at its least."""
    for width, depth in ((0, 0), (10, 0), (0, 10), (10, 10)):
        if site not in ("head", "pelvis", "foot"):
            yield ["ridge", width, depth, 3, 1, 0]
    if site == "foot":
        yield from (["sleek", 5, 5, 0, 1, 0, bulk] for bulk in (0, 100))
        return
    plan = None if site == "forearm" else profiles.editors()[site][0]
    stock, limits = (list(sleek.PROFILE), sleek.LIMITS) if plan is None else (list(plan.defaults), plan.limits)
    for i in range(9):
        for end in limits[i]:
            yield ["sleek", 5, 5, 0, 1, 0, *stock[:i], end, *stock[i+1:]]
    yield ["sleek", 5, 5, 0, 1, 0, *(lo for lo, _ in limits[:6]), *stock[6:]]


@pytest.mark.parametrize("site", ["head", "chest", "chest_back", "pelvis", "upper_arm", "forearm", "thigh", "shin", "foot"])
def test_no_control_can_make_a_wall_under_two_lines(site):
    side, tried = "L" if site in armory.PAIR else "", 0
    for spec in controls(site):
        try:
            parts = armory.resolve(site + side, spec)
        except ValueError:
            continue             # the editor won't draw it either
        tried += 1
        for p in parts:
            if p.color == "armor":
                thin = walls.openings(bare(p, "left" if side else ""), SHARED.get(p.name, walls.TWO_LINES))
                assert not thin, (spec, p.name, thin)
    assert tried > 1


def test_the_armory_will_not_hand_out_a_holed_wall(monkeypatch):
    """The rear shoulder as it was printed with an opening in it, 2026-12-22."""
    slots = {slot: ["sleek", 5, 5, 0, 1, 0] for slot in armory.SLOTS}
    design = dict(version=1, palette=["#112233"]*5, slots=slots)
    assert armory.kit(design, ["chest_back"])
    part, = armory.resolve("chest_back", slots["chest_back"])
    monkeypatch.setattr(shells, "YOKE_AIR", 40)       # no trim beside the shoulders, as before
    old = replace(part, solid=shells.torso(*sleek.torso(False))[1].solid)
    monkeypatch.setattr(armory, "resolve", lambda *_: [old])
    with pytest.raises(walls.ThinWall, match="chest_back chest_back has a wall too thin to print, 3.7 mm long"):
        armory.kit(design, ["chest_back"])


def test_armory_and_catalog_reject_the_old_front_shoulder_pocket(monkeypatch):
    armor = sets.load("sleek")
    front, = armor.worn["chest"]
    y = skeleton.SHOULDER_Y
    square = box(0, 17.4, y-5.35, y+5.35, -60, skeleton.TOP+.35)
    damaged = replace(front, solid=front.solid-square)
    # Reproduce the short pinch that the general strip thresholds miss.
    assert not walls.openings(bare(damaged))
    monkeypatch.setattr(armory, "resolve", lambda *_: [damaged])
    design = dict(version=1, palette=["#112233"]*5,
                  slots={k: ["sleek", 5, 5, 0, 1, 0] for k in armory.SLOTS})
    with pytest.raises(walls.ThinWall, match="too thin beside shoulder"):
        armory.kit(design, ["chest"])

    broken = replace(armor, worn={**armor.worn, "chest": [damaged]})
    monkeypatch.setattr(sets, "all_sets", lambda: [broken])
    with pytest.raises(walls.ThinWall, match="too thin beside shoulder"):
        catalog.printables()
