# Printing and assembly details

Use the [v0.4.0-rc.2 downloads](https://github.com/obartra/baroque-instax-frames/releases/tag/v0.4.0-rc.2): the eight finished fronts with their repaired matching slide-in backs. Keep each pair together. The backs passed scoped digital loading and toolpath checks; physical fit, retention, glue strength and finish still need prototype testing. RC1 is withdrawn; v0.3.0 remains a separate earlier version.

The [five-step illustrated guide](../README.md#print-and-assemble) and the sequence below describe the intended glued assembly. The latest user direction permits back changes to restore loading while keeping the existing visible fronts unchanged; an exact original four-peg back is no longer required for this repair. Acanthus uses two retained positioning forks and permanent glue; the other seven repaired backs have three. Use the exact matching back for each frozen front, and keep film insertion and removal open after permanent assembly. [Dated repair scope](../workflows/frame-factory/EXISTING-FRONTS-BACK-REDESIGN-AUTHORIZATION-2026-12-02.md).

The illustrations show different mat and frame colors; a single filament also works.

## Materials and profile

Keep the supplied settings of each unchanged front project. The repaired back candidates use the exercised P2S 0.4 mm PLA profile: 0.20 mm first and following layers, black filament, 220 °C nozzle / 55 °C textured PEI, 15% gyroid, with supports, prime tower, brim and raft off. These settings apply to RC2, not to earlier v0.3.0 projects.

| Item | Supplied project setting or requirement |
| --- | --- |
| 3MF printer profile | Supplied Bambu P2S, 0.4 mm nozzle settings |
| Build surface | Textured PEI |
| Filament | Your chosen filament; supplied profiles use PLA |
| Supplied 3MF layer heights | Front: 0.08 mm; first layer 0.20 mm. Keep each back project’s supplied layer settings. |
| Mat and ornament | Assign the same filament, or optional separate colors |
| Front project | Preserve every supplied front part and pose; prints as one front, mat then ornament |
| Back project | Matching back; choose its material separately |
| Supports / prime tower | Disabled in the supplied profile |
| Magnets | Three round magnets, 6 mm diameter × 3 mm thick |
| Adhesive | Suitable for both your printed material and magnets; follow its preparation and curing instructions |

Open the `.3mf` **as a project** in Bambu Studio so its parts and color assignments are retained. For another printer, choose the appropriate machine and review the resulting slice and clearances. Set a profile for your filament. For a single-color front, assign the mat and ornament to the same filament before slicing. Separate colors require a filament change; check the resulting purge requirements.

The current front mat/base is **0.36 mm high**: a 0.20 mm first layer plus two 0.08 mm layers (three total). With separate colors, the front then changes to the ornament filament. With one filament, that color change is unnecessary. The front is one fused piece, with no separate mat to glue or assemble.

### Changing colors

- **Multicolor setup:** assign a filament to each region. Check the first ornament layer in the preview.
- **Manual filament swap:** with a **0.20 mm first layer and 0.08 mm subsequent layers**, finish the mat through **layer 3, Z = 0.36 mm**, then pause/change **before layer 4, Z = 0.44 mm**. Use your printer’s supported pause or filament-change feature and confirm placement in the sliced preview.
- **Single color:** assign both regions the same filament; no change is needed.

If you change layer heights or use adaptive layers, locate the first ornament toolpath in the preview and put the change immediately before it. The separately printed back uses one chosen filament.

## 1. Print the matching pair

Print the front and its matching RC2 back as separate jobs. Open each 3MF as a project, select your actual printer and filament, and slice before sending. Four front files retain embedded P2S slices; the other four are editable projects without embedded Gcode. The back uses 0.20 mm layers, while the detailed front uses 0.08 mm after its 0.20 mm first layer.

Let the plate cool, then flex the plate away from the frame. Avoid lifting the print by pulling on the inner mat.

## 2. Glue the magnets

On the rear of the back piece, apply a small amount of suitable adhesive in each magnet pocket. Seat all three exposed magnet faces evenly at the rear plane, following your adhesive's instructions. Keep adhesive out of the photo channel, springs and snaps.

Let the adhesive cure fully **before assembly or inserting film**. Keep loose magnets away from children and pets. Do not use a part with an unsecured magnet.

## 3. Locate and glue together while empty

Put the ornamental front face down on a soft cloth, with its socket side facing upward. Dry-fit the matching back with its retained positioning forks toward their matching sockets. Acanthus has **two positioning forks**; all other repair candidates have **three**. Align them before applying gentle pressure near each joint. Support the nearby rail rather than pressing on a flower or leaf. Do not add or drill a fourth socket.

The photograph goes in **after** the front and back are joined. There are three guide sides and compliant edge fingers to locate the sheet inside the assembled channel.

This is a permanent glued assembly; the forks locate the parts and are not a substitute for the glue bond, especially on Acanthus. During the empty dry-fit, identify the front/back lands that actually touch. Apply suitable adhesive sparingly to those mating lands and the retained fork/socket joints, using the exact installed pose in the current pair packet. Do not bridge the entry mouth or put adhesive into the photo channel, spring fingers, fork slots or magnet pockets. Let it cure fully while empty before loading film. Dry-fit contact and digital clearance checks do not establish adhesive strength, insertion force or physical fit.

## 4. Slide in the whole photo

The frame holds a complete **86 × 54 mm Instax Mini sheet**; its nominal image is 62 × 46 mm. Keep the instant film whole and do not force it.

Inspect the exact pair's open channel and registered film orientation. With the frame upright and viewed from the front, the repaired entry directions are:

| Design | Photo entry/removal | Retained positioning forks |
| --- | --- | ---: |
| Acanthus Gallery | Left edge | 2 |
| Landscape Oval | Left edge | 3 |
| Floral Corners | Left edge | 3 |
| Canted Octagon | Right edge | 3 |
| Botanical Garland | Left edge | 3 |
| Cushion Cartouche | Left edge | 3 |
| Segmental Arch | Bottom edge | 3 |
| Portrait Oval | Bottom edge | 3 |

The source controls test the continuous film sweep and sampled insertion positions, preserving the intended seated spring contacts and keeping the entry clear beyond them. Current native pair checks must also confirm the printed route; a seated photo-room check or an exported slice alone is insufficient. These digital controls do not establish physical insertion force or glue performance.

For Segmental Arch, orient the wide white film margin at the top: it enters first through the bottom channel. The other designs retain the image orientation shown in their photo-fit view.

Slide gently until the sheet reaches the firm stop. If it binds before reaching the stop, remove it and inspect the channel, adhesive and print quality. The paper border should sit behind the surround. Shaped openings deliberately mask parts of the image; their visible area is recorded in each design's geometry report.

These projects are for Instax Mini, not Polaroid Go, full-size Polaroid, Instax Square or Instax Wide film.

## 5. Place and change

Place the magnet side against a magnet-attracting surface, such as a fridge, locker or display board. To change the picture, gently slide it out through the same entry side.

## Illustration sources

[Editable diagrams and source records](assembly/README.md) · [Geometry records](../catalog/current.json) · [Build instructions](CURRENT-CATALOG.md#rebuild)

## Upgrading an existing frame

Use the versioned RC2 pair for each design. Older backs and the withdrawn RC1 backs are not interchangeable with these repaired backs. Do not force apart a glued frame. Prior v0.3.0 files and their upgrade guide remain available separately.

## Other Bambu printers

The release includes optional front/back process presets for P1S, P1P, X1 Carbon, A1 and A1 mini. Select the correct 0.4 mm machine profile first, import its process preset, choose PLA and re-slice. The adapters inherit the installed Bambu machine's own startup and tool-change behavior; they contain no P2S machine Gcode. They are starting profiles, not target-printer or physical validation. Verify bed placement, the gray-to-black transition and the photo channel in the preview.
