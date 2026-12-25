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

## First custom gem plate, 2026-12-19

The owner printed and assembled the 20-piece kit. The thigh overlaps looked good. The gauntlets were loose, one shoulder plug broke, the back was difficult to fit and the boots looked too stretched. Lower legs and torso still had exposed seams. This print predates the changes below.

## Gem R3, 2+1 torso

**Printed** · The owner reports a much better assembly. The two outer front plugs and single rear plug give a snug, easy torso installation. Keep those 5.9 mm plugs and their pockets as the reference. The gauntlets still have some play. The rear shoulder shows an opening and the boot sole has projecting corners.

**Modelled** · Gem R4 reuses the R3 rear STL exactly. At the shoulder the wall narrows to 0.33 mm. On the A1, Classic omitted the side paths at 11.8, 12.0 and 12.2 mm and parts of adjacent layers. Arachne with an 80% minimum bead width restores paths across both sides on those three layers. Check in plastic for residual pinholes and recheck the plug fit. The five-piece test plate also has both gauntlets with 0.195 mm nominal contact per rib (up from 0.182), and both boots with bevels across the sole corners. Check the wrist slide and standing stability. Since 2026-12-22 every torso is generated with these 2+1 plugs (`torso_plugs()` in `shells.py`); the three-plug shells are gone, and an old three-plug shell can't be paired with a new one.

## Torso, 2026-12-22

**Modelled** · Every torso now has the 2+1 plugs. The rear shoulder opening came from the shape, not only the slicer: the back shell's side wall was 0.33 mm, between the bone's 0.4 fitting room and the arm's swing, and Classic laid nothing there on three layers (11.8 to 12.2 mm above the bed). Beside the shoulders the room is now 0.2, the wall 0.53, and both Classic and Arachne fill it. Check in `torso_test` that the opening is gone and the back still slides on easily.

## Thin walls, 2026-12-22

**Modelled** · A sliced test wall tapering from 0.8 to 0.2 mm disappears below 0.42 with Classic walls; Arachne kept all of it. `armature/walls.py` refuses a gap that narrow, or a whole panel. It refuses the old rear shoulder, and passes every stock piece. Of 971 random Armory prints, none had one. Edges that feather out, as at the hip, thigh and cuff hems and beside some visors, are not refused: they print ragged but leave no hole.

## Armory 3MF, 2026-12-23

**Modelled** · A kit now has `armor.3mf`: one plate per color, Arachne, 2 walls, 10% gyroid, no brims or supports, and 0.12 mm layers for faces and trim. Bambu Studio 2.8's command line opens and slices the Envelope and Hero kits with those settings. They are also written on each part, and held when the printer was changed to an X1C with its stock presets. Not opened in the app's window, OrcaSlicer or another slicer yet.

**Modelled** · No Armory control, at either end of its range, makes a wall under 0.8 mm. Of 480 random outlines, one helmet came out between 0.75 and 0.8. Thinner spots are the same in every design: the seam lips on the front thigh and shin (0.55 to 0.6), the back beside the shoulder (0.65 to 0.8) and a 4 mm long spot on the chest front (0.45 to 0.5). The widest, flattest Ridge gauntlet had a loose fin outside its vents, now cut away.

## Upper arm socket

The owner reports that upper arm socket cracks always appear on the first insertion and never during subsequent use. The crack location, insertion angle and exact print settings are unconfirmed. Check a fresh arm before and immediately after the first insertion. Later cycles on the same arm cannot replicate a first insertion. The earlier successful keyhole test was on a thigh.

**Printed** · [Shoulder R1](../studies/shoulder/README.md). The owner found that one arm held best and the other three popped off too easily. The photo most closely matches A (stock) based on the straight edge of the identification strip and the shorter slot. Identification is provisional. The tested changes were a 0.8 mm longer slot (B), more clearance at the entry corners (C) and both together (D). Keep stock as the retention baseline. The entry model measures required opening, and easing insertion can also ease release. Resistance to cracking remains unconfirmed. Shared bones and joints are unchanged.

**Modelled** · Shoulder R2 compares stock A with a tapered oval E at the end of the flex slot. E keeps the stock depth and mouth. Its half ellipse has radii 1.35 × 2.15 mm, then tapers smoothly to the stock slot 4 mm from the ball center. Across 28 paired 2D section tests at equal opening, peak strain near the slot fell 11–15%, side strain changed by −0.5 to +2.0% and stiffness rose 0.3–1.7%. Grip and crack resistance still need a physical comparison. The local A1 plate has stock on the outside and E in the middle, with one of each facing each way.

