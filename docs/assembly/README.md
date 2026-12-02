# Illustrated assembly guide

The five steps use the original three-sheet layout. The SVGs keep editable text, arrows and schematic details; their frame views are rendered from the actual current meshes. The PNG previews appear in the main README. Illustration colors are examples.

| Steps | SVG | PNG |
| --- | --- | --- |
| 1–2: print the matching pieces and glue magnets | [Print and prepare](01-print.svg) | [Preview](01-print-and-magnets-v3.png) |
| 3–4: glue the empty frame and slide in the photo | [Assemble and load](02-assemble.svg) | [Preview](02-snap-and-load-v3.png) |
| 5: place on a magnet-attracting surface | [Display](03-load-and-display.svg) | [Preview](03-magnetic-display-v3.png) |

The landscape example is the retained Floral Corners front with its repaired back; the portrait example is the retained Segmental Arch. These views preserve the actual carving and registered photo position. Exploded connector sections and tools remain schematic. The illustrated photos are drawn placeholders.

Seat and glue the empty matching pieces, keeping adhesive out of the photo channel, spring slots and magnet pockets. Let it cure, then slide the whole film in and out without removing the back. Acanthus has two positioning forks; the other backs have three. Landscape entry is from the left except Canted Octagon, which loads from the right; portrait entry is from below. Directions are viewed from the front. Segmental keeps its wide caption border above the image. Follow each design's photo-fit view.

The last sheet uses the actual Floral Corners footprint against a representative 600 × 1700 mm fridge. Its separate detail is enlarged and labeled. The mat/base is 0.36 mm at the supplied front settings. The rendered gold/white colors do not change the saved gray-to-black print sequence.

Rebuild with the existing CAD Python environment and `rsvg-convert`:

```sh
PYTHONPATH=source:.runtime python publishing/v0.4.0-rc.2/refresh_site_media.py assembly
```

[Current view sources and hashes](sources.json) · [Printing and assembly details](../PRINTING.md). Physical fit and finish checks remain pending.
