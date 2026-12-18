# For agents

This repository is a printable toy system: a posable skeleton, and rules for parts that fit it. You are probably here to make a part, change one, or check one.

## Read these, in this order

1. `docs/spec.json`: every number the system depends on, in printed millimetres, with where each ball, socket and port sits on each bone. It is generated from the code, so trust it over prose.
2. `docs/SYSTEM.md`: the same connectors explained, with a recipe for each kind of part.
3. `docs/STATUS.md`: what has really been printed. "Modelled" means the tests pass and nothing more.
4. `README.md`: where things are in the code.

## Two sizes, and how not to mix them up

- **Printed millimetres** are what `docs/`, the STL files and `armature check` use.
- **Design units** are what the Python code draws in. They are 1.5 times larger; every print is scaled by `S = 2/3` on its way out (`armature/scale.py`).
- In code, a size the printer has to resolve (a clearance, a rib, a groove) is written `real(mm)`. A shape is written in design units. If you are unsure which a number is, it is a shape.

## Commands

```bash
uv run armature build                        # every STL into out/stl/, plus the viewer's and forge's data
uv run pytest                                # the fit and printing tests, about 50 s
uv run armature check part.stl --as thigh    # does an STL of your own fit?
uv run armature spec                         # rewrite docs/spec.json and the table in docs/SYSTEM.md after changing a size
uv run armature slice figure_bones           # a plate, if Bambu Studio is installed
```

If `armature` can't be found, `uv run python -m armature ...` does the same.

## Rules a part must keep

- **No slicer supports.** Nothing may start in mid-air; overhangs stop at 45 degrees. Supports that are needed are modelled in (`armature/plugs.py`).
- **Anything that bends, bends along its layers:** cup jaws, split pegs, split shafts. That decides how a part lies on the bed (`lay`).
- **One body per print.**
- **Minimum detail:** raised lines 0.8 wide, grooves 0.5, relief 0.4.
- **On bones, cut detail in; never raise it.** Armor clears bones by about 0.2.
- **For more joint grip, thicken the jaws.** Never rib them, and never round the cup's lip.
- **The skeleton is shared.** Changing a size in `armature/skeleton.py` or `armature/joint.py` changes every set and everything already printed. Ask the owner first.
- **If a test fails, fix the shape.** Don't loosen a limit to make it pass; say so if you think a limit is wrong.

## Recipes

**Armor for one bone, made in any tool.** Open that bone's STL from `out/stl/skeleton/`. Model your shell around it at printed size, for the left side if the bone is one of a pair. Give it a peg into an armor port (sizes under `armor_port` in the spec), or let it grip like the gauntlet. Then:

```bash
uv run armature check yours.stl --as thigh --lay stand
```

It puts your part on the figure in place of the Sleek armor at that site and runs the project's fit tests: seating on the bone, joint travel, clearing the armor next to it, printing without supports. Sites are `chest`, `chest_back`, `pelvis`, `upper_arm`, `forearm`, `thigh`, `shin`. The check covers one piece at a time and armor only; heads, feet, hands and cannons are not covered yet.

**A new armor set, in this code.** Follow "Add an armor set" in `README.md`. A set is outside shapes and a part list; `armature/shells.py` cuts the insides, pegs, supports and seam lips. The tests pick a new set up by themselves.

**An arm cannon.** Use the forge (`uv run armature view`, then `/forge/`), or `armature/rings.py`: `elbow_ring()`, `ring()` and `twist_muzzle()` turn any solid into pieces that slide on the forearm bone and lock. Sizes are under `ring_arm` and `twist_lock` in the spec.

**A hand or tool.** Model it onto `out/stl/connectors/wrist_shaft.stl`, lying flat so the split shaft bends along its layers.

**A head or a foot.** Any print with the cup (`out/stl/connectors/cup.stl`) on it. See "Making a head" and "Making a foot" in `docs/SYSTEM.md` for the room the jaws need.

**A change to the skeleton or a clearance.** Put clearances in `armature/reach.py` or `armature/shells.py` so every set gets them. Run `uv run pytest`, then `uv run armature spec`, then `uv run armature build` and look at the result in the viewer: passing tests don't mean it looks right.

## Before you finish

- `uv run pytest` passes.
- `uv run armature spec` leaves no changes, or you commit what it changed.
- `docs/STATUS.md` says "Modelled" for anything new. Only the owner can say it printed.
- Commit source only. `out/`, `viewer/parts.js` and `forge/parts.js` are generated, and `.mcp.json` is private.
