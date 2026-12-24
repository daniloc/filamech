# Customizer usability review

The main problem was losing track of the edit target. A user could pick the left cannon, see handles on both arms, find the default orange ring swatch, and export the whole forearm under “Selected part.” Each control made sense on its own. Together they suggested that the wrong part was selected.

This is a walkthrough of the live editor and its source, including desktop and simulated phone layouts. Findings describe observed behavior and likely sources of confusion. No participant testing was performed.

## Findings and changes

| Priority | Observed friction | Change in the local editor |
| --- | --- | --- |
| High | Select, Pose and Skeleton shared a single control. Two buttons could be active together. | Select part and Pose now share the mode control. Skeleton has a separate switch. Text in the inspector explains hidden armor or unavailable handles. |
| High | A chosen panel had no persistent marker unless the user zoomed. The cannon was excluded even then. | A contrasting contour follows the selected surface without changing its material. Focus controls the camera. Pose mode, MCP views and exports stay clean. |
| High | Numeric fields hid useful travel ranges. Changes waited for a separate preview button, so leaving the form could lose work. | Section controls expose bounded sliders, live units, endpoints, keyboard adjustment and reset. A released slider requests a preview and fit check. Subsequent local edits accumulate while the worker is busy. Save and download wait for the accepted result. |
| High | At 1280 × 720, the export area overlapped the style picker. At 375 × 667, the initial view only exposed the first row of part buttons. | One compact picker keeps the active part, side and Focus together. The download controls move to the end of the panel on phones and short screens. Selecting another part on the robot brings its controls into view. |
| Medium | The other gauntlet showed handles even when a single side was selected. The wrench had no matching cap selector. | Selecting one side limits the grips to that arm. Either cap can be selected. The inspector distinguishes the ring base color from cap and plug colors and identifies whole-gauntlet export. |
| Medium | The capsule showed an ineffective stroke control. Symbol changes could immediately violate the width, offset or stroke limits. Rear shin overrides depended on clearing number fields. | Capsule hides stroke. Switching to a symbol fits its dimensions to the opening. Rear sliders begin linked to the front and have individual Match front actions. Rear selection shows the back of the assembly. |

## Checks and remaining tradeoffs

- The saved robot retained its 23.8 mm face width, 6% roundness and 266-pose fit result. On an isolated copy, changing face width to 22.4 mm and roundness to 23% during a check preserved both edits after navigating away and back.
- The direct manipulation check covered the helmet, visor, paired shins, rear panels, cannon and wrench. The phone check covered access to part selection and scrolling at 375 × 667. Real touch hardware and a screen reader remain untested.
- Slider limits cover the generator's declared dimensions, minimum section spacing, the forearm core and visor relationships. The complete solid, overhang and motion checks still run after release. A rejected edit restores the last accepted design.
- The compact picker trades visible discovery of every part for more workspace. The next usability test should ask a new user to locate an obscured back panel, change only one wrist and export the intended pieces without coaching. Observe whether they find the part selector, side controls and download options on a short screen.
