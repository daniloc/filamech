# Mech armature: the connectors

Print anything you like. It belongs to the system if it carries one of these connectors.
Ready-made pieces are in `out/connectors/`; sizes live in `armature.py` and `ball_joint.py`.
All dimensions are millimetres, for PETG from a 0.4 mm nozzle at 0.20 mm layers with 6 walls.

| Connector | What it joins | Key sizes |
|---|---|---|
| Ball | The body side of every posable joint: chest, pelvis, and the lower end of each limb bone | 12 ball, 5 neck, 10 from ball centre to the body |
| Cup | The limb side. Snaps over a ball | 15.6 wide, 10.1 thick, 0.15 squeeze per side, wraps the ball to 58 degrees from the neck |
| Wrist shaft | Any hand, tool or weapon to a forearm | 6.5 round, 15 long, flat 2.9 below its axis, clicks every 30 degrees |
| Wrist adapter | A wrist shaft that presses into a pocket in any other print | Pocket 8.16 x 5.96 x 10.5 deep |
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

To hide the elbow, wrap it in a shroud: leave a round space 9.6 in radius around the cup, then subtract `elbow_sweep_cutter.stl`, which is every position the upper arm can take. The elbow keeps its full forward bend, tilt and twist, and stops 25 degrees back from straight. Keep upper arm armor at least 14 from the elbow ball. The buster and `armor/gauntlet.stl` both do this. The gauntlet slides up the forearm from the wrist before the hand goes in.

## Making chest and back armor

The arm sweeps a fixed round shape about the shoulder axis whatever its pose, so armor can close right round the joint. Measured inward from the ball's centre toward the body, leave 6.9 within a 7.4 radius of that axis, 8.9 out to a 13.6 radius if a shoulder pad has to swing through, and 5.9 beyond that. `socket()` in `torso_armor.py` cuts exactly this. Stop the shells at 42.4 above the waist joint so the head can turn.

`armor/chest_front.stl` and `armor/chest_back.stl` print upside down on their flat tops without supports. Each has three plugs. Front and back share the chest's holes, so the plug tips stop 1.2 apart. `armor/chest_gem_and_vents.stl` and `armor/chest_thrusters.stl` press in, for a second color.

## Two armor sets

`out/armor/` (with `out/heads/` and `out/feet/`) is the Hero set: faceted, with press-in trim for a second color. `out/sleek/` is the Sleek set: smooth, one color, no trim. Its one optional extra is a color visor: print `head_for_visor.stl` and press in `visor.stl`, or print `head.stl` for a single piece. Both fit the same skeleton and follow the rules here, so pieces can be mixed. In `sleek.py` each shell's outside is a short table of control sections; edit the numbers to reshape it, and the insides are cut for you.

## Making hip and leg armor

Split each piece into a front and a back along the middle of the bone. Give each shell one plug, and never let two plugs meet in a hole if there are two holes to use: fronts go right through the bone in the upper port, backs in the lower.

Print shells standing up, so the plugs lie along the layers and don't snap. `plug()` in `plugs.py` makes a ribbed plug together with its support, a 0.9 thick web that climbs from the shell's wall at 45 degrees and touches only at 0.6 teeth. Bend the web sideways to snap it off. `brim()` adds a one-layer rim that peels off, for tall shells on small feet. These supports are part of the STL files, so leave slicer supports off.

- **Hip:** the same rule as the shoulder. `swept()` in `leg_armor.py` measures the space any thigh armor needs and cuts it from the hip armor.
- **Knee:** the elbow rule turned backward. Mirror `elbow_sweep_cutter.stl` front to back, and stop thigh armor 13.5 above the knee ball.
- **Ankle:** leave a 11 radius around the ankle ball.

## Making a head

There is no head bone either. A head is any print with the cup on it, opening down. Print it on its back: the face is then drawn in the printer's sharp x/y plane, and the jaws bend along the layers. The neck ball can sit up inside the skull, as it does in the example: `socket()` in `head.py` is the neck cup with a split nape plate that hides the ball from behind. Leave 9.6 clear either side of the ball for the jaws to open.

The example is split by color, so it needs no paint and no multicolor printer. All four parts print face up, without supports:

| Part | Fits by |
|---|---|
| `heads/hero_helmet.stl` | Neck cup built in |
| `heads/hero_eyes.stl` | Drops into the back of the face, showing through the eye holes |
| `heads/hero_face.stl` | Clicks in from the front and traps the eyes. A bow spring down each side carries a 0.3 bump |
| `heads/hero_crest.stl` | Presses into the slot above the face |

To make your own face, keep the outline, the flat back and the side springs of `hero_face.stl` and change the features: any such face fits this helmet. To swap faces, push from behind through the neck opening before the head goes on.

The kit is built by `head.py`. Print the face at 0.12 mm layers for smoother cheeks; 0.20 is fine for the rest.

Details that survive a 0.4 nozzle: raised lines 0.8 wide or more, grooves 0.5 or more, relief of at least 0.4.

## Making a foot

There is no foot bone: the armor is the foot. A foot is any print with a cup on it, 20 from ankle ball to sole. Print it on its inner side so the cup's jaws bend along the layers, and keep everything 9.8 clear of the ankle in front and behind. `feet/boot_left.stl` and `feet/boot_right.stl` are the examples.

Print the shaft and adapters lying flat, so the split legs bend along their layers.

Status: revisions 1 and 2 of the ball and cup have been printed and work. Revision 3, described here, and everything else are checked in the model only. All revisions use the same 12 mm ball, so they fit each other.
