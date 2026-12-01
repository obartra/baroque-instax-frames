# Frame factory: two-stage operating procedure

This is the current entry procedure for the eight-frame collection and future
styles. The user supplies a style and format; the agent researches the design,
operates Meshy, and runs the local pipeline. No command here prints or publishes.
The factory is an exercised assisted workflow, not a claim that arbitrary AI
meshes can already be converted unattended.

Start with the [short operating card](FRAME-FACTORY-QUICKSTART.md); load the
sections below and adapter details only for the operation being performed.

Current architecture: [structural rail and local underside ramps](../workflows/frame-factory/RAIL-AND-LOCAL-RAMP-DIRECTION-2026-11-27.md).
Quality requirements: [FRAME-QUALITY-GATES.md](FRAME-QUALITY-GATES.md).
Implemented adapters and limits: [FRAME-FACTORY-ADAPTERS.md](FRAME-FACTORY-ADAPTERS.md).
Exact prompt templates: [FRAME-RENEWAL-PLAYBOOK.md](FRAME-RENEWAL-PLAYBOOK.md).
All earlier case studies are preserved verbatim in the
[archived procedure](history/FRAME-FACTORY-BEFORE-COMPACT-PROCEDURE-2026-11-27.md).
Load a relevant case when changing that method, not the whole history per worker.

## Entry point for any requested style

The product is a reusable **style brief → researched concepts → reviewed3D
master → configured printable front/back pair** pipeline. Converting these eight
frames is its current exercise, not its scope limit. The user can return with a
different style and photo format without supplying CAD, scripts or Meshy prompts.
Stage 1 ends with the researched, reviewed concept renders. Stage 2 obtains and
reviews their 3D master, then performs the configured manufacturing conversion.
Recipe field names group the design brief and manufacturing settings; they do
not move model generation ahead of concept review.

1. **Resolve the brief:** style, historical region/date where applicable, photo
   format, orientation, size/crop preference, finish and manufacturing constraints.
   Reuse the working Instax platform when the format is unchanged. A different
   format gets its own room/hardware configuration and validation, not scaled pegs.
2. **Research the requested design language:** inspect actual relevant objects
   and details. For a historical style use the institutional evidence gate below;
   for a contemporary/original style record its design references and original
   choices without inventing a period attribution. Derive architecture, profile,
   proportions, material logic, motif hierarchy and permitted negative space.
3. **Generate and review concepts:** compile exact reference-bound prompts,
   produce the complete render, and check architectural opening/layout early.
   Use the selected concept as the visual target. Multiple angles must agree on
   one object; independent image generations are not geometry validation. Never
   impose flowers, shells, asymmetry, inward overlaps or Rococo mouldings on a
   style whose references do not call for them.
4. **Obtain the master:** operate Meshy in the built-in browser for sculpture,
   preserving actual inputs, prompts, settings, credits and downloaded originals.
   Use direct parametric geometry when the design is simple/geometric and does
   not need generative sculpture. Review actual3D forms before mechanical work.
5. **Run the common manufacturing route:** feed the frozen master, architecture
   curve, feature ownership and format configuration into the steps below.
   Preserve the selected style while resolving even mat, film masking, thin
   matching back, original connections and support-free local construction.
6. **Review and deliver:** use style-appropriate historical/design expertise,
   sculpture/composition and manufacturing critics; exact current evidence,
   reproducible configuration, renders, editable projects and sliced files.
   Physical validation and later dispatch remain separate.

Persist the brief, reference bindings, submitted prompts, concept/master hashes,
resolved configuration and exceptions as the reusable recipe. The user should
not have to repeat these decisions between stages. Prompt tooling supports
`period_inspired`, `identified_object_reproduction`, and `original_design` briefs,
with either a `meshy` master request or a `direct_cad` construction brief. These
are drafted instructions, not automatically generated images/CAD or approvals.
The historical branches retain two distinct institutional references. The
original-design branch requires two distinct inspected design references, an
explicit design intent and a rationale for each invented feature; it does not
invent an institution, period or attribution. Both routes bind inspected images
and the complete feature morphology. Future Meshy budgets
must be separately authorized. The goal is broad style coverage through a common
pipeline, not an assertion that every arbitrary form is already convertible
without design work or that new styles inherit this collection's approvals.

```sh
python3 source/frame_factory.py new studies/new-style/recipe.json \
  --style 'requested design language' --design new-frame \
  --claim original_design --master-method direct_cad
python3 source/frame_factory.py prompts studies/new-style/recipe.json \
  --out studies/new-style/prompts-r01
```

