# Current eight-frame catalog

**v0.4.0-rc.2** pairs the eight existing ornamental fronts with repaired matching backs. The visible fronts are unchanged. Photographs slide in and out after the back is permanently glued to the front; no disassembly is required. RC1 backs are withdrawn and must not be substituted.

The [versioned release](https://github.com/obartra/baroque-instax-frames/releases/tag/v0.4.0-rc.2), [package guide](../publishing/v0.4.0-rc.2/README.md) and [exact manifest](../publishing/v0.4.0-rc.2/release-manifest.json) identify the current files. This is a digital prerelease: scoped digital loading, native-back and changed-region film-masking checks are recorded; physical fit, insertion force, spring response, glue strength and finish still need prototype acceptance. It is not physical or whole-pair production certification.

## Matching pairs

Each design archive contains its exact `Front-Editable.3mf` and `Back-Editable.3mf`. Keep these pairs together. Entry directions below are viewed from the **front** of the assembled frame.

| Design | Preserved front | Photo entry | Back estimate / PLA |
| --- | --- | --- | --- |
| Acanthus Gallery | R46 | left | 26m 30s / 5.31 g |
| Landscape Oval | R46 | left | 26m 21s / 4.92 g |
| Floral Corners | R44 | left | 26m 51s / 5.45 g |
| Canted Octagon | existing six-positive front | right | 22m 51s / 3.18 g |
| Segmental Arch | existing N3 front | bottom | 22m / 3.47 g |
| Botanical Garland | existing five-positive front | left | 27m 6s / 5.58 g |
| Cushion Cartouche | R64 | left | 27m 16s / 5.64 g |
| Portrait Oval | existing R06 ten-positive front | bottom | 26m 43s / 5.36 g |

The [frozen-front record](../quality/existing-eight-back-repair-2026-12-02/ALL-EIGHT-ACCESSIBLE-FRONT-PROJECTS.json) and [repaired-pair handoff](../deliverables/slide-in-back-repair-2026-12-02/BACK-REPAIR-HANDOFF.json) bind exact identities and evidence. Display renders use gold frames and white mats; the supplied print projects retain their gray/black mapping.

## Printing and assembly

The saved projects target **Bambu Lab P2S, 0.4 mm nozzle, PLA and textured PEI**. Fronts use a 0.20 mm first layer and 0.08 mm detail layers; backs use 0.20 mm layers. Supports, prime tower, raft and brim are off. Fronts print gray from the bed through the completed base/mat, then change once to black; backs print black. Remap filament slots to the loaded spools and re-slice before printing. See [print profiles and other-printer adapters](../publishing/PRINT-PROFILES.md).

A front project may retain embedded P2S toolpaths; others are editable-only. Neither opening a project nor a packaging integrity check is a new slice or a print start. Do not send P2S toolpaths to another printer. Other-printer adapters are unsliced configuration starting points, not printer-specific qualified jobs.

The working room remains 86.3 × 54.3 × 1.2 mm, rotated for portrait layouts, for an uncut nominal 86 × 54 mm Instax Mini sheet. Shaped apertures and overlapping ornament mask some image area. Use the [registered photo positions](../publishing/v0.4.0-rc.2/PHOTO-REGISTRATION.json); a generic centered image or common offset sign is incorrect for Segmental Arch. Botanical's fully seated registration is 0.10 mm right of the earlier test model.

Glue three Ø6 × 3 mm magnets into the rear pockets. Dry-fit the matching parts and photograph before permanent gluing. Acanthus uses two locating snaps plus glue; the other seven retain three snaps. Keep glue out of the loading channel, spring and snap slots, and magnet pockets. Let adhesive cure before loading the photo. The magnets can attach to any suitable magnet-attracting surface.

## Review scope and provenance

All eight repaired backs have independent bounded source/native reviews and recorded changed-region film-border checks. Those checks do not requalify the unchanged fronts, every optical angle, physical print quality or the entire assembly. Short edge-lead and bridge-finish risks remain disclosed in individual handoffs. The [quality gates](FRAME-QUALITY-GATES.md) distinguish digital, prototype and physical acceptance.

These are modern French rocaille-inspired compositions, using floral groups, folded acanthus, C/S scrolls, shells and carved mouldings. They are not replicas of eight identified antiques. Their miniature photo format, mat, polymer construction and magnetic assembly are modern adaptations. See [provenance](../PROVENANCE.txt), [license scope](../LICENSING.md) and the [changelog](../CHANGELOG.md).

The [pre-RC2 catalog and development notes](CATALOG-HISTORY-BEFORE-RC2-2026-12-03.md) preserve superseded original-back conversion branches and earlier release states. They are history, not current build or download instructions. The reusable [factory workflow](FRAME-FACTORY-QUICKSTART.md) remains separate from the versioned release.

## Rebuild and verify

```sh
python3 publishing/v0.4.0-rc.2/export_release.py --verify-sources
```

This checks exact current source hashes, archive structure and saved P2S settings. It does not regenerate geometry, re-slice, upload or start a print. See the [packaging guide](../publishing/v0.4.0-rc.2/README.md) for streamed exports and storage limits.
