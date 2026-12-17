# Mech armature

An open custom armature for 3D-printed mech-androids: a posable skeleton about 215 mm tall, and simple rules for hanging anything you like on it. Designed for a Bambu Lab A1 and PETG, with no slicer supports and no glue.

Two armor sets come with it. **Sleek** is smooth and one color, with an optional color visor. **Hero** is faceted, with press-in trim and a sculpted face. Both fit the same bones, and pieces can be mixed.

## Quick start

Needs [uv](https://docs.astral.sh/uv/). Slicing also needs [Bambu Studio](https://bambulab.com/en/download/studio).

```bash
uv run armature build           # every STL into out/stl/, and the viewer's data
uv run armature view            # the viewer and the cannon forge, on this computer
uv run pytest                   # does everything still move, seat and print?
uv run armature slice           # every plate into out/plates/, or name the ones you want
```

Print `joint_test` first, then `plug_test`. Between them they try the snap joint, the plugs and the snap-off supports in under an hour and a half.

## What's where

| | |
|---|---|
| `armature/joint.py` | The snap-fit ball and cup every posable joint uses |
| `armature/skeleton.py` | The bones, the waist lock and the wrist |
| `armature/connectors.py`, `hands.py` | Adapters for your own prints, and the hands |
| `armature/reach.py` | Where moving parts go, as shapes to cut from armor |
| `armature/shells.py` | The insides of armor: clearances, plugs, supports. Works on any outside shape |
| `armature/sets/` | The armor sets: outside shapes, and a list of parts |
| `armature/fit.py`, `tests/` | Poses the figure and measures what touches |
| `prints/` | Plates and printer settings |
| `viewer/` | The viewer page. `parts.js` next to it is generated |
| `armature/rings.py` | Arms that come apart: rings on the forearm bone, held by a muzzle |
| `forge/` | The cannon forge: drag an arm cannon into shape in the browser and save an STL |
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

`forge/cannon.js` holds the shape: a cannon is a stack of bands, each with its own length, widths, roundness, sides and twist. It knows nothing about the page, so the tests run it under [Node](https://nodejs.org) and check its presets, 40 random cannons and some hard-pulled edits for fit, elbow travel and steep overhangs. `forge/app.js` is the page: grips, sliders, undo and saving. It opens on the whole cannon, with three grips that scale every band underneath them; clicking a band shows that band's own controls. The elbow's cutouts come from the Python side through `parts.js`, so there is one set of fit rules.

It cuts solids with [Manifold](https://github.com/elalish/manifold), the same library the Python code uses, bundled in `forge/vendor/` under its Apache 2.0 license.

## Profiles

`prints/profiles/` holds Bambu Studio's own A1, PETG HF and process presets with our changes: 6 walls, 15% infill, supports off, 0.20 and 0.12 mm layers.
