# Status

Update this whenever something is printed. "Modelled" means the tests pass; it doesn't mean it works in plastic.

| Part | State | Notes |
|---|---|---|
| **Two-thirds size** (`S` in `scale.py`) | **Printed: the size is right**, 2026-12-18 | "Scale wise, we're home." Thigh, forearm and fist: "great". Parts not on the test plates are still unprinted at this size; small clearances inside shapes shrank with them. Viewer and forge still show the old size |
| Joint at 8 mm, squeeze 0.25 | **Printed, works**, wants more | Good, but more click and more friction "would perfect the premise" |
| Split pegs, webs with a tab | **Printed, works** | Thigh shells "installed nicely and even the supports snapped off clean" |
| Light armor: 2 walls, 10% gyroid | **Printed**, "decent" | The butt seam between front and back shells feels cheap: wants one lip over another |
| Cap muzzle | **Printed, failed** | Not snug on the bone; slips right off. Wants a twist lock like the waist |
| Joint, squeeze 0.30 with deeper clicks | **Printed, works** in PETG and PLA, 2026-12-18 | PETG: click "isn't bad", would like more. PLA: works and holds a pose, could grip a bit harder. No cracking reported in either. PLA bones matter: everyone has it. Before: Modelled | Bumps 0.36 high in 0.42 dimples (were 0.25 in 0.30). The next try after 0.25 |
| **Joint for PLA: jaws 1.47 mm, bumps 0.40 by 1.5** | **Printed, works GREAT in PLA**, 2026-12-18 | The two-groove grip cup, now the skeleton's own cup. PLA bones are the plan. Tests still pass with the wider cup; in the thigh armor the jaws have about 0.07 mm less room than they need to open fully, so limbs go on before armor |
| Twist-lock muzzle | **Printed, works** | "Cannon is perfect." | A post with two lugs on the muzzle goes into notches at the wrist and turns a quarter turn into pockets that tighten. Changes the forearm bone's wrist end; fists use the same socket as before |
| Seam lip | **Printed, works**, thigh only | "Armor slots perfectly, seams look great." Still to roll out to shins, torso and hips | The front thigh shell carries a raised 0.6 mm lip that laps 1.6 mm over the back shell. Raised, not flush, because the walls are only about 0.7 mm. Other shells wait on the verdict |
| Frame detail on the bones | Modelled | Ring groove round every armor port; a recessed channel down the free sides of upper arms, thighs and shins. Chest: a field of small diamond facets over the front face (0.5 mm deep, 2.8 by 4 mm), a round seat for an optional reactor disc (`extras/reactor`) that drops in with its slot upright and locks with a quarter turn clockwise, two ears under a lip that closes down on them, panel lines on the back, a line and three vents on each flank. All cut in, nothing raised. Thinnest spot: about 0.7 mm of roof left over the waist lock under the facets |
| **Whole figure: skeleton, Sleek armor, Brick ring cannon** | **Printed and assembled**, 2026-12-18 | Bones in PETG, armor in PLA, gyroid. Stands, holds the cannon arm straight out. Verdict: "badass", but **too big: move to two-thirds size** |
| Plugs and snap-off webs, full size, PLA | **Printed, works**, with flaws | Pegs come out clean and strong and none snapped. Webs needed angle snips: too hard to remove, want a handle. Plugs a little too snug |
| Ring cannon, full size | **Printed, works**, with a flaw | Rings fine. Pushing the muzzle's adapter into the wrist socket was really hard |
| Joints, full size, in use | **Printed, works**, with a flaw | Hold a pose, but too easy to nudge while posing: want more friction |
| Armor walls | Too heavy | 6 walls in PLA is stronger and stiffer than wanted; should feel lighter and go together more easily |
| Ball and cup, rev 1 (smooth) | **Printed, works** | "Worked GREAT" |
| Ball and cup, rev 2 (click texture) | **Printed, works**, with a flaw | Could pop out when forced sideways. Led to rev 3 |
| Ball and cup, rev 3 | Modelled | Wraps further; about 2.5x the pull-out force of rev 2 by estimate |
| Ball and cup at two-thirds size (8 mm ball) | **Printed, works** | PETG coupon, 2026-12-18. No cracking or whitening, holds a pose, clicks, survives repeated snapping on and off. Same dimples as full size, fewer of them. Only the coupon exists at this size |
| Waist lock, wrist | Modelled | Shortened waist post may click stiffer |
| 5 mm ball necks at shoulders and hips | Modelled | The likeliest thing to break in a drop |
| Plugs and snap-off webs | Modelled | Unknown: how cleanly PETG webs come away. `plug_test` answers it |
| Press-in trim, face snap, visor | Modelled | Grip is set by 0.3 mm ribs and a 0.3 mm bump |
| Both armor sets | Modelled | |
| Ring arms: Brick, drill, both wrist adapters | Modelled | `ring_test` answers: do the rings stay put, does the muzzle click and hold, does the drill spin? |
| Cannon forge | Modelled | Presets, 40 random cannons and 42 hard-pulled edits pass the tests; none printed |
| Hero shoulder pads | Stand-in | No printable plug yet; the Sleek pads have one |

## Numbers to turn when a print disagrees

| Symptom | Change |
|---|---|
| Joint too loose or too stiff | `SQUEEZE` in `joint.py` (per side, 0.05 steps) |
| Ball pops out | `MOUTH` in `joint.py`: lower wraps further, and tilts less |
| Cup too hard to snap on | `SLOT_BACK` in `joint.py`: longer bends more easily |
| Plugs loose or tight | `RIB` in `plugs.py` |
| Webs won't come off | `TOOTH` or `AIR` in `plugs.py` |
| Trim loose or tight | `PLUG_FIT` in `shells.py` |
| Rings or cap muzzle loose or tight on the bone | `RIB` in `rings.py` |
| Webs still hard to remove | `TOOTH`, `CAP` or `AIR` in `plugs.py` |
| Pegs too stiff or too loose | `SLOT` and `RIB` in `plugs.py` |
| Muzzle falls off its adapter | `ADAPT_RIB` in `connectors.py` |
| Reactor won't turn home, or is loose when home | `EAR_TIGHT` and `EAR_LOOSE` in `skeleton.py` |
| Muzzle won't turn home, or is loose when home | `LOCK_TIGHT` and `LOCK_LOOSE` in `skeleton.py` |
| Seam lip rubs or gapes | `LIP_AIR` in `shells.py` |
| Joint clicks too hard or too soft | `BUMP_H` and `DIMPLE_H` in `joint.py` |
| Drill pulls out or won't spin | `SPIN_BUMP_H` in `skeleton.py` |
| Face falls out | `SNAP` in `sets/hero_head.py` |

## Decisions worth remembering

- **Balls on the torso, cups on the limbs.** It keeps the silhouette human and lets any limb fit any ball.
- **Cup jaws are never rounded at the lip.** Rounding them cut away the part that holds the ball.
- **Everything that bends, bends along its layers.** That decides how each part lies on the bed.
- **The armor is the foot and the head.** There are no bones for them.
- **A cannon replaces the forearm**, not the hand. A ring arm does it by covering the forearm bone: rings in place of the gauntlet, a muzzle in the wrist socket.
- **One plug per shell where there are holes to spare.** Two plugs in a hole once stopped 0.3 mm apart. Where they must share, the gap is 1.2.
- **Supports are part of the model**, so a beginner never has to set them up.
- **Simple beats clever.** The hinge, the threaded pad and the plug elbow in `archive/` all worked and were all too much.
