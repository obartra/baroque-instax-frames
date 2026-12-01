# Film seating and coplanar depth regression

Recorded 25 November 2026. This supplements the renewal workflow; it does not alter the working 86.3 × 54.3 × 1.2 mm room or approve a new holder.

The compact r08 front with the actual v15 back has a reproducible masking counterexample. A zero-thickness sheet exactly on the tray floor returned zero visible white-border pixels. Moving that same sheet and its image 0.001 mm above the floor exposed approximately 47.51 mm² in the bottom 20° view and 13.58 mm² in the left 35° view. At 0.01 mm above floor, the corresponding areas were 47.51 and 13.25 mm². These are finite 850 px projected areas, not physical measurement of an actual photograph. The original artifacts and delivered native slice remain unchanged.

Evidence: `studies/compact-film-seating-coplanar-regression-2026-11-25/COPLANAR-REGRESSION.json` binds the exact v14/v15/r08 meshes. `R08-EPSILON-FLOOR-COUNTEREXAMPLE.png` shows the actual geometry with exposed white border marked magenta.

## What failed in the earlier check

The prior predicate required the sheet's camera depth to exceed every body surface by 1e-5 mm. A sheet coplanar with the opaque back floor loses that comparison, so the tray can numerically hide its front surface. Equality is not proof that an opaque photo face is physically concealed. The epsilon is a numerical test, not a printer tolerance or a measured film thickness.

For every future mask/holder study:

- Keep the sheet and its image on the same translated seating plane. Identify the actual white border separately from the image; do not accidentally cover the test image with a fixed ceiling-plane image.
- Include floor + 0.001 mm and floor + 0.01 mm controls as well as the nominal floor/ceiling tests. Retain the real back in the scene; its walls and guard remain legitimate occluders. Do not let a coincident tray floor erase the film face.
- Test actual reachable back poses and film XY play, including a justified axial seating range. A nominal one-plane render or a free-plane floor render alone does not establish all seated states.
- State which ranges are geometrically possible, which a retaining mechanism constrains, and which are verified physically. A proposed spring's prescribed compressed mesh is not a solved contact/force model.
- Preserve counterexamples and hash bindings. Reopen masking review when a prior test has a blind spot; do not silently relabel old results or rewrite delivered approval evidence.

## Room versus actual sheet

The pilot has a rigid floor, tray walls, left guard and sliding-head detents. Those detents retain the back; they do not preload the photo toward the front. V15 trims walls and adds no photo spring. A 1.16 mm legacy test envelope in a 1.2 mm room would leave 0.04 mm nominal axial play before back motion; it is a fit probe, not a measurement of the user's actual film. A thinner sheet can occupy a deeper image plane. The conservative thin-sheet counterexample does not by itself prove leakage from the user's real seated photo.

A proposed back-owned preload insert may retain the full nominal room while yielding below the tray floor. It must be reviewed as a new mechanism. Test the physical thickness range, force, root retention, contact location, photo bending/scratching, creep and repeated loading before treating photo-to-mask contact as established. Keep the original rigid back as the baseline.

Current local trial: `studies/back-owned-preload-insert-coupon-r01-2026-11-25`. It contains a side-printed leaf, capture fixture and rear keeper, actual prescribed contact states, an illustration and a supports-OFF native P2S PLA coupon. It has not been printed or physically accepted. The proposed contact pads belong beneath the film's opaque white border, with the carving, picture window and working room unchanged.
