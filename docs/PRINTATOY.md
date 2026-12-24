# Print My Toy · product plan

The working name is **printmytoy.app**. See the [application and release procedure](../printmytoy/README.md) for the current implementation. This design brief includes future editor capabilities.

A visitor can play with a robot, print that exact kit, or reshape it with their hands or their own agent. The first print is free. No account, email, model subscription or multicolor system is needed. The skeleton stays freely available for replacements and new armor.

## The first minute

**Home · /**

Use **Maintenance**, the broad 45° service-hatch version in [the first Armory study](../out/armory/Maintenance-study/wide/body1.png). Keep the original asymmetric details on the shoulders and cuffs. Use white armor, a black skeleton, black fists, hip covers and boots, and an orange visor. The [articulated display asset](../out/printatoy-study/Maintenance.glb) has separate pivots for posing. It omits print aids.

Put the complete robot in a lively three-quarter pose (about 127 mm high as posed in the display asset), large enough to grab, with room around the hands. A small wordmark, one line of help, two big buttons. “Drag a limb to pose. Drag the background to turn.” Stop the gentle idle turn on first input and respect reduced motion. A reset and accessible pose presets support people who can't drag. On phones keep both actions visible beneath the robot.

- **Print now** has a small adjacent format selector, initially **Bambu 3MF** or switch to **STL**. One tap proceeds with the selected format. Show “One plate. One robot.” Explain that the default can print in one color. Offer the pictured black, white and orange finish separately with parts grouped by filament.
- **Customize** moves the same robot left and opens the controls beside it. Preserve pose, camera, selected part and recipe. A prior local draft is an explicit “Resume” option so it never silently replaces the advertised kit.
- Ship just the default display meshes, joint data and a still of the same pose first. Load the full Armory and geometry engine only for Customize. Keep both downloads accessible if the viewer fails.

**Print guide · /print?format=3mf or /print?format=stl**

Transition to the guide and request the versioned same-origin attachment once on that navigation. Keep **Download again** and the other format visible immediately in case the browser blocks it. Direct visits initiate once. History restoration, re-rendering, and guide links shouldn't retrigger it. Say “Your download should start automatically.” The site can't confirm a file was saved.

Show the actual laid-out parts beside the steps. Tap a part to highlight it on the assembled robot. The most useful illustration is a two-color closeup of what comes off and what stays. A first-time printer should be able to assemble from this page on a phone.

1. **Slice.** PLA, 0.4 mm nozzle, 0.20 mm first layer, 100% scale in mm. Keep the supplied orientation. Turn slicer supports and extra brims off. Open the 3MF as a project, choose your printer and filament and slice. Show the single-profile settings below for STL. No glue.
2. **Peel the tabs.** Once cool, lift the raised tab by each ball and peel sideways. There are 11. Peel the thin rims on the armor.
3. **Free the pegs.** Twist the handle on each thin web beneath an elevated armor peg with pliers, or use angled flush snips on the small connecting teeth. Keep both prongs. Shoulder and rear thigh pegs sit directly on the bed. Leave those pegs intact. Show the separate R5 socket detail. Its tiny contacts are designed to separate on straight insertion. Keep the permanent material at the roots of the fingers.
4. **Snap together.** Use a diagram for the frame and insert balls straight. Stop if a finger lifts or turns white. Slide gauntlets on before fists. Match recessed L/R to the robot’s own sides, F/B to front/back. Seat the back before the chest and rear leg shells before fronts. Press the visor into the helmet. Show a final exploded view and a replacement-part link.
5. **Make another set.** Reopen this recipe in Customize with “Armor only” in easy reach. Offer the joint and shell test pieces as optional troubleshooting.

## Maintenance release check

The first [Maintenance recipe](../printmytoy/robots/maintenance.json) uses the broad service-hatch shell and R5 frame. It occupies 140.42 × 146.62 mm. Local reinforcement at the shoulder pockets fixes the original narrow chest walls. The build checks walls, seating and articulation on both sides. Bambu Studio produced one plate with no generated supports and flagged potential floating regions on the hip shells. Confirm that the breakaway webs release cleanly in plastic. The original R1 print had different shoulder parts.

The second [Prism recipe](../printmytoy/robots/prism.json) pairs faceted navy–teal silk armor with a copper frame and visor. The two color plates reproduce the filament grouping. The appearance depends on filament and print orientation.

## Earlier Envelope plate study

The initial study used **Envelope** with the current R5 skeleton, two fists, reactor and removable visor. Leave the spare cannon in the custom system. The figures below apply only to this earlier layout.

A local feasibility slice used the current working tree, Bambu Studio CLI, A1, PLA Basic and textured PEI. The 13 frame pieces and 20 armor pieces occupy 147.25 × 147.41 mm, with 5 mm between bounding boxes. The 11 first-layer ties are included. Both slices reported a single plate, no parts outside it and no slicer supports.

| File | Settings tested | Slicer estimate |
| --- | --- | --- |
| Bambu project | 33 named objects, 6 walls and 15% gyroid on the frame, 2 and 10% on armor, 0.12 mm visor, otherwise 0.20 mm | 3 h 44 min · 50.63 g |
| Single binary STL | 33 disconnected solids in one file, 0.20 mm throughout, 6 walls and 15% gyroid everywhere | 4 h 32 min · 61.35 g |

Both used Arachne, 25 mm/s first layer, random frame seams, 50 mm/s frame outer walls and 25 mm/s bridges on the frame. For STL apply these to the entire plate. STL carries geometry alone. Show those settings before slicing. Test that profile on a second slicer before generalizing the estimates. Don't scale down to fit a smaller bed. Offer a split layout separately if needed.

All 16 centered shell insertion checks cleared at 0.5 mm steps with zero added tolerance. The smallest gap was 0.083 mm at the chest. This measures ideal geometry only. The combined jobs, raised peel tabs and assembly still need physical validation. The earlier flat ties fixed ball adhesion in the owner's retry and proved hard to remove.

**Release build.** Use one versioned recipe and generator revision to produce the display meshes, laid-out bodies, object roles, assembly map, named 3MF project, STL and estimates. Generate ties explicitly for both exports. Raw skeleton STLs omit them. Reuse the placement transforms across formats. Publish the unsliced project and geometry as static downloads. Keep printer-specific toolpaths out of the download. Changing pose never changes bed orientation.

## One editor, two tabs · /customize

Keep the robot on the left. Put **Design** and **MCP** on the right, or in a bottom sheet below the robot on phones. Keep Undo, Redo and Print available across tabs. Tap a part to select. In the editor, use an explicit pose mode so posing, orbiting and dragging an outline never compete. Focus, explode and isolate are views only.

**Design** keeps the existing Armory interaction. Select a part and Both, Left or Right. Edit cross sections, roundness, creases, visor, boots, independent calves, Gem facets, Ridge detail and spools. Mirror a side. Save the editable recipe or share a read-only copy. Preserve old version 1 recipes. Allow printing the complete robot, armor alone or selected replacements. For a custom multicolor or oversized kit show the actual plate count and spool plan before export. Keep one-spool output available.

**MCP** offers a private connection URL, copyable client configuration, connection status, last action, Undo and Disconnect. Keep the agent conversation in the user's existing client. A first prompt could be “Give the left shoulder a Ridge plate marked 07. Facet both gauntlets and leave the right shoulder alone.”

A person and an agent edit one versioned recipe. Switching tabs leaves the session running. A successful agent action updates the controls and preview together and takes one Undo. An invalid edit leaves the last valid design in place. The agent can inspect the current design, constraints and rendered result to iterate without a screenshot from the user.

## How the agent builds new armor

Use Agentcamp's Worker route, per-session Durable Object, stateless MCP handler, WebSocket updates, revision checks, rate limits and expiry. Adapt the spreadsheet flow so the live browser owns geometry and acceptance. The relay only coordinates messages. It never runs CAD or inference.

1. Create a session only when the user connects. Scope a revocable agent credential to the active design. Keep it out of share links and logs. Disconnect invalidates it without losing the local design. Only one editor tab owns validation at a time.
2. Offer tools to read a design and part limits, patch a batch of slots, author a new shell, inspect a preview and run print checks. Return human-scale named parameters in printed mm, available ranges and a revision. Keep internal arrays and design-unit conversions behind an adapter.
3. Send edits with the expected revision and a unique operation ID. Reject stale edits with the current revision. Deduplicate retries. If the browser is gone, return a disconnected result. Never queue a surprise edit for later.
4. For new armor, let an agent start from a bare mount, define an outer profile by sections, add bounded relief, grooves or facets, and mirror or vary either side. The engine owns the inside, clearances, attachment geometry, seam lips, orientation, labels and supports. Save these operations as editable data. Start with a gauntlet, then expand to paired shells and other sites. Never run agent-supplied scripts. A free-form mesh import needs its own validation path.
5. Render a provisional preview immediately. Build only changed parts and affected neighbors in a browser worker. Discard superseded results. Return the accepted revision or the failing part, measurement, limit and a correction. One batch succeeds or fails together. Export only the exact checked revision. An agent cannot send a job to a printer.

**Validation.** Apply the same limits to sliders, imports, agent tools and export. Preserve the skeleton. Enforce printable bodies, support-free orientation with modeled aids, 45° overhang limits, minimum detail, wall continuity, shared bed contact, seating, assembly paths and sampled joint travel. Preserve existing thin-edge exceptions. Target 0.8 mm on editable walls and reject openings under the existing 0.45 mm rule. Distinguish a hard collision from an advisory tolerance risk. Preflight covers armor shells only. Keep helmets, boots, hands and trim within tested generators until they have equivalent checks. Label physical validation separately.

## Build order and acceptance

1. **Prove the default.** Extend [project.py](../armature/project.py) with object roles and a shared layout, using [plates.toml](../prints/plates.toml), [ball ties](../armature/ball_ties.py) and [Armory](../armature/armory.py). Reopen both outputs, check the first layers and object settings, print and assemble each, and photograph the removal steps. Verify one-spool operation, all 33 parts, visor, articulation and standing.
2. **Ship the front door.** Extract the rig and joint limits from [the viewer](../viewer/index.html), bind the [Armory scene](../armory/scene.js) to it and serve prebuilt assets. Verify phone gestures, keyboard operation, slow loads, both downloads, blocked downloads and back navigation. Home and Print work without a live service.
3. **Prove local geometry early, alongside step 1.** Current preview and kit routes call Python with NumPy and Manifold. The [Forge](../forge/cannon.js) already runs Manifold in the browser. Port one complete gauntlet path to a worker first, from outline to mesh, checks and export. Compare against Python fixtures for accepted and rejected profiles, dimensions, volume, fit, and sliced paths. Measure on phones. Target immediate visual feedback within 100 ms and a checked single-part update within a second on a reference laptop. These are goals. If parity is slow, ship the static print path independently.
4. **Connect Design and MCP.** Expand the shared local engine to every exposed control and export. Use the Agentcamp references in the sibling checkout, worker/index.ts, worker/mcp.ts, worker/session-do.ts and src/lib/live.ts. Test agent and manual edits interleaved, conflict, disconnect, undo, reconnect and invalid geometry. Demonstrate a new shell from a blank mount, edit it by hand, save and reopen it, then print it on the same skeleton.

See [the connector guide](SYSTEM.md), [print history](STATUS.md), [assembly checks](PREFLIGHT.md) and [Envelope controls](ENVELOPE.md). This is a product plan and a feasibility result. It does not change the current exporter or deploy a site.
