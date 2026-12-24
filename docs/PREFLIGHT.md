# Preflight for armor shells

Run from the project root. All distances are printed millimetres. Omit the recipe for stock Envelope. A saved Armory `design.json` rebuilds the shapes using the current generator. To reproduce an older print exactly, keep its STLs and the source revision as well.

```sh
uv run armature preflight
uv run armature preflight design.json --site shin --step 0.125
uv run armature preflight design.json --offset 0 --tolerance 0
uv run armature preflight design.json --step 0.125 --offset 0.05 --tolerance 0.05 --json
```

The torso has two front plugs and one rear plug, each reaching 5.9 mm into its own port, as on the Gem R3 print.

## Read a row

1. **Gap** measures the least separation on a centered path. The reference is a stationary bone, its rib region, or an installed rear plate. A rib-region row isolates the pocket from the pegs. Two warnings can identify the same restriction.
2. **Shifted** includes four additional paths, displaced by `--offset` in either direction along each axis perpendicular to insertion. Each pass keeps a constant offset. Both gap columns stop at zero on contact.
3. **Margin** subtracts `--tolerance` from Shifted. This is a combined surface error budget. If a cavity wall moves inward by 0.03 and its mate grows by 0.02, use 0.05. A negative value measures the budget shortfall. It does not measure penetration depth.
4. **To seat** is the distance left to travel at the smallest gap, or at the peak centered collision. Sampling starts at the seat and moves outward. Equal minima favor the sample closest to the seat on the first path to attain that minimum.

**COLLISION** means positive hard overlap on a centered path and exits with code 1. **RISK** means a path touched or exhausted the margin. **CLEAR** means all sampled paths retained clearance. Risks are advisory and return 0 unless a centered collision was also found. Invalid inputs return 2.

The defaults of 0.10 offset, 0.10 combined tolerance and 0.50 step are a stress scenario. They are not measured printer errors. The standard peg core has about 0.14 clearance per side, so this scenario deliberately uses up that margin. Start with zero error, then increase one variable at a time. Reduce the step to investigate a snag. Discrete samples can miss narrow features between steps.

## What moves

- Chest, back, hip, shoulder, thigh and lower leg shells slide along the local Z axis. The back goes on first. Front shells also travel past the seated rear shell. Both halves of each selected pair are checked.
- Gauntlets slide from the wrist along Y with the hand removed. Assumed assembly starts on a bare host bone. Identical left and right settings share one calculation. Asymmetric settings run separately in the canonical left frame.
- Intended crush ribs are excluded from rigid clearance against bones. Peg cores and split slots remain. The JSON report includes the centered seated contact count, overlap volume in mm³ and widest contact patch along X. If the widest patch is within the allowance, check for a loose fit. These measurements describe geometry only.
- The JSON `shift_mm` vector is in the local armor frame. `overlap_mm3` is the largest sampled centered hard overlap. `samples` counts path positions for one moving and fixed pair.

The harness skips trim, labels, temporary supports, helmets, boots and hands. It does not simulate tilted insertion, simultaneous placement, print warping, elasticity, friction, breakage or retention force. Use the existing pose tests for articulation and try the fit in plastic.

## Gem R3 example

Using the same outlines as the R2 recipe and the 2+1 torso, the centered front pocket clears the ribs by 0.083 and the back by 0.352. With a 0.05 lateral offset and a 0.05 combined manufacturing allowance, the front pocket has a margin of −0.015 and the back +0.255. Check the fit of the front by itself if assembly binds. If it fits alone, check alignment with the installed rear shell. The original printed back measured only 0.023 at the same ribs in its archived mesh.
