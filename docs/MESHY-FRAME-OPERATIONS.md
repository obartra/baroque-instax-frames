# Operating Meshy for the frame campaign

## Current controls — 25 November 2026

Read `workflows/frame-renewal/PARALLEL-RENEWAL-ADDENDUM.md` and the live
`meshy-credit-ledger.json` before using the dated guidance below. The user
superseded the original 200-credit total cap with **100 total credits for each
of eight collection frames**, including its earlier 25-credit generation. The
aggregate ceiling is 800; there is no cross-frame borrowing or session reset.
Every paid operation still needs a reservation for its actual displayed quote
and reconciliation against observed charge evidence. Account balance is not
spending authority.

The user requested the **built-in browser**. Signed-in Meshy was reached there
on 25 November, including an actual staged Meshy 7.1 / Ultra 4K / textures-off
25-credit task and raw STL download with resize off. Prefer that route; the
Chrome access notes below are historical and do not authorize a fallback that
overrides the current browser preference. Open an authorized HTTPS workspace
page; do not work around a browser security rejection of an internal error page.

Use the frozen playbook and current native-fidelity addendum for engineering.
A concept illustration is not an existing mesh or a verified additional view.
Keep raw sources immutable, obtain independent source-specific reviews, and
never substitute Meshy's completion narrative for actual-mesh inspection.
The current user instruction remains **no printing or publication**.

The original 24 November text is retained below as dated operational evidence;
its initial cap, planning arithmetic and Chrome access limitations are historical.
An exact copy is in `docs/history/MESHY-FRAME-OPERATIONS-2026-11-24.md`.

## Dated operational record — 24 November 2026

## Authorization and credit accounting

The user authorized this agent to operate Meshy (called “mesh.ai” in the request)
for additional frame generations, with a **total 200-credit campaign budget** on
24 November 2026. This is a local spend ceiling, not the account's available
balance and not 200 per frame/session. Earlier generations precede this new cap.
Count every campaign concept generation/edit, 3D generation, paid analysis,
repair, conversion, retry and download/export charge if any. Local CAD and native
slicing use no Meshy credits. No credit purchase, subscription upgrade or new API
access is implied.

Shared ledger: `workflows/frame-renewal/meshy-credit-ledger.json`.
Use `source/frame_meshy_budget.py` before **every** paid click/request. This helper
guards reservations, not the website: the operator must still verify the final
displayed quote and options before clicking Approve/Generate.

```sh
python3 source/frame_meshy_budget.py status
python3 source/frame_meshy_budget.py reserve --id segmental-arch-001 --design segmental-arch --operation image-to-3d --credits 25 --request-sha256 REQUEST_SHA256 --evidence quote-screen.png
python3 source/frame_meshy_budget.py submitted --id segmental-arch-001 --task-id TASK_ID_OR_CHAT_ACTION --evidence submitted-screen.png
python3 source/frame_meshy_budget.py settle --id segmental-arch-001 --charged 25 --evidence task-cost-screen.png
```

Use actual IDs/hashes/evidence paths. Reserve the full quoted upper bound;
available = 200 minus confirmed spend minus all unresolved reservations. Reserve
before the paid boundary. If the quote changes, do not click: resolve the old
unsubmitted reservation and reserve the actual new quote. Submit only one paid
operation at a time; inspect it before the next. A reservation is not a paid task.
If submission outcome is unclear, mark `unknown` and retain the full reservation;
look for its existing task before any retry. Never infer failure from a timeout.
Release only a definitely unsubmitted reservation. After an actual task, even a
failure/cancellation, settle only against charge/refund evidence; do not assume
refunds. If the actual charge exceeds the reserved quote, record it honestly;
the ledger flags any cap overrun and stops further reservations.

