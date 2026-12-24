# Maintenance casing study

This is a visual study on the existing skeleton. It uses the production shell cutters to show the joints and mating surfaces. The R1 test plate below covers one mix. Other combinations remain visual studies.

From the repository root, with the project environment installed and clang++ on the path, run

```sh
uv run python -m studies.maintenance.detail
uv run armature view --port 8793
```

Open [the study](http://localhost:8793/out/armory/Maintenance-study/). The generator creates four detail variants at each of two corner widths. It checks the count and positive volume of the individual solids and writes the comparison images and posed mesh data to the output folder. The live mixer uses Three.js from the same CDN as Armory. Choices last until you refresh the page.

The bevel width is the setback along each adjacent face in design units. The two widths use equal setbacks on both faces for a 45° cut. For the broad version, the helmet also uses a shorter lens to leave a flat rim. Cuts shrink in the plane of the panel and the socket channels continue across the diagonal face. The shoulders use shallower detail over the joint cavity.

Each selection includes the corresponding rear relief. The service pack, exhaust fan and power connectors are decorative recesses. Choose [Rear](http://localhost:8793/out/armory/Maintenance-study/#rear) to compare them. In Mix parts, Turn around keeps the same framing and zoom. The helmet details sit above the neck jaws, and the shoulders use reduced cut depths over the cup.

## First test plate

The archived R1 recipe captures the broad service hatch mix with a left tool shoulder, right cooling shoulder, left cooling cuff and right service cuff. It wrote the 20 labeled or keyed parts and insertion report under `out/armory/Maintenance-R1/` and the sliced project under `out/plates/Maintenance-R1-0.24.3mf`. It uses a 0.20 mm first layer and 0.24 mm subsequent layers on the A1 with a 0.4 mm nozzle, textured PEI and PLA.

The plate has deeper 2+1 torso plugs, more clearance over the front ribs, extra breakaway feet at the front supports, hip clearance based on these thighs, and room for the ankle jaws to spread. Remove the modeled webs and tabs before assembly. Fit the back first.

On this recipe the highest tested layer height that preserved a blank layer between support teeth in the sampled toolpaths was 0.25 mm. The 0.26, 0.27 and 0.28 mm slices all closed the gap under the back plug. Changes to first layer height, orientation or the support shape can change that result. Confirm release and retention in plastic.

## R2 ankle bell

The archived R2 trial uses the same boot and pegs, with the A1 0.4 mm PLA profile, 0.24 mm layers, Arachne and an 80% minimum bead width.

The R1 chamfer cuts into the ankle cavity. Changing wall generators alone leaves the opening. The new sides flare outward by 0.97 mm each below the service hatches and retain their width through the hem. Cutting the boot arch through both faces after forming the overlap keeps the lip clear of the rear shell.

For a physical check, look along both edges of each overlap for a continuous wall to the hem. Fit the rear panel first. Tilt the foot forward, back and sideways, and check both legs together in a straight stance. Inspect the knee edges separately. Their shape is unchanged.

## R3 knee contact

The X1C R2 attempt failed with the brims still stuck. The shins print knee down. The diagonal end bevels left only a few small patches joining the second layer to the first. R3 carries the octagonal cross section to the bed, broadens the two rear feet, and keeps the R2 ankle bell. The shared shin cutter clears the knee sweep after adding the rear material.

With Bambu Studio installed, run `uv run python -m studies.maintenance.ankle` for the four panels or `uv run python -m studies.maintenance.plate` for the 20-piece kit. These write new A1 projects under `out/plates/Maintenance-R3-Ankles.3mf` and `out/plates/Maintenance-R3-0.24.3mf`. Both use Arachne. The R1 and R2 files remain historical controls.

For the physical trial, check that both rear feet stay attached to the brim through the whole print. Peel the brim and check that the knee can still flex and twist before repeating the ankle checks above.

## R4 leg release

The fronts have recessed seats for a 2 mm hex key. The rear panels and the plugs keep their previous geometry. The test uses the R3 knee and ankle outlines. Keep the R3 plate files as controls.

Run `uv run python -m studies.maintenance.ankle --fronts` to make just the four replacement fronts. The default ankle command and full plate now write R4 files. Follow [Removing leg armor](../../docs/SYSTEM.md#removing-leg-armor) and check whether the front can be started without whitening the edge. Then check that the rear plug can be pushed free, and compare grip after refitting.
