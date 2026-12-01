# Frame factory: exercised operation details

The user supplies a style, photo format and preferences. The agent researches,
writes prompts, operates generation/CAD tools and runs manufacturing checks.
The eight Rococo frames are regression examples, not a motif template for other
styles. Current engineering is exercised on Instax; a different photo format
needs its own qualified adapter.

## Two stages, four saved outputs

| Step | Agent work | Output before advancing |
| --- | --- | --- |
| **1. Style and concept** | Inspect references, derive architecture/proportions, compile exact prompts, generate and independently review concepts | Reference-bound brief, submitted prompts, selected concept renders and decision |
| **2a. Sculptural master** | Operate Meshy or direct CAD; retain untouched source; compare actual triangles to the concept | Frozen master/pose, named protected forms and voids, genuine camera views and current master review |
| **2b. Manufacturing** | Resolve size/crop, even mat, film masking, local rooted undersides, original snaps and thin matching back | Configured editable pair, installed views, fit/appearance checks |
| **2c. Qualification** | Slice the exact pair; inspect readback, ordered paths, material/heat sequence; obtain independent reviews | Bound digital handoff, estimates/warnings, remaining physical tests |

Historical inspiration, reproduction of an identified object and original design
are different claims. Historical work needs inspected period evidence; original
work needs design references and reasons for its choices. Do not inherit French
attribution, flowers, Rococo curves or an overlap requirement for unrelated styles.

Review opening proportions, approximate mat/crop and intended ornament overlap
before paying for a master. Concept images cannot guarantee exact dimensions or
consistent angles. Preserve the visual target, then resolve precise mat and
holder dimensions locally. Never repair bad AI proportions by squashing motifs.

Freeze the sight-opening shape separately from the outside carving. If a true
ellipse is requested, derive it from its centre and two axes; a normal inset of
an ellipse is generally not an ellipse. `frame_layout.elliptical_aperture` and
`mat_from_aperture` prepare that explicit opening and a constant-normal outer
mat as a **layout proposal**, without altering the carved rail. Compare actual
whole-front projection and mat section before a body edit: irregularities may
belong to the mat rather than inward petals. In the current Portrait diagnostic,
the complete visible opening matches the actual mat hole, and deviates from the
same-axis true ellipse by1.224mm. The proposed ellipse stays within the frontal
safe image; this does not yet establish all-angle film masking or rail fit.
For ornament overlap, measure complete source-owned forms against the actual
photo aperture as well as the mat. A flower over the mat need not overlap the
photograph. Retain whole cup/lip anatomy and its attachment when moving a motif;
an isolated upper cap is a placement diagnostic, not an edited complete flower.

## Use the shared entry point

For a new design, create the recipe, fill its reference-bound brief, then compile
prompts. The agent supplies that configuration; the user does not need to write it.

```sh
python3 source/frame_factory.py new studies/new-style/recipe.json \
  --style 'requested style' --design new-frame \
  --claim original_design --master-method direct_cad
python3 source/frame_factory.py prompts studies/new-style/recipe.json \
  --out studies/new-style/prompts-r01
python3 source/frame_factory.py intake studies/new-style/recipe.json
```

For resolved Stage-2 components, the agent can compile the existing builders with
`source/frame_factory_pair_recipe_v2.py --config <resolved-pair.json> --directory
<new-output> --python <CAD-venv-python>`. It emits the runner recipe and an
explicitly incomplete inventory. Three-package metadata preflights preserved
missing inputs as IE. A recovered Floral configuration subsequently executed
layout, front and back construction in one shared recipe (3.97 seconds); its
new back and native bearing still require qualification. Compiling or executing
a recipe does not approve a pair. Known original profile identities remain unscaled even if
a component is mislabeled as artwork. See the
[compiler review and exercise](../quality/any-style-configured-pair-compiler-root-review-2026-11-28/REVIEW-AND-EXERCISE.json).

Choose the actual claim and `meshy` for a generated sculptural master. These
commands prepare/verify instructions and evidence; they do not generate a mesh,
spend credits or approve a design. Save exact submitted prompts, actual inputs,
settings, task/charge and untouched output. Use the signed-in built-in browser
when needed. Future styles do not inherit this collection's Meshy budget.
The compiler separates the geometry brief from a bound operator checklist.
An image-only Meshy route consumes its actual image inputs; do not claim the
draft text or additional views conditioned it unless the service consumed them.
Before a paid selected-master or repair request, the agent can run
`source/frame_meshy_prepaid_request.py --request <bound-request.json> --output
<new-report.json>`. It checks the reviewed approximate layout and exact declared
image/model/text/settings/quote identities. Its receipt comparison is separate;
it does not authenticate service consumption. The optional reservation hook is
not live enabled and is not a gate for first-ever concept generation.