**Printed** · [Socket R3](../studies/shoulder/four_finger.py) on the short handle gave the owner the best grip yet with a distinct click. Removing the two webs was easy with a tool. Keep this four-finger geometry and the 0.8 mm split as the control. This result is for the coupon. Other joints and long-term durability remain untested.

**Printed** · Socket R4 replaces the pull tabs with four offset supports inside the same split. The owner reports that the test cup works perfectly and the supports leave a clean gap. [Test procedure](../studies/shoulder/README.md#four-finger-sockets).

**Printed** · The owner found the [R4 skeleton](../studies/shoulder/skeleton_plate.py) generally worked well, but one finger on a teal thigh lifted away on the first ball insertion. The photos show the finger bent away from its partner. The fracture origin and whether a layer bond failed are unconfirmed. All eight sockets had the expected four posts in the slice.

**Printed** · The owner reports the teal replacement thigh seems to work fine. [R5](../studies/shoulder/README.md#r5-thigh) angles the rounded end of the split forward at the outer edge. This leaves a permanent web of about 3.74 mm² per jaw at the middle of the split. The ball cavity, detents, tips, breakaway posts and armor envelope are unchanged. This is one sample. Repeated insertions and long-term durability remain unverified.

**Printed** · The standard skeleton uses [R5](../armature/limb_cup.py) on both upper arms, forearms, thighs and shins. Only the thigh has a reported R5 assembly result. The joint dimensions, torso, pelvis, fists, reactor and other cups are unchanged. The figure plate uses Arachne, random seams, 50 mm/s outer walls and 25 mm/s bridges. Compare the remaining sockets for clean release and grip after insertion.

## Filamech skeleton-first kits

**Printed · 2026-12-24** · The owner confirmed successful physical prints of all three current kits, Maintenance r6, Prism r5 and Breakwater r5. The recipes pin the corresponding 3MF and STL archive digests. This is a kit-level confirmation. The owner did not specify which file format, printer or filament was used for each test.

The 13-piece starter includes both fists. Its A1 3MF slice takes about 1 h 39 min and uses 18.6 g PLA. Numbered plates include spare fists where tools replace them. The single-color alternative contains just the final build.

## Reactor core fit trial

The owner reported that the upper edge of the printed threaded core catches before the core fully seats. The candidate core eases into the grip over 0.6 mm, retains 0.6 mm of full grip and tapers back over the final 0.3 mm beside the driver slot. The chest, thread pitch and seated depth are unchanged. Test only the replacement core in a previously printed chest. Confirm that it reaches the stop and stays snug. Bambu Studio sliced both the individual 3MF and STL without support or warnings on the textured A1 PLA profile at 0.20 mm and 0.25 g. This revision has no physical confirmation yet.

## Modelled, not yet printed at this size

| Part | Notes |
|---|---|
| [Print My Toy](../printmytoy/README.md) · Maintenance r2 and Prism r2 | **Modelled**. The original waist corners started in midair. In r2 both panels flare gradually from a continuous bed face. The A1 slices of both 33-object 3MFs, both STLs and every color plate have no floating-region warning or automatic supports. Inspect both flanks, the breakaway webs and the seated waist in plastic. The skeleton and peg dimensions are unchanged. |
| [Print My Toy custom suit](../printmytoy/tests/armor.json) · Prism T | **Modelled**. The original front hip warning cleared after regenerating with the tapered waist. The 33-object A1 slice used no slicer supports and passed all eight socket seam checks. Check the visor, guards and hip fit in plastic. |
| Maintenance r5, Prism r5 and Breakwater r4 · Downloads | **Modelled**. Both 3MF and STL kits include a single-color plate for the whole robot and a separate plate per color. Each Bambu project uses one filament. The print estimate covers the combined plate. |
| Maintenance r4 · 33 pieces | **Modelled**. The black wrench replaces the right fist on the original white sleeve. Check wrist retention in plastic. The single-color Bambu project and all three color plates sliced without warnings. |
| Prism r4 · 37 pieces | **Modelled**. Four left rings, a metallic copper accelerator and a navy–teal plug replace the sleeve and fist. Check the quarter turn and plug in plastic. The single-color Bambu project and both color plates sliced without warnings. |
| Maintenance, Prism and [Breakwater r3](../printmytoy/robots/breakwater.json) · Chest front | **Modelled**. The orange PETG Breakwater print showed a small hole beside the shoulder. Its A1 toolpath has a gap on layer 14 at 2.8 mm. A 45° bevel inside both upper pocket corners preserves the outer surface and the arm sweep. All chest exporters now check for a continuous 0.8 mm path across the bare panel from 2.5 to 4 mm above the bed. The replacement PETG slice closes the gap. Check the new chest front in plastic on the original frame. |
| Particle accelerator · Custom gauntlet | **Modelled**. Four connected coils with a press-fit face plug use the same 10 mm wrist as the revised cannon. Check plug and wrist fit in plastic. |
| [Breakwater r2](../printmytoy/robots/breakwater.json) · Filamech FM–03 | **Cannon printed, wrench modelled**. The cannon and wrench posts reach 10 mm into the original wrist with four tapered ribs at 0.05 mm nominal radial interference. The quarter-turn tabs, bell plug, wrench jaws and forearm are unchanged. Both replacement caps sliced without added supports. The X1C started the cannon in teal silk PLA with a 0.4 mm nozzle, 0.20 mm layers, six walls and 15% gyroid. The owner reports that the new cannon works much better. Check the wrench for seating, wobble and resistance to turning back out. |
| Breakwater r1 · Filamech FM–03 | **Printed fit issue**. The teal silk PLA cannon registers in the wrist but does not hold. The post was 5 mm long. The cause is unconfirmed. 38 pieces, left two-ring octagonal cannon with a separate plug, right four-ring wrench. Both plate formats and four color plates sliced on the A1 profile without added supports. Check the elbow openings, plug and hip travel in plastic. |
| Breakwater · Print My Toy MCP suit | **Modelled**. The original rear hip warning cleared after regenerating the front and rear panels. Both sides passed 133 motion samples each. The 33-object A1 project passed all eight socket seam checks. All four spool plates and a two-part hip replacement plate sliced without warnings or auto supports. Verify the waist corners, visor and joint travel in plastic. |
| Breakwater · [Tool gauntlets](../printmytoy/README.md#tool-gauntlets) | **Modelled**. Four rings per arm, right wrench and left toy cannon. The left collar flares from 2.5 to 6 mm over its wrist-side 7 mm. The orange octagonal ring matches the 24.8 mm width across the flats. Short rings can reach this width in all four profiles. The revised torso preserves the rib crease. Both stacks passed the insertion and wrist lock checks and 133 motion samples per side. The 39-object Bambu A1 project passed eight socket seam checks. The project, single STL and four spool plates sliced without warnings or automatic supports. The wrench now tapers from the handle into the collar. Its standalone A1 slice also passed without warnings or automatic supports. Verify the jaw bridge, ring grip, elbow stop and cap retention in plastic. |
| Breakwater · Jet cannon | **Modelled**. Smooth outer cowl with internal stationary vanes, a blind center bell and the existing wrist lock. The 30 mm round variant with a 14.6 mm bell and 19.2 mm length also sliced without warnings or automatic supports. The 27.6 mm round cap passed 133 motion samples per side on Breakwater. The A1 project passed all eight socket seam checks. The project, STL, four color plates and standalone round, square, hex and octagonal caps sliced without warnings or automatic supports. Check first-layer adhesion on both lips, the bell recess and wrist retention in plastic. |
| Breakwater · Inset bell plug | **Modelled**. A separate plug seats in the revised jet socket. A 0.64 mm wide, 0.45 mm deep V-groove follows the profile inside a 0.90 mm rim. Bambu Studio preserved the groove at a 0.20 mm first layer for all four shapes at 8, 14.6 and 22 mm bell widths. The 40-object A1 project passed eight socket seam checks and the robot passed 133 motion samples per side. The project, STL, four spool plates and individual plugs and caps for all four profiles sliced without warnings or automatic supports. Check face alignment and retention in the intended material pair. |
| Hero helmet · ear pod flare | **Modelled**. The growing-island check also caught both ear tips. The 45° underside now starts inside the helmet wall. Studio flagged the former helmet and sliced the revision without warnings or automatic supports. |
| **A whole skeleton** (`figure_bones`) | Sliced and sent 2026-12-18. First print of the chest, pelvis, upper arms and shins at this size, and of everything below |
| Bed grip | Metallic PLA lost parts off the bed on the full bones plate (2026-12-18). Since then: first layer at 25 mm/s, bones squared off on the bed side with a 0.3 bevel, no ring grooves on the bed face. Contact up 8 to 24% per bone (upper arm 91 to 105 mm2, shin 104 to 129). Balls still land on their own 12 mm2 flat. Not yet printed |
| Waist lock | **Second PLA print 2026-12-18: the whole skeleton "printed PERFECTLY"**, with the resize below. First print swivelled too loosely. Its click bumps and dimples were plain numbers, so they shrank to 0.2 mm with the size; the bump only presses 0.1 mm into the wall. **Resized and printed:** bumps and dimples 0.4 mm, 0.25 mm of press between clicks, post clearance 0.15. The user then asked for a little more friction: bump 0.45, press 0.30, post clearance 0.12 (not yet printed), and 18 clicks of 20 degrees (real-size dimples don't fit 24 round the post) |
| Ball necks at shoulders and hips, 3.3 wide | The likeliest thing to break in a drop |
| Frame detail | Ring groove round every armor port; a channel down the free sides of upper arms, thighs and shins. Chest: a field of diamond facets on the front (0.5 deep, 2.8 by 4), panel lines on the back, a line and three vents on each flank. All cut in, nothing raised. Thinnest spot: about 0.7 of roof over the waist lock under the facets |
| Reactor | Rebuilt 2026-12-18, not printed: a core 6.3 across (5 at first; enlarged the same day to the most that fits between the waist socket and the top of the slope) threaded top to bottom (3 starts, 2 mm crest to crest), screwed in clockwise, square to the bed. It printed with its face cut to the chest's slope and the high edge caught; its top is now flat and under the surface, 5.9 tall, about one turn, not printed. The floor under it has a 4.3 mm window through the back. The first version (a 1.5 mm disc with a quarter-turn lock) printed and worked |
| Envelope (replaces Sleek) | **Modelled**. New finless shells, smooth helmet and capsule visor. The original thigh print results above predate the new shape. Before the gauntlet rim revision, the 20-piece armor ZIP sliced on the A1 profile at 125 minutes and 30.9 g as one PLA plate with slicer supports off. Check the revised visor, waist walls, hip shell and boot fit in plastic. |
| Envelope gauntlet editor | **Modelled**. One roundness control, independent section positions, widths, depths and creases. A level rim and rounded U opening clear the elbow. Tests trace the rim at all 101 settings in smooth and gem finishes. A reshaped 100% round pair sliced at 28 minutes and 4.85 g PLA on the A1 profile with supports off. Check wrist grip and elbow clearance in plastic. |
| Envelope outline editor | **Modelled**. Eight part types support movable sections, width, depth, roundness and creases. Boots use a single dial. All nine support gem facets. A browser export with all nine outlines edited and mixed finishes sliced as one A1 plate with supports off (20 STLs, 135 min, 33.1 g PLA). Test the shaped visor seat, mating edges, hip and knee clearance, and boot fit in plastic. |
| Envelope flared shins | **Modelled**. Wider ankle, calf and upper shin sections with mirrored outer flares. A gem pair with the ankle control at 23.3 mm sliced with supports off on the A1 profile (four STLs, 46 min, 8.74 g PLA). Test the hem and boot clearance in plastic. |
| Envelope helmet and independent calf plates | **Modelled**. The crown can raise or lower the cap. Shin and calf outlines can flare separately. A tall gem helmet, visor and two pairs of leg plates sliced on the A1 profile with supports off (six STLs, 57 min, 12.19 g PLA). Check the visor seat and the step between the front and rear plates in plastic. |
| Envelope visor editor | **Modelled**. Narrow slit, wraparound, X, cross and T examples each include a shell and a matching insert. All ten STLs sliced together with supports off on the A1 profile (78 min, 20.05 g PLA). Test the slit, crush ribs and 8 mm bridge across the underside of the wraparound insert in plastic. |
| Envelope gem facets | **Modelled**. All nine Envelope types use a shared 4 mm target for triangle edges. Chest and back have extra relief. A custom all-gem kit sliced as one A1 plate with supports off (20 STLs, 135 minutes, 32.14 g PLA). Test the visor seat, waist, upper chest, cuff walls and bed contact on the boots in plastic. |
| Gem R3 fit plate | **Modelled**. 20 pieces with the experimental two front plugs and one centered back plug. Each reaches 5.9 mm into a separate port. Fit the back first and use the matching front. The standard three-plug shells cannot be mixed with these. Both shoulder plugs and both rear thigh plugs print directly on the bed. First-layer paths leave the two prongs separate. Check slot clearance, retention and rear shell rotation in plastic. A1 estimate 142 min, 34.17 g. |
| Revised shell fit | **Modelled**. Two bands of tapered grip ribs, round-ended plug slots, a reinforced shoulder plug, more room behind the chest and overlapping edges on torso and lower legs. The seven-piece Gem R2 fit plate includes both torso panels and the left shoulder, sleeve, shin, calf and boot. A1 estimate 69 min, 15.26 g. Try on the existing skeleton. Check plug removal and retention as well as initial insertion. |
| Boot profile and shape limits | **Modelled**. A single compact-to-heavy dial replaces independent boot stretches. The original gem recipe maps to 27%. Shoulder tips, cuff thickness, calf taper, helmet brow and crown have additional limits. Test ankle motion and stance. |
| Visor release | **Modelled**. A 2 mm slot behind the chin follows the insert. Try a 0.8 mm wire with a short bent tip. Helmet and visor alone sliced at 22 min, 3.44 g. The full revised kit sliced at 143 min, 34.36 g with supports off. Check that the slot prints open and the visor comes out without damage. |
| Hip seam lip | Pending. |
| L, R, F and B marks inside the shells | **Modelled**. Recessed 0.4 mm on the inner walls and under the boots. Export tests read the letters in the STLs. A 20-piece gem kit with independently flared calves sliced on the A1 profile at 143 min and 34.51 g PLA with supports off. Check legibility after removing the webs in plastic. |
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
- **Bones are sliced with `seam_position = "random"`.** Two PLA thighs cracked shallowly at a jaw (2026-12-18). The slicer turns each part as it arranges a plate, so a seam in one place lands wherever it likes: with the default, at the end of the slot between the jaws; with "back", halfway along one jaw on 34 of 38 layers of every limb bone (an earlier check sliced a thigh alone, unturned, and missed it). The earlier count of about 11 layers with scattered starts included false starts along curved paths. With arc moves and object IDs accounted for, the densest 1 mm radius clusters of outer wall starts in the jaw region on the archived `figure_bones` plate span four layers on one upper arm and three on the other. This does not establish why the socket cracked. A test checks clustering on a fresh four-bone slice. Bones will show small pimples instead of one line.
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

## Maintenance casing R1

**Printed** · The X1C completed the white [Maintenance R1 kit](../studies/maintenance/README.md#first-test-plate) at 0.24 mm. The owner reports the same rear shoulder opening seen on Gem R3. Neither print tests the R4 slicing change. Assembly paths and sampled motion passed for this mix. Plug release and ankle flex still need a physical check.

The flat helmet in the white kit takes the Maintenance R1 pill insert (`out/armory/Maintenance-R1/visor.stl`) for a 12.2 × 3.7 mm aperture. The taller Gem R3 visor does not fit. Orange PETG fit remains unverified.

**Printed · R1 assembly** · The white kit photos show irregular edges around the hip, knee and ankle openings. At the ankle the original bevel cuts through the side wall. In the local 0.24 mm Classic slice, a section 0.65 mm behind the shin axis lacks rear wall paths for the last nine nominal layers of the hem on both legs. Re-slicing with Arachne alone leaves the missing wall. The earlier Gem R4 shoulder trial did not address the leg edges. The hip and knee edges remain open for investigation.

**Modelled · [Maintenance R2 ankle bell](../studies/maintenance/README.md#r2-ankle-bell)** · Both front and rear panels retain paths at the sampled side walls through the final layer. The rear side wall has a nominal 1.23 mm radial allowance at the ankle. The two legs clear each other by 1.1 mm. Both sides pass insertion and separate pitch (±27°) and roll (±30°) checks with the white kit boot. The four-panel A1 plate estimates 42 minutes and 8.27 g. Physical fit and edge quality remain unverified.

**Failed print · Maintenance R2** · The owner reported spaghetti on the X1C and firmly attached brims. The printer recorded completion. Each shin printed knee down. The first layer had 158 mm² at the rear and 264 mm² at the front, but the common area through the first 0.80 mm was only 5.4 and 10.7 mm² respectively. The location and timing of the first separation are unknown.

**Modelled · [Maintenance R3](../studies/maintenance/README.md#r3-knee-contact)** · The broader knee ends give each rear shell 39.3 mm² and each front 61.3 mm² of common area. The shared rear support surface also widens the stock shins. The [bed contact rule](SYSTEM.md#bed-contact) applies to printable bodies at build, Armory export and slicing. The X1C four-panel silk PLA slice estimates 40 minutes and 8.81 g. Using 0.4 mm wide strokes on a 0.05 mm grid, the path overlap through four layers rises from 3.7–4.2 to 33.5–33.6 mm² at the rear and from 8.2 to 51.5–51.6 mm² at the front. This is a toolpath estimate. Check release, knee motion and edge quality in plastic.

**Modelled · Wrapped visor feet** · A 19.2 × 9 mm custom lens had only 31.6 mm² of shared base. Shortening the central bridge by 1.33 mm adds 0.67 mm to each foot, giving 43.4 mm². The helmet seat uses the same ramps. Regenerate the matching helmet with a wrapped lens. The stock and Maintenance pill inserts are unchanged.

**Modelled · Forge bases** · Narrow muzzle and sleeve ends now widen locally for bed contact. The Drill preset’s muzzle went from 18.5 to 38.7 mm² and Gem from 66.3 to 83.1 mm². Reopening an existing design can show a wider first ring. The forge checks the cut pieces at export.

**Printed · [Armor tension knee R1](../studies/tension/README.md#physical-result)** · The owner reports easy rotation and pose holding on the two-bone print. It feels less snug and clicky than the existing skeleton. The inner clip swings off the locating peg during flexion unless held. The smooth 8 mm bearing has 0.40 mm nominal radial clearance. Guard retention is unresolved. No measured holding torque, bare versus guarded comparison or lifetime result yet.

**Modelled · [Maintenance R4 leg release](../studies/maintenance/README.md#r4-leg-release)** · The front thigh and shin have a 2.6 mm opening for a 2 mm key. The rear wall takes the load. The split plugs and rear shells retain their geometry. The A1 four-front slice estimates 38 minutes and 6.65 g. At the test section, all six openings measure about 2.6 mm between the estimated front path edge and the nominal rear surface. Rigid tool checks cover entry, rocking the key and reaching both rear prongs. Check release force and wear in plastic.

**Printed and shelved · [R4 left leg with captive knee](../studies/tension/LEG.md#physical-result-and-design-decision)** · The owner confirmed the joint and armor work together. The visual compromise is too large for the 145 mm figure. Keep the existing skeleton and save the armor-tensioned knee, 45° detents and removable cross-key for a possible larger mech. The black frame and key printed on Replicator 2, the teal armor and boot on Replicator 3.

**Printed · X1C R5 Sparkle PLA on textured PEI** · The owner aborted the combined red and silver plate after two limb balls lifted. Each color had only one skip ID, so individual failed limbs could not be skipped. The owner reports repeated PLA adhesion problems at the balls on PEI.

**Printed · [R5 first-layer ties](../studies/shoulder/README.md#x1c-sparkle-pla-on-textured-pei)** · The owner reports that the flat tabs fixed ball adhesion on stock textured PEI but were difficult to remove.

**Printed · R5 across filaments** · The owner reports one skeleton lost to a ball coming loose in gold Sparkle across a run spanning several manufacturers and matte, silk and sparkle finishes. Replicator 3’s gold and yellow plate used the original untied geometry. The red and silver X1C retry used flat ties. The gold loss leaves adhesion with ties in that filament untested. Use gold Sparkle on stock textured PEI for the next removal and adhesion check.

**Modelled · R5 raised pull tabs** · Each round pad now carries a 1.6 mm rise at 45° perpendicular to the neck. The flat tie and its first-layer contacts are unchanged. The 0.20 mm X1C Sparkle PLA test slice shows all 11 grips on layers 2 through 9. Check whether a fingernail can catch the free end and peel both attachment points cleanly without tearing the pad.
