# Mech armature: the connectors

Print anything you like. It belongs to the system if it carries one of these connectors.
Ready-made pieces are in `out/stl/connectors/` after `armature build`; sizes live in `armature/skeleton.py` and `armature/joint.py`.
**Size:** the numbers below are design units. Prints come out at two-thirds of them (`S` in `armature/scale.py`), so a 5 mm port prints at 3.3 mm. This page will be rewritten in printed millimetres once the two-thirds test prints are proven.

All dimensions are millimetres, for PETG from a 0.4 mm nozzle at 0.20 mm layers with 6 walls.

| Connector | What it joins | Key sizes |
|---|---|---|
| Ball | The body side of every posable joint: chest, pelvis, and the lower end of each limb bone | 12 ball, 5 neck, 10 from ball centre to the body |
| Cup | The limb side. Snaps over a ball | 15.6 wide, 10.1 thick, 0.15 squeeze per side, wraps the ball to 58 degrees from the neck |
| Wrist shaft | Any hand, tool or weapon to a forearm | 6.5 round, 15 long, flat 2.9 below its axis, clicks every 30 degrees |
| Wrist adapter | A wrist shaft that presses into a pocket in any other print. The spinner version turns freely | Pocket 8.16 x 5.96 x 10.5 deep |
| Elbow adapter | A cup that clicks for good into a pocket in any other print, making it a forearm | Pocket 10.24 x 10.34 x 17.5 deep, with a ridge groove |
| Armor port | Shells to bones | 5 hole, 4.8 peg. Chest: three, at 9.5 either side and 35 above the waist, and one in the middle at 29. Pelvis: one, in the centre, so a belt must also wrap the pelvis sides to stop it turning. Thigh: two, running front to back while the cup's open face points outward |
| Waist post | Pelvis to chest, twist-lock | 10 post, 14 long, 15 degree clicks |

## Making a hand

1. Model it onto `wrist_shaft.stl`, with everything else below the shaft, or
2. subtract `wrist_pocket_cutter.stl` from any model and press in a printed `wrist_adapter.stl`.

## Making a forearm

A forearm is whatever snaps onto the elbow ball. The buster is one: it replaces the forearm and the hand together.

1. Give your model a cup (`cup.stl`), or
2. subtract `elbow_pocket_cutter.stl` from it and click in a printed `elbow_adapter.stl`.

Add the wrist recess from `forearm.stl` only if you want it to take hands.

To hide the elbow, wrap it in a shroud: leave a round space 9.6 in radius around the cup, then subtract `elbow_sweep_cutter.stl`, which is every position the upper arm can take. The elbow keeps its full forward bend, tilt and twist, and stops 25 degrees back from straight. Keep upper arm armor at least 14 from the elbow ball. The busters and gauntlets in both sets do this. The gauntlet slides up the forearm from the wrist before the hand goes in.

## Making an arm from rings

The standard forearm bone is the spindle. Rings slide up it from the wrist, and whatever is in the wrist socket keeps them on, so each piece can be its own color or material. Measured down from the elbow ball:

1. **Elbow ring:** from 7 above the ball to at least 21.5 below. Cut it like any elbow shroud, with its floor 4.3 below the ball, where it stops against the cup.
2. **Rings:** anything that fits between there and 35.2. The hole is 13.5 x 11 with 1.7 corner rounds, right through. Add 0.35 crush ribs where the bone is full width, below 19.
3. **Muzzle:** anything, starting at 35.5. Subtract `wrist_pocket_cutter.stl` and press in `wrist_adapter.stl` to click round in 30 degree steps, or `spinner_adapter.stl` to spin freely.

`armature/rings.py` does all of this to any solid shape: `elbow_ring()`, `ring()` and `muzzle()`. Its Brick and drill are the examples.

## Making chest and back armor