The agent fills the brief and inspected reference bindings before the second
command. `--master-method meshy` selects the sculptural request instead. The
direct route emits `DIRECT-CAD-BRIEF.txt` without a Meshy request; neither route
submits anything or spends credits. Current processing still enforces the
working Instax room: another photo format needs a separately qualified format
adapter, not rescaled hardware or bypassed fit checks. The handoff draft, report
collector and completeness audit carry this claim too: historical designs require
a historian, original designs a design expert, and both require sculpture and
manufacturing reviews. Original-design reports must explicitly bind their claim.
This routing is not evidence that a new design has passed those reviews or that
its geometry is already manufacturable.

The formal quality manifest also distinguishes `claim_level: original_design`:
use a `design_target` with intent/rationale, creator-identified design references,
and independent design/composition criteria rather than fabricated period
attribution. All exact-artifact, calibrated-role, manufacturing, current user
approval and physical-publication gates remain. See the claim routes in
`FRAME-QUALITY-GATES.md`; completeness checks do not grant those approvals.

## Consolidation priorities from the first three digital pairs

Keep the two product stages distinct: **researched, reviewed design/master**,
then **configured manufacturing and validation**. A future style changes the
design language and feature contract; it does not require inventing another
photo holder, snap profile, rendering tool or evidence format.

The independent process review identified three concrete implementation gaps:

1. **One pair constructor:** extract the remaining frame-specific assembly glue
   into a versioned configuration for architecture, feature ownership, local
   returns, connector sites, carrier outline and installed seat. First replay
   all three completed pairs unchanged and exercise adverse inputs. The existing
   landscape-assuming back adapter is not a universal constructor.
2. **An explicit master intake:** bind the selected concept, actual downloaded
   or parametric master, complete feature contract and claim-appropriate current
   independent reviews before production mechanical work. Prompt compilation
   and a populated `concept_images` field do not enforce this transition. The
   runner creates schema-v2 production recipes with mandatory `master_intake`.
   It rechecks the exact intake and underlying review/source evidence before
   execution and even before a cache hit; an omitted or false stage flag cannot
   weaken production scope. Explicit purpose-bound diagnostic recipes and old
   schema-v1 replays remain diagnostic and do not acquire production approval.
   Original designs need
   design/composition expertise without an invented historical attribution.
3. **Selective configuration caching:** declare each stage's actual configuration
   dependencies before narrowing its cache key. Test both relevant-change
   invalidation and unrelated-change reuse, including transitive dependencies.
   Until that extraction is validated, retain the current conservative whole-
   `stage2` key; do not claim that a connector change preserves unrelated caches.

Use `python3 source/frame_factory.py intake <recipe.json>` to check the intake
without running geometry. New production recipes require intake at recipe scope.
For a bounded local evidence/repair subrecipe, use the initializer's explicit
`diagnostic_purpose`; `requires_master_intake: true` may add an intake check to
a diagnostic stage but cannot turn it into approved production. The guard
verifies evidence identity, review scope and completeness,
not the truth of a critic's judgment or its personal calibration. Formal quality
gates remain separate. See the adapter contract below for the exact fields.

Research, concept generation, Meshy/direct-CAD operation and review remain
agent-operated. Exact prompt compilation, declared local-stage execution,
unchanged-output verification and handoff completeness checks are implemented.
The three pairs are digital regression fixtures, not physical validation or
proof that arbitrary incoming meshes can be converted unattended.

## Read current state first

### Short operating loop learned from the first three digital packages

Floral Corners R44, Landscape Oval R46 and Acanthus Gallery R46 are the
configuration examples. Their current files were re-audited in
[the three-package baseline](../workflows/frame-factory/three-package-process-baseline-r01/REPORT.json).
This establishes intact digital evidence, not physical validation or a universal
constructor. Use this short route before loading the detailed methods below.

