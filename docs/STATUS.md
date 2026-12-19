# Status

Update this whenever something is printed. "Modelled" means the tests pass; it doesn't mean it works in plastic.
The toy prints at two-thirds of the size it is drawn at (`S` in `armature/scale.py`): about 145 mm tall, 8 mm balls. All sizes here are printed millimetres.

## Printed and working at this size

| Part | Result | Notes |
|---|---|---|
| The size itself | "Scale wise, we're home" | 2026-12-18 |
| Ball and cup | **Works GREAT in PLA**; works in PETG | Squeeze 0.30 a side, jaws 1.47 thick, bumps 0.40 by 1.5 in 0.42 dimples. The two-groove grip cup of 2026-12-18. Earlier steps (0.15, 0.25 squeeze, 1.2 jaws) all worked and all wanted more grip and click |
| Thigh, forearm, fist | "Great" | PETG and PLA. The fist in the wrist socket was easy at full size and is unchanged |
| Split pegs and webs with a tab | "Installed nicely and even the supports snapped off clean" | Thigh shells, PLA |
| Seam lip | "Seams look great" | Thigh only so far. A raised 0.6 lip on the front shell laps 1.6 over the back one. Raised, not flush, because the walls are about 0.7 thick |
| Twist-lock muzzle, Brick ring cannon | "Cannon is perfect" | Rings on the forearm bone, muzzle turns a quarter turn into the wrist |
| Armor at 2 walls, 10% gyroid | "Decent", fits "perfectly" | PLA |

## Modelled, not yet printed at this size

