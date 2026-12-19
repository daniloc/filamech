# Mech armature

An open custom armature for 3D-printed mech-androids: a posable skeleton about 145 mm tall, and simple rules for hanging anything you like on it. Designed for a Bambu Lab A1 and plain PLA, with no slicer supports and no glue.

A whole figure is two plates, about 55 g of filament and under four hours: the bones first (1h 30m), so there is something to pose while the armor prints (2h 30m).

Two armor sets come with it. **Sleek** is smooth and one color, with an optional color visor. **Hero** is faceted, with press-in trim and a sculpted face. Both fit the same bones, and pieces can be mixed.

## Quick start

Needs [uv](https://docs.astral.sh/uv/). Slicing also needs [Bambu Studio](https://bambulab.com/en/download/studio).

```bash
uv run armature build           # every STL into out/stl/, and the viewer's data
uv run armature view            # the viewer and the cannon forge, on this computer
uv run pytest                   # does everything still move, seat and print?
uv run armature slice           # every plate into out/plates/, or name the ones you want
uv run armature check my.stl --as thigh   # does a part you made elsewhere fit?
uv run armature spec            # rewrite docs/spec.json after changing a size
```

Print `figure_bones`, then `figure_armor`. With a new printer or filament, print `joint_test` and `shell_test` first: together they try the snap joint, the pegs, the snap-off supports and the seam in about 40 minutes.

## Size

Shapes are drawn in design units, at the size of the first build, and every print is scaled by `S` in `armature/scale.py` on its way out: two-thirds. Anything the printer has to resolve, such as a clearance or a rib, is written `real(mm)` and comes out at that many millimetres whatever `S` is. The STL files and `docs/SYSTEM.md` are in printed millimetres.

## What's where

| | |
|---|---|
| `armature/joint.py` | The snap-fit ball and cup every posable joint uses |
| `armature/scale.py` | How big the toy prints |
| `armature/skeleton.py` | The bones with their frame detail, the waist lock, the wrist and its twist lock, the reactor |
| `armature/connectors.py`, `hands.py` | Adapters for your own prints, and the hands |
| `armature/reach.py` | Where moving parts go, as shapes to cut from armor |
| `armature/plugs.py` | Split pegs that hold armor on, and the snap-off supports they print on |
| `armature/shells.py` | The insides of armor: clearances, plugs, seam lips. Works on any outside shape |
| `armature/sets/` | The armor sets: outside shapes, and a list of parts |
| `armature/fit.py`, `tests/` | Poses the figure and measures what touches |
| `prints/` | Plates and printer settings |
| `viewer/` | The viewer page. `parts.js` next to it is generated |
| `armature/rings.py` | Arm cannons that come apart: rings on the forearm bone, held by a muzzle that twists to lock |
| `forge/` | The cannon forge: drag an arm cannon into shape in the browser and save its pieces |
| `AGENTS.md` | For coding agents: what to read, the rules, and a recipe for each kind of part |
| `docs/spec.json` | Every number the system depends on, in printed millimetres. Written from the code by `armature spec` |
| `armature/spec.py`, `check.py` | What writes the spec, and what tests an outside STL against the system |
| `docs/SYSTEM.md` | The connector rules, for making parts in any CAD program |
| `docs/STATUS.md` | What has really been printed, and what is still a guess |
| `archive/` | Early hinge and ball tests, kept for reference |

`out/`, `viewer/parts.js` and `forge/parts.js` are rebuilt from source and aren't in git.

## Add an armor set

1. Copy `armature/sets/sleek.py` to `armature/sets/yourset.py` and change its key and label in `build()`, along with the keys of its heads, boots and cannon.
2. Add `"yourset"` to `ORDER` in `armature/sets/__init__.py`.
3. Reshape the skins. Each is a solid outside shape; `shells.py` cuts the joints, plugs and supports into it.
4. `uv run pytest`. The tests pick the set up by themselves and name any pose that binds.
5. `uv run armature build && uv run armature view`. It is in the Armor set menu.
6. Add plates for it to `prints/plates.toml`.

A part is described once:

```python
Part("thigh_front", shell.solid, pull=(0, 0, .8), lay="stand", supports=shell.supports, side="left")
```

`pull` is how it comes off in the viewer, `lay` is how it goes on the bed, and `side` makes the mirrored twin.

## Cannon forge

Drag an arm cannon into shape in the browser and save it as pieces that fit the forearm bone: a sleeve that slides on from the wrist, cut into separate rings at its crisp and step joints if you like, and a muzzle that twists to lock. The files it saves are at printed size.

`forge/cannon.js` holds the shape: a cannon is a stack of bands, each with its own length, widths, roundness, sides and twist. It knows nothing about the page, so the tests run it under [Node](https://nodejs.org) and check every piece of its presets, 40 random cannons and some hard-pulled edits: one body, no supports needed, nothing blocking the elbow. A sample of them is also slid onto the bone and twist-locked, as the ring arms in `armature/rings.py` are. `forge/app.js` is the page: grips, sliders, undo and saving. It opens on the whole cannon, with three grips that scale every band underneath them; clicking a band shows that band's own controls.

Everything the pieces have to fit comes from the Python side through `forge/parts.js`: the bone's hole, the elbow's cutout, the ribs, the lock post and the size. So there is one set of fit rules, and `armature build` must run before the page will load.

It cuts solids with [Manifold](https://github.com/elalish/manifold), the same library the Python code uses, bundled in `forge/vendor/` under its Apache 2.0 license.

## Plates and profiles

`prints/plates.toml` lists what goes on each plate, with its filament, walls and infill. `prints/profiles/` holds Bambu Studio's own A1, PLA Basic, PETG HF and process presets with our changes: gyroid infill, supports off, 0.20 and 0.12 mm layers. Bones use 6 walls and 15% infill; armor plates ask for 2 walls and 10%. The first layer runs slowly (25 mm/s) so parts hold the bed. Bone plates set `process = { seam_position = "back" }` so walls don't all start at the end of the slot between the jaws (`armature/seams.py` counts where they start); `process` takes any Bambu Studio process setting. Bones have no round on their bed side and no ring grooves there, so more of each grips the bed. A plate can ask for `brim = 3`, a peel-off rim round each part, if a filament still lets go; none does now.
