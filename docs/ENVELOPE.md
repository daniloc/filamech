# Shaping Envelope

For boots, choose **Envelope** and use **Boot profile**. For every other part in **Assembly**, choose **Envelope**, then **Edit outline**. For a broad shoulder with a tight lower edge, widen the dome, bring the lower section up and switch on its **Crease**. Try it on just the left arm. Pick another Envelope part to keep shaping or choose **Done** to check the whole figure.

## Move a section

Drag the center of a line to move the section. In **Width** and **Depth**, drag an orange end to resize it. A gray end stays fixed. Use arrow keys for 0.1 mm steps or hold Shift for 1 mm. The number shows the span at rest and the section position while you move it. All dimensions are in printed millimetres.

Use the roundness slider to change all three sections together. **Crease** adds a sharp bend along the length of the part at one section. A round cross-section can still have a crisp fold. Choose **Reset outline** to restore the stock shape while keeping the finish and paint.

The numbers describe the control sections. The finished surface also accounts for joint openings, mating edges and printable slopes. Near these features the mesh can taper or keep some corner radius even at the square end of the slider.

| Part | Sections from bottom to top | How movement is limited |
| --- | --- | --- |
| Helmet | Face, brow, crown | The visor follows the face. The socket and flat back stay in place. |
| Chest and back | Waist, ribs, chest or back | Each panel moves outward from the shared seam. Shape the two panels independently. |
| Shoulders | Lower, dome, crown | The peg and rear face stay in place. |
| Gauntlets | Wrist, middle, upper | The cuff and elbow clear the grip and joint. |
| Hips | Hem, hip, waist | The thigh openings cut into both halves. |
| Thighs | Knee, lower thigh, mid thigh | Flare the lower half. The upper outline keeps room for high kicks. |
| Shins | Ankle, calf, upper shin | The knee opening and ankle sweep trim the ends. |

**Save part** or **Save pair** exports all the corresponding prints, including the matching visor or both halves of a split shell. **Save kit** exports the full assembly. Open the ZIP’s `design.json` to resume editing.

## Shape the boots

**Boot profile** moves from a compact runner to a heavy armored foot. The toe keeps a blunt front wall, the heel and instep blend into the same upper and a chamfer runs around the sole. The ankle socket stays at its original height. The sole grows outward, away from the other foot. **Inspect boot** lets you orbit a single boot or check it from the front and side. **Reset profile** restores 50%. You can still mirror a pair or use separate finishes.

Each new boot stores one integer from 0 to 100. Earlier 15-value outlines open at an equivalent overall size based on the sum of their six span changes in tenths of a millimetre. The old independent stretches and creases no longer control the geometry. Keep the old STLs for exact reprints.

## Shape the helmet

In **Helmet → Edit outline**, drag the center of **Crown** up or down. The crown section can sit 15.7–22.8 mm above the base. At the ends of the range the top of the helmet follows it. For a tall, tapered helmet, narrow the crown and widen the brow. For a low cap, lower the brow first to leave room for the crown. Use **Depth** to bring the brow forward over the lens. The visor insert follows the face and the neck socket stays in place.

The helmet limits abrupt changes between the cheeks, brow and crown, especially around a wide lens. The closing rings follow the crown. The lower edge rises at the corners so the helmet clears the shoulder deck as the head turns and nods.

### Shape and position the visor

Choose **Helmet → Edit visor**. Drag the lens up or down on the helmet, or use **Vertical position** for 0.1 mm steps. Zero is the original eye line. A short lens can move 3.5 mm in either direction. The editor reduces travel for taller lenses to keep the opening on the face. Drag the shell or background to orbit.

- Choose **Capsule** for rounded ends. **Narrow slit** starts at 14.4 × 1.4 mm. **Wraparound** starts at 19.2 × 9 mm. Both presets leave the width and height sliders available. Past 14.4 mm wide, the ends reach farther back toward the temples. Check **Side** or **3/4** to see the curve.
- Choose **X**, **Cross** (+) or **T** for intersecting bars. Set **Stroke** to change their thickness. A shorter opening has a smaller maximum stroke to keep the shape legible.
- Switch between **Shell** and **Visor** to shape each independently. **Reset visor** restores the original capsule and keeps the shell. **Save part** includes the helmet with its matching opening and the separate trim insert. Print both as oriented. The wide lens stands on its ends and bridges across the middle.

### Remove a visor

Take the helmet off the neck ball. Look up inside the chin, just in front of the cup. The 2 mm wide slot leads to the middle of the lens. Slide a blunt wire up the slot and press the lens toward the front. For a high or narrow lens, try a 0.8 mm paper clip with the last 1 mm bent toward the face. Keep the wire away from the flexible jaws. The slot follows the visor as you edit its height. The single-piece helmet has no slot.

## Match the shells

Fit the back first, then the chest. The new side covers start at the waist and taper out below the moving shoulders. Each shin has a continuous cover down both sides. A wider calf gets a local bevel where it meets the cover. Reprint front and rear together after an outline change so the edges match. The thigh covers are unchanged.

## Flare the shins and calves

Start in **Together** to shape both plates at once. Select **Shin** for the front or **Calf** for the back. The view turns to the selected plate, and **Depth** measures from the seam. Each plate keeps its own widths, depths, heights, roundness and creases. **Gem facets** still applies to the whole lower leg.

Try a narrow shin with a broad **Mid calf**. Choose **Done** to see both plates on the figure. **Reset calf** restores only the rear plate. **Match both** copies the selected outline to both plates and returns to **Together**. Use **Undo** to recover the separate outlines.

