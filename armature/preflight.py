"""Sample straight insertion of armor on bare bones and over a seated rear shell.

All public distances and volumes are in printed mm and mm³. This is rigid
geometry: the tolerance is a combined surface error budget for two parts,
not a measured material model. No bending, friction or insertion force.
"""
from dataclasses import dataclass
from math import ceil, isfinite

from . import plugs, shells, skeleton
from .fit import bone, overlap
from .parts import SITES
from .scale import S, real
from .solids import box, rod, union


@dataclass(frozen=True)
class Check:
    moving: str
    fixed: str
    gap_mm: float             # minimum clearance on the centered path
    shifted_gap_mm: float     # minimum across all paths including centered
    margin_mm: float          # shifted gap minus the combined tolerance
    at_mm: float              # distance still to insert at the minimum
    shift_mm: tuple[float, float, float]
    overlap_mm3: float        # peak centered hard interference during insertion
    press_mm3: float          # intended seated rib interference only
    press_span_mm: float      # widest seated rib contact patch along armor X
    contacts: int             # separate patches of seated rib interference
    samples: int
    status: str               # collision, risk or clear


def _rigid(site, solid):
    """Remove only the proud crush features for bone clearance checks.

    Keep the peg cores, slot, seating pads, root fillets and shell walls.
    Working in the armor frame keeps the thigh ports parallel to Z.
    """
    if site == "forearm":
        # Narrow strips along the two ridges on either side of the cuff.
        # Stop at the grip bore, leaving the corners and elbow intact.
        bands = union(box(min(6.7*k, 6*k), max(6.7*k, 6*k), -skeleton.FOREARM, -19, z-.65, z+.65)
                      for k in (-1, 1) for z in (-2.5, 2.5))
        # Original printed cuffs used four longer, thinner ribs farther
        # apart. Include just their projection into the bore for replays.
        old = union(rod(.351, (k*6.7, -skeleton.FOREARM+2.29, z), "y", 12.02, 12)
                    for k in (-1, 1) for z in (-3, 3))
        return solid - (bands + (old ^ box(-6.7, 6.7, -40, -19, -4, 4)))
    if site == "thigh":
        ports = [(shells.MID, y) for _, y in skeleton.LEG_PORTS]
    else:
        ports = skeleton.BONES[site][2]
    # The ribs run along +/- X on the stem. Mask only their footprints
    # outside the nominal cylinder, within the thickness of the bone.
    radius = plugs.PLUG_R
    bed, top = (-5, 5) if site == "thigh" else (skeleton.BED, skeleton.TOP)
    cuts = []
    for x, y in ports:
        shaft = rod(radius, (x, y, bed-1), "z", top-bed+2)
        for direction in (-1, 1):
            cx, r = x+direction*radius, plugs.RIB+.01
            cuts.append(box(cx-r, cx+r, y-r, y+r, bed, top) - shaft)
    return solid - union(cuts)


def _paths(moving, fixed, part, target, axis, sign, tolerance, offset, step, press=None):
    """Trace a pull in reverse, from the seat through full AABB separation."""
    a, b = moving.bounding_box(), fixed.bounding_box()
    run = (b[axis+3]-a[axis]) if sign > 0 else (a[axis+3]-b[axis])
    steps = max(1, ceil(run*S/step))
    shifts = [(0., 0., 0.)]
    if offset:
        for i in range(3):
            if i != axis:
                for d in (-offset, offset):
                    shifts.append(tuple(d if j == i else 0. for j in range(3)))

    peak, nominal, worst = 0., None, float("inf")
    for n, shift in enumerate(shifts):
        for j in range(steps+1):
            at = j*step
            delta = list(shift)
            delta[axis] += sign*at
            placed = moving.translate(tuple(real(x) for x in delta))
            # A tiny search radius prunes most of the mesh. Never treat a
            # capped min_gap result as an actual measured distance.
            radius = max(1e-6, min(worst, 1.))
            distance = placed.min_gap(fixed, real(radius))*S
            while distance >= radius-1e-9 and radius < worst:
                radius = min(radius*2, worst)
                distance = placed.min_gap(fixed, real(radius))*S
            if n == 0 and distance < 1e-8:
                volume = overlap(placed, fixed)*S**3
                if volume > peak:
                    peak, location = volume, (at, shift)
            if distance < worst-1e-9:
                worst, location = distance, (at, shift)
        if n == 0:
            nominal = worst
    margin = worst - tolerance
    status = "collision" if peak > 1e-8 else "risk" if margin <= 1e-8 else "clear"
    contacts = [] if press is None else [p for p in press.decompose() if p.volume() > 1e-8]
    spans = (p.bounding_box()[3]-p.bounding_box()[0] for p in contacts)
    return Check(part, target, nominal, worst, margin, *location, peak,
                 sum(p.volume() for p in contacts)*S**3, max(spans, default=0.)*S,
                 len(contacts), len(shifts)*(steps+1), status)


def analyze(worn, *, tolerance_mm=.10, offset_mm=.10, step_mm=.5):
    """Take a partial ArmorSet.worn mapping, using unmirrored mounted Part solids.

    The insertion axis is Z for shells, Y for the gauntlet (hand removed).
    Four extra paths are offset by +/- offset_mm along either transverse
    axis. Every path includes the fully seated position. An additional
    check isolates the chest ribs, where tight pockets can hide behind a
    smaller peg clearance. Nonprintable parts and trim are skipped.

    press_span_mm measures the X extent of the widest connected patch
    of intentional overlap at the centered seat. Both peg and cuff ribs
    press along X. This is a geometric proxy, not a displacement or force.
    Gap measurements exclude those ribs only against the host bone. A
    nominal hard collision records its peak overlap and location. Offset
    collisions count as risk and gaps saturate at zero on contact.
    """
    if not all(isfinite(v) and v >= 0 for v in (tolerance_mm, offset_mm, step_mm)) or not step_mm:
        raise ValueError("tolerance and offset must be finite and nonnegative, step finite and positive")
    checks = []
    pairs = {}
    options = tolerance_mm, offset_mm, step_mm
    for site, parts in worn.items():
        if site not in SITES:
            raise ValueError(f"Unsupported armor site: {site}")
        host = "chest" if site == "chest_back" else site
        target = bone(host)
        if host == "thigh":
            target = target.rotate((0, 90, 0))
        for part in parts:
            if not part.printable or part.color != "armor":
                continue
            if part.solid.is_empty():
                raise ValueError(f"Empty solid: {part.name}")
            rear = site == "chest_back" or part.name.endswith("_back")
            axis = 1 if site == "forearm" else 2
            sign = -1 if rear or site == "forearm" else 1
            rigid = _rigid(host, part.solid)
            press = (part.solid ^ target) - rigid
            checks.append(_paths(rigid, target, part.name, host+" bone", axis, sign, *options, press))
            if host == "chest":
                ribs = target ^ box(-22, 22, 1, 23, -10, 10)
                checks.append(_paths(rigid, ribs, part.name, "chest ribs", axis, sign, *options))
            if host in ("chest", "pelvis", "shin", "thigh"):
                pairs.setdefault(host, {})[rear] = part
    for pair in pairs.values():
        if len(pair) == 2:
            front, back = pair[False], pair[True]
            checks.append(_paths(front.solid, back.solid, front.name, back.name, 2, 1, *options))
    return checks