The arm sweeps a fixed round shape about the shoulder axis whatever its pose, so armor can close right round the joint. Measured inward from the ball's centre toward the body, leave 6.9 within a 7.4 radius of that axis, 8.9 out to a 13.6 radius if a shoulder pad has to swing through, and 5.9 beyond that. `shoulder_socket()` in `armature/reach.py` cuts exactly this, and `torso()` in `armature/shells.py` applies it to any skin. Stop the shells at 42.4 above the waist joint so the head can turn.

`hero/chest_front.stl` and `hero/chest_back.stl` print upside down on their flat tops without supports. Each has three plugs. Front and back share the chest's holes, so the plug tips stop 1.2 apart. `hero/chest_gem_and_vents.stl` and `hero/chest_thrusters.stl` press in, for a second color.

## Two armor sets

`out/stl/hero/` is the Hero set: faceted, with press-in trim for a second color. `out/stl/sleek/` is the Sleek set: smooth, one color, no trim. Its one optional extra is a color visor: print `head_for_visor.stl` and press in `visor.stl`, or print `head.stl` for a single piece. Both fit the same skeleton and follow the rules here, so pieces can be mixed. In `armature/sets/sleek.py` each shell's outside is a short table of control sections; edit the numbers to reshape it, and the insides are cut for you.

## Making hip and leg armor

Split each piece into a front and a back along the middle of the bone. Give each shell one plug, and never let two plugs meet in a hole if there are two holes to use: fronts go right through the bone in the upper port, backs in the lower.

Print shells standing up, so the plugs lie along the layers and don't snap. `plug()` in `armature/plugs.py` makes a ribbed plug together with its support, a 0.9 thick web that climbs from the shell's wall at 45 degrees and touches only at 0.6 teeth. Bend the web sideways to snap it off. `brim()` adds a one-layer rim that peels off, for tall shells on small feet. These supports are part of the STL files, so leave slicer supports off.

- **Hip:** the same rule as the shoulder. `swept()` in `armature/reach.py` measures the space any thigh armor needs and cuts it from the hip armor.
- **Knee:** the elbow rule turned backward. Mirror `elbow_sweep_cutter.stl` front to back, and stop thigh armor 13.5 above the knee ball.
- **Ankle:** leave a 11 radius around the ankle ball.

## Making a head

There is no head bone either. A head is any print with the cup on it, opening down. Print it on its back: the face is then drawn in the printer's sharp x/y plane, and the jaws bend along the layers. The neck ball can sit up inside the skull, as it does in the example: `neck_socket()` in `armature/shells.py` is the neck cup with a split nape plate that hides the ball from behind. Leave 9.6 clear either side of the ball for the jaws to open.

The example is split by color, so it needs no paint and no multicolor printer. All four parts print face up, without supports:

| Part | Fits by |
|---|---|
| `hero/head_helmet.stl` | Neck cup built in |
| `hero/head_eyes.stl` | Drops into the back of the face, showing through the eye holes |
| `hero/head_face.stl` | Clicks in from the front and traps the eyes. A bow spring down each side carries a 0.3 bump |
| `hero/head_crest.stl` | Presses into the slot above the face |

To make your own face, keep the outline, the flat back and the side springs of `head_face.stl` and change the features: any such face fits this helmet. To swap faces, push from behind through the neck opening before the head goes on.

The kit is built by `armature/sets/hero_head.py`. Print the face at 0.12 mm layers for smoother cheeks; 0.20 is fine for the rest.

Details that survive a 0.4 nozzle: raised lines 0.8 wide or more, grooves 0.5 or more, relief of at least 0.4.

## Making a foot

There is no foot bone: the armor is the foot. A foot is any print with a cup on it, 20 from ankle ball to sole. Print it on its inner side so the cup's jaws bend along the layers, and keep everything 9.8 clear of the ankle in front and behind. `boot_left.stl` and `boot_right.stl` in either set are the examples.

Print the shaft and adapters lying flat, so the split legs bend along their layers.

See `docs/STATUS.md` for which of these have been printed. Every revision of the joint uses the same 12 mm ball, so they all fit each other.
