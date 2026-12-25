# Filamech Armor System

Build a poseable, 3D-printable robot, then change its armor without redesigning the joints. This repository contains the [printmytoy.app website](printmytoy/README.md), the [shared mechanical system](docs/SYSTEM.md), the armor designers, the printable part generators and their tests. The frame stands about 145 mm tall with armor. The parts snap or twist together without glue or slicer supports.

## Please steal my work.

Make toys. Sell toys. Start a company. Teach a class. Build something I haven’t thought of. Make a million dollars.

I believe the world is materially improved when people can build freely upon one another’s accomplishments.

Please remember where you found it, and make it easy for the next person to find me.

— [Danilo Campos](https://pandora.associates) · [Print My Toy](https://printmytoy.app) · [Licenses and credit](#licenses-and-credit)

**Working with a coding agent?** Start at [AGENTS.md](AGENTS.md). To change a robot through a live editor session, use [Customize → MCP](printmytoy/README.md#agent-sessions).

## Start here

Use Python 3.12+, [uv](https://docs.astral.sh/uv/), Node 24+ and npm. Run these commands in the repository root on macOS or Linux. The local app needs no account or cloud credentials.

```sh
make setup
make app
```

Open [Print My Toy](http://127.0.0.1:8797/). The first build generates the models, print files and illustrations from source. For later UI work, stop the server and run `make preview`. Without Make, use the [underlying commands](printmytoy/README.md#run-locally).

| Kit | Explore | Source |
| --- | --- | --- |
| [FM–01 Maintenance](http://127.0.0.1:8797/?robot=maintenance) | Service panels and a wrench on the standard right gauntlet, 33 pieces | [Recipe](printmytoy/robots/maintenance.json) · [generator](printmytoy/scripts/maintenance.py) |
| [FM–02 Prism](http://127.0.0.1:8797/?robot=prism) | Faceted shells and a copper particle accelerator, 37 pieces | [Recipe](printmytoy/robots/prism.json) · [shells](armature/sets/sleek.py) |
| [FM–03 Breakwater](http://127.0.0.1:8797/?robot=breakwater) | Custom outlines, wrench, cannon and separate bell plug, 38 pieces | [Editable slots](printmytoy/robots/breakwater.json) · [tool geometry](printmytoy/geometry/tools.py) |

**Print now** downloads a ZIP in Bambu 3MF or STL. Start with **01 Skeleton** and both fists. Print the remaining numbered plates by color while you assemble and pose the frame. For a single-color build, print only the file in **Alternative**. Each 3MF uses one filament. See [print status](docs/STATUS.md) for physical results and [the release procedure](printmytoy/README.md#canonical-robot-pipeline) for the checks behind a download.

## Pick a project

| Goal | First stop |
| --- | --- |
| Make a new suit in the editor | [Editable outlines, local saves and sharing](printmytoy/README.md#editing-and-sharing) |
| Give an agent control of one robot | [MCP example and revision handling](printmytoy/README.md#agent-sessions) |
| Change the site, add a tool or publish a kit | [App source map and testing recipes](printmytoy/AGENTS.md) |
| Fit an STL from your own CAD tool | [Connector guide](docs/SYSTEM.md) · [machine-readable dimensions](docs/spec.json) |
| Design another family of armor | [Add an armor set](#add-an-armor-set) · [how the outlines work](docs/ENVELOPE.md) |
| Investigate a tight fit | [Preflight](docs/PREFLIGHT.md) · [physical test notes](docs/STATUS.md) |
| Run the whole test suite | `make check` after setup. Use [focused checks](AGENTS.md#checks-by-change) during development. |

## Standalone CAD tools

Run `make armory` for the [Armory](http://127.0.0.1:8791/armory/), [Viewer](http://127.0.0.1:8791/viewer/) and [Cannon Forge](http://127.0.0.1:8791/forge/). The Armory and the web editor have different recipe formats. Use the editor that saved your JSON.

The standalone stock figure uses two plates, bones first and armor second. Two armor sets come with it. **Envelope** is a plain, finless shell with an optional press-in visor. It replaces Sleek and keeps the `sleek` filenames. **Hero** is faceted, with press-in trim and a sculpted face. Both fit the same bones, and pieces can be mixed.

Slicing needs [Bambu Studio](https://bambulab.com/en/download/studio).

```bash
uv run python -m armature build           # every STL into out/stl/, and the viewer's data
uv run python -m armature view            # the Armory, viewer and cannon forge on this computer
uv run pytest                   # does everything still move, seat and print?
uv run python -m armature slice           # every plate into out/plates/, or name the ones you want
uv run python -m armature preflight       # trace shell assembly with fit allowances in printed mm
uv run python -m armature check my.stl --as thigh   # does a part you made elsewhere fit?
uv run python -m armature spec            # rewrite docs/spec.json after changing a size
```

Build, Armory export, cannon forge export and slicing check [bed contact](docs/SYSTEM.md#bed-contact) for each body. If a part fails, widen its flat base or change its print orientation. A larger single-layer brim cannot fix a narrow attachment above it.

Print `figure_bones`, then `figure_armor`. On textured PEI the PLA bone plate adds 11 first-layer ties. Hook a fingernail under each raised tab and peel sideways to free the ball before assembly. With a new printer or filament, print `joint_test` and `shell_test` first: together they try the snap joint, the pegs, the snap-off supports and the seam in about 40 minutes.

Print the chest and back as a matched set and fit the back first. Each lower leg also needs its own matching shin and calf. The raised front edges overlap the rear plates. To release an Envelope visor, remove the helmet and push the lens forward from the [slot inside the chin](docs/ENVELOPE.md#remove-a-visor).

Read the recessed letters on the inside of the shell, or under the boot. **L** and **R** are the figure’s own left and right. **F** and **B** are front and back. Each leg uses **LF**, **LB**, **RF** and **RB** on both the thigh and lower leg. The Armory and stock plates use the labeled pairs. The older interchangeable `shin_front`, `shin_back` and `gauntlet` files still work on either side and omit the side letter.

## Design your own armor

After building, run `uv run python -m armature view` and open [the Armory](http://127.0.0.1:8791/armory/). Start with Envelope for the plain shape. Kestrel, Breakwater and Nightjar are mixed examples. Click a part on the figure or choose it in Assembly. Drag the background to orbit, zoom with the wheel, or use Focus and Explode.

- For any **Envelope** part except boots, choose **Edit outline**. Drag each center handle to move a section. Drag the orange ends to resize it in **Width** or **Depth**. One roundness slider shapes the whole part. **Crease** adds a sharp bend at an individual section. Drag away from the handles to orbit, Shift-drag to pan and scroll to zoom. Choose **3/4** for a clear view, switch parts in Assembly to keep editing, or choose **Done** to see the fit on the figure. [How the profile editor works](docs/ENVELOPE.md).
- In **Boots**, use **Boot profile** to go from compact to heavy. **Inspect boot** shows the part on its own. The toe, heel and sole grow together while the ankle stays in place. Earlier boot edits map to a single profile.
- In **Helmet**, pull the crown up and widen the brow to change the silhouette. Choose **Edit visor** to shape a capsule, X, cross or T and drag it up or down on the face. In **Shins**, choose **Calf** to flare the rear plate on its own. **Match both** copies the active outline to both plates.
- Turn on **Gem facets** for any Envelope part to build staggered triangular faces into the STL. A common 4 mm spacing target keeps the pattern consistent across the figure. Select Left or Right first to facet just one side. Turn the toggle off to restore the smooth outline.
- Mix Envelope and Hero parts with **Ridge**, a family of adjustable plates for the chest, back, shoulders, forearms, thighs and shins. Bare leaves a bone exposed. Heads and boots have their own cups, so choose a complete one. The unpegged Hero shoulder is excluded.
- Try a broad shoulder with a narrow cuff, twin pods on the back, or a diamond window over the reactor. On a Ridge shoulder, type one or two digits to engrave a squad number. Clear it to get the vents back.
- Choose **Both** to edit a pair together, or **Left** or **Right** to customize one limb. **Mirror** copies the selected side to its twin. Undo restores the last change.
- Assign each shell a spool. Change a filament color to update every piece using it. The preview shows separate prints in their own colors, including visors and trim. A single-piece boot stays one color.
- **Save kit** downloads a ZIP of armor for `figure_bones`. **Save part** and **Save pair** export a smaller selection. In Bambu Studio, open the ZIP's `armor.3mf`: each color has its own plate and the settings are chosen, for an A1 and PLA. For any other slicer, print one of each STL in its supplied orientation, at 100% scale, with slicer supports off. Try one part before committing to a whole plate.
- Open the ZIP's `design.json` in the Armory to edit the full build, even after a partial export. Copy link keeps the recipe in the URL. The recipient needs the same local server running at that address. No design is uploaded.

The Armory needs the Python server for live geometry and ZIPs. A static copy of the page alone cannot build parts. See [print status](docs/STATUS.md) for what has been tested in plastic.

## Check an assembly before printing

Run `uv run python -m armature preflight design.json` on a saved Armory recipe or omit the file for stock Envelope. The report checks straight insertion on the bone and front over back, with separate allowances for sideways alignment and manufacturing error. Use `--site chest` to focus on both torso panels. [Read the report and replay the 2+1 torso experiment](docs/PREFLIGHT.md).

## Size

Shapes are drawn in design units, at the size of the first build, and every print is scaled by `S` in `armature/scale.py` on its way out: two-thirds. Anything the printer has to resolve, such as a clearance or a rib, is written `real(mm)` and comes out at that many millimetres whatever `S` is. The STL files and `docs/SYSTEM.md` are in printed millimetres.

## What's where

| | |
|---|---|
| [`printmytoy/`](printmytoy/AGENTS.md) | Filamech web app, kit recipes, MCP relay, geometry server and Cloudflare packaging |
| [`studies/maintenance/`](studies/maintenance/README.md) | The source study used by the FM–01 generator |
| [`studies/shoulder/`](studies/shoulder/README.md), [`studies/tension/`](studies/tension/README.md) | Mechanical experiments and printable coupons |
| `armature/joint.py` | The snap-fit ball and cup every posable joint uses |
| `armature/scale.py` | How big the toy prints |
| `armature/skeleton.py` | The bones with their frame detail, the waist lock, the wrist and its twist lock, the reactor |
| `armature/connectors.py`, `hands.py` | Adapters for your own prints, and the hands |
| `armature/reach.py` | Where moving parts go, as shapes to cut from armor |
| `armature/plugs.py` | Split pegs that hold armor on, and the snap-off supports they print on |
| `armature/shells.py` | The insides of armor: clearances, plugs, seam lips. Works on any outside shape |
| `armature/sets/` | The armor sets: outside shapes, and a list of parts |
| `armature/preflight.py`, `armature/inspect_fit.py` | Sample shell insertion, measure clearance and report intended press contact |
| `armature/fit.py`, `tests/` | Poses the figure and measures what touches |
| `prints/` | Plates and printer settings |
| `armature/ridge.py` | Adjustable plates, vents and engraved shoulder numbers |
| `armory/`, `armature/armory.py` | The designer, its local preview endpoint and its kit exporter |
| `armature/project.py` | Writes a kit's Bambu Studio project, without needing Bambu Studio |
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
5. `uv run python -m armature build && uv run python -m armature view`. It is in the Armor set menu.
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

`prints/plates.toml` lists what goes on each plate, with its filament, walls and infill. `prints/profiles/` holds Bambu Studio's own A1, PLA Basic, PETG HF and process presets with our changes: gyroid infill, supports off, 0.20 and 0.12 mm layers. Bones use 6 walls and 15% infill; armor plates ask for 2 walls and 10%. The first layer runs slowly (25 mm/s) so parts hold the bed. Bone plates set `process = { seam_position = "random" }` so no two layers start their walls in the same place: a seam in one place is a line of joints up a jaw, wherever the slicer turns the part (`armature/seams.py` reads where they start from a sliced plate); `process` takes any Bambu Studio process setting. Bones have no round on their bed side and no ring grooves there, so more of each grips the bed. A plate can ask for `brim = 3`, a peel-off rim round each part, if a filament still lets go; none does now.

## Licenses and credit

- **Software** · I license the Filamech code, including the web editor, MCP relay and CAD generators, under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0). When redistributing code, include the license, retain applicable notices and mark files you’ve changed.
- **Designs and creative work** · I license my robot and armor designs, including their STL and 3MF models, illustrations, assembly guides and stories, under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). You can remix them and sell prints. When sharing or selling them, credit the original, link to the license, keep applicable notices and say what you changed.
- **Your designs** · Use the [connector specifications](docs/SYSTEM.md) freely to make compatible parts. I claim no rights in your original work just because you used these tools. If you remix a Filamech design, credit the parts you used.

For a remix, a credit like this works well in a project description, build guide or product listing. Swap in your own changes.

> Based on [Filamech](https://printmytoy.app) © 2026 [Danilo Campos](https://pandora.associates), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). I redesigned the helmet and added a second pair of arms.

Third-party materials, including [Manifold](forge/vendor/manifold-LICENSE.txt) and the Bambu Studio profiles, retain their own licenses.