Suggested planning, not quotas: inspect existing usable assets first; allow up
to roughly 20–25 credits for a justified first generation per design, keeping
headroom for repairs. Seven other designs at 25 cost 175, leaving 25—not enough
for unlimited concept edits. There is no promise all eight can pass for 200.
If remaining credits cannot fund the next justified action, finish free work and
ask for the exact additional amount. Do not reset this ledger or create a new cap.

## Access route verified this session

Signed-in personal Chrome Meshy workspace was reached through native Mac AX
controls on 24 November 2026. The existing chat URL was
`https://www.meshy.ai/agent/3mHRU8zlKp3uJ_gA_EU6h?chat=Eg3Ph-Z8wUOtik_cjQ_Gy`.
This historical link is context; inspect current tabs instead of assuming IDs.
No Meshy connector tools were available. Direct Chrome tab attachment reported
“Browser attachment requires a network policy. Update the Codex desktop app”.
Native `cua_repl` still successfully selected the personal window and Meshy tab,
showed the signed-in account, the raw/repaired frame assets and credit controls.

Prefer a sufficient current connector or already-authorized API, if available.
Otherwise use `cua_repl`: inventory → relevant browser/tab; if the attachment
capability is unavailable, native Chrome app → Window menu → correct personal
window → Meshy tab. Observe after actions and use fresh AX indexes. Do not rely
on remembered indexes or repeatedly click coordinates when nothing changes.
The account balance is not permission to spend more than the campaign cap.

Use a separate project/chat per design to keep the pilot and raw source intact.
Upload only that design's relevant inputs. Keep normal per-action cost approval
enabled; choose **Approve**, not “Approve and don't ask again.” The existing user
authorization permits the agent to approve a justified task within budget.
No need to ask the user to click routine buttons when remote controls work.

For browser text entry, use atomic `setValue`/`fill` or paste and inspect the
complete draft before clicking Send. Native `typeText` with paragraph breaks
can submit the first paragraph while leaving the rest in the composer. If this
occurs, stop the response before any paid approval, retain an exact routing
erratum, and submit a verified complete replacement. A saved intended prompt
must not be labelled as the exact submitted prompt when the UI differs.

For uncertain control routing, use a harmless draft text edit and verify the exact
draft before Send. If native input is blocked or the user is working in another
window, continue local geometry/reference work and report the concrete access
need; do not claim a task ran without UI/task evidence. Do not change security
settings or create credentials to solve a routine browser problem.

## Choosing settings, not just a model name

On the pilot account the agent explicitly reported Meshy 7.5 unavailable and
used Meshy 7.1 Ultra 4K. Official API documentation currently lists 7.1; verify
the live selector rather than assuming 7.5 access from a label or old screenshot.
Prefer untextured geometry, no low-poly simplification, no automatic texture
generation. Preserve a high-detail raw source; make any simplified copy separately
and compare its actual geometry before accepting it.

