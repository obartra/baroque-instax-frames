# Concealed rear contact before adding extensive supports

For each new sculptural master, measure the actual lowest rear surface in the
intended print pose. A front can require blanket supports simply because its
rear floats above the bed, even when most of that rear is nearly planar. Do not
infer support necessity or rear shape from a beauty render.

The compact pilot's native toolpaths showed 98.25% of direct support material
below Z1.40 mm. At PETG contact locations, the carving's lowest rear surface had
a volume-weighted median native Z of 0.944 mm. The support map is in
`studies/compact-hidden-rear-support-map-2026-11-24`. These numbers belong to that
exact artifact and do not transfer to other frames.

Try additive fill beneath concealed rear regions before changing the sculpture.
Keep source pose, source triangles, mat height, film room, matching back and
locking clearances fixed. Do not extrude a rectangle, convex hull or entire
silhouette: that can close piercings, wall off petal returns and expose a plain
band. A flat functional rear does not require flattening the visible front.

Before generating fill, declare the reserved photo/assembly volumes and the
source-visibility comparison. Screen columns using actual rear triangle depth
and every prescribed front/oblique camera; screening is only a candidate
selection method. Then render the completed fill triangles against the frozen
body/source at matching camera, extent and resolution. Reject visible source
coverage, silhouette expansion or added mass. Show the intentionally changed
rear separately, and inspect all inner and outer edges. Preserve real undercuts
where the fill would be visible. Finite camera agreement is not proof for every
view or physical manufacturing accuracy.

Use double precision for boolean operations. Snap raster-cell edges before
polygon union. Otherwise nominally shared edges can become separate columns;
inward erosion then produces thousands of nozzle-width dots. Reject those
despite passing visual occlusion. Remove small isolated contacts and inspect
actual first-layer paths and narrow necks. A boolean-connected model does not
establish that its first layer prints as a sound base.

Subtract exact mechanical cutters and check final fit plus the insertion/slide
sweep. Coplanar floating-point residue must be distinguished from true geometric
penetration using plane bounds and actual intersection topology. Do not hide a
collision by widening a clearance or an appearance tolerance.

Re-slice with the same resolved native profile, then compare direct Support,
Support transition and Support interface paths separately from purge/tower
material. Report added model material, total time and swaps as well as support
savings. A smaller contact area does not imply the same percentage reduction in
support trees. Test a separate supports-off slice if useful, but inspect islands,
bridge anchors, keyhole roofs and petal undersides; a completed slice alone does
not establish support-free feasibility. Keep necessary removable interfaces if
their alternative damages the carving or fit.

## Compact pilot trial outcome

Both additive fill trials were rejected, with the original front retained:

| Same no-tower process | Direct supports | Total estimate | Total filament |
|---|---:|---:|---:|
| Unchanged front | 5.525 g | 7h35m16s | 61.562 g |
| Broad fill r01 | 2.653 g | 7h28m23s | 60.517 g |
| Recessed fill r02 | 4.197 g | 7h38m41s | 61.313 g |

All kept 29 material changes. Broad fill reduced direct supports by 52%, but
added a lip in shallow views and saved only 6m53s overall. More recessed fill
still showed a lip in held-out shallow directions and added 3m25s to the total.
The supports-off r01 had actual detached commanded deposits and a floating
cantilever warning. Keyhole roof bridges and high sculptural folds remained.

The original 13 fitted cameras, and then 18 fitted cameras, could pass while
held-out equivalent views exposed the same class of defect. Use a declared
shallow azimuth envelope and independent held-out cameras; do not call a fixed
set of matching projections universally concealed. A smaller support mass also
does not mean the whole print improves: count added model material, all swaps
and total time. Do not keep iterating this fill method just to pass its cameras.

Reports: `studies/compact-hidden-rear-fill-r01-2026-11-24` and
`studies/compact-hidden-rear-fill-r02-2026-11-24/FINAL-DISPOSITION.json`.
The canceled PETG trial, no-tower process, rear fills and supports-off variant
have separate states. None authorizes a restart, physical acceptance or
publication. A future master should consider its rear datum and mat assembly
together before conversion; this result does not establish support-free geometry.

## Automatic organic-tree routing and contact recovery

The user's later direction permits backing some decorative gaps and rejects a
44-bed-group result. The 24 November routing study is in
`studies/compact-tree-root-reduction-2026-11-24`; its connected-back revision is
`studies/compact-connected-rear-web-r04-2026-11-24`. These are local development
artifacts, not physical validation or permission to print.