In **Shins → Edit outline → Width**, pull the ankle edge outward. The ankle section goes up to 23.3 mm, the calf to 20.6 mm and the upper shin to 18.3 mm. Beyond the original 1.6 mm of extra width, only the outside grows. The ankle flare extends to the hem. Widen the calf to carry it farther up the leg or leave the calf narrow for a bell shape. The surface tapers where the print angle limits how far it can reach.

**Save pair** mirrors flared shells for the opposite leg. Keep the `shinL` and `shinR` prints on their respective sides so the flares point outward. Look inside for the recessed codes. **LF** and **RF** go on the front of the figure’s left and right legs. **LB** and **RB** go behind them. To check a code before printing, select a side, isolate **Shin** or **Calf**, then choose **3/4** and orbit to the inside.

## Inspect the part

Drag the part or background to orbit, Shift-drag or right-drag to pan, and scroll to zoom. On a touchscreen, use one finger to orbit and two to pan or pinch. **Width** and **Depth** recenter the part. As you turn it, the handles follow the section and switch to the dimension most visible from the camera. They hide when you look directly along the section axis. **3/4** starts a clean inspection view with the handles hidden. Edits, undo and redo keep the viewing angle.

## Gem facets

Select any Envelope part and check **Gem facets**. Select a side first for independent finishes on paired parts. You can also change the finish while editing the outline. The smooth outline stays editable. Switching the finish off restores that outline.

Envelope uses the Forge cannon’s staggered rings. The spacing target is a 4 mm triangle edge on the print. Each part gets a ring count based on its length and a side count based on its girth. Larger panels get more triangles. Corners are spaced by distance around the section. The counts stay fixed as you drag, so the pattern stays in place. Facets stretch around flares and shorten near openings or tightly spaced creases.

Each band starts as the convex hull of two rings. The chest and back then lift alternating vertices across the broad faces, easing the relief near the neck and shoulders. The builder checks the sloping triangles and reduces peaks that would overhang too far. Joint openings, sockets, split seams and grips are cut afterward. These faces are part of the printed solid. The recipe stores the finish as `gem` for each selected slot. Reopening an earlier gem recipe regenerates it at the new spacing.

## Shape the sleeve

- In **Width** or **Depth**, drag a dark ↕ handle up or down to move a section. Drag either orange edge to change the span symmetrically. The handle shows the span at rest and the height above the wrist during a vertical drag. Use the arrow keys for 0.1 mm steps or hold Shift for 1 mm.
- Raise **Wrist** to make a straight cuff below that section. Its opening stays at the base. The **Middle** and **Upper** handles move independently. The elbow rim follows the width and depth of the upper section with a gentle taper. The inside keeps its clearance for the moving arm.
- One **Gauntlet roundness** slider controls the outside from wrist to elbow, including the rim. At 0% the corners are square. At 100% the outline is elliptical. Use **3/4** view to see the corners and the elbow opening together.
- **Crease** adds a sharp change in slope along the sleeve. It works independently of the end shape, so even a round section can have a crisp fold. Raise the wrist section above zero to enable its crease.

The editor keeps consecutive sections at least 3.6 mm apart and limits how quickly the sleeve can flare outward as it prints from the wrist up. Rounding a narrow section can widen it to keep material around the rectangular grip. The editor explains when a limit affects a drag.

## From recipe to print

The browser gets dimensions, scale and limits from `armature build`. For parts with section handles, the recipe starts at the lowest section and stores three width and depth pairs, then three heights (all in tenths of a printed millimetre), three integer roundness percentages and three crease flags. The slider writes the same percentage to all three slots. Older gauntlets with different values show **Mixed** until you move the slider. The original six-span recipes retain their dimensions and use the new default of 75%. All recipes use the revised elbow rim. An empty profile uses the stock Envelope. The older `sleek` identifier selects Envelope. Keep any STLs you need from the previous finned set.

An edited visor adds five integers to the helmet outline. These store shape (0 capsule, 1 X, 2 cross, 3 T), width, height, vertical offset and stroke. Dimensions use tenths of a printed millimetre. Helmets without these values retain their original lens.

A linked lower leg uses one 15-value outline. Independent plates store two of these outlines in order, front then rear. Each stores the full section dimensions so the same shape can be applied to either plate. Existing single outlines open in **Together**.

The preview and STL use the same solid. `gauntlet()` in `armature/sets/sleek.py` samples matching points around each section and joins them with cubic curves. At a crease the curves can approach from different directions. A steep outward transition tapers the curvature to keep the print within the overhang limit. The lip stops 3 mm above the elbow center in printed dimensions, below the point where the joint clearance would cut scallops into it. A U-shaped opening with rounded ends gives the arm room to bend. `shells.sleeve()` then cuts the elbow sweep and wrist opening and restores the grip ribs.

## Checking the edge

In `tests/test_envelope.py`, rays trace two paths along the rim and both sides of the U on the finished solid. The top must be level within 0.01 mm, both sides of the opening must rise without a second dip, and a thin slice under the edge must remain connected after a 0.4 mm inset. The tests sweep all 101 roundness settings in both finishes. For a visual check, compare **Width**, **Depth** and **3/4** at 40%, 45%, 65%, 85% and 100%, then orbit down to eye level with the rim.

## Checking the rest of the kit

The shared editor configuration lives in `armature/profiles.py`. The torso and shoulder, leg and hip, and helmet and boot builders live in `body_profiles.py`, `leg_profiles.py` and `end_profiles.py`. Run `uv run python -m pytest -q tests/test_*profiles.py tests/test_outline_editor.py tests/test_envelope.py` to check the controls, exported meshes, seams and motion. The full-figure regression uses edited neighbors in alternating finishes. See [print status](STATUS.md) for physical testing.
