# Native Gray-through-mat, then Black

`source/frame_native_height_color.py` prepares a height-based Bambu ToolChange
without splitting the frame into new color solids. It never invokes a slicer,
printer, Gcode emitter or paid service. Geometry, relationships, full connectors,
room, back and sculpture are not redesigned. Every original geometry member and
process-settings member remains byte-identical; modifier geometry and metadata
remain unchanged. Only the normal object's/parts' initial filament assignment and
one custom event are prepared.

The exercised native reference is Landscape R23, BambuStudio02.09.02.62. Its
actual original14resource package prints model paths with Gray through TOP0.36,
then Black from TOP0.44 through12.12, with one T1 change and no model reset.
The three higher unsupported caps remain. This is a verified digital color
process, not a support-free, physical AMS, fit, sculpture or print approval.

## Bound input and preparation

Use a fresh output directory:

```sh
python source/frame_native_height_color.py --config BOUND-CONFIG.json --output FRESH-DIRECTORY
```

The complete exercised config, capability witness, actual successful native argv,
preparation-only equivalence audit and author binding are under
[`reusable-height-color-extraction-r01`](../../studies/frame-renewal/landscape-oval/r23-whole-inner-rail-return-preconstruction-r01/reusable-height-color-extraction-r01/).
`R23-PREPARATION-CONFIG.json` is an example of schema
`frame-native-height-color/v1`; do not reuse its source/mat hashes for another
frame. `VERIFIED-ACTUAL-SUCCESSFUL-ARGV.json` records the exact executed argv,
including all original paths, binary hash and source run. The actual CLI spelling
is **`--load-custom-gcodes`**. The internal configuration key uses underscores;
passing that spelling as a CLI flag was rejected before loading/slicing and is
preserved in the original trial.

Inputs bind the editable project, slicer, previous successful capability witness,
actual manufactured mat primitive and semantic ownership evidence, and actual
parsed paths/audit plus their raw Gcode and sliced project. The caller must
provide `first_black_course_top_z_mm`; the helper does not add0.08 or choose a
new layer schedule. Expected normal/modifier counts and actual filament colours
are explicit. A changed binary needs its own capability evidence.

## Guards

The first reusable form accepts one millimetre build instance, one flat inline
assembly and one matching metadata object with explicitly counted normal parts
and modifiers. Every plain mesh is decoded and validated, including non-owner
parts. Nested/external resources, painting/material tables, inherited sliced
Gcode, an existing height event and variable-layer profiles/ranges stop this
preparer; they are not silently discarded. The complete original archive remains
unchanged on disk, and an existing output directory cannot be overwritten.

All normal objects/parts are assigned filament1. Any modifier or feature selector
that introduces another material is rejected. The exercised recipe requires
P2S single0.4mm nozzle, by-layer printing, multiple1.75mm plain PLA filaments,
and supports/tower/brim/raft OFF at project and any object/part overrides. Black
must be a different configured PLA slot. Event display colour is recorded
separately from the unchanged actual filament colour/preset. These guards are
not permission to substitute another printer or relax a source's settings.

The intended mat comes from a separately bound, source-owned manufactured mat
primitive, not the maximum Z of a part named Gray. Its literal upward/downward
faces must form flat upper/lower courses, its native floor must be the bed,
and its highest literal top is retained without rounding to0.36. Read-only
Manifold subtraction checks that the complete primitive is owned by the actual
normal solids, in the owner's local coordinates; no new body is emitted from
that query. A nonempty residual stops preparation for attribution, rather than
triggering an area cutoff or geometry cleanup. Semantic evidence still has to
establish that this is the intended even mat rather than an unwanted source panel.

Actual native course height comes from the bound raw Gcode's **CHANGE_LAYER →
Z_HEIGHT/LAYER_HEIGHT header**, not per-command extrusion heights. Bridge and
other feature heights can differ at the same TOP. The initial extraction's
stricter per-command-height guard rejected R23; that control is retained. The
corrected preparer keeps those feature heights as evidence, derives the last
course sampling the source mat, requires the supplied Black TOP to be its
immediate actual successor, and checks complete native CrossSections at both
critical MIDs. All contours/holes are retained. A roof coincident with a MID,
a tilted mat or uncertain ownership needs a separate audit, not a guessed phase.
Source mat height and its last native sampling TOP remain distinct reported facts.

## Separate native execution and verification

Preparation writes a 3MF, one `MultiAsSingle` ToolChange JSON, the equivalent
`Metadata/custom_gcode_per_layer.xml`, all critical mat contours, and an audit
with the proposed argv. It does **not** execute that argv. Official release code
and the actual R23 output establish that this override persists for walls,
sparse and solid infill despite all normal source assignments remaining1.
This is a native event, not hand-edited postprocessed Gcode.

After separately authorized execution, require complete source face/coordinate/
transform readback for every normal and modifier, same-stage effective-setting
comparison, and exported event readback. The exercised14part checker is
`studies/frame-renewal/author-toolkit-r06/readback_native_normals_modifiers_height_event_r03.py`.
For two normals without modifiers, the canonical
`source/frame_native_source_readback.py` accepts explicit extruder1 specs for
both; it does not inspect custom-event semantics itself. Other inventories need
an appropriate exercised complete readback, not a two-part checker bypass.

Parse actual raw and embedded Gcode with `source/frame_native_parse.py`; verify
Gray model TOPs through the mat course, one Black change at the supplied next
TOP, no later reset, actual heat/filament settings, no support/tower roles and
archive/embedded equality. Retain serialization collapses and signed components.
A source-identical color process does not repair native omitted or floating
carving: inspect complete affected parents, prior/current/next courses and all
actual gain/loss. The R23 reference retained both rim gains, exact zero gain/loss
in all15 fixed contexts and39 complete neighboring parents per control, while
all three higher caps stayed unanchored. No extra R23 slice was run for extraction.

## Finite verification

`tests/test_frame_native_height_color.py` exercises a0.52mm mat and explicit
next TOP0.60, bridge-height/course separation, stale or mismatched evidence,
unowned/sloped mat, non-PLA/material/support/tower/raft/brim overrides, painted
non-owner geometry, duplicate/corrupt archives, existing events and overwrite
prevention. Nineteen tests pass without invoking the fixture slicer. The exact
R23 preparation is separately compared against the already-executed package:
all14 mesh resources/settings/placements remain unchanged and metadata/event
semantics agree. This establishes reusable preparation, not renewed manufacture
or collection adoption.


## Guard hardening and independent R03 preparation approval

The current helper is R03, independently reviewed in
`quality/native-height-color-independent-code-2026-11-27/r03/REVIEW.md`.
The original nineteen-test extraction remains historical. Current29tests plus
nine independently implemented replacement/removal identity controls pass.
Earlier R01/R02 source and failures are preserved beside the exercised R23 job.

Reject inherited event/profile members case-insensitively, mixed-filament
configurations and noncanonical SEM modes, plate process overrides, and
noncanonical/missing/mismatched plate object/instance identities. Bind the
selected plate to its actual sole build assembly rather than assuming object3;
assembly17 is a positive control. Rejection never means silently stripping the
conflicting input. These are preparation guards, not universal slicer schemas.

Every R03 prepared archive member remains byte-identical to R02 on the exact
exercised R23 input; event semantics and all14 model resources/settings/placements
match the native R23 reference. No additional native slice was run to obtain
this code-review result. Other frames still require their own semantic mat,
real course schedule, complete archive readback and actual color/heat/path audit.
The R03 PASS approves bounded preparation only, without print or publication.
