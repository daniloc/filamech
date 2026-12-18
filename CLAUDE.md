# Working on this project

Read `AGENTS.md` first: it has the commands, the rules a part must keep and a recipe for each kind of part. This file adds what is particular to this owner and this machine.

`README.md` has the layout and `docs/STATUS.md` what has really been printed. Shapes are drawn in design units and every print is scaled by `S` in `armature/scale.py` (now 2/3). Write anything the printer must resolve as `real(mm)`.

## Every change

1. Edit, then `uv run pytest` (about 45 s). It covers joint travel, seating, plug clearance and printing without supports, for every set.
2. `uv run armature build`, and look at it in the viewer. Passing tests don't mean it looks right.
3. `uv run armature spec` if a size changed; a test fails if `docs/spec.json` is stale.
4. `uv run armature slice <plates>` for any plate whose parts changed.
5. Commit source only. `out/` and `viewer/parts.js` are generated.

If a test fails, fix the shape. Change a tolerance or a limit only when the user agrees to lose that movement, and say so.

## Rules the geometry depends on

- Put new clearances in `reach.py` or `shells.py`, so every set gets them. Sets hold outside shapes and part lists only.
- The skeleton is shared. Changing a size there affects every set and everything already printed, so check with the user first.
- Jaws, springs and plugs must bend along their layers. Check `lay` when you add one.
- A part that starts in mid-air fails the tests. Give it a 45 degree slope, or a web from `plugs.py`. Don't turn on slicer supports.
- Raised detail needs at least 0.8 of width and grooves 0.5 for a 0.4 nozzle.
- Detail on bones is cut in, never raised: armor clears them by about 0.2.
- For more joint grip, thicken the jaws (`JAW`); don't add ribs to them.

## The user

- Wants simple, quick iterations and toy-like results over realism. Overthinking is the usual complaint.
- Prints on A1s in PLA, bones and armor alike; PETG also works. Long prints need a reason; offer a small test plate first.
- The pitch: play quickly, figures are extremely cheap, build a collection in days. A figure is two plates, bones then armor.
- Nothing is proven until they say it printed. Update `docs/STATUS.md` when they do.

## Outside this folder

- The viewer is also a private claude.ai artifact, "Mech armature viewer", slug `ab08188e-55eb-4511-a6e4-6555a6ae407b`. Update it with `viewer/index.html` and `viewer/parts.js` after a visible change.
- The cannon forge is a second private artifact, "Cannon forge", slug `8775493b-a6cc-4a96-b0b3-726a3a823f13`. Files: `forge/index.html`, `app.js`, `cannon.js`, `parts.js` and `vendor/`. It needs the `downloads` capability.
- On this Mac something re-hides files inside `.venv`, and Python then ignores the link to this folder: `armature` can't be found. `chflags nohidden .venv/lib/python*/site-packages/*.pth` fixes it for a while; `uv run python -m armature ...` and `uv run pytest` work regardless.
- `.mcp.json` holds a secret connector URL. It is ignored by git. Never print it or commit it.