| Step | Reuse | Work specific to this frame; stop before the next step if unresolved |
| --- | --- | --- |
| 1. Freeze the sculptural master | Research/prompt templates, same-pose intake, fixed whole/low/reverse views | Historical composition, legible rail, complete cups/roots and acceptable AI undersides. Correct an inherited shelf or curtain here, before fitting hardware. |
| 2. Resolve one layout | Working photo room, complete original snap profiles, working thin open-back pattern and configurable even-mat/layout helpers | Architecture curve, uniform scale, photo pose, full connector/magnet envelopes and back seating. Compare a bounded size cohort with image fraction and installed depth together. |
| 3. Build one pair prospect | Shared ring, exclusion, finite-root and local-ramp helpers | Named anatomical roots and allowed underside stock. Check useful added/retired volume, complete growing-feature ancestry, new-stock births and mechanical exclusions on serialized output. |
| 4. Review actual appearance | One fixed camera/light/section suite, neutral critic intake | Whole front and installed materials, both low directions, reverse, complete affected motifs and neighbours. A concrete historical or sculpture blocker stops slicing. |
| 5. Run one current native trial | Common PLA/P2S policy with explicit exceptions, packaging/readback, ordered paths and optical helpers | Both actual parts, sockets/slots and every unresolved path family. Derive the actual installed back seat before final optics and installed views. Classify the cause before choosing a repair; warning count is not a target. |
| 6. Package and validate | Handoff draft/audit, existing independent role routing | Exact current artifact decisions, then separately authorized physical fit, adhesion, snap force and finish validation. Digital completion does not close those physical questions. |

**Freeze the common platform.** Reuse the86.3×54.3×1.2mm room, full original
8mm snap profiles, blind sockets, three magnets, thin open carrier, and current
PLA/P2S0.4 process. Gray prints through the completed mat/base and Black follows
once. The three examples use Gray through TOP0.36 and Black from TOP0.44;
verify those actual paths rather than copying a project label. The successful
fronts do not share one infill or minimum-bead setting: Floral uses a dense
process and explicit layer bands; the other two use15%gyroid with different
bead settings. All backs use a dense process. Preserve each justified process
exception until a controlled comparison supports changing it. Connector sites,
carrier outline, installed seat and material representation remain frame-specific.
Do not rescale hardware, copy another frame's back transform or force all three
mesh representations into an assumed equivalent union.

**Repair one diagnosed cause.** Use existing-stock finite roots when a complete
cap fits real predecessor ink; otherwise declare a coherent new bed-root/web.
Use a local continuous underside return for a genuine void, and a process
diagnostic for source stock the slicer omitted. A guessed post under every flag
is not the method. Preserve the original failed test and compare fixed targets,
new failures, visible mass and negative-space changes. After two failures of the
same construction family, change the method rather than tune more coordinates.

**Preserve the design and interfaces, not a diagnosed defect.** Distinguish the
raw downloaded sculpture, reviewed master and latest manufactured variant.
An entire older engineered mesh is not automatically immutable source carving.
If it already contains a rejected collar, skirt or platform, requiring every
lower face and old root cap to survive will preserve that defect. For the next
trial, name the replaceable lower-stock owner and protect the actual upper
forms, rail, voids and working hardware/photo interfaces. Re-derive affected
finite roots and recheck their complete native ancestry. Keep the prior frozen
trial and its failed predicates unchanged; this is an explicit new construction
contract, not retroactive relaxation or permission to crop a good flower.

**Keep the working context small.** Give each author the current source/config,
exact failed criterion, fixed targets, permitted change and next command. Keep
the history as linked evidence. One author owns a revision. Default to one heavy
geometry/native job while other workers perform cheap layout, causal diagnosis
or independent review. A measured capacity check may release two isolated bounded
builds: record live free memory/disk, each job's peak/output budget and guard,
and the combined headroom. Preparation does not reserve an idle machine
indefinitely; launch ready bounded work when that capacity is available. Reuse existing adapters and frozen
helpers; keep frame choices in configuration instead of copying another full
script. Cache only exact unchanged stages and outputs with the existing runner.
Its current key includes the whole stage2 configuration, so it deliberately
does not promise selective reuse after a stage2 change. New geometry needs
current affected reviews and a final complete regression pass.

**Next automation to consolidate:** one versioned per-frame configuration for
architecture, feature ownership, layout, sites, seat and local returns, driving
the existing body/back and evidence adapters. Generate one normalized current-pair
inventory with `frame_factory_handoff_draft.py`; include the raw/posed source,
production representation, assembled/print-pose back, transforms and actual
process settings. Early installed previews have provisional seating until the
current native pair establishes it; do not copy the−0.04mm adjustments from
Landscape/Acanthus as a universal allowance. The three successful builds still
have bespoke assembly glue; they are examples for this extraction, not evidence
that such a generic constructor is already qualified. Qualify any extracted
operation against all three unchanged outputs and adverse controls before
replacing their producer chains. Record per-stage elapsed time, cache hits,
changed causes, native trials and paid credits; no speed/token saving is claimed
without those measurements.

