# Eight floral Instax Mini frames

Eight ornamental frames with matching slide-in backs. Glue the empty front and back together, then slide photographs in and out through the loading edge without disassembling the frame.

[Download the collection](https://github.com/obartra/baroque-instax-frames/releases/tag/v0.4.0-rc.2) · [Printing and assembly](PRINTING.md) · [Printer profiles](../publishing/PRINT-PROFILES.md)

## Matching pairs

Each design archive contains `Front-Editable.3mf` and its matching `Back-Editable.3mf`. Keep the pair together. Entry directions are viewed from the **front** of the assembled frame.

| Design | Format | Photo entry | Back estimate / PLA |
| --- | --- | --- | --- |
| Acanthus Gallery | Landscape | left | 26m 30s / 5.31 g |
| Landscape Oval | Landscape | left | 26m 21s / 4.92 g |
| Floral Corners | Landscape | left | 26m 51s / 5.45 g |
| Canted Octagon | Landscape | right | 22m 51s / 3.18 g |
| Segmental Arch | Portrait | bottom | 22m / 3.47 g |
| Botanical Garland | Landscape | left | 27m 6s / 5.58 g |
| Cushion Cartouche | Landscape | left | 27m 16s / 5.64 g |
| Portrait Oval | Portrait | bottom | 26m 43s / 5.36 g |

Display renders use gold frames and white mats. The supplied projects use gray for the front base/mat, then black for the ornament, and black for the separately printed back. Choose your colors and remap the filament slots before slicing.

## Printing and assembly

The saved projects target **Bambu Lab P2S, 0.4 mm nozzle, PLA and textured PEI**. Fronts use a 0.20 mm first layer and 0.08 mm detail layers; backs use 0.20 mm layers. Supports, prime tower, raft and brim are off. With separate colors, finish the mat through layer 3 at 0.36 mm, then change before layer 4 at 0.44 mm.

Open each 3MF **as a project**, retain all parts and orientations, select your actual printer and filament, and re-slice. Do not send P2S toolpaths to another printer. The [other-printer process presets](../publishing/PRINT-PROFILES.md) are configuration starting points that require a slice for the chosen machine.

The photo room is 86.3 × 54.3 × 1.2 mm, rotated for portrait layouts, for an uncut nominal 86 × 54 mm Instax Mini sheet. Shaped apertures and overflowing petals mask some image area. Check each frame's photo-fit view and loading edge before choosing and inserting a photograph.

Glue three Ø6 × 3 mm magnets into the rear pockets. Dry-fit the matching pieces while empty, then glue their mating surfaces. Acanthus uses two locating snaps plus glue; the other seven use three. Keep adhesive out of the loading channel, spring and snap slots. Let it cure before loading the photo. See the [illustrated guide](../README.md#print-and-assemble).

<a id="historical-basis"></a>

## Design and provenance

These are modern French rocaille-inspired compositions, using floral groups, folded acanthus, C/S scrolls, shells and carved mouldings. They are not replicas of eight identified antiques. Their miniature photo format, mat, polymer construction and magnetic assembly are modern adaptations. See [provenance](../PROVENANCE.txt) and [license scope](../LICENSING.md).

<a id="rebuild"></a>

## Rebuild and verify

The [build guide](BUILDING.md) describes the source, rendering and packaging entry points. Exact file identities are recorded in the [manifest](../publishing/v0.4.0-rc.2/release-manifest.json) and [matching-pair handoff](../deliverables/slide-in-back-repair-2026-12-02/BACK-REPAIR-HANDOFF.json).

```sh
python3 publishing/v0.4.0-rc.2/export_release.py --verify-sources
```

This checks source hashes, archive structure and saved P2S settings without changing geometry or starting a print. Engineering records describe digital checks; they do not establish physical fit or adhesive strength. The [factory workflow](FRAME-FACTORY-QUICKSTART.md) covers developing additional designs.
