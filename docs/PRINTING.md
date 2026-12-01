# Experimental printing and assembly — v0.4.0-rc.1

**EXPERIMENTAL DIGITAL REVIEW. None of the eight renewed front/back pairs has physical validation.** File identity, nominal fit, masking and bounded native-path reviews establish digital evidence only. Snap feel, real film insertion, adhesion, bridge finish, surface quality and material behavior remain unvalidated. Formal prototype and physical-publication gates remain separate.

## Choose the correct files

Download the [current editable 3MF collection](https://github.com/obartra/baroque-instax-frames/releases/download/v0.4.0-rc.1/Floral-Instax-Frames-v0.4.0-rc.1-Editable-3MF.zip), or a design ZIP from the [current catalog](../README.md#choose-a-frame). Each pair has **Front-Editable.3mf and Back-Editable.3mf as separate projects**, not two plates in one project. Always use both from the same current design. Earlier backs and old two-plate projects are not interchangeable without exact evidence.

Open each file **as a project** in Bambu Studio to preserve normal positive parts, coordinates, material assignments and process data. Some editable archives also contain saved native toolpaths. Treat those paths as evidence for the recorded machine and configuration; choose profiles for your own machine and filament and reslice. Never send embedded machine Gcode as a universal print file. Check the release manifest/checksums when identifying a downloaded pair.

## Recorded process

| Item | Reviewed digital setting |
| --- | --- |
| Front printer / nozzle | Bambu P2S / 0.4 mm |
| Material | Gray PLA then Black PLA; separate back Black PLA |
| Front layers | 0.20 mm first layer, then 0.08 mm |
| Front color event | Gray through layer top Z = 0.36 mm; first black layer top Z = 0.44 mm |
| Supports / PETG / prime tower / raft / brim | Off in the reviewed front process |
| Back | Its own exact project settings; Canted Octagon, Portrait Oval and Segmental Arch use 0.10 mm layers |
| Magnets | Three Ø6 × 3 mm discs per frame |
| Photo | Whole 86 × 54 mm Instax Mini sheet; nominal room 86.3 × 54.3 × 1.2 mm |

The earlier **0.68 mm mat / change before layer 8** applies to v0.3.0, not this prerelease. At the recorded current front schedule, gray finishes after three layers (0.20, 0.28, 0.36 mm); black starts at the next layer top, 0.44 mm. If changing the layer schedule, find the actual completed base and first black paths in the preview. Keep the saved per-design process; front infill and back settings differ.

Review every layer around projecting ornament, starts and bridges, closed socket roofs, open socket cavities and split peg slots. A slicer warning may remain alongside a bounded review of the exact paths; do not treat a warning-free slice as physical proof or erase recorded native risks. Inspect the complete front, bottom edges, photo aperture and matching back. The [current catalog](../catalog/current.json) records these settings; exact reports are linked from [the evidence guide](CURRENT-CATALOG.md).

## Intended assembly, pending physical validation

1. Review and experimentally print the matching front and back using the exact selected projects and your printer's profiles. Allow the plate to cool, then flex the plate away; avoid lifting by thin leaves, petals or the inner mat.
2. Dry-check the photo channel, blind sockets and open split pegs without forcing the parts. Stop if the parts bind or thin ornament bends. Do not assume nominal digital clearance proves a working fit.
3. Glue three magnets into the rear pockets using an adhesive suitable for the material. Follow its preparation and curing instructions. Keep adhesive out of the photo room and snap slots.
4. After the adhesive cures, align the matching pegs with their blind front sockets and seat gently. A roof closes each socket below the visible sculpture. Preserve the original snap profile; do not substitute the older failed T/keyhole connection.
5. Keep the entire film sheet uncut. Inspect each current design’s open channel and registered film orientation; do not infer insertion direction from old diagrams. Confirm retention and magnetic holding before display.

The older [illustrated assembly diagrams](assembly/README.md) depict the prior generation. They explain the general sequence and do not establish renewed geometry, fit, color heights or print validation. Current intended-material images and the renewed demonstration show digital geometry, not photographs of a successful print.

## Other slicers and prior STL files

This prerelease distributes editable 3MF projects. Importing only mesh resources can discard assembly poses, per-part materials and process settings. Check the complete assembly and dimensions before using another slicer. No newly verified STL pack is claimed here.

The [v0.3.0 stable release](https://github.com/obartra/baroque-instax-frames/releases/tag/v0.3.0) retains its own STL and two-plate 3MF downloads and [upgrade guide](UPGRADING-v0.3.0.md). Those files, old print times, old backs and 0.68 mm instructions remain specific to that version.

[Report an issue](https://github.com/obartra/baroque-instax-frames/issues/new?template=print-report.md) with design, release, exact front/back filenames, printer, material, settings and clear front/oblique/rear photos. Record preparation, print start and completion separately.