```sh
python3 source/frame_factory_status.py --index workflows/frame-factory/COLLECTION.json
python3 source/frame_factory_status.py --index workflows/frame-factory/COLLECTION.json --design portrait-oval
```

Read the exact current handoff, unresolved criteria, and latest user direction.
Do not transfer an old approval to a new mesh. Keep originals and failed controls.
For an existing catalog design create an isolated revision with
`source/frame_renewal_job.py new <catalog-slug>`; use the recipe tool below for a
new style. One author owns each revision directory. Parallel workers receive a
short task, current brief, exact files/hashes, and necessary controls; they do
not need the complete conversation or diagnostic history.

## Stage 1: researched and reviewed concept renders

1. For historical work, declare the region/period and whether this is an inspired adaptation or a
   reproduction of one identified object. Inspect actual images from at least
   two distinct institutional period objects, or one object plus period drawing.
   Record image hashes, IDs, dates, observed details, and uncertainties.
   For an original contemporary design, use `claim:original_design`, explicit
   `design_intent` and two actual design references with creator/object ID/date,
   URL, inspected detail and bound image. Label new choices as
   `original_design_choice` with a rationale; do not call them observed history.
2. Map rail profile, corners/centres and the actual style's named forms, joints,
   voids and overlap order to those references. Shells, flowers and leaf anatomy
   are feature requirements only when the selected design contains them.
   Do not accept generic ornament vocabulary as whole-composition evidence.
3. Generate a front concept and review the complete composition. Measure the
   quiet architectural sight opening; test an even nominal mat and film-room
   placement before buying a mesh. Prompts do not establish actual proportions.
Freeze the selected concept, its references, architectural opening and complete
feature intent before the paid model-generation stage. A new style starts here;
an unchanged approved concept need not be regenerated for a manufacturing fix.

## Stage 2: master to configured printable pair

1. Operate Meshy through connected tools or the signed-in built-in browser.
   Follow [Meshy operations](MESHY-FRAME-OPERATIONS.md), the live shared credit
   ledger and current per-frame budgets. Reserve the observed quote before
   approval; reconcile the actual charge/task/download. Preserve exact submitted
   prompt, actual conditioning inputs/model/settings, raw output and task ID.
   Separate generated views are not verified rotations or proof of conditioning.
2. Render actual returned triangles before mechanics: whole front, opposed low
   obliques, reverse, principal cups, small flowers, scroll returns and their
   complete roots/undersides. Reject visible extruded cutouts, inflated forms,
   cropped/buried anatomy, broken rail hierarchy or poor junctions even when
   those defects were already in the AI source.

```sh
python3 source/frame_factory.py new studies/new-style/recipe.json \
  --style 'STYLE AND PERIOD' --design new-frame
python3 source/frame_factory.py prompts studies/new-style/recipe.json \
  --out studies/new-style/prompts
```

The compiler records draft requests; it does not generate or approve an image.
Freeze the reviewed master and a feature contract identifying upper anatomy,
roots, rail, important voids and justified feature-specific comparison limits.
A defective raw underside may be redesigned; exact raw-AI identity is not the
historical target. Disclose visible changes and review the resulting whole.

**Construction realism.** Use the independent
[structural roots assessment](../quality/period-frame-structural-roots-application-2026-11-27/REPORT.md)
and its bound institutional evidence when designing this collection's undersides.
Historical joined profiles, carved blocks and added leaf ends support a real
rail carrying ornament through coherent roots; they do not establish a historical
30-degree printing ramp or a universal flat rear. Before geometry, record how
each proposed addition follows an existing stem, calyx, leaf spine or scroll
into the rail. Place strength behind that root while preserving bowls, turned
lips, overlap order, important shadow breaks and outside openings. Substantial
root stock and locally steep edges are not failures by themselves; unrelated
pedestals and prolonged contour curtains still require correction. Document
what is historically observed, what is inferred and what is a modern printing
adaptation. A criteria report never approves an uninspected current body.

An exact raw-source XY projection is a useful comparison or a deliberately
frozen trial guard, not a universal historical requirement. If that guard makes
a finite printable root infeasible, retain the failed trial and declare a new
anatomically bounded rail/heel envelope before another construction. Show any
added silhouette or closed gap in whole and opposed low views. Do not shrink
the root cap repeatedly, reinterpret the old guard as passed, or substitute an
arbitrary exposed pedestal to preserve a defective AI underside.

