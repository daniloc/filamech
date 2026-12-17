"""What an armor set is made of. Describe each print once, as a Part; building, the viewer and the fit tests do the rest."""
from dataclasses import dataclass, field

from manifold3d import Manifold

from .solids import union

# Where a part can be worn. A left-side part on a paired bone is mirrored for the right.
SITES = {"chest": "Chest", "chest_back": "Back", "pelvis": "Hips", "upper_arm": "Shoulders", "forearm": "Forearms", "thigh": "Thighs", "shin": "Shins"}
# The thigh bone's own z faces outward; thigh armor is drawn facing front like everything else and turned into place.
TURN = {"thigh": (0, -90, 0)}
LAY = {"flat": (0, 0, 0), "stand": (90, 0, 0), "headfirst": (-90, 0, 0)}


@dataclass(frozen=True)
class Part:
    """One print.

    name      file name, and the name plates.toml uses
    solid     in place, in the frame of the bone it sits on
    color     armor, trim, face or bone: which color picker drives it in the viewer
    pull      how it moves per millimetre of the pull-apart slider, in the same frame
    lay       how it goes on the bed: flat (as drawn, +z up), stand (+y up) or headfirst (+y down)
    supports  snap-off webs and brims; in the STL, not in the picture
    side      "left" or "right" if it is drawn for one side and needs a mirrored twin; None if one shape fits both
    overlay   a region of the same print to show in another color, as (color, solid)
    printable False for shapes that only illustrate something
    """
    name: str
    solid: Manifold
    color: str = "armor"
    pull: tuple = (0, 0, 0)
    lay: str = "flat"
    supports: Manifold | None = None
    side: str | None = None
    overlay: tuple | None = None
    printable: bool = True

    def prints(self):
        """{file name: solid as it lies on the bed}"""
        m = self.solid + self.supports if self.supports else self.solid
        m = m.rotate(LAY[self.lay])
        if not self.side:
            return {self.name: m}
        other = {"left": "right", "right": "left"}[self.side]
        return {f"{self.name}_{self.side}": m, f"{self.name}_{other}": m.mirror((1, 0, 0))}


@dataclass(frozen=True)
class End:
    """A swappable head, forearm, hand or foot."""
    kind: str                       # head, fore, hand or foot
    key: str
    label: str
    parts: list
    hidden: list = field(default_factory=list)      # shown but not printed with this end, such as a connector
    whole_arm: bool = False         # a forearm that takes the hand's place too
    bend_back: int | None = None    # a forearm: how far it bends the wrong way, if its shroud limits that
    nod: tuple | None = None        # a head: lowest and highest nod before it meets the chest

    def solid(self):
        return union(p.solid for p in self.parts)


@dataclass(frozen=True)
class ArmorSet:
    key: str
    label: str
    worn: dict                      # site: [Part, ...]
    ends: list                      # [End, ...]; the first of each kind is the set's own
    limits: dict = field(default_factory=lambda: {"arm_raise": 100, "ankle_roll": 30})   # where armor stops a joint early

    def parts(self):
        return [p for ps in self.worn.values() for p in ps] + [p for e in self.ends for p in e.parts]

    def on(self, site):
        """Everything worn at a site, in the bone's own frame."""
        return union(p.solid for p in self.worn[site]).rotate(TURN.get(site, (0, 0, 0)))

    def end(self, kind):
        return next(e for e in self.ends if e.kind == kind)