Use Bambu's native `tree(auto)` / `tree_organic` generator to place and merge
branches automatically. Do not draw a separate post beneath every overhang.
Local nonprinting `support_enforcer` volumes constrain protected contact areas;
they are not added frame geometry. Generate, slice and measure controlled
variants in code. Preserve the native override metadata, current material/heat
settings and one gray-to-black model change. Changing support routing does not
justify changing temperatures or the sculptural master.

Count actual first-layer support footprints separately from support networks
connected through later layers. `tools/analyze_support_networks.py` uses native
line widths and adjacent-layer footprint overlap. Its non-bed-origin groups are
not automatically trees resting on the frame: they can include tiny interface
patches, detached deposits or uncertain nominal connections. Classify their
roles, height, volume and preceding actual model/support underlay. Fewer bed
roots achieved by relocating a forest onto the carving is not success.

Compare the actual current model's underlay at every interface height, including
locking roofs and small outer curls. A baseline-interface similarity map alone
is insufficient: a new rear connection can correctly replace an old support,
and some old contact margins can be redundant. Diagnostic distance flags are
not calibrated bridge limits or automatic vetoes. Inspect remaining runs, their
anchors and exact solid sections before deciding; physical sag, bonding and
removal still require a print. Keep unresolved findings explicit.

In this pilot, the first organic layout had nine bed footprints but changed
critical roof contacts. Smaller tips restored most roof coverage; however, a
rear-web top cap at native Z1.60 left dozens of tiny contact patches between the
web and carving. R04 raises only existing opaque interior backing toward the
carving, fading back to the previous cap near its edge. It adds about29.74mm³,
retains the old XY footprint and exact mechanical cuts, and does not edit the
source carving. Independent actual-mesh comparisons found no new silhouette
or source burial in the inspected views, but localized underside thickening is
visible and the earlier gap-backing tradeoff remains subject to user review.

The r04 organic candidate with local enforcers has ten actual bed footprints,
versus66 in the slim-tree r03 comparison. Its native estimate is6h41m19s,
57.068g total and0.31382g direct support, with27 material changes. This retains
over80% support-material reduction against the original5.525g no-web slice,
but does not establish print readiness. All current geometry, manufacturing and
physical holds must be reconciled separately. Preserve the original, best
current native project and failed physical slice; rejected intermediate toolpath
files can be regenerated from retained inputs and hash-bound reports.

## User direction — 25 November 2026: solid ground, supports off

The user explicitly requested removing all supports and extending the existing
frame background down to the build bed, confirmed for both the compact frame
and all new collection frames. Develop this as a separate variant. This supersedes
the earlier default to PETG contact interfaces for this branch; it does not erase
the failed trials or their diagnosis. Preserve volumetric upper flowers, legible
sight moulding, the main picture aperture, working photo room and matching back.
A deliberate functional solid rear/vertical ground is now requested; do not reject
it merely for having a flat rear. Avoid material outside the existing carved XY
outline or a new ornamental apron. Show the actual front and low/side/rear cost.

Disable supports in the native profile, re-slice, verify zero support and PETG
paths, and inspect first-layer islands, every-layer attachment, bridge anchors,
petal returns and mechanical roofs. Extending a rear footprint does not prove all
remaining overhangs are supported. A completed slice is not a physical pass.
Initial compact variant: `studies/compact-solid-ground-r05-supports-off-2026-11-25`.
Original sources and failed physical slice remain immutable. No print started
from this development instruction.

## Current underframe allowance and gap ownership

The later structural-frame instruction in
`workflows/frame-renewal/STRUCTURAL-FRAME-MINIMUM-SIZE-ADDENDUM.md`
supersedes the earlier carved-outline restriction above: a coherent structural
frame beneath the carving is allowed. Keep complete flowers, readable moulding,
film masking and the working hardware; arbitrary bottom-only appendages and
buried bowls remain unacceptable.

Before closing a gap, identify its actual lower and upper surfaces. A thin raw
backing slab already buried in the accepted body is different from a visible
cup floor or a returned petal. Neither original ownership nor hiddenness alone
settles whether it can change. Inspect the complete natural gap field and its
open boundaries, not just the selected native footprint. A partial-height fade
can leave a new shoulder; full-field closure can instead create a tall curtain.

The Portrait atlas at
`studies/frame-renewal/portrait-oval/r09-foundation-gap-atlas-preflight-r01/NEUTRAL-FOUNDATION-GAP-ATLAS.json`
is a read-only counterexample. Raw first-entry projection missed buried slabs;
actual exposed-foundation fields were larger than the target seeds, with a
5.48 mm sampled gap on the leaf field. All components and ownership ambiguities
are retained. Its source-specific 2.84 mm plane is not a collection default,
and the atlas does not approve a geometry repair or support-free print.