| Part | Notes |
|---|---|
| **A whole skeleton** (`figure_bones`) | Sliced and sent 2026-12-18. First print of the chest, pelvis, upper arms and shins at this size, and of everything below |
| Bed grip | Metallic PLA lost parts off the bed on the full bones plate (2026-12-18). Since then: first layer at 25 mm/s, bones squared off on the bed side with a 0.3 bevel, no ring grooves on the bed face. Contact up 8 to 24% per bone (upper arm 91 to 105 mm2, shin 104 to 129). Balls still land on their own 12 mm2 flat. Not yet printed |
| Waist lock | **Second PLA print 2026-12-18: the whole skeleton "printed PERFECTLY"**, with the resize below. First print swivelled too loosely. Its click bumps and dimples were plain numbers, so they shrank to 0.2 mm with the size; the bump only presses 0.1 mm into the wall. **Resized and printed:** bumps and dimples 0.4 mm, 0.25 mm of press between clicks, post clearance 0.15. The user then asked for a little more friction: bump 0.45, press 0.30, post clearance 0.12 (not yet printed), and 18 clicks of 20 degrees (real-size dimples don't fit 24 round the post) |
| Ball necks at shoulders and hips, 3.3 wide | The likeliest thing to break in a drop |
| Frame detail | Ring groove round every armor port; a channel down the free sides of upper arms, thighs and shins. Chest: a field of diamond facets on the front (0.5 deep, 2.8 by 4), panel lines on the back, a line and three vents on each flank. All cut in, nothing raised. Thinnest spot: about 0.7 of roof over the waist lock under the facets |
| Reactor | Rebuilt 2026-12-18, not printed: a core 6.3 across (5 at first; enlarged the same day to the most that fits between the waist socket and the top of the slope) threaded top to bottom (3 starts, 2 mm crest to crest), screwed in clockwise, square to the bed. It printed with its face cut to the chest's slope and the high edge caught; its top is now flat and under the surface, 5.9 tall, about one turn, not printed. The floor under it has a 4.3 mm window through the back. The first version (a 1.5 mm disc with a quarter-turn lock) printed and worked |
| Envelope (replaces Sleek) | **Modelled**. New finless shells, smooth helmet and capsule visor. The original thigh print results above predate the new shape. Before the gauntlet rim revision, the 20-piece armor ZIP sliced on the A1 profile at 125 minutes and 30.9 g as one PLA plate with slicer supports off. Check the revised visor, waist walls, hip shell and boot fit in plastic. |
| Envelope gauntlet editor | **Modelled**. One roundness control, independent section positions, widths, depths and creases. A level rim and rounded U opening clear the elbow. Tests trace the rim at all 101 settings in smooth and gem finishes. A reshaped 100% round pair sliced at 28 minutes and 4.85 g PLA on the A1 profile with supports off. Check wrist grip and elbow clearance in plastic. |
| Envelope outline editor | **Modelled**. All nine part types support movable sections, width, depth, roundness, creases and optional gem facets. A browser export with all nine outlines edited and mixed finishes sliced as one A1 plate with supports off (20 STLs, 135 min, 33.1 g PLA). Test the shaped visor seat, mating edges, hip and knee clearance, and boot fit in plastic. |
| Envelope flared shins | **Modelled**. Wider ankle, calf and upper shin sections with mirrored outer flares. A gem pair with the ankle control at 23.3 mm sliced with supports off on the A1 profile (four STLs, 46 min, 8.74 g PLA). Test the hem and boot clearance in plastic. |
| Envelope gem facets | **Modelled**. All nine Envelope types use a shared 4 mm target for triangle edges. Chest and back have extra relief. A custom all-gem kit sliced as one A1 plate with supports off (20 STLs, 135 minutes, 32.14 g PLA). Test the visor seat, waist, upper chest, cuff walls and bed contact on the boots in plastic. |
| Seam lip on shins, torso and hips | Waiting to be rolled out from the thigh |
| L, R, F and B marks inside the shells | Agreed, not built |
| Hero set | Shrunk with everything else. Its shoulder pads are a stand-in with no printable plug |
| Drill on a spinner adapter | Printed at full size only; pressing the adapter in was hard there |
| `armature check` | Tests an outside STL as armor for one site. The project's own shells pass at all seven sites and a plain block fails. Heads, feet, hands and cannons are not covered |
| Armory / Ridge | **Modelled**. Adjustable chest, back, shoulders, sleeves, thighs and shins. The tests sample the slider limits, mixed sets, engraving, mirrored parts and ZIP exports. Before the Envelope revision, Kestrel with 27 on both shoulders sliced on the A1 profile as one PLA plate (23 STLs, 145 min, 34.64 g, no slicer supports). No physical Ridge prints yet. Test the numbered shoulder, vent detail and chest window first. |
| Cannon forge | Rebuilt 2026-12-18 to save ring-arm pieces at printed size: muzzle with the twist lock, sleeve in one piece or cut at its joints. Every piece of 92 cannons passes the printing checks, and 21 are slid onto the bone and locked in the tests. Nothing from it has been printed. Saving several files at once from the hosted page is untested |

## History: the full-size build

The first whole figure (2026-12-18, about 215 mm, PETG bones, PLA armor) stood and held its cannon arm straight out: "badass", but too big. What it taught:

- Webs needed snips to remove: they now have a tab and shorter teeth.
- Plugs were a little too snug: they are now split into two prongs.
- The muzzle's press-in adapter was really hard to fit: the muzzle now twist-locks. A friction cap was tried in between and slipped straight off.
- Joints held a pose but nudged too easily: squeeze and jaw thickness went up.
- Six-wall armor was heavier and stiffer than wanted: armor is now two walls.
- Before that, the joint went through three revisions at 12 mm: smooth ("worked GREAT"), click texture (could pop out sideways), and a deeper cup.

## Numbers to turn when a print disagrees

| Symptom | Change |
|---|---|
| Joint too loose or too stiff | `SQUEEZE` or `JAW` in `joint.py`. Thicker jaws add grip with less strain than more squeeze |
| Joint clicks too hard or too soft | `BUMP_H`, `BUMP_W` and `DIMPLE_H` in `joint.py` |
| Ball pops out | `MOUTH` in `joint.py`: lower wraps further, and tilts less |
| Cup too hard to snap on | `SLOT_BACK` in `joint.py`: longer bends more easily |
| Pegs too stiff or too loose | `SLOT` and `RIB` in `plugs.py` |
| Webs hard to remove | `TOOTH`, `CAP` or `AIR` in `plugs.py` |
| Seam lip rubs or gapes | `LIP_AIR` in `shells.py` |
| Trim loose or tight | `PLUG_FIT` in `shells.py` |
| Rings loose or tight on the bone | `RIB` in `rings.py` |
| Muzzle won't turn home, or is loose when home | `LOCK_TIGHT` and `LOCK_LOOSE` in `skeleton.py` |
| Reactor core too stiff to screw in, or rattles | `REACTOR_FIT` (room round the thread) and `REACTOR_BITE` (how oversize the top 1.5 mm is) in `skeleton.py` |
| Drill pulls out or won't spin | `SPIN_BUMP_H` in `skeleton.py` |
| Drill falls off its adapter | `ADAPT_RIB` in `connectors.py` |
| Face falls out | `SNAP` in `sets/hero_head.py` |

## Decisions worth remembering

- **Two-thirds size.** Shapes stay drawn at the first build's size and are scaled on the way out; anything the printer must resolve is written `real(mm)`.
- **PLA for everything.** Everyone has it and it has the colors. PETG works too.
- **A figure is two plates:** bones first, so there is something to pose while the armor prints.
- **Balls on the torso, cups on the limbs.** It keeps the silhouette human and lets any limb fit any ball.
- **Bones are sliced with `seam_position = "random"`.** Two PLA thighs cracked shallowly at a jaw (2026-12-18). The slicer turns each part as it arranges a plate, so a seam in one place lands wherever it likes: with the default, at the end of the slot between the jaws; with "back", halfway along one jaw on 34 of 38 layers of every limb bone (an earlier check sliced a thigh alone, unturned, and missed it). Scattered, the worst spot where the jaws bend has a start on about 11 of 38 layers, none in a column. `armature/seams.py` reads this from a real plate and a test holds it. Not yet printed. Bones will show small pimples instead of one line.
- **The waist post is a stiff split rod again, with two rows of bumps** (2026-12-19). Thin 1.4 mm legs were tried on the theory that the thick halves bend past what PLA springs back from; printed, the waist was "looser than ever", so the theory was wrong in practice and the legs are gone. Best so far was the stiff rod at 0.25 press ("could use a little more friction"). Now each lug has two bumps (18 clicks, two rows of dimples in the chest), and a dimple is no wider or deeper than a bump reaches (1.25 x 0.30), so a clicked waist has no play. Needs a new chest and pelvis: `waist_test`. Not yet printed.
- **Every cup's slot ends in a 2.6 mm keyhole** (2026-12-19). Printed on a thigh beside a plain one: "works GREAT". Two plain thighs had cracked at a jaw. `KEYHOLE` in `joint.py`.
- **The reactor core's top is flat and sits under the chest's surface** all round its hole (2026-12-18): cut to the slope, its high edge caught. It is 5.9 mm tall for it, down from 9.4 at its high side. Not yet printed.
- **Cup jaws are not thinned to trade for more squeeze.** One thigh on the full PLA skeleton (2026-12-18) gripped loosely; the user found a subtle break in it, so it was a damaged cup, not a loose design. Thinner jaws would break more often.
- **Cup jaws are never rounded at the lip**, and never ribbed. Rounding cut away the part that holds the ball; a rib would crack first. For more grip, thicken the whole jaw.
- **Everything that bends, bends along its layers.** That decides how each part lies on the bed.
- **The armor is the foot and the head.** There are no bones for them.
- **A cannon replaces the forearm**, not the hand: rings on the forearm bone in place of the gauntlet, a muzzle locked into the wrist.
- **One plug per shell where there are holes to spare.** Where two must share a hole, their tips stop 0.8 apart.
- **Supports are part of the model**, so a beginner never has to set them up.
- **Detail on the bones is cut in, never raised**, so it can't foul the armor.
- **Simple beats clever.** The hinge, the threaded pad and the plug elbow in `archive/` all worked and were all too much.