Do not select the highest resolution without checking the intended edit route.
On26November the live web agent refused a targeted local edit of the Floral
Corners Ultra4K source; the exact response is retained in
`studies/frame-renewal/floral-corners/r27-targeted-sculptural-edit-r01/`.
This was an unpaid capability result, not a repair or a failed charged task.
The general [Model Edit guide](https://docs.meshy.ai/en/webapp/guides/3d-model/meshy-edit)
describes region editing but does not enumerate every resolution restriction.
Check the actual model's edit eligibility. An editable Ultra2K source may be a
better production choice than an Ultra4K source that cannot receive selective
edits; that remains a measured quality tradeoff, not blanket approval of lower
detail. Do not spend on printability repair or remesh as a substitute for fixing
visible anatomy, and do not assume uploading a copy changes its eligibility.

On27November the AcanthusR28 trial exposed a different boundary: the chat gave a
generic Ultra2K/global-edit refusal, but that exact untextured982066-face model's
viewer accepted **Edit → Brush → Send to Agent**, producing a17-cell local
selection and a real20-credit `edit_model` card. That one task completed and its
raw GLB was downloaded. Check the exact viewer/tool rather than treating a chat
capability explanation as conclusive. This demonstrates one local edit route,
not support for distributed perimeter edits or a successful sculptural repair.
The initial inquiry, actual selected-region request, tool prompt, quote,
confirmation and raw output are preserved in
`studies/frame-renewal/acanthus-gallery/r28-targeted-mesh-edit-capability-r01/`.
Surface-only brush selection is not a through-volume lasso; record what the
actual selector includes. Inspect the returned mesh and its region boundaries
before inferring that the desired underside or neighboring anatomy changed.

The separate R33 trial used the original model viewed from **Bottom**, with a
visible-surface Brush selection across the exposed lower side wall and its
natural curl-root transitions (19 cells). Its exact request, paid card,
988→968 balance, unscaled GLB and same-pose comparisons are retained in
`studies/frame-renewal/acanthus-gallery/r33-direct-sidewall-mesh-edit-r01/`.
A narrower ten-cell quote was superseded before approval and cost nothing.
Do not confuse that quote or R28's front-facing17-cell selection with the actual
R33 task. Keep **Always Ask** enabled. The source edit rounds the shoulder but
also reauthors front-visible lobes/root space; it is not an exact local CAD edit.
A successful edit/download does not prove anatomy preservation or side-wall
closure. These two trials do not justify buying an automatic retry: change the
method or record the unresolved source limitation before further spending.

Single-image supports Ultra 4K; the documented multi-image endpoint takes 1–4
images of the same object and currently supports standard/Ultra 2K, with the first
image treated as front. Choose depth consistency versus fine detail deliberately.
Four angles attached to a chat are not proof that all four conditioned generation:
inspect the pending task's actual source image(s). Do not feed old angles with
new proportions. Texture resolution is not geometry resolution.

Current pricing is guidance only; the displayed task quote controls the ledger.
Official web pricing lists 20 credits standard or 25 Ultra 2K/4K generation;
the API separately lists 20 + 5 Ultra surcharge and 10 for print repair. API
credits and web balances can differ. Remesh is free in the documented web route
but charged in the API. Count the route you actually use.

Sources checked 24 November 2026:
- [Web pricing](https://docs.meshy.ai/en/webapp/pricing)
- [API pricing](https://docs.meshy.ai/en/api/pricing)
- [Image-to-3D](https://docs.meshy.ai/en/api/image-to-3d)
- [Multi-image-to-3D](https://docs.meshy.ai/en/api/multi-image-to-3d)
- [Repair printability](https://docs.meshy.ai/en/api/print/repair)
- [3D Agent](https://docs.meshy.ai/en/webapp/3d-agent)

Do not send a text geometry prompt to a texture-only parameter. The browser agent
can discuss the brief, but inspect how it translates that into the actual tool.
For API work, use documented parameters only. No API key is configured by this
workflow, and the browser route does not require one.

## Prompt templates

Fill design-specific fields from its reviewed brief. These templates do not
constitute concept approval or permission to spend before checking the ledger.

### Sculptural generation

> Create a separate untextured sculptural master for **[design name]** from the
> attached **[one consistent front / matched views]**. Preserve this specific
> **[arch/oval/octagonal/cartouche]** architecture, proportions and ornamental
> hierarchy; do not replace it with the previous frame's composition. The target
> is a modern miniature inspired by **[identified regional/period references]**.
> Preserve complete cupped flowers, curved petal folds and turned edges, real
> centres, rooted stems, acanthus spines, shell ribs, scroll returns and important
> pierced voids. Selected complete petals project inward over the sight moulding;
> the continuous carved moulding remains visible between overlaps. Do not flatten
> the flowers into cutouts, squash motifs to fit the opening, close deliberate
> voids or add straight bands, shelves, aprons, bases or a stand. Keep the central
> aperture a real open through-hole. Do not generate a mat, photo, glass, solid
> central panel, back holder or magnets; those are engineered locally. Preserve
> the source as a separate asset. Use **[actually available geometry model]**,
> **[selected geometry resolution]**, textures OFF, low-poly OFF. Propose exactly
> one generation, with its source inputs and credit quote, and wait at its normal
> paid-action approval. Do not launch extra image edits, textures or repairs.

### Correct an organic form

> Make a new candidate, preserving the previous source. Correct **[feature ID,
> observed defect and named view]** to match **[reference anatomy/target]**.
> Preserve **[neighbouring roots/rim/negative spaces/silhouette]**. Do not change
> the mat/aperture fit, manufacture a plain patch, or crop surrounding carving.
> If the edit requires whole-object regeneration, say so and show the proposed
> operation and cost first. One candidate only; no unrequested additional tasks.

### Repair trial

> Analyze the selected raw mesh at **[measured intended physical longest side]**
> mm. Save the report. If repair is justified, propose one separate repaired
> variant at that explicit size and quote its cost before running. Preserve the
> original. Do not add a backing slab or fill the picture aperture. We will
> independently compare actual silhouette, visible surfaces, voids and cup depth;
> a healthy wall report alone is not acceptance. Do not run repeated repair or
> texture operations automatically.

Meshy's FDM repair target is documented as 1.0 mm and can materially change
ornament. It is not the printer's calibrated minimum and is not an instruction to
inflate every petal to 1 mm. Any generated variant enters local comparison with
no inherited approval.

## Download and reconcile

Observe a succeeded task, use its Download control, choose raw STL/GLB, and verify
the local file exists and loads. Record task identity, charge evidence, raw file
hash, unit/axis assumptions and actual extents. Do not count an image preview as
a downloaded mesh. Save the source/repair separately. Archive signed URLs only as
provenance, not as durable asset storage; download the bytes before expiry.

If a paid action is pending when work stops, record its chat/task and reserved
credits so the next session polls/reconciles it instead of submitting a duplicate.
Campaign state and credit ledger must survive chat compaction and session changes.


## Observed regional-edit limitation — 27 November 2026

Canted R30 used a visible-surface brush from four orthographic sides (118cells),
a normal20credit regional-edit quote and raw unscaledGLB download. Its source
intake and charge are recorded in
`studies/frame-renewal/canted-octagon/r30-perimeter-underside-source-edit-r01/`.
The independent review
`quality/canted-r30-independent-source-sculpture-2026-11-27/REVIEW.md` rejects
visible leaf-recurvature and lower-scroll void regressions, despite coherent
major cups and rail. The service's preservation claims did not establish
unchanged unselected anatomy. This is evidence about that one edit, not proof
that every regional edit fails or that every steep rear face is wrong.

Treat the selectedcells as the requested edit region, never as an exact geometry
preservation mask. Compare the entire downloaded object against the old source
at the same explicit transform and cameras before transferring a sculptural
master, engineering fit or any approval. Keep the original; do not automatically
pay for another edit to repair the new edit's regressions. A failed trial's cost
still counts toward its original per-frame budget.

## Agent-generated multi-view selection — Landscape R39

On27November, a concrete complete-flower correction request against the existing
editable Landscape R11 concept02 asset caused the web agent to build and refine
its own front/side/back selection boxes. It displayed a six-view selected-surface
preview and a20-credit Edit Model approval. No manual browser canvas drawing or
invented brush-cell selection was needed for this request. Exact submitted text,
actual tool prompt, selection image, quote and approved-start evidence are in
`studies/frame-renewal/landscape-oval/r39-complete-small-flower-source-edit-r01/`.

The card explicitly disclosed that about15% of surface around the selection,
including bordering leaf tips, scroll curls and rail, would also regenerate.
The operation was approved within Landscape's100-credit cap; the live ledger
tracks submission/settlement. This establishes a usable selection-and-quote
route, not successful anatomy, exact preservation, or permission for another
paid task. Inspect the returned complete mesh at the same pose before adoption.
