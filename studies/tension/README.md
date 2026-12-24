# Armor tension trial R1

Can a removable shin guard turn a loose print-in-place knee into a joint that holds a pose? This isolated coupon keeps the 8 mm ball diameter and uses smooth contact surfaces so clicks cannot mask friction. Both bones print together. The guard is the only separate part. No changes to production connectors.

## Physical result

The owner reports that the joint rotates easily and holds a pose. It feels less snug and clicky than the existing skeleton. On flexion the inner clip swings free of the peg unless held. This trial shows that the printed pair can articulate and hold a pose. The contribution of the guard alone, loaded performance and wear remain unmeasured.

The smooth 3.2 mm pilot sits 2.8 mm into a 3.7 mm hole, with no latch. A simple pivot about the jaw contacts 24.5 mm away would lift the pilot center by its engagement depth in about 6.6°. This estimates leverage only. In the centered, undeformed model, a one-degree sweep toward the guard first intersects the face plate at 147° from straight. Check whether release occurs early or only in a deep fold before attributing the cause to contact.

The proposed catch-only comparison was skipped. [R4](LEG.md#physical-result-and-design-decision) combined mechanical retention and detents in a complete leg.

## Bench test

1. Let the parts cool. Lift the pair together. Check that the ball stays captured and moves gently by hand. If fused or already stiff, record that before trying the guard.
2. Hold the wide forked shin vertical with the knee at the top. Bend the narrow thigh out horizontally. Note whether it drops after 10 seconds. For a more sensitive comparison, hang a paper clip from the thigh hole and keep the load identical between trials.
3. Place the guard flat, pin up. Align its pin with the hole in the wide shin and both flared tips with the outside of the socket. Press both cheeks down evenly until seated. Stop for whitening, cracking or a hard jam.
4. Repeat with the same load and angle. Check that the thigh still moves smoothly. Cycle it 20 times and repeat. Gently spread the guard tips to remove it, then repeat bare. A loose–firm–loose result isolates the guard's effect. Note any guard lift, ball escape or permanent bend.

## Geometry and slice

Dimensions are printed mm. Each pad intrudes 0.78 into the unloaded cheek. In a simple lateral translation the first 0.40 closes the ball clearance, leaving approximately 0.38 to be shared by flex and contact deformation. The pin has 0.25 radial slack. Actual force, grip and durability require bench testing.

Use `uv run python -m studies.tension.plate` for the A1 0.4 mm black silk PLA plate. The knee STL contains two separately closed shells. Keep them in their saved relative positions. The guard prints face down. No brim or supports. Continuous contact through the first 0.8 mm measures 190, 214 and 343 mm² for thigh, shin and guard respectively. The first slice sent for testing had a minimum estimated in-layer bearing gap of about 0.37 mm from sampled extrusion paths and stated widths. Physical bead spread can change that.

Run `uv run pytest tests/test_tension_knee.py` for capture along three straight exit paths, bare articulation, guard seating and bed checks. These tests use rigid shapes.

## R4 assembled leg

The [complete leg](LEG.md) worked in plastic. The owner shelved it for aesthetic reasons at this scale and suggested revisiting the mechanism for a larger Gundam-style mech.
