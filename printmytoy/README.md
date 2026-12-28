# Print My Toy

Part of the [Filamech Armor System](../README.md). See the [app source map](AGENTS.md) for where to edit each feature.

[Maintenance](http://127.0.0.1:8797/) opens on the broad service-hatch study with white silk armor, a black frame and a wrench in the right wrist of the original gauntlet. [Prism](http://127.0.0.1:8797/?robot=prism) pairs navy–teal silk with a metallic copper frame and a left-arm particle accelerator. The shader approximates a dual-color strand. Print orientation and filament affect the result.

[Breakwater](http://127.0.0.1:8797/?robot=breakwater) is FM–03, the 38-piece advanced kit. The robot’s left arm carries an octagonal cannon and a separate bell plug. Its right arm carries a wrench. Orange and cream silk armor sits beside matte black parts on a pearlescent teal frame and cannon. The five-color ZIP includes the editable design and an assembly sequence. The editor loads the checked kit meshes directly until a geometry change requires another fit check.

**Print now** downloads a ZIP in your chosen format, Bambu 3MF or binary STL. Print **01 Skeleton** first. It includes both fists, even on a kit with two tools. Start **02** while you assemble and pose the frame. Print the rest of the numbered plates once each for the pictured finish. For a single-color build, print only the complete robot in **Alternative**. Custom shades include the hex value in the filename. The ZIP includes a print guide and the editable design. Each 3MF has one PLA slot, named objects and a 0.12 mm visor where present. The cover shows estimated print time and filament in grams for the skeleton and the full numbered set. The guide also shows the one-plate estimate. The editor can also export individual parts and armor-only kits. A pose changes only the preview.

## Illustrated build guide

Open **Build guide** and choose Plate, Cleanup, Frame or Armor. Select a drawing to enlarge it, switch to 3D for inspection, or print all four pages. Cleanup shows how to peel the 11 ball tabs and remove peg supports. Gray marks the removable pieces. The demonstrations illustrate the motion and do not predict the force needed. The still drawings are used for printing and by default when reduced motion is enabled.

Choose **PLA for a display skeleton**. It gives the best finish, but joints can lose holding strength over time. Choose **PETG for heavy play**. It can look plainer, but joints grip better through repeated posing. For **armor**, PLA and PETG both work well. PETG also works well for translucent parts. Pick a color for each part in Customize. Estimates on the guide use the PLA slice. Each revision still needs its own physical confirmation.

`npm run robots` builds the manual from the same geometry as the print files. The bake separates the upper arm tab and shin web from their parent parts. [illustrate.mjs](scripts/illustrate.mjs) assembles the drawings, and [ink.mjs](scripts/ink.mjs) renders the 3D surfaces with depth-tested outlines. To revise the illustrations after a bake, run `node scripts/illustrate.mjs` before bundling.

## Run locally

Use the surrounding mech-armature checkout, Python 3.12+ with uv, and Node 24+ with npm. This app depends on the current armature sources, prints/profiles, prints/plates.toml and studies/maintenance/{plate,detail}.py. Include those sources when transferring this workspace. The build needs no API keys.

```sh
# From the mech-armature root
uv sync --frozen
cd printmytoy
npm ci
npm run dev
```

Wrangler serves the Worker, static assets and Durable Object on [127.0.0.1:8797](http://127.0.0.1:8797/). The same command starts a Python geometry server on the loopback interface at port 8798. After the first build use `npm run preview` to restart both processes. File watching is disabled because Worker restarts drop live MCP rooms. Run `npm run bundle` after client changes, restart the preview and reload. If the Armory profile bounds change, run `npm run profiles` first. Keep generated kits, dist, Wrangler state and private session URLs out of Git.

For a local test of the production Worker and its Docker container, run `CHOKIDAR_USEPOLLING=true npx wrangler dev --config wrangler.production.jsonc --ip 127.0.0.1 --port 8801` after bundling. In a second terminal run `PMT_CONTAINER=1 npm run test:relay`. This exercises the production path without a deployment. Keep generated files unchanged while the test runs so Wrangler does not reload the Worker.

## Editing and sharing

In **Customize**, select **Pose** and choose a preset. Turn on **Animate** to loop the motion or turn it off to restore the still pose. Dragging a limb stops the animation at the current frame and switches to **Custom**. Choose a preset to enable **Animate** again. Posing affects only the preview.

Dragging an outline slider deforms a temporary copy of the worn mesh once per animation frame. The browser uses the section data from `npm run profiles`. Releasing the slider (or a held arrow key) requests the actual geometry and fit proof, reusing an existing checked result for the same recipe when available. Only accepted revisions enter undo history, autosave and print exports. The preview approximates the silhouette and cannot cut sockets or rebuild topology.

**My robots** keeps named designs in this browser's local storage. The first visit recovers the previous single draft. Save a copy before exploring a variation. IndexedDB caches checked custom meshes and proofs by saved robot, geometry parameters and CAD build. Clearing site data removes these local copies. The base kits ship with the app. New custom geometry and cache misses still use the geometry service.

Each checked edit updates the address bar in place with a `#design=PMT1.…` fragment. **Share** opens a preview with **Copy link**. The shared editor URL carries the snapshot in `/customize?robot=…&design=PMT1.…` so the server can render the actual armor and colors. Anyone with the link can read the design. Opening Share sends the recipe to the preview service, even before you copy. The page and URL analytics can also see the recipe. Older links and codes over 8,000 characters use the fragment and show the base kit card.

Open a shared link directly or use **Paste link or code**. Fresh links open a separate local copy after a successful fit check. Reloading the same history entry reuses its local model if it still matches. Links use the current origin, so localhost links are for testing. Guide links omit the automatic download.

On a slow first load, the viewer shows the skeleton and available stock parts while CAD generates the custom pieces. Downloads stay locked until the fit checks pass. A new tab opening the last saved design can reuse that browser's checked geometry without taking over the original save.

The production workshop caches up to 64 complete CAD responses for 24 hours each. It keys them by Worker version and a digest of the exact geometry request, which excludes paint. The cache stores the preview and printable meshes with both fit checks. It does not store the request body, link, or visitor identity. Simultaneous requests for the same geometry share the first build. Errors, incomplete streams and responses over 7.5 MB are never cached. A new deployment starts with a fresh cache key.

Opening Share requests the same image URL used by Open Graph readers. Production caches the JPEG for up to 24 hours at the edge and in the shared cards Durable Object, which retains up to 128 images keyed by recipe digest. Missing images can be rebuilt from the URL. If rendering fails, the lineup appears without caching the failure. The card renderer skips print validation and its previews never authorize exports. To refresh the ten stock images after kit or artwork changes, run `npm run cards` with Chrome installed and the kits baked, then `npm run bundle`.

**Copy code** encodes design JSON as a `PMT1.` prefix followed by unpadded base64url of gzip data. The code carries the kit choice, dimensions, gauntlets and colors. It omits camera position, pose, names, history, meshes and fit results. **Paste link or code** validates the recipe and opens a new robot. Download JSON for a readable backup.

## PostHog

The browser shares the Network Games and Timeline project. Filter on `$host` and `$pathname` for the homepage, `/customize` and `/print`. The SDK keeps its standard URL, referrer and campaign properties. Production builds enable analytics on HTTPS at `printmytoy.app` and `www.printmytoy.app`. To use a different domain, set `VITE_ANALYTICS_HOST` to the bare hostname at build time. Local previews, Do Not Track and Global Privacy Control skip initialization.

The router emits `$pageview`. Use `robot_selected`, `format_selected`, `print_requested` and `download_requested` to follow the print flow. A download request records an automatic link, manual link or editor export. It cannot confirm the browser saved the file or that anyone printed it. The editor emits `mcp_session_started` when the relay is ready and `design_updated` after a successful editor or agent change. These events omit the design and private session link. Autocapture and session recording are off.

## Canonical robot pipeline

1. **Define the recipe.** Add a lowercase ID in [robots](robots) with a matching filename, sequential kit number, positive revision, four swatches, a spool name per printed color (including overrides) and `physical: null`. Supply a family or a full set of editor slots as in [Breakwater](robots/breakwater.json). For a family, use an existing generator or register one in [bake.py](scripts/bake.py). A family supplies both sides and the same named sites as the existing kits. Keep the shared skeleton unchanged. Increment the revision for geometry changes, clear prior approval and rerun the pipeline.
2. **Generate and check.** `npm run robots` loads the frame with 11 removable ties. The base layout has 13 frame pieces including fists and 20 armor and trim pieces. Family recipes can override individual slots with `defaults`. Maintenance swaps one fist for a wrench and keeps both sleeves (33 pieces). Prism swaps one fist and sleeve for four rings, an accelerator and a plug (37 pieces). Breakwater replaces the two fists and sleeves with six rings, two locking caps and one plug. The numbered sets include the spare fists, bringing the totals to 34, 38 and 40 pieces respectively. [checks.py](scripts/checks.py) checks solid count, positive volume, bed contact, layer starts, shell walls without print aids, 16 centered insertion checks per side with 0.05 mm tolerance, and 133 joint samples per side. The builder also samples neighboring mixed sets. It packs the complete kit and the color plates, reopens the combined STL, checks the named frame settings in the Bambu project, records SHA-256 hashes of the two ZIPs and emits lightweight previews plus full-resolution print meshes. [colors.mjs](scripts/colors.mjs) uses the same packer as the browser.
3. **Verify the app.** `npm run verify` checks the client and Worker types, runs the export, validation and live geometry tests, and executes [four Coherence invariants](PrintMyToy.spec.md) with the local npm CLI. Each has a recorded negative case and passing rerun. `npm run test:relay` uses the SDK against a running local preview. Run `uv run pytest` and `uv run armature spec` at the parent root when changing geometry and review any changes to the system spec.
4. **Slice the outputs.** `npm run slice` needs Bambu Studio. Set `BAMBU_STUDIO` to its executable if it lives outside the default macOS path. Each job uses a temporary data directory. It generates G-code locally with orientation and arrangement fixed, checks bed limits, object settings, support use and toolpaths, and checks the seam distribution on all eight limb sockets in the combined Bambu project and across the color projects. It covers both canonical formats, every color plate and a mixed editor project. Nothing is sent to a printer. The estimates use Bambu A1 slices for the selected format. The full build sums the numbered plates, including any spare fists. The alternative uses only the parts in the final design. Commit the updated `src/print-times.json` after slicing. Estimates are keyed by file digest and disappear for changed files until you slice again. The guide and release checks use the full slice report. `npm run slice:studio` additionally reopens Studio's exported project and checks the per-object settings after slicing. This optional round trip needs a working desktop session on macOS.
5. **Review the candidate.** `npm run release` reruns steps 2–4, bundles the site, checks the final downloads against the slice report and performs a Wrangler dry run. Inspect `dist/kits/catalog.json`, `dist/kits/slice-report.json`, and the first layers, bridges, overhangs and webs in the slicer. A floating-region warning fails the slice. The waist of each hip panel must be one continuous section for the first 2 mm, before the breakaway web begins. Check the tapered sides in plastic. The A1 estimates assume PLA Basic and a 0.4 mm nozzle. Silk and metallic spools can require different settings.
6. **Confirm in plastic.** The owner [confirmed all three current kits in plastic](../docs/STATUS.md#filamech-skeleton-first-kits). For each candidate print the two one-plate formats, remove the ties, rims and webs, count all pieces, assemble the robot and check the visor, grip, joint release, range of motion and standing. Record the printer, filament, settings, observed warnings and results in [STATUS.md](../docs/STATUS.md). Only after the owner confirms the results, set the recipe's `physical` to an object with `evidence` pointing to that specific record and `files` copied from that robot's catalog entry. Any digest mismatch invalidates the badge and production check.
7. **Deploy when approved.** Run `npm run deploy` from a machine with the slicer, Docker and Cloudflare credentials for the intended account. This repeats the candidate checks and requires matching physical records before calling Wrangler. [wrangler.production.jsonc](wrangler.production.jsonc) declares the Worker, static assets, session rooms and a Cloudflare Container for the Python engine. The build context is the parent checkout. The account must support Containers, which can incur charges. The [Durable Object Container API](https://developers.cloudflare.com/containers/examples/stateless/) starts the named CAD image on demand. One container handles one build at a time, has outbound networking disabled and sleeps after five idle minutes. Cold starts can delay the first preview. The editor's geometry endpoint is public and accepts up to 24 KiB of JSON. Apply traffic limits appropriate to the intended audience before public launch. The domain is a working name. No account, DNS record or production route is hardcoded.

### Cloudflare preview builds

Cloudflare Workers Builds watches `daniloc/filamech` on `main` from the repository root. Use `cd printmytoy && npm ci && npm run build:cloud` for the build and `cd printmytoy && npx wrangler deploy --config wrangler.production.jsonc` for deployment. The preview uses workers.dev. GitHub hosts source and versioned kit assets only.

The Linux build downloads the verified kit bundle pinned by [cloud-kits.json](cloud-kits.json). It checks the source fingerprint and archive digest, runs the TypeScript checks and app tests, bundles the site, and checks all six downloads against slice reports and physical approval. A change to a tracked kit input stops deployment until the new assets are verified. Use a fresh checkout for this command because it replaces generated `public/kits`.

For new kit inputs, run the canonical pipeline above and confirm the current files before packaging. From this directory, choose a unique release tag beginning with `kits-`, then run the following with the target source commit already on GitHub.

```bash
node scripts/cloud-kits.mjs "$TAG"
gh release create "$TAG" ../out/filamech-kits.tar.gz --target "$(git rev-parse HEAD)" --title "$TAG" --generate-notes
npm run build:cloud
```

Commit the updated `cloud-kits.json` with the release. A subsequent push to main uses the pinned download. Keep generated meshes and printer jobs out of Git.

## Tool gauntlets

Open [Breakwater with both tools](http://127.0.0.1:8797/customize?robot=prism&example=breakwater) or choose **Customize → Gauntlets**. Choose Left, Right or Both, then **Shell style → Tool stack**. Select the Cannon, Wrench or Accelerator preview to install a complete stack. Change **Wrist cap** to keep your rings and swap only the tool. Choose **Restore sleeve** to bring back the sleeve and hand, including its earlier guard.

To keep an existing sleeve, choose **Hands → Left or Right → Wrench**. In MCP, edit the hand with `"wrist": "wrench"`. Choosing a hand style restores the fist.

Select the tall elbow collar. Drag the orange grip to flare its wrist end. The dark grip changes the wall at the elbow. The arm cannon starts at 2.5 mm near the joint and opens to 6 mm at the rim. On the first ring only, MCP accepts an optional `flare` equal to the finished rim thickness in millimetres with one decimal place (for example, `4.3` means 4.3 mm). It ranges from `thickness` to 6 mm. Omit it for a straight collar. Only the last 7 mm widen. Print with the wide end on the bed.

Select the cannon on the robot or the last swatch beside the rings, then **Zoom to cannon**. The dark handles set the cowl width and length. The orange handle sets the center bell width. Dragging a rim against its limit moves the other rim to preserve the gap. Hold Shift to fine-tune, or use the arrow keys. Choose round, square, hex or octagon to shape both rims. Print the cowl with both lips on the bed and the quarter-turn post pointing up. The center bell has a blind socket for a separate flat plug.

**Particle accelerator** adds four coils connected by rails. Choose **Zoom to accelerator** to drag the coil width, length and core width on the model. The core plug prints separately for a contrasting or translucent filament. Print the coils as one piece with the flat face down, post up.

Breakwater r2 and custom cannon, accelerator and wrench caps share a 10 mm solid post with four tapered grip ribs. To upgrade either tool on r1, reprint just its cap. Reuse the forearm, rings and cannon plug. Align the tabs with the wrist slots, push the cap fully home and turn 90° to lock. Check that the cap stays seated as the arm moves. The owner confirmed improved cannon retention in teal silk PLA. The current kits have owner confirmation. Individual tool endurance results are unrecorded.

The **Bell plug** color follows the visor until you choose another color. **Plug STL** exports just the insert. The kit ZIP includes it on the corresponding numbered color plate. The Bambu project keeps it as a separate object. Print the insert with the engraved face on the bed. Its V-groove follows the profile 0.9 mm inside the edge and closes over 0.45 mm of height. Keep the first layer at 0.2 mm for the checked setup. Align the profile and press the tapered end into the matching bell until the face sits flush. The new socket differs from the earlier open recess, so use the updated cap with this plug. Check fit in the intended filaments before printing a full kit.

MCP accepts an optional `jet` object beside `rings` when `cap` is `cannon` or `accelerator`. On the accelerator, `width` sets the outer coils and `bell` sets the core. A saved cannon without this object opens with the current default jet. Example settings are `"jet": {"profile":"round","width":27.6,"bell":14.6,"length":22}`. Use tenths of a millimetre. The cowl spans 20–30 mm, the bell spans 8–22 mm and the cap length beyond the wrist is 16–29 mm. Measure across flats. Keep the bell at least 8 mm narrower than the cowl to leave 4 mm per side for the gap and wall. The cap length is independent of the 28 mm ring stack. For a contrasting plug, set `plugColor` on the tool beside `jet`, for example `"#33f4ec"`. Omit it to follow the visor.

Print the wrench standing on both jaw tips, with the twist-lock post pointing up. The inside shoulders close with a 1.3 mm bridge. A taper supports the round collar as it grows out of the handle. Leave automatic supports off.

Each stack uses the existing forearm as its core. Slide the elbow collar on from the wrist first, then rings 2 onward. The split in the collar faces the elbow bend. Leave off the fist. Line up the cap lugs with the wrist slots, press in and twist a quarter turn. The 3MF retains individual objects, using the frame settings for the cap. Each kit ZIP includes a separate plate per spool.

The editor redistributes height as rings change. MCP accepts a complete stack through `build_tool_gauntlet` with `revision`, `side` and `tool`, or through the `tool` field on a forearm edit in `edit_armor`. Use `describe_armor` for `forearm` to get both examples. Send 2–5 rings from elbow to wrist, totaling 28 mm. The first ring spans 19–26 mm and the remaining rings span 2–9 mm each. Thickness is 1.6–3.4 mm on the elbow collar and 1.6–6.7 mm on later rings, measured radially from the bore envelope to a flat for polygons. To match the collar, add 0.7 mm to its flare or straight thickness. A 6 mm flare and 6.7 mm ring both measure 24.8 mm across. Dragging a short ring snaps to the collar width. Hold Shift or use arrow keys for finer adjustment. Use 0.1 mm increments. The optional color on a ring overrides forearm paint and the cap color overrides frame paint.

```json
{
  "revision": 1,
  "side": "Right",
  "tool": {
    "cap": "wrench",
    "rings": [
      { "profile": "octagon", "height": 19.5, "thickness": 2.2 },
      { "profile": "round", "height": 2, "thickness": 1.7, "color": "#29424b" },
      { "profile": "hex", "height": 4, "thickness": 3.1 },
      { "profile": "round", "height": 2.5, "thickness": 2.2, "color": "#33f4ec" }
    ]
  }
}
```

The generator checks the individual solids, the sliding bore, elbow stop, keyed insertion, quarter turn, retention and joint travel. To reproduce the separate 40-piece development example through the local MCP relay, run `PMT_TOOLS=/tmp/Breakwater npm run test:relay` with the preview running. It writes the editable JSON, Bambu project, single STL and color ZIP.

## Agent sessions

In **Customize → MCP**, start a session, copy the private HTTP URL or JSON config into a Streamable HTTP client, and keep the editor open. Anyone holding the URL can edit the active design. Keep it out of source control, logs and screenshots. Disconnect to revoke access. Sessions expire after one hour.

The browser owns the current revision, previews and undo history. A session stays tied to that tab. Agents can see the model canvas and the design recipe. They cannot operate a printer.

1. Call `read_design` for the revision, slots, palette and any completed fit checks.
2. Call `describe_armor` for each site you want to change. It returns field names, defaults, ranges and combination rules. The ten sites are `head`, `chest`, `chest_back`, `upper_arm`, `forearm`, `hand`, `pelvis`, `thigh`, `shin` and `foot`. Paired sites default to `Both` and also accept `Left` or `Right`.
3. Submit up to 16 edits in one `design_armor` call using the revision you read. Omitted dimensions use the generator defaults. Set `refine` to true on an existing custom shape to retain its other parameters. Use `edit_armor` to paint parts or reset them to a kit. For a custom sleeve, set `part` to `forearm` in `design_armor`. Set width, depth and height at the wrist, middle and upper arm end, and choose roundness in 1% increments within the fit limits.
4. Use `preview_robot` with `view` set to `current`, `front`, `left`, `right` or `back` for a JPEG without changing the editor camera. Read the new revision before further edits. If an edit fails, inspect the error and read the design again. A busy geometry server can be retried.

For example, if the current revision is 1, this input to `design_armor` creates a faceted helmet and its fitted T-shaped visor.

```json
{
  "revision": 1,
  "edits": [{
    "part": "head",
    "shape": {
      "surface": "faceted",
      "dimensions": { "browWidth": 21.5, "crownWidth": 17.5, "visorWidth": 13.2, "visorHeight": 6 },
      "visor": "T"
    }
  }]
}
```

[The complete sample](tests/armor.json) is the edits array for a new suit. Use `PMT_SAMPLE=/tmp/suit.3mf npm run test:relay` with the preview running to generate it in an isolated session and save the project and its adjacent design JSON. The sample uses the Prism palette. Choose **Shell style → Custom outline** to edit the same parameters by hand.

## How a custom part becomes printable

The [geometry engine](geometry/engine.py) accepts bounded parameters in printed millimeters. It builds section profiles, faceted or smooth surfaces, custom visor cutouts and inserts, independent shin and calf profiles, beveled boots and integral hand guards. Socket geometry, the wrist shaft, the fist grip and shared frame stay fixed. The engine accepts no uploaded meshes, code or external assets.

Smooth chest and back panels use evenly spaced rows between section handles and interpolate radii along shared angular samples. The backing protects the mounts. Reject disconnected or perforated panels before preview and export. The viewer keeps the full edited skin mesh and splits shading at named creases. The Breakwater regression traces the waist-to-ribs transition on both sides.

Each new outline streams to the viewer as soon as its preview mesh is ready. The engine checks the actual print solids, bed contact, unsupported layer starts, shell walls and gauntlet grip. It checks the assembled combination with 16 insertion checks and 133 sampled poses per side. The editor holds exports until the full batch passes. A failed check, stale revision or disconnected agent discards the proposed change. A successful batch is one undo step. Paint-only changes reuse checked geometry. Reopening a saved design rebuilds custom meshes when needed.

Checks are geometric and sampled. The sample passed a separate Bambu Studio A1 slice with 33 objects, eight socket seam checks and no slicer supports. Regenerate older plates from their design JSON to pick up the revised hip panels. Check the physical fit of each new design before treating it as proven.

Design JSON uses the web app's schema. Legacy Armory recipes and arbitrary curves need an adapter. Color overrides change preview and spool grouping. The editor and kit builder use the same 3MF packer. STL geometry carries no color information.
