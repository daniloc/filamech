"""Run assembly checks on a saved Armory recipe, using the current generators."""
import json
import math
from dataclasses import asdict
from pathlib import Path

from . import armory, preflight
from .parts import SITES


def checks(design=None, site=None, **settings):
    """Keep asymmetrical recipes separate. Identical sides share a canonical test."""
    if design is None:
        slots = {key: ["sleek", 5, 5, 0, 1, 0] for key in armory.SLOTS}
    else:
        if not isinstance(design, dict) or design.get("version") != 1 or not isinstance(design.get("slots"), dict):
            raise ValueError("expected an Armory version 1 design.json")
        slots = design["slots"]
    rows = []
    for name in SITES:
        if name == "chest_back":
            continue
        group = ("chest", "chest_back") if name == "chest" else (name,)
        if site and site not in group:
            continue
        paired = name in armory.PAIR
        sides = ("L", "R") if paired else ("",)
        for key in group:
            for side in sides:
                if not isinstance(slots.get(key + side), list):
                    raise ValueError(f"missing or invalid slot {key + side}")
        identical = paired and slots[name+"L"] == slots[name+"R"]
        for side in (("L",) if identical else sides):
            worn = {key: armory.resolve(key + side, slots[key + side]) for key in group}
            for result in preflight.analyze(worn, **settings):
                rows.append(dict(side="L/R" if identical else side, **asdict(result)))
    if not rows:
        raise ValueError("no fitted armor at the selected sites")
    return rows


def run(args):
    settings = dict(tolerance_mm=args.tolerance, offset_mm=args.offset, step_mm=args.step)
    if not all(math.isfinite(x) and x >= 0 for x in settings.values()) or args.step <= 0:
        raise ValueError("use finite nonnegative offsets and tolerances, and a positive step")
    design = json.loads(Path(args.design).read_text()) if args.design else None
    rows = checks(design, args.site, **settings)
    source = args.design or "Envelope"
    scope = "Armor shells only. No helmets, boots, hands, trim, support removal or material deformation."
    if args.json:
        print(json.dumps(dict(source=source, scope=scope, settings=settings, checks=rows), indent=2, allow_nan=False))
    else:
        print(f"{source} · straight insertion · printed mm")
        print(f"Combined allowance {args.tolerance:g}   Lateral offset {args.offset:g}   Step {args.step:g}")
        print(f"{'Result':10} {'Side':4} {'Moving':16} {'Against':16} {'Gap':>7} {'Shifted':>8} {'Margin':>8} {'To seat':>8}")
        for r in rows:
            print(f"{r['status'].upper():10} {r['side']:4} {r['moving']:16} {r['fixed']:16} "
                  f"{r['gap_mm']:7.3f} {r['shifted_gap_mm']:8.3f} {r['margin_mm']:+8.3f} {r['at_mm']:8.3f}")
        print("Margin is the worst sampled gap minus the combined allowance. To seat is the remaining travel there.")
        for r in rows:
            if r["contacts"] and r["press_span_mm"] <= args.tolerance + 1e-6:
                print(f"Check retention on {r['moving']} {r['side']}. Widest press contact "
                      f"({r['press_span_mm']:.3f} mm) is within the allowance.")
        print(scope)
    return 1 if any(r["status"] == "collision" for r in rows) else 0