**Preserve complete forms, not only guarded coordinates.** Botanical R16's
blanket protection of upward-facing facets retained low AI fragments while
adjacent stock moved, leaving visible teeth. Segmental R19/R20 retained upper
skins but squared off lower folds; R22 retained every original Z coordinate
yet introduced a horizontal gouge by recessing sidewalls. These are recorded
regressions, not alternative approved methods. Define the complete anatomical
root and the stock that may change before deformation; inspect its whole
cross-section and neighbouring return from both low directions. An unchanged
crest, positive local mapping derivative, valid face orientation or continuous
height field cannot establish that the whole carved form survived. Stop a
failed construction family rather than improving only its numeric guard.

### Manufacturing through reusable adapters

Freeze source/pose, structural rail, quiet sight-edge curve, photo/image pose,
nominal mat, mechanical sites, protected features and allowed underside changes.
Run cheap screens before expensive booleans, renders or slices.

**Layout and scale.** Seek a small tested feasible assembly while retaining
roughly70%+ of the photo where feasible. Report actual size, crop and installed
depth together; do not claim a global optimum. Derive the even mat from the
running architectural rim, passing behind overflowing petals. Never inset a
raw hole containing a flower intrusion and call its copied bulge an even mat.
Remove an unwanted AI centre panel throughout the quiet sight opening before
installing the manufactured mat. Retain the actual moulded rim.

**Photo and pose.** Preserve the86.3×54.3×1.2mm working room and complete uncut
film masking. Room/image translation is allowed when recorded together. The
shared canonical datum has image62×46 centred(0,0), room centre(−4,0). Portrait
uses a proper−90° Z rotation into that datum and the inverse for display; rotate
all source curves, hardware and witnesses together, never only the picture.
Freeze raw-to-installed and native placement matrices explicitly.

**Support-free body.** Use a bed-contact structural ring, existing roots and
minimal permanent underside ramps/webs. Preserve upper cups, folds, complete
petal tips, rim, meaningful inward overlaps and outside gaps. Do not fill the
ornament envelope, add arbitrary bottom aprons or leave tall copied-outline
curtains. Separate real source voids, native-omitted source stock and already
anchored features using actual ordered predecessor paths. A local repair must
support the complete failing feature, not just its first point. A proposed solid
already contained in the source is a no-op; do not slice it to claim progress.

For a growing native island, also trace its **complete source owner backwards**
to its birth and established rail/bed ancestry. Immediate predecessor source
coverage does not establish that the source itself was rooted. Canted R34's
left flower first appeared natively at TOP3.56/3.64 with source beneath it, but
those source branches were born separately at TOP3.40/3.56 and remained
unrooted before their later merge. The repair belongs to the shared flower
underside and both complete source histories; increasing infill beneath only
the first emitted beads would miss the cause. Keep a terminal omission, a
rooted source feature omitted by the slicer, and an unrooted source ancestor
as separate findings. Preserve every original birth and the actual native
chronology when a nominal source birth already has printed lateral contact.

Check the repair's new stock as well as the original targets. Portrait R44's
closed-volume construction reached all20 selected growing source regions but
also created new disconnected course families. The counterquery used the
serialized addition plus the complete old source: one real0.54mm² component
began above the bed and joined the rooted body only later. This is not proved
by examining additive-difference fragments alone, and is not cleared by target
coverage or an area cutoff. Trace complete combined owners, their earlier
ancestors and later attachment; preserve numerical import residuals separately.
If a method proposes retiring unnecessary added stock, prove that its removal
preserves all required complete-target roots and the visible anatomy before
another full native run.

Make a root finite-width through the material transition, not a point touching
Gray in CAD. Derive its cap from the actual nozzle/bead settings, contain the
complete cap in the completed predecessor ink, then check its first native
course and complete continuation. Acanthus R44's point root disappeared for two
courses; R45's finite cap survived from the first Black course and anchored the
complete curl. This is one exercised local construction, not an all-frame pass.
The exact comparison is in
`studies/frame-renewal/acanthus-gallery/r45-finite-gray-root-complete-curl-frustum-r01/NATIVE-RESULT-HANDOFF.json`.

Root placement must also preserve the form's lower reading. Cushion R54's
complete finite caps did not make its added stock acceptable: a vertical return
copied beneath a rolled tip read as a separate peg in opposed low/reverse views.
The [current rejection](../quality/cushion-r54-fresh-independent-whole-sculpture-2026-11-27/REPORT.md)
held native slicing. Prefer a continuous local web that descends back along the
existing leaf/curl spine into real rail stock, retaining a turned terminal,
instead of extending the terminal's silhouette vertically to the bed. This is
a whole-form integration check, not a ban on simple planar ramps or generous
roots. A thin exposed post and a full curtain can both fail despite valid caps.

