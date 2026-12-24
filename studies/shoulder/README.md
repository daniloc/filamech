# Upper arm socket study R1

The experiment isolates two changes to the shoulder socket. It leaves the standard skeleton, elbow ball, armor port and click bumps alone. Markings are cut into the stem between the port and elbow.

| Arm | Dots | Extra slot depth | Entry flanks |
|---|---:|---:|---:|
| A | 0 | 0 | 58° |
| B | 1 | 0.8 mm | 58° |
| C | 2 | 0 | 70° |
| D | 3 | 0.8 mm | 70° |

The mouth stays at 58° in the center plane. C and D use an elliptical cone to trim the corners where the mouth meets the channel for the ball neck. B and D move the 2.6 mm diameter hole farther down the stem.

## Reproduce

Run from the repository root. The first command uses the installed Bambu Studio slicer and the skeleton plate settings. The optional second command runs separately so the design tools need no solver dependencies.

```sh
uv run python -m studies.shoulder.plate
uv run --no-project --with scipy --with triangle --with manifold3d python -m studies.shoulder.flex
```

The plate is `out/plates/Shoulder-R1.3mf`. See `out/Shoulder-R1/report.json` for path and seam measurements and `flex.json` for the 12 paired bending comparisons. Reslicing can change part placement and random seam locations.

## Interpretation

- **Entry** measures the sideways distance one rigid jaw would need to move to clear a centered ball. A smooth sphere gives about 1.14 mm for A and 0.95 mm for C straight in. With the actual dimpled ball on the handle, the corresponding estimates are 1.10–1.11 and 0.91–0.92 mm. At 10° tilt, C needs about 1.18 mm. A projected silhouette bounds the sweep from above. A confirmed 3D overlap along the path bounds it from below. This represents one roll angle, one plane of tilt and the leading half of the socket. Real jaws bend and twist.
- **Flex** compares A and B under equal mean lip displacement. A linear plane stress model uses three parallel sections, a clamped stem and distributed forces at the lips. Each comparison reports peak principal tensile strain averaged over a 0.4 mm diameter neighborhood, and stiffness in normalized units. Moving the hole reduced modeled peak strain near the hole by 3–6% and at the side by 12–15%, with a 12–16% stiffness loss across the sampled meshes and clamp locations. It does not model material failure, layer bonds, friction, permanent set or retention. Do not multiply the opening and bending results to infer fracture probability.
- **Seams** counts distinct layers with nearby outer wall starts from the actual sliced plate. The count is a check for clustering. It cannot detect a weak bond or diagnose a crack.

## Print comparison

Use the same spool and print profile across arms. Record material, settings and any departure from the sliced plate. Inspect the jaws, round slot end and sidewalls under oblique light before fitting. Photograph any mark and record which face was against the bed. Exclude visibly damaged specimens from further loading.

Compare A with C first, then B with D. Use the same reference ball and orientation with the armor off. Push straight into the mouth, inspect immediately, then compare grip and inspect after ten gentle rotations. Stop at whitening or cracking. Record whether it was already there, appeared at insertion or developed during motion. Damage during removal is a separate observation.

If several pass, repeat the stock and preferred change on a second plate with swapped positions before changing shared parts. A single sample per variant cannot separate a design effect from print variability.

## Four-finger sockets

The R3 control uses `four_finger.coupon()`. Its pull tabs come out sideways before assembly. The R4 coupon uses `four_finger.breakaway()`. Both are already in printed millimetres. To export R4 from the project root, run

```sh
uv run python -c 'from armature.solids import write_stl; from studies.shoulder.four_finger import breakaway; write_stl(breakaway(), "Socket-R4.stl")'
```

Use the A1 0.4 mm nozzle, Generic PLA Silk, 0.20 mm layers including the first, six walls, Arachne, random seam, 50 mm/s outer walls and 25 mm/s bridges. Keep the handle flat and slicer supports off. Verify four single short lines at each of 3.2, 3.4, 3.6 and 3.8 mm. The upper two layers step 0.20 mm toward the mouth, leaving a nominal 0.22 mm lap on each 0.42 mm wide post. The intended break is between layers, with each half left on its own finger. All four supports sit outside the straight path of an 8 mm ball.

Inspect the slit from the side before testing. Reject sagged or fused fingers. Insert the same 8 mm ball straight in once, stopping at unusual resistance or whitening. Inspect both slits from the side for separated contacts, loose material and cracks at the rounded roots. A click alone does not establish release. Compare grip with R3 only if the fingers are free and undamaged. If paired fingers travel together, an intact post can still hold them together. The owner confirmed a clean gap and good function on the R4 coupon.

### Full R4 skeleton

Run `uv run armature build` followed by `uv run python -m studies.shoulder.skeleton_plate --r4` to slice `out/plates/Skeleton-R4-PLA2.3mf` locally. The 13-part plate uses the R4 split and posts on the eight limb cups. It keeps the stock balls, ports, torso, pelvis, fists and reactor. Check four support strokes per cup on each of the four layers above. The plate uses the A1 0.4 mm preset with Generic PLA Silk. Select teal PLA in slot 2 on Replicator 3 when printing this configuration.

### R5 thigh

R4 left the same length of split across the width of each jaw. In R5 the rounded stop advances 0.5 mm per millimetre toward the outer side. This keeps more material between the two fingers near their base and retains the 0.8 mm gap at the tips. The added material stays outside the path of a centered 8 mm ball. The shorter free length could increase insertion force or keep the breakaway posts from separating.

Export the single thigh from the project root with

```sh
uv run python -c 'from armature.skeleton import thigh; from armature.scale import S; from armature.solids import write_stl; from studies.shoulder.four_finger import breakaway; write_stl(breakaway(thigh().scale(S), braced=True), "R5-thigh.stl")'
```

Use the R4 settings above. The first local slice on the A1 has four isolated post strokes plus the two permanent webs on each split layer. Inspect before assembly and after one straight insertion using the same ball. The permanent web should remain intact and the tips should return together with the slit open. Stop on whitening, lifting or unusual resistance. Compare grip and articulation with an intact R4 thigh.

### Full R5 skeleton

The standard skeleton STLs and `figure_bones` plate now use R5 on all eight limb cups. The viewer shows the open gaps after breakaway. The uncut bones still define the clearance envelope. Run `uv run armature build` followed by `uv run python -m studies.shoulder.skeleton_plate Red Black` for separate A1 Generic PLA Silk plates. Each plate has all 13 parts. Check both webs and the four isolated contacts on each cup at 3.2, 3.4, 3.6 and 3.8 mm.

### X1C Sparkle PLA on textured PEI

After building the STLs, run `uv run python -m studies.shoulder.x1c_batch Red Silver`. Each file has two R5 kits in one color. Keep each piece as a separate object so the printer can skip a single failed limb. Do not merge kits into a single mesh for batching. Clear the plate between colors.

The 0.20 mm first layer uses 25 mm/s for walls and 45 mm/s for infill. Each ball has a 2 mm wide tie to its parent on that layer, with a round pad. The new pull tab rises 1.6 mm at 45° from the pad, away from the neck. Slip a fingernail under its free end and peel the strip sideways. Check for a clean release at both ends and free movement of the assembled ball. Keep the permanent jaw webs intact.
