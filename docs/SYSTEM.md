# Mech armature: the connectors

Print anything you like. It belongs to the system if it carries one of these connectors.
Ready-made pieces are in `out/stl/connectors/` after `armature build`.

**Sizes on this page are printed millimetres**, for a 0.4 mm nozzle at 0.20 mm layers. The STL files are already at that size.
The code draws everything 1.5 times larger and scales it by `S` in `armature/scale.py` on the way out, so a number here is the code's number times two-thirds. Clearances and ribs are the exception: the code writes them `real(mm)`, and they are the same here as there.

**Choosing a skeleton material**

- **PLA for display.** PLA gives the frame the best finish. Its joints can lose holding strength over time.
- **PETG for heavy play.** The finish can look plainer, but the joints grip better through repeated posing.

**Armor** works well in either PLA or PETG. Try PETG for translucent parts.

Pick a color for each part. Bones print with 6 walls and 15% gyroid infill, armor with 2 walls and 10%.

<!-- spec:connectors: written by `armature spec`, don't edit -->
| Connector | What it joins | Key sizes |
|---|---|---|
| Ball | The body side of every posable joint: chest, pelvis, and the lower end of each limb bone | 8 ball, 3.33 neck, 6.67 from ball centre to the body |
| Cup | The limb side. Snaps over a ball | 10.94 wide, 6.73 thick, jaws 1.47 thick, 0.3 squeeze per side, wraps the ball to 58 degrees from the neck |
| Wrist shaft | A hand or tool to a forearm | 4.33 round, 10 long, flat 1.93 below its axis, clicks every 30 degrees |
| Twist lock | A muzzle to a forearm, in the same socket | 4.33 post, 5 long, two lugs 2 wide reaching 3.07 from the axis, 1.47 to 2.67 behind the muzzle's back face. In through the notches, then a quarter turn |
| Wrist adapter | A wrist shaft that presses into a pocket in any other print. The spinner version turns freely | Pocket 5.44 x 3.97 x 7 deep |
| Armor port | Shells to bones | 3.48 hole, 3.2 peg split by a 0.6 slot, a 0.3 rib on each prong. Positions for every bone are in `docs/spec.json` |
| Waist post | Pelvis to chest, twist-lock | 6.67 post, 9.33 long, 20 degree clicks |
| Reactor seat | An optional core to the chest | A threaded hole square to the bed, 5.91 deep at its centre, over a 0.8 floor with a 4.3 window. The core is 5.3 at the root and 6.3 over a 3-start thread, 2 crest to crest. Clockwise goes in. The last 0.6 of taper leads into a 0.6 grip band with 0.3 of relief at the rim |
<!-- /spec:connectors -->

Every number the system depends on, with where each ball, socket and port sits on each bone, is in `docs/spec.json`. That file and the table above are written from the code by `armature spec`.

## Making a hand

1. Model it onto `wrist_shaft.stl`, with everything else below the shaft, or
2. subtract `wrist_pocket_cutter.stl` from any model and press in a printed `wrist_adapter.stl`.

Print the shaft and adapters lying flat, so the split legs bend along their layers.

## Making a forearm

A forearm is whatever snaps onto the elbow ball. Give your model a cup (`cup.stl`), and add the wrist recess from `forearm.stl` if you want it to take hands.

To hide the elbow, wrap it in a shroud: leave a round space 6.4 in radius around the cup, then subtract `elbow_sweep_cutter.stl`, which is every position the upper arm can take. The elbow keeps its full forward bend, tilt and twist, and stops 25 degrees back from straight. Keep upper arm armor at least 9.3 from the elbow ball. The gauntlets in both sets do this. A gauntlet slides up the forearm from the wrist before the hand goes in. Two bands of four tapered ribs each grip the full-width part of the forearm with about 0.195 mm of interference.

## Making an arm cannon from rings

An arm cannon replaces the forearm's armor and its hand, not the bone. The standard forearm bone is the spindle: rings slide up it from the wrist, and a muzzle locked into the wrist keeps them on, so each piece can be its own color. Measured down from the elbow ball:

1. **Elbow ring:** from 4.7 above the ball to at least 14.3 below. Cut it like any elbow shroud, with its floor 2.9 below the ball, where it stops against the cup.
2. **Rings:** anything that fits between there and 23.4. The hole is 9.2 x 7.5 with 1.1 corner rounds, right through. Add 0.35 crush ribs where the bone is full width, below 12.7.
3. **Muzzle:** anything, starting at 23.7. Add the twist-lock post to its back face. Push it on turned a quarter, then twist it square.