Choose a finite root from real ink rather than repeated guessed coordinates.
`frame_finite_root_anchor.py` intersects declared predecessor-layer ink and a
whole-cap anatomical domain, erodes by the fixed cap/serialization guard, then
projects once to the nearest feasible centre. Cushion R51 exercises this on all
three Gray courses. The caller still proves the complete3D root, connected stem
route and new native deposition; a2D placement result is not manufacturing approval.

That is the **existing-stock root class**, not a requirement that every new root
already exist in the old slice. When its finite reach has no solution, change
the construction rather than repeat guessed caps: a narrow new bed-contact
spine may join the structural ring and run beneath the relevant anatomical
root. Declare that new footprint, its first-layer deposition and connection,
Gray stock through the completed base, and its complete continuation into the
ornament. Keep it inside the intended local footprint and preserve outside
openings. Do not substitute an independent post under every tip or restore the
whole removed source slab. A failed existing-stock reach test remains failed;
it neither disproves this additive bed-root class nor proves it printable.
Both classes need the new slice's actual ordered ancestry. The source can guide
the route without making untouched raw-AI underside geometry a requirement.

When retiring broad basal stock, assess the **entire branching ornament**, not
only the chosen spine's terminal cap. An anchored central spine can leave lower
side lobes beginning before that spine reaches them. Canted Octagon R32 passed
its complete main cap and appearance checks but its first native trial added
three no-prior-layer components at TOP1.08,1.72 and2.68; all sixteen earlier
components remained. The exact retained result is
`studies/frame-renewal/canted-octagon/r32-source-retained-local-bedspine-preflight-r01/CURRENT-NATIVE-REGRESSION-SUMMARY.json`.
Before another complete body/native trial, trace each affected lower fork's
first course and growing continuation into a shared anatomical root network.
Check the intervening courses, not just the final apex and first Gray layers.
Use finite shared midrib/heel branches where necessary; do not restore the
retired full skirt or attach a separate post under every flagged point. A tiny
initial patch that grows into an unanchored leaf is a structural finding, not
an area-based exemption. Geometric course checks remain preflight evidence;
only actual ordered native paths establish the digital deposition result.

**Mechanics.** Preserve complete original8mm split pegs and rear-entry blind
sockets at each frame's own sites, with closed face roofs and open peg slots.
Keep a thin open removable back, original photo clearances and three concealed
magnets. Test final unions for new socket/slot/moat obstructions. Compare the
complete working catalog control before prescribing spring motion: an original
double-attached flexure is not a broken cantilever. Do not cut working original
attachments to satisfy an invented displacement model. Profile/static-fit and
unmeasured physical force/compliance are separate claims.

Compose all regional cutters first, then exclude the full actual mat, room,
placed socket walls/roofs/cavities, magnet features and retained rail/root stock
as the LAST cutter operation. Bind current sites/transforms and full3D query
solids; a quiet2D outline is not the complete mat, and guessed zero-rotation
profiles are not the current placed hardware. Check the baseline against the
same queries, then the final cutter before emitting the body. R49/R50 exposed
missing mat stock and connector deficits that earlier local checks missed.
Audit every output component after the full union. Restore a cut anatomical
neck or design a reviewed finite connection when needed; do not delete a small
fragment or promote a disconnected upper detail because its area is small.

**Appearance before native.** Emit one complete body and actual-mesh views:
whole front in neutral and intended materials, installed film/back, opposed low
views, all edges/underside, raking light, principal details and sections. Show
carving depth, added stand-off and back depth separately. Judge the final exposed
union, not a buried construction seed. Retain every Boolean/numerical residual;
use identity controls and actual boundaries before calling it physical loss.
A failed exact-zero diagnostic stays failed, but is not automatically a new
user requirement or proof of a visible defect. Do not relax a frozen criterion
after seeing failure; state the scope and obtain independent assessment.

