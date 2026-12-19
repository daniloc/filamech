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
| Reactor | Rebuilt 2026-12-18, not printed: a core 6.3 across (5 at first; enlarged the same day to the most that fits between the waist socket and the top of the slope) and 9 tall, threaded top to bottom (3 starts, 2 mm crest to crest), screwed in about one and a quarter turns clockwise, square to the bed. Its face is cut to the chest's slope. The floor under it has a 4.3 mm window through the back. The first version (a 1.5 mm disc with a quarter-turn lock) printed and worked |
| The rest of Sleek | Head, visor, torso, hips, shoulders, shins, boots, gauntlets. Small clearances written as plain numbers inside the shapes shrank with everything else (0.3 became 0.2) and have not been reviewed one by one |
| Seam lip on shins, torso and hips | Waiting to be rolled out from the thigh |
| L, R, F and B marks inside the shells | Agreed, not built |
| Hero set | Shrunk with everything else. Its shoulder pads are a stand-in with no printable plug |
| Drill on a spinner adapter | Printed at full size only; pressing the adapter in was hard there |
| `armature check` | Tests an outside STL as armor for one site. The project's own shells pass at all seven sites and a plain block fails. Heads, feet, hands and cannons are not covered |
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
- **Bones are sliced with `seam_position = "back"`.** A PLA thigh split shallowly at the end of the slot between its jaws (2026-12-18). With Bambu's default seam, the outer wall and every inner wall started at that exact spot on 22 of 37 layers (31 of 38 on the upper arm): a row of butt joints where the jaws bend most. A nick in the stem did not draw the seam away; the slicer prefers the slot because it is hidden. "Back" puts it on a jaw's tip: 0 layers at the slot on thigh, upper arm and shin. Sliced and counted with `armature/seams.py`, not yet printed. The forearm's port hole is 1.4 mm behind its slot and still has a seam facing it.
- **Cup jaws are not thinned to trade for more squeeze.** One thigh on the full PLA skeleton (2026-12-18) gripped loosely; the user found a subtle break in it, so it was a damaged cup, not a loose design. Thinner jaws would break more often.
- **Cup jaws are never rounded at the lip**, and never ribbed. Rounding cut away the part that holds the ball; a rib would crack first. For more grip, thicken the whole jaw.
- **Everything that bends, bends along its layers.** That decides how each part lies on the bed.
- **The armor is the foot and the head.** There are no bones for them.
- **A cannon replaces the forearm**, not the hand: rings on the forearm bone in place of the gauntlet, a muzzle locked into the wrist.
- **One plug per shell where there are holes to spare.** Where two must share a hole, their tips stop 0.8 apart.
- **Supports are part of the model**, so a beginner never has to set them up.
- **Detail on the bones is cut in, never raised**, so it can't foul the armor.
- **Simple beats clever.** The hinge, the threaded pad and the plug elbow in `archive/` all worked and were all too much.