New production recipes require current reviewed-master intake before execution
or cache reuse. Bounded diagnostics remain explicit diagnostics; successful
local processing does not grant production, print or publication approval.

## Reuse the platform; resolve each design

Reuse photo-format and full connector profiles, mat/film tests, back-construction
methods, native parsers, review contracts and packaging. Resolve the rail,
ornament ownership, protected voids, size, crop, socket/magnet sites, installed
seat and process settings for each design. Current Instax contract: working
86.3 × 54.3 × 1.2 mm room, full original snaps, rear-entry blind sockets with
closed face roofs, three concealed magnets and a separate thin open back.

Keep the style-dependent decisions small and explicit: a reviewed concept,
named complete forms/voids, a rail/underside construction brief and a resolved
layout. Feed those decisions to the shared adapters. Do not encode this
collection's flower positions, material partition meshes or a blanket
upward-face protection rule as defaults for the next style. The latter preserved
unwanted AI bases in Canted R47 and caused stepped undersides; see the
[construction lessons](FRAME-FACTORY-CONSTRUCTION-LESSONS.md).

Current process: P2S 0.4 mm PLA, 0.20 mm first layer/0.08 mm detail, supports,
PETG, tower, raft and brim off. Gray through the completed mat/base, then one
Black transition; Black back. Verify actual Gcode and temperatures, not labels.
A new style may require an explicitly reviewed process exception.

Resolve the full photo-sheet registration against the image opening early.
The sheet centre and image centre differ on Instax: an even architectural mat
can still have a poor image-edge margin. Before enlarging the mat, test whether
the complete holder/room can move to align the image with the opening. Preserve
the real sheet/image offset and room size; recheck all springs, magnets, snap
lands, insertion, outside film edges and oblique masking. A frontal layout pass
does not prove that thin stock is hidden at a low angle.

Use a bed-contact rail and minimal local underside returns. Preserve volumetric
upper forms, legible rail and intended outside voids. The user explicitly accepts
[thin lower cut edges](../workflows/frame-factory/THIN-CUT-EDGES-ACCEPTED-2026-11-28.md);
do not add work merely to round those edges. Distinguish intended upper forms from
flat skirts or extruded sidewalls already present in an AI master. Preserving
every raw lower face or its entire projected plan can preserve the defect;
redesign the underside while protecting the complete intended carving. No whole-envelope plaque,
cropped/flattened ornament, arbitrary apron or tall copied-outline curtains.
Review actual front, opposed side, low-bottom and reverse cameras early; record
matrices separately from lighting. Show front-only and installed views where the
back changes the silhouette. Named left/right lights are not side cameras. Use the shared
camera-relative light for the primary shape review; backlit silhouettes alone
cannot establish root or underside quality. Additional raking lights are optional.

Run cheap layout/exclusion checks before body construction, appearance before
native work, then whole fit/masking and actual ordered-path checks. Supports off
is not proof of printability. Distinguish real missing undersides from sparse
infill, late joins and terminal finish; group complete source-owned failures.
A concrete visual veto stops promotion despite engineering passes.
Bind that veto to actual lost, flattened, buried or cropped form, an oversized
stand/sidewall, or a filled intended gap in the current mesh. A short plain basal
cut edge alone does not establish an extruded cutout or historical implausibility.
Keep the original judgment when correcting an unsupported category inference;
a withdrawn veto is not automatically a PASS.

## Keep each iteration small and measurable

For a complete native warning cohort, use the reviewed contact-first adapter
`source/frame_native_parent_contacts_local_first.py` before expensive centreline
coverage or a second whole-course graph. It retains every flagged complete
parent, actual command widths, previous-course and strictly earlier contacts,
endpoints and atomic checkpoints. It preserves the legacy local bounding-box
support selection; it does not union the whole plate for every queried course.
The exercised Cushion cohort completed all260 parents in7.112seconds, versus
238 saved parents before a180second timeout with the global-course method.
Independent reuse review is in
`quality/native-parent-local-contact-first-independent-2026-11-28/CURRENT-CRITERIA.json`.
This is a diagnostic speed improvement, not relaxed printability criteria.
For whole-component growth across layers, use the independently reviewed
`source/frame_native_component_ancestry_v2.py --config <capture.json> --output
<new-capture-directory>`. Bind the actual paths, screen, parse audit, complete
contact-first parent evidence and explicit rigid native-to-source XY transform.
It retains every Q8 component, positive-area previous-layer link and complete
flagged parent, keeping Q12 witnesses separate from Q8 ownership. Eventual
merges do not retrospectively anchor earlier floating material. The affected
[v2 review](../quality/ancestry-adapter-affected-independent-review-2026-11-29/v2-r01/REVIEW.json)
closes fail-closed count validation; Portrait155-course and Botanical175-course
captures remain exact v1 diagnostic evidence, not relabelled v2 executions.
Use saved complete families to distinguish real source-air from source-width,
serialization and native-planning omissions before constructing new stock.
Neither capture nor a source-present footprint approves ordered starts or a print.
Whole-parent contact does not approve its leading start. Measure fixed missing
curves against their actual current command positions, including strictly earlier
commands within a long parent, before declaring a cause resolved. Do not run
full per-command coverage over an entire long parent merely to inspect a short
known target; retain the whole parent and complete warning cohort separately.

