# Working on Filamech

This is one repository. The Python armature, the standalone designers and the Print My Toy app share mechanical geometry. Use the smallest change that expresses the idea. A new silhouette often fits in one recipe.

## Find the right entry point

| Task | Read or edit first | Follow the change into |
| --- | --- | --- |
| Customize a single robot in an open editor | [MCP session walkthrough](printmytoy/README.md#agent-sessions) | Read the design, describe the site, edit against its current revision, preview and inspect the fit result. |
| Work on the homepage, inspector, shared links, app kits or MCP | [App agent guide](printmytoy/AGENTS.md) | [App tests](printmytoy/tests/) and [release checks](printmytoy/README.md#canonical-robot-pipeline) |
| Add a shell or change a silhouette | [Set registry](armature/sets/__init__.py) and [Envelope](armature/sets/sleek.py) | [Shell construction](armature/shells.py), [clearance sweeps](armature/reach.py), [fit tests](tests/test_fit.py) |
| Change adjustable outlines | [Profiles](armature/profiles.py), [torso](armature/body_profiles.py), [limbs](armature/leg_profiles.py), [ends](armature/end_profiles.py) | [Armory](armature/armory.py) and [web bounds](printmytoy/geometry/specs.py) |
| Work on standalone tools | [Armory](armory/app.js), [Viewer](viewer/index.html), [Forge](forge/app.js) | [Local server](armature/cli.py), [mesh export](armature/build.py) and [rings](armature/rings.py) |
| Diagnose printing or assembly | [Preflight](docs/PREFLIGHT.md), [physical records](docs/STATUS.md) | [Contact](armature/contact.py), [walls](armature/walls.py), [seams](armature/seams.py), [plate recipes](prints/plates.toml) |

For any mechanical change, read [printed dimensions](docs/spec.json), [connector rules](docs/SYSTEM.md), [print status](docs/STATUS.md), then [the project map](README.md#whats-where). The spec is generated from code. The status log distinguishes sampled geometry from observed results.

## Checks by change

Run `make help` from the root. `make setup` installs both lockfiles for a new checkout. For CAD alone, `uv sync --frozen` is enough.

- **Web interface** — follow [the app guide](printmytoy/AGENTS.md). A CSS change needs no new slice. Inspect the actual viewer at phone and desktop sizes.
- **Outline or shape** — start with the nearest test, for example `uv run python -m pytest -q tests/test_fit.py`. Then run the root suite, build and inspect the affected parts. If shared geometry changed, rebuild the app kits too.
- **Shared dimensions** — regenerate the spec and review the diff in `docs/spec.json` and `docs/SYSTEM.md`. Update the app’s generated bounds with `cd printmytoy && npm run profiles` when profile limits change.
- **End-to-end** — `make check` runs the root tests, bakes the web kits, checks types, runs the app and geometry tests and checks Coherence. The optional seam test uses Bambu Studio when installed. For downloadable plate changes also follow the [slice and release procedure](printmytoy/README.md#canonical-robot-pipeline).
- **Repository hygiene** — keep generated meshes, printer jobs, build directories, private MCP URLs and credentials out of Git. Review `git status --short` and `git diff --check`. The Coherence journal and run records are versioned. Keep user changes intact.

## Two sizes, and how not to mix them up

- **Printed millimetres** are what `docs/`, the STL files and `armature check` use.
- **Design units** are what the Python code draws in. They are 1.5 times larger; every print is scaled by `S = 2/3` on its way out (`armature/scale.py`).
- In code, a size the printer has to resolve (a clearance, a rib, a groove) is written `real(mm)`. A shape is written in design units. If you are unsure which a number is, it is a shape.

## Commands

```bash
uv run python -m armature build                        # every STL into out/stl/, plus the viewer's and forge's data
uv run python -m pytest                                # the standalone fit and printing tests
uv run python -m armature check part.stl --as thigh    # does an STL of your own fit?
uv run python -m armature spec                         # rewrite docs/spec.json and the table in docs/SYSTEM.md after changing a size
uv run python -m armature slice figure_bones           # a plate, if Bambu Studio is installed
```

Use the module form from the repository root so Python resolves the local source.

## Rules a part must keep

- **No slicer supports.** Nothing may start in mid-air; overhangs stop at 45 degrees. Supports that are needed are modelled in (`armature/plugs.py`).
- **Anything that bends, bends along its layers:** cup jaws, split pegs, split shafts. That decides how a part lies on the bed (`lay`).
- **One body per print.**
- **No wall under 0.45 mm.** Bambu Studio's Classic walls leave out anything narrower than 0.42. `armature/walls.py` refuses a part with such a gap, in the tests, in `armature check` and in Armory downloads. A control in the Armory must stop before 0.8, two lines, at either end of its range, so people never meet that refusal. Thinner spots belong in shared geometry and are listed in `tests/test_walls.py`.
- **Minimum detail:** raised lines 0.8 wide, grooves 0.5, relief 0.4.
- **On bones, cut detail in; never raise it.** Armor clears bones by about 0.2.
- **For more joint grip, thicken the jaws.** Never rib them, and never round the cup's lip.
- **The skeleton is shared.** Changing a size in `armature/skeleton.py` or `armature/joint.py` changes every set and everything already printed. Ask the owner first.
- **If a test fails, fix the shape.** Don't loosen a limit to make it pass; say so if you think a limit is wrong.

## Recipes

**Armor for one bone, made in any tool.** Open that bone's STL from `out/stl/skeleton/`. Model your shell around it at printed size, for the left side if the bone is one of a pair. Give it a peg into an armor port (sizes under `armor_port` in the spec), or let it grip like the gauntlet. Then:

```bash
uv run python -m armature check yours.stl --as thigh --lay stand
```

It puts your part on the figure in place of the Sleek armor at that site and runs the project's fit tests: seating on the bone, joint travel, clearing the armor next to it, printing without supports. Sites are `chest`, `chest_back`, `pelvis`, `upper_arm`, `forearm`, `thigh`, `shin`. The check covers one piece at a time and armor only; heads, feet, hands and cannons are not covered yet.

**Shoulder accessories.** Use `shells.pad(m)` for the upper-arm socket relief, peg and breakaway web. On the left pad, −X points forward and +Z points outward. The checker needs a separate bone-relative STL before bed rotation and placement. For the left upper arm, use `write_stl(part.solid.translate((0, 0, -BED)).scale(S), path, drop=False)` with `BED` from `armature.joint`. Run `uv run python -m armature check check.stl --as upper_arm --lay stand` on that file. Export `part.print_for(hand).scale(S)` separately for the slicer. Check long protrusions against head and arm motion in addition to the stock tests.

**A new armor set, in this code.** Follow "Add an armor set" in `README.md`. A set is outside shapes and a part list; `armature/shells.py` cuts the insides, pegs, supports and seam lips. The tests pick a new set up by themselves.

**An arm cannon.** Use the forge (`uv run python -m armature view`, then `/forge/`), or `armature/rings.py`: `elbow_ring()`, `ring()` and `twist_muzzle()` turn any solid into pieces that slide on the forearm bone and lock. Sizes are under `ring_arm` and `twist_lock` in the spec.

**A hand or tool.** Model it onto `out/stl/connectors/wrist_shaft.stl`, lying flat so the split shaft bends along its layers.

**A head or a foot.** Any print with the cup (`out/stl/connectors/cup.stl`) on it. See "Making a head" and "Making a foot" in `docs/SYSTEM.md` for the room the jaws need.

**A change to the skeleton or a clearance.** Put clearances in `armature/reach.py` or `armature/shells.py` so every set gets them. Run `uv run python -m pytest`, then `uv run python -m armature spec`, then `uv run python -m armature build` and look at the result in the viewer: passing tests don't mean it looks right.

## Before finishing a mechanical change

- `uv run python -m pytest` passes.
- `uv run python -m armature spec` leaves no changes, or you commit what it changed.
- `docs/STATUS.md` says "Modelled" for anything new. Only the owner can say it printed.
- Commit source only. `out/`, `viewer/parts.js` and `forge/parts.js` are generated, and `.mcp.json` is private.