**Intact detail views retain occluders.** Set a close view's projected camera
window while keeping the complete subject geometry in the depth calculation.
Do not remove triangles outside a world-space region and label the result an
intact complete motif: those triangles may project in front of the detail.
World-cropped geometry is permitted as an explicitly labelled cutaway diagnostic,
paired with the intact view. The existing `frame_factory_lighting_views.py`
uses world bounds only to set the projected window and retains all triangles.
`tests/test_frame_detail_occlusion.py` exercises an analytic ten-mm foreground
occluder outside the detail cube, plus a deliberately compromised world-crop
control. Both tests pass. This validates that specific visibility distinction,
not surface quality or a current frame's appearance. Cushion R55's independent
full-occluder check found both a real exposed wall in one low view and false
exposure in the opposite cropped view; neither observation may stand in for
the other. Existing artifact-bound render helpers are preserved unchanged.

**Current masking before a full native trial.** Run the finite film screen on
the complete current production assembly and its exact matching-back pose,
after the body/appearance checks and before a full native run. Bind every actual
Gray/Black part, or their literal all-face assembly; a separately constructed
canonical whole is not assumed equivalent. An unchanged mat primitive or photo
room does not preserve all oblique occluders. Cushion R56 retained those guards
but exposed white film in20 of100 nominal1.16mm cases after peripheral stock
changed. Preserve that failure and restore the missing functional coverage
without rebuilding the rejected exterior columns. Locate the exposed stock
rays and the responsible retired material; a thin local rear return within the
real rail is a candidate, not blanket permission for an envelope plaque. Keep
the full room, original hardware and upper carving. Earlier or thinner-stock
stress results remain separate evidence. Recheck the actual installed pose
after native seating corrections; never narrow failed poses to obtain a pass.

**Native process.** P2S0.4mm, PLA,0.20mm first/0.08mm detail; supports, PETG,
tower, raft and brim OFF. Gray from bed through the completed mat/base, then
one Black transition; separate back Black. Verify actual material resources,
commands, temperatures and tool sequence, not just preset names. Native mesh
readback must bind the exact intended normal parts and modifiers. GUI save plus
CLI slice is not a GUI Slice-button export.

First compare the fixed failed features and neighbours against new native paths.
A disappearing cap is a regression, not a support improvement. If this fails,
stop that trial before a full audit and retain the partial result. Otherwise
run the complete ordered-layer screen, including every component/start/bridge,
source-form fidelity, socket roofs/cavities, full peg slots, room and seated
pair clearance. Validate actual native floor/wall quantization and finite film
masking with positive exposure controls. Do not silently narrow failed poses.
A fit allowance can enlarge photo movement: preserve the minimum working-room
contract, record the actual clearance separately, and recheck masking at the new
finite motion bounds and the current installed back datum. An old optical pass
does not approve a changed back or increased play.
A nominal screen does not guarantee adhesion, physical bridging or snap force.

## Execute and cache actual stages

**Resource failures preserve the trial.** Check available storage against the
stage's expected outputs and temporary allocation before concurrent full-mesh
jobs. Disk pressure also changes while other Mac work runs. An ENOSPC export
does not establish a geometry failure or authorize regenerating the candidate.
Record the terminal handle, exception and every already-saved output/hash;
distinguish a readable completed candidate from a truncated archive. Recover
space with the byte-preserving storage adapters or archive owned unused
intermediates, then finish readback from the saved candidate. If a completed
computation lost its in-memory report, preserve the failed attempt and run one
explicitly recorded, identical-input serialization-recovery replay in a new
output directory. Never silently replace the original failure, restart a live
handle, or use a partial report as approval. Stagger memory-heavy jobs while
capacity is constrained; keep original sources and necessary failed controls.

```sh
python3 source/frame_factory.py run studies/new-style/recipe.json all
python3 source/frame_factory.py audit studies/new-style/FACTORY-HANDOFF.json \
  --out studies/new-style/FACTORY-AUDIT.json
```

Declare each stage's argv/interpreter/cwd, all inputs, imported local
`code_dependencies`, distribution `packages`, dependencies and owned outputs.
The runner hashes those resources and recursively checks upstream caches.
Changed input/output/helper or failed stages prevent reuse. Each recipe has an
OS lock and each output one owner. Record duration, memory, credit spend and
outcomes; reuse passing unchanged evidence rather than repeating full audits.
The runner executes implemented adapters, not arbitrary geometry by itself.

## Independent review, package and stop rules

Independent historian, sculpture and manufacturing reviewers receive the current
brief and a neutral views-only manifest first. Freeze whole-object observations
before author metrics, risk narratives or peer verdicts. Use appropriate review
controls and disclose contamination or qualification limits. A concrete defect
vetoes advancement; no majority vote or inherited source approval closes it.
Review changed geometry and neighbours; reuse only exact unchanged subjects.