For collection status, start here rather than rereading all historical trials:

```sh
python3 source/frame_factory_status.py \
  --index workflows/frame-factory/COLLECTION.json --design <design-id>
```

One worker packet contains the current source/configuration, failed criterion,
exact paths, one proposed cause-specific change, fixed comparisons and resource
limit. Track resolved failures, new failures, appearance, fit, cost and runtime
together. Derive native novelty from complete baseline/current paths, not counts.
After two unsuccessful same-method trials, change method. Retain useful roots
and failed controls; do not build one post or run one full slice per warning. Save expensive
intermediates and complete failure cohorts before assertions, so a failed
certificate can be diagnosed without repeating geometry construction.

For long complete-course functional queries, the reviewed v4 checkpoint
adapter retains the complete committed prefix and current accumulators under
exact input/helper/runtime identities. Its numerical sequence is different from
v3. Do not assume it is faster: on the new configured back, repeated exports and
reimports of inactive large accumulators exceeded 960 seconds without finishing,
whereas the existing v3 completed all 36 queries over 99 courses in 69.98 seconds.
Choose the bounded method from actual cost evidence. V3's complete raw snapshot
survived a later duplicate-report writer interruption; its current recovery index
references all 36 objects without rerunning geometry and verifies 5,994 bound raw
artifacts. The original execution still failed; the index is not approval.
The remaining factory reporting improvement is to avoid those duplicate exports.
The new `frame_native_feature_courses_indexed_v3.py` reporting wrapper now calls
the unchanged v3 measurement kernel and writes one complete snapshot with feature
JSON pointers. Its configured-back trial completed all36 queries over79 courses
in57.83seconds/2.434GB, with159.55MB total output. Numerical-prefix equivalence
and all4880 current raw bindings were checked by the author. Independent reuse
passed the bounded unchanged-kernel/indexed-report scope; whole-pair engineering
disposition remains separate. Keep v3 and its failed writer record
immutable; this successful report does not approve the back or its process.
The local guard must report failed cleanup honestly instead of leaving a stopped
job marked as running.

For a nominal paired-snap check, reuse an exact unchanged front native only after
oriented complete-mesh, source/archive, pose and process identity have been
independently established. The configured Floral front exercise proved exact
vertex rows and oriented triangle multiset despite different face order, avoiding
a redundant front slice. Its actual119 front/79 back course pair query saved all
three site results before a final report-writer type error. A saved-only recovery
verified492 artifacts without reconstructing geometry. This is a targeted nominal
connector result, not physical spring force, roof strength or whole-pair approval.

Reuse only exact unchanged, successful evidence. Current caching is conservative;
selective dependency inference is unfinished. A position-only surface proof does
not establish solid membership, fit or emitted paths. Give critics neutral
current evidence before maker/peer verdicts. Never manufacture PASS records.

Before routing a fresh calibration exercise, verify that its required payloads
still exist and its withheld expected judgments were actually finalized before
the response. A producer's `PENDING` key is not a scoreable answer key. Keep
retired-geometry limitations and accidentally disclosed labels explicit; do not
repeat an exercise after feedback to obtain a pass. Bounded source-assisted
modern-composition findings and full historical-role qualification are separate.

Use the exercised CAD Python environment for native parsing and geometry, and
check its NumPy, Shapely and Manifold imports before launching. Bind the actual
interpreter path and environment configuration: a shared Python binary hash
alone does not establish the environment's installed packages. If parsing fails
after a successful native slice, continue from the saved slice rather than
slicing the same model again.
For these saved planar checks, use the exercised NumPy2.3.5/Shapely2.2 runtime
at `/tmp/lid-cad-venv/bin/python` and the prepared native screen. The older
Shapely2.0 environment and unprepared screen timed out on the Botanical control;
their completed prefixes were preserved and continued from saved data. Use the
Rtree environment only when the actual operation needs that package. Invoke the
guard with the intended interpreter too: it launches its producer with the same
Python, so running the guard with system Python changes the runtime.