`armature/rings.py` does all of this to any solid shape: `elbow_ring()`, `ring()` and `twist_muzzle()`. Its Brick is the example, and the cannon forge makes these pieces from a shape you drag.

For something that should spin, such as a drill, use `muzzle()`: it cuts the wrist pocket, and a printed `spinner_adapter.stl` presses in.

Rings print standing on their wrist-side end. A muzzle prints standing on its front, post up.

## Making chest and back armor

The arm sweeps a fixed round shape about the shoulder axis whatever its pose, so armor can close right round the joint. Measured inward from the ball's centre toward the body, leave 4.6 within a 4.9 radius of that axis, 5.9 out to a 9.1 radius if a shoulder pad has to swing through, and 3.9 beyond that. `shoulder_socket()` in `armature/reach.py` cuts exactly this, and `torso()` in `armature/shells.py` applies it to any skin. Stop the shells at 28.3 above the waist joint so the head can turn.

Fit the back first. Its pocket has 0.4 mm of relief behind the ribs and keeps the plug seating pads at their original depth. A tapered lip on each side of the chest covers the seam up to the shoulder opening. Chest and back shells print upside down on their flat tops with built-in plug webs. The front has two plugs, in the outer ports, and the back has one, in the middle. No port is shared, so each plug reaches 5.9 into the 6.7 thick chest and its long prongs press in easily. Three short plugs per shell were hard to fit.

The chest bone's front carries the reactor seat, a threaded hole that runs almost to the back. Armor that covers it needs nothing special; armor with a window there shows the reactor.

## Making hip and leg armor

Split each piece into a front and a back along the middle of the bone. Give each shell one plug, and never let two plugs meet in a hole if there are two holes to use: fronts go right through the bone in the upper port, backs in the lower.

Print shells standing up so the plugs lie along the layers. Shoulder pads and rear thigh shells end exactly at the plug flat. Both prongs print directly on the bed. Leave them intact and peel only the rim off the rear thigh. The brim is cut away from the plug and its slot.

`plug()` in `armature/plugs.py` generates a breakaway web only for elevated plugs. Pass the bed height in the shell’s frame to omit the web when the flat sits on the bed.

- **The plug** is split into two prongs with a 0.3 rib on each, so it squeezes into its port. The slot ends in a 0.3 radius. Long ribs taper at the tip. The shoulder plug has a flared base and the ribs start 3.7 from the wall.
- **The web** under it is 0.9 thick, widening to 1.5 under the plug. It climbs from the shell's wall at 45 degrees and touches only at 0.4 teeth.
- **A tab** rises past the plug's tip. Twist the web off by it.

`brim()` adds a one-layer rim that peels off, for tall shells on small feet. These supports are part of the STL files, so leave slicer supports off.

On thighs and lower legs, `lip()` in `armature/shells.py` gives the front one a raised lip, 0.6 thick, that laps 1.6 over the edge of the back one. The seam then reads as one plate over another.

- **Hip:** the same rule as the shoulder. `swept()` in `armature/reach.py` measures the space any thigh armor needs and cuts it from the hip armor.
- **Knee:** the elbow rule turned backward. Mirror `elbow_sweep_cutter.stl` front to back, and stop thigh armor 9 above the knee ball.
- **Ankle:** leave a 7.3 radius around the ankle ball.

## Removing leg armor

The front panel carries a release recess level with its upper plug. Find it on the outside of the thigh or either side of the shin. The straight section is 3.2 mm along the leg, with a 2.6 mm opening and a 0.9 mm stop between the tool and bone. The sloping edge supports the return of the seam cover as it prints.

1. Hold the rear shell against the bone. Insert the short straight end of a 2 mm hex key sideways into the recess. Rest it on the thick rear edge. Keep pressure off the thin overlapping strip.
2. Gently rock the exposed end toward the rear until the front starts to lift. Pull the front straight off by hand. Stop if the wall bends or turns white.
3. Push the flat end of the key through the exposed lower hole to press both tips of the rear plug outward. Refit the rear panel first.

This procedure applies to the two-port legs. The hips and standard torso share ports between panels.

