# R4 · Left leg with a captive knee

[Bare, straight, flexed and exploded views](../../out/Leg-R4/assembly.png)

The orange highlight in the exploded view identifies the small black key. Keep both bones together. The knee prints assembled. The hip cup, ankle ball and thigh ports use the current figure dimensions.

## Physical result and design decision

**Printed and shelved.** The owner confirmed that the joint and armor work together. The visual compromise is too large for the current 145 mm figure. Keep the existing skeleton for this line.

Save the mechanism for a larger Gundam-style mech. The shin guard doubles as the spring that tensions the knee. A larger silhouette could make the guard an intentional part of the calf and conceal the cross-key behind a removable panel. Leave room for the guard to flex and the key to slide out. A larger version would need fresh checks of spring force, holding torque and print clearance.

## Assembly

1. Let the plate cool. Lift the frame as a pair and save the separate forked key. Remove the plug webs from the thigh shells. Leave the hip cup’s small breakaway contacts for the first straight insertion onto the hip ball. Check afterward that the tips move independently and the permanent root webs are intact. Leave the knee captive.
2. With the leg straight, gently roll the thigh a quarter turn about its long axis relative to the shin. The two round armor ports should face forward as in the first view. The face that was up on the bed turns to the figure’s left, toward the outside of this leg. Check the bare joint first. Stop if fused.
3. Press the shin guard on from the front with the three vents down near the ankle. Seat the two sides evenly until all three key holes line up. The guard supplies the squeeze.
4. Slide the key fork first from the outside through both walls and the shin. The fork splits toward the knee and ankle. Check that both barbs emerge and open on the inside. Stop if the slot binds or the plastic whitens. To remove it, pinch both tips together and push back toward the head, then spread the guard tips gently.
5. Fit the rear thigh shell first, then the front with the inset hatch. Snap the boot onto the ankle with the toes pointing forward. The front thigh shell retains the pry recess for a 2 mm hex key.

## Bench check

Hold the thigh and lift the shin to 45° and 90° from straight. Feel for a distinct seat, then watch for drift for 10 seconds. Repeat 20 bends without touching the guard. Check for the key walking out, the guard peeling up, loss of clicks, or whitening at the jaw roots. Check ankle tilt with the guard installed. A loose knee before the guard goes on is expected.

## Design and verification

R1 held a pose but its pilot could swing out. R4 combines a through key, two rows of eight pockets at 45° intervals, four jaw bumps and a full leg. That combination tests the assembled mechanism. It does not isolate the effect of each change. Additional pockets face the bumps during printing. The unloaded model has a 0.399 mm minimum gap in the print orientation. Sampled extrusions in the black A1 slice give about 0.38 mm at the bearing.

The pads intrude 0.78 mm per side. Moving a rigid jaw inward 0.30 mm clears the seated ball at 0°, 45° and 90° and touches between those positions. Sampled bends through 120° clear the guard. The boot clears the guard at ±30° of pitch or roll separately. Click force, spring deflection, pull-out force and wear have not been measured.

The key shaft clears the shin by 0.34 mm and the head clears the guard by 0.27 mm. The open flexible catch comes within 0.17 mm of the outer corner. A 0.30 mm inward shift per tip fits through the nominal channel with 0.26 mm left between tips. The sampled fork slot in the sliced plate stays at least 0.83 mm wide. A rigid pull of 1 mm catches the barbs. These are geometry checks only.

## Rebuild

Keep both solids in captive_knee.stl in their saved relationship. Each is independently closed and bed-supported. All pieces use the saved orientation with no generated supports or brim. The A1 0.4 mm silk PLA estimates at 0.20 mm layers are 24 minutes and 3.02 g for the frame, 46 minutes and 7.11 g for the armor.

```sh
uv run python -m studies.tension.leg_plate Black Frame
uv run python -m studies.tension.leg_plate Teal Shin Trim
uv run python -m studies.tension.leg_view
uv run pytest tests/test_tension_leg.py
```

The preview is generated at `out/Leg-R4/assembly.png` and accompanies the guide in the print bundle.
