# Status

Update this whenever something is printed. "Modelled" means the tests pass; it doesn't mean it works in plastic.

| Part | State | Notes |
|---|---|---|
| **Two-thirds size** (`S` in `scale.py`) | Modelled | Every print now comes out at 2/3: about 145 mm tall, 8 mm balls, 3.3 mm ports. Squeeze 0.25 (the two-groove coupon). Only the joint coupon is printed at this size. `small_bones` and `small_armor` test the rest. Clearances written as plain numbers inside shapes shrank too (0.3 became 0.2) and have not been reviewed one by one. Viewer and forge still show the old size |
| Split pegs, webs with a tab | Modelled | Peg is two prongs with a rib each; the web has a wider top to carry both prongs, 0.4 mm teeth and a tab past the tip. Wider top may make webs harder to remove, not easier: the test plate answers it |
| Cap muzzle | Modelled | Slides over the end of the bone and grips with ribs; no adapter. Takes the front block's place. The drill still uses an adapter |
| Light armor: 2 walls, 10% gyroid | Modelled | Set per plate with `walls` and `infill` in `plates.toml` |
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
