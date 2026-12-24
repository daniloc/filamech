"""Everything that can be printed, as {"folder/name": solid lying on the bed}."""
from functools import lru_cache

from . import connectors, joint, limb_cup, rings, sets, walls
from .hands import HANDS
from .parts import End, Part
from .reach import elbow_sweep
from .scale import S
from .skeleton import BONES, PEG_D, reactor, wrist_shaft
from .solids import rod


@lru_cache
def hands():
    return [End("hand", k, label, [Part(k, make(), "bone", side="right")]) for k, (label, make) in HANDS.items()]


def bone(name, *, supports=False):
    """Finished bone in design units. Keep the unsplit stock for clearance checks."""
    stock = BONES[name][1]()
    if name not in limb_cup.LIMBS:
        return stock
    part = limb_cup.socket(stock.scale(S))
    if supports:
        part = limb_cup.supported(part)
    return part.scale(1 / S)


def printables():
    out = {f"skeleton/{k}": bone(k, supports=True) for k in BONES}
    for end in hands():
        for p in end.parts:
            out |= {f"hands/{n}": m for n, m in p.prints().items()}
    for s in sets.all_sets():
        for p in s.parts():
            if p.printable:
                if p.name == "chest_front":
                    walls.require_part(p)
                out |= {f"{s.key}/{n}": m for n, m in p.prints().items()}
    for end in rings.arms():
        for p in end.parts:
            out |= {f"rings/{n}": m for n, m in p.prints().items()}
    ball, cup = joint.coupons()
    out |= {
        "coupons/joint_ball": ball, "coupons/joint_cup": cup,
        "extras/reactor": reactor(),
        "connectors/ball": joint.ball_end(20), "connectors/cup": joint.cup_end(20),
        "connectors/wrist_shaft": wrist_shaft(), "connectors/wrist_adapter": connectors.wrist_adapter(),
        "connectors/spinner_adapter": connectors.spinner_adapter(),
        "connectors/elbow_adapter": connectors.elbow_adapter(), "connectors/armor_peg": rod(PEG_D / 2, (0, 0, 0), "z", 6)}
    return {name: m.scale(S) for name, m in out.items()}


def cutters():
    """Shapes to subtract from your own models. Not for printing."""
    out = {"connectors/wrist_pocket_cutter": connectors.wrist_pocket(), "connectors/elbow_pocket_cutter": connectors.elbow_pocket(),
           "connectors/elbow_sweep_cutter": elbow_sweep() ^ rod(30, (0, -30, 0), "y", 60)}
    return {name: m.scale(S) for name, m in out.items()}