Keep storage bounded as well as computation. Retain original/paid masters,
current designs and their dependencies, completed editable print packages and
their required evidence, plus the few failed controls still needed for an active
decision. Prefer hash references to repeated frozen mesh copies. After a stage
is resolved, retire obsolete generated slice exports, parser caches, debug
fields and superseded derived bodies when their inputs/recipes and useful
findings remain. Record what was removed and how to reconstruct it; mark old
evidence availability as retired instead of pretending its files still exist.
Read `COLLECTION.json`’s `storage_retirement_register` and preserve every
registered restoration input before another cleanup; older exports may now be
retired even when a historical report still records their original hash.
Never remove original downloads or a current handoff dependency to meet a disk
target. Report measured free-space change, since APFS shared blocks make summed
file sizes an unreliable estimate of recovered space.

## Deliverables and limits

Deliver the brief/references, exact prompts, frozen concept/master, resolved
recipe, editable front/back, actual-mesh views, native estimates/toolpaths and
current independent evidence. Digital completion, user prototype approval,
physical validation and publication are separate. No print/publication is
currently authorized.

The runner, prompt compiler, intake and bounded shared adapters exist. Several
front replays and a new portrait/tail back build/native test are exercised.
The back constructor has bounded independent adoption for those demonstrated
configurations; arbitrary layouts and complete raw-master-to-pair replay remain
unfinished. This is an agent-operated factory, not an
unattended arbitrary-mesh converter. Reuse implementations, not approvals.

The **post-construction evidence binder** now prepares existing renderer and
optical configurations from successful exact runner outputs:

```sh
CAD_PYTHON source/frame_factory_pair_evidence.py \
  --config EVIDENCE-BIND-INPUT.json --directory NEW_PREPARATION
CAD_PYTHON source/frame_factory_lighting_views.py \
  --config NEW_PREPARATION/renderer-CONFIG.json --output NEW_VIEWS
CAD_PYTHON source/frame_factory_render_coverage.py \
  --config RENDER-COVERAGE-BIND-INPUT.json --directory NEW_COVERAGE
CAD_PYTHON source/frame_factory_optical_recipe.py \
  --config NEW_PREPARATION/optical-CONFIG.json --directory NEW_OPTICAL \
  --python CAD_PYTHON
CAD_PYTHON source/frame_factory.py run NEW_OPTICAL/recipe.json film-border-screen
```

The render-coverage input binds the actual renderer manifest and preparation
report, with an explicit object basis and camera policy. It verifies each panel's
complete front/back identities and literal identity poses, hashes actual images,
then feeds the shared camera validator. It does not infer anatomy or qualify
the installed seat. Preserve each guarded execution and inspect the actual views.
The saved Floral exercise consumed new constructed front/back outputs, produced
five actual views, and found no visible white film in its 300 finite optical
cases; it does not inherit the original pair's native or mechanical approval.
See [the actual execution](../quality/pair-evidence-actual-execution-2026-11-28/ACTUAL-EXECUTION-AUTHOR-HANDOFF-r02.json).

Supplied camera/optical templates and identity installed coordinates are still
required. Native preparation needs a compatible exact height-event/process seed.
The new configured Floral back has now passed exact print-pose/editable
transport, an actual native slice, full source readback and the ordered 98-layer
screen (zero unsupported starts; three anchored bridge groups). Its complete
36-feature functional measurements are now saved across all 99 courses and indexed
from the complete raw snapshot after a report-writer interruption. Independent
identity/completeness and engineering dispositions remain pending. This is not its
manufacturing approval, nor the old back's evidence. The binder leaves unfinished checks
pending and never attaches an older back's native evidence to a new back.
The compiler, camera validator,
prepaid-input checker and checkpoint query already exist; do not duplicate them.
See the earlier
[independent streamlining recommendation](../quality/any-style-streamlining-independent-2026-11-28/RECOMMENDATION.md).

Then complete the remaining demonstrated gaps: qualify the matching-back route,
replay the three packages through resolved shared configurations, and exercise a
different design language. A non-floral metadata fixture can test interface
generality; it cannot establish a successfully manufactured new style.
The user should be able to request a style and receive researched concepts,
then a reviewed editable print package through this same route. The agent owns
the research, prompts, tool operation and configuration work. Repeated bespoke
geometry scripts or fresh review paperwork for unchanged completed artifacts do
not establish factory readiness. The earlier evidence-based gaps remain in
[the three-package review](../quality/any-style-three-package-streamlining-gap-check-2026-11-28/RECOMMENDATION.md).

Load details only for the current operation: [entry contracts](FRAME-FACTORY.md),
[adapter status](FRAME-FACTORY-ADAPTERS.md), [construction preflight](FRAME-FACTORY-CONSTRUCTION-LESSONS.md),
[exact prompt templates](FRAME-RENEWAL-PLAYBOOK.md), [Meshy operations](MESHY-FRAME-OPERATIONS.md)
and [quality gates](FRAME-QUALITY-GATES.md).