Canted R35 illustrates the separate roles: its current material/rake sculpture
supplement passed, while the fresh historian identified a bare inboard ledge
beneath a flower that reads as a platform over the mat. That specific visible
relationship stops its next native trial. The objection is not to permitted
concealed local rear ramps, and an inherited raw-source shelf is still open to
correction. Freeze the exact landmark and the cup, calyx, rail and shadow gaps
that must survive; do not ask a critic to accept it because another role passed.

The historian's six source-inference claims do not by themselves test whole-frame
style discrimination. The separate seven-object exercise at
`quality/whole-frame-style-discrimination-controls-r01-2026-11-28/reviewer/`
tests rail/ground, corner/centre hierarchy and integrated ornament against the
declared French inspiration, with distinct other traditions and ambiguous related
objects. A fresh reviewer receives only that folder, freezes architectural reasons,
contrary observations and recognition disclosures, then receives a scored supplement.
The curator key stays outside the reviewer folder. Exact dates cannot be inferred
from a photograph; a coherent non-target frame is not a badly designed object.
Unchanged original photographs retain potential photography/content cues, so the
score is bounded. This exercise does not close printable period-incoherent 3D
hybrid, source-transfer, hidden-root or physical checks. Do not relabel those gaps
as passed, transfer one reviewer's qualification to another, or treat calibration
as approval of an active candidate. Future styles need their own reference target.

Use `source/frame_review_intake.py` to produce the first-pass image/subject
whitelist. A packet titled "neutral" can still contain maker conclusions,
prospective gains or peer context. Supply only `VIEWS-ONLY.json` until the whole
response is frozen; retain `ROOT-PROVENANCE.json` for later audit. If narrative
was already seen, disclose it and treat that pass as bounded observations rather
than the qualifying blind first response. Do not ask the same reviewer to
forget it. Landscape R45 exposed this routing error; its additional material
and whole-raking images remain useful evidence.

In underside construction, distinguish complete anatomical volumes from low
legacy ground and vertical skirts that are explicitly being replaced. Merely
being a nonvertical source facet does not make a basal skirt protected carving.
Keep genuine mat/rail descent separate from leaf/curl spines. The complete
30-degree network envelope is a conservative planning diagnostic, not a new
universal zero-deficit requirement: actual ordered deposited roots, anchored
bridges and partial bead overhang must decide remaining printability. Never
restore a plaque or crop a turned lip solely to zero that diagnostic.

The handoff binds source/config, commands, both mesh/native parts, actual
previews, dimensions, nominal mat, checks, reviewer criteria, estimates and
`print_authorized:false`. Structured check/review assertions need exact
`decision:PASS`, `blockers:[]`, design/revision/criterion and current subject
hashes as required by `REPORT_SUBJECTS` in the runner. An author does not create
reviewer approvals. The audit verifies evidence completeness, not aesthetic
truth, physical performance or user authorization. Preserve stale native
thumbnails/time/weight disclosures after any offline path changes.

Set `claim` on each new artifact inventory and keep it through draft, collection
and audit. `original_design` requires `design_expert`, `sculpture` and
`manufacturing`, with that explicit claim on every supplied report. Historical
claims require `historian` instead. Legacy historical inventories/reports retain
their historical default; changing the label cannot reuse them as original-design
reviews. Unknown claims stop draft creation and fail the completeness audit.

Use `source/frame_factory_collect_attestations.py --draft DRAFT.json --report
REVIEW.json --out HANDOFF.json` to assemble explicitly supplied independent
reports (repeat `--report` for every record). It verifies exact current subject
hashes and design/revision/criterion, preserves REVISE/INSUFFICIENT EVIDENCE and
does not invent missing PASS decisions. Supply the original unasserted draft;
old wrappers are not inherited. A partial collection stays incomplete. Run the
ordinary factory audit on the output. This clerical adapter was exercised with
all eleven Landscape R46 records; six failure/partial-collection controls pass.
It does not establish reviewer independence, geometry quality or print authority.

After two unsuccessful same-method trials, change the cause or method. Do not
keep tuning endpoints, buying generations or weakening criteria. Keep the
strongest current counterexample, choose one bounded next construction, and
render it before costly downstream work.

Digital package completion, user-authorized prototype, physical acceptance and
publication are distinct. Use `source/check_frame_quality_gates.py` for formal
phase eligibility. Current printing/publication remain unauthorized. A later
explicit dispatch checks live printer/spools/clear bed and records prepared,
sent, started, completed and physically accepted states separately.
