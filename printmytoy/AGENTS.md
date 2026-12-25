# Print My Toy · app guide

Read the [system guide](../AGENTS.md) for shared geometry and the [app README](README.md) for setup and release. Commands here run inside `printmytoy/` unless marked otherwise.

## Pick an entry point

| Goal | Start here | Check |
| --- | --- | --- |
| Change the cover, page dots or actions | [index.html](index.html), [cover.css](src/cover.css), [main.ts](src/main.ts) | Switch kits with arrows and dots. Reload the URL and check the name, active dot and download target. |
| Change pose, selection or shadows | [studio.ts](src/studio.ts), [selection.ts](src/selection.ts) | Compare both arms, skeleton mode and exploded view on desktop and phone. |
| Change how a print looks | [filament.ts](src/filament.ts) (layer lines, silk, metallic), [lightbox.ts](src/lightbox.ts) (what it reflects), [lay.json](src/lay.json) (print direction, checked against the CAD) | Compare all three kits at normal size and zoomed right in. A finish comes from a word in the recipe's filament name: silk, metallic, pearl or matte. |
| Add an inspector control | [outline.ts](src/outline.ts), [slider.ts](src/slider.ts), [morph.ts](src/morph.ts) | [Outline tests](tests/outline.test.js), [model tests](tests/models.test.js) and release-to-check behavior |
| Build a gauntlet | [tools.ts](src/tools.ts), [handles.ts](src/handles.ts), [stack.ts](src/stack.ts) | [Tool CAD](geometry/tools.py), [jet CAD](geometry/jet.py), [tool tests](tests/tools.test.js) |
| Change local saves, share links or undo | [models.ts](src/models.ts), [library.ts](src/library.ts), [main.ts](src/main.ts) | Open a shared link in a second tab. A failed import must preserve the current robot. |
| Change assembly instructions | [manual.ts](src/manual.ts), [assembly.ts](src/assembly.ts), [illustrate.mjs](scripts/illustrate.mjs), [ink.mjs](scripts/ink.mjs) | Rebuild drawings with `node scripts/illustrate.mjs`. Inspect static pages, motion and reduced motion. |
| Change downloads or packing | [print.ts](src/print.ts), [export.worker.ts](src/export.worker.ts), [colors.mjs](scripts/colors.mjs), [project.py](../armature/project.py) | [Kit tests](tests/kit.test.js), `npm run slice` and [release checks](scripts/release.mjs) |
| Extend an agent tool | [Worker](worker/index.ts), [editor connection](src/live.ts), [data contract](src/design.ts) | Run `npm run test:relay` in a second terminal against the preview. |

## Trace one edit

1. The editor and MCP share [design.ts](src/design.ts). They apply edits to a copy of the current recipe. The browser owns the revision. Use [the MCP examples](README.md#agent-sessions) for a session that needs no source changes.
2. A slider drag deforms a temporary preview. On release, [assets.ts](src/assets.ts) resolves checked parts or sends a bounded recipe to `/live/armor`. The [local service](geometry/server.py) and [Cloudflare container](worker/cloud.ts) both run [engine.py](geometry/engine.py).
3. The engine emits previews before the final print meshes and checks. A preview alone never authorizes export. Keep the last accepted design on failure. Review [the invariants](PrintMyToy.spec.md) before changing this boundary.
4. The [shape schema](src/shapes.ts) reads [profiles.json](src/profiles.json). Update [the Python source](geometry/specs.py) or the [shared profiles](../armature/profiles.py), then regenerate with `npm run profiles`. Keep the app and MCP bounds in sync.

## Try a new kit

**Explore first.** Open [Breakwater in Customize](http://127.0.0.1:8797/customize?robot=breakwater), save a copy, change one side and download JSON. The editor accepts that file or a share link. Keep experiments outside `robots/` until you want a catalog entry.

**Add a stock variant.** Copy [Maintenance](robots/maintenance.json) or [Prism](robots/prism.json) to a new lowercase filename. Match the ID to the filename, assign the next sequential number, start revision 1 and leave `physical` null. Give every printed color a filament name. Use `family` for a registered generator.

**Add a sculpted kit.** [Breakwater](robots/breakwater.json) shows how to embed complete editable `slots` instead of a family. Its source parts come from Prism. Preserve the per-side tools and the hidden hand definitions. In [bake.py](scripts/bake.py), `bake_design` runs the live generator and packages its checked meshes. For new tool layouts, review the illustrated assembly order, cap settings, [3MF template choice](src/print.ts), part counts and per-color exports.

**Wire it in.** The catalog generates navigation and styles. Check kit-specific artwork in [cover.css](src/cover.css), finish and assembly text in [main.ts](src/main.ts), and printed instructions in [colors.mjs](scripts/colors.mjs). Exercise every format. Model changes invalidate prior physical confirmation.

## Local loop

- **New checkout** — run `make setup` and `make app` from the root. Ports 8797 and 8798 serve the site and local CAD. Restarting the preview disconnects MCP sessions.
- **UI** — stop the preview, run `make preview` from the root and reload. This reuses baked kits. Run `npm run typecheck` and `npm test` here.
- **CAD or kit recipes** — run `npm run build` then `npm run verify`. The latter runs the app tests, geometry tests and Coherence. Run the root tests as well for shared geometry.
- **Download changes** — run the [full release procedure](README.md#canonical-robot-pipeline). The local build works without Bambu Studio. The slice report and production checks require additional tools. Keep printer dispatch and deployment separate from local verification.

The source of a web kit is its recipe and generators. `public/kits/`, `dist/`, `.wrangler/` and `node_modules/` are disposable. Never include a private MCP session link in a fixture, screenshot or log.