## Making a head

There is no head bone. A head is any print with the cup on it, opening down. Print it on its back: the face is then drawn in the printer's sharp x/y plane, and the jaws bend along the layers. The neck ball can sit up inside the skull, as it does in the examples: `neck_socket()` in `armature/shells.py` is the neck cup with a split nape plate that hides the ball from behind. Leave 6.4 clear either side of the ball for the jaws to open.

The Envelope helmet has a [visor release slot](ENVELOPE.md#remove-a-visor) behind the center of each removable lens. Access it from the chin with the helmet off.

The Hero head is split by color, so it needs no paint and no multicolor printer. All four parts print face up, without supports:

| Part | Fits by |
|---|---|
| `hero/head_helmet.stl` | Neck cup built in |
| `hero/head_eyes.stl` | Drops into the back of the face, showing through the eye holes |
| `hero/head_face.stl` | Clicks in from the front and traps the eyes. A bow spring down each side carries a small bump |
| `hero/head_crest.stl` | Presses into the slot above the face |

To make your own face, keep the outline, the flat back and the side springs of `head_face.stl` and change the features: any such face fits this helmet. To swap faces, push from behind through the neck opening before the head goes on. Print the face at 0.12 mm layers for smoother cheeks.

## Making a foot

There is no foot bone: the armor is the foot. A foot is any print with a cup on it, 13.3 from ankle ball to sole. Print it on its inner side so the cup's jaws bend along the layers, and keep everything 6.5 clear of the ankle in front and behind. `boot_left.stl` and `boot_right.stl` in either set are the examples.

## Bed contact

Give every separate print a broad, flat base. The area that counts is the material shared by the bed face and the first several layers. A one-layer brim helps with peeling, but contributes nothing where there is air above it. Keep a full section at the bottom of a bevel and cut the joint clearance through that section. For shins the knee end sits on the plate.

A bone can pass the area check while its ball starts on a separate patch. For PLA on textured PEI, the `figure_bones` slicer connects each ball to its own bone with a one-layer tie and checks for one continuous first-layer island. A 45° pull tab rises 1.6 mm from the round pad, perpendicular to the neck. Only the first layer joins the tie to the ball and bone. The base must pass the area check before adding ties. Exported skeleton STLs retain the original geometry.

At this scale, require both of these per body in its print orientation.

- At least 25% of the largest sampled horizontal section above the brim.
- At least 1 mm² for each millimetre of height. Below 12 mm tall, multiply this requirement by height / 12 to allow small inserts.

The cannon forge uses the same limits. It widens narrow outer rings locally at the plate and measures each cut solid again before saving. The bore, lock post and elbow clearances keep their original cutters.

For example, a 31.3 mm panel with a 110 mm² peak section needs at least 31.3 mm². The [check](../armature/contact.py) intersects sections just above the bed and at layer centers through 0.80 mm, covering 0.20 mm first layers followed by 0.20 or 0.24 mm layers. It samples the rest at intervals up to 0.5 mm. These are design limits for this system. They cannot predict adhesion or bond strength. Check the actual first few layers in Preview, especially after changing orientation, layer height or nozzle.

## Detail

- **What survives a 0.4 nozzle:** raised lines 0.8 wide or more, grooves 0.5 or more, relief of at least 0.4.
- **On bones, cut detail in; never raise it.** Armor clears the bones by about 0.2. The skeleton's own rings, channels, facets and panel lines are all 0.3 to 0.5 deep.
- **Keep clear of** ball necks, cup jaws and the jaw slot, ball surfaces, and the wrist end of the forearm.

## Two armor sets

`out/stl/sleek/` is the Envelope set. The files retain the original Sleek names. Its smooth shells have no fins or surface decoration. Its one optional extra is a color visor: print `head_for_visor.stl` and press in `visor.stl`, or print `head.stl` for a single piece. `out/stl/hero/` is the Hero set: faceted, with press-in trim for a second color. Both fit the same skeleton and follow the rules here, so pieces can be mixed. In `armature/sets/sleek.py` each shell's outside is a short table of control sections; edit the numbers to reshape it, and the insides are cut for you. The [Armory](ENVELOPE.md) exposes three adjustable sections on each of the nine Envelope parts. The editor limits their movement around sockets, mating seams and print surfaces.

See `docs/STATUS.md` for which of these have been printed.
