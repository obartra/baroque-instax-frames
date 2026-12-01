# Support choice: preserve sculpture, then optimize manufacture

## Current user direction — 24 November 2026

The user subsequently identified the orange spool as **Prusament PETG Prusa
Orange, 1.75 mm, 1 kg**, explicitly rejected reverting to all-PLA supports, and
requested a best-guess PETG setup with possible reprint accepted. Use PETG for
the contact interfaces and PLA for the support bodies. This supersedes the
earlier unidentified-spool decision below. Do not require Bambu-brand PETG or a
separate section trial as a precondition when the user has chosen this trial.

Current study: `studies/compact-prusament-petg-interface-2026-11-24/`. It preserves
the geometry and separately records settings, actual paths and independent
process findings. Starting choices: 250°C Prusament PETG, 230°C PLA, 60°C bed,
zero contact gap, dense PETG interfaces, 10 mm³/s PETG maximum, conservative
800 mm³ PLA↔PETG flushing with 1.0 multiplier, no flushing into model/infill or
supports. These are explicit starting estimates, not calibrated guarantees.
Gray→black model sequencing is retained; PETG adds other material changes.

The first native trial exposed an inherited **270°C purge target despite a
250°C print target**. It was rejected and retained separately. The corrected
profile bounds the Prusament range at240–260°C and explicitly sets its ordinary
and fast flushing target260°C. Inspect the native `M620.10` command's `T` purge
and `P` print values; the filament temperature field alone is insufficient.
Actual standard-flow interface speed is40 mm/s in this trial, with detected
PETG volumetric flow about1.40 mm³/s; a three-entry process speed vector must not
be mistaken for one value per filament.

Native P2S SaveAs normalizes `support_object_skip_flush` to1. This machine
capability concerns skipping filament changes for excluded objects; it is not
the `flush_into_support` setting. Retain `flush_into_support`, `flush_into_infill`
and `flush_into_objects` at0 and verify actual purge blocks. Do not repeatedly
fight a machine capability normalization that does not remove those purges.
The GUI can also display “Default” in the custom interface dropdown even when
saved `support_interface_filament=3` and actual paths assign PETG correctly;
resolve that ambiguity with native readback and actual toolpath roles.

Prusament's [PETG material page](https://prusament.com/materials/prusament-petg/)
specifies a 250±10°C hotend range and part cooling. Its ordinary PETG-bed advice
is for printing PETG objects on the bed; this trial keeps the bed appropriate for
the PLA frame because PETG is used only at support contacts/tower. Prusa's
[combining-materials guide](https://help.prusa3d.com/article/combining-materials-xl_498103)
also describes PLA/PETG supports, on a different printer. Neither source
certifies this P2S combination; use them as evidence for the stated trial choices.

The compact v14 front was deliberately reviewed with removable tree supports.
It is not a support-free model. Earlier attempts to force support-free geometry
flattened petals, cropped flowers and changed the lower frame profile. Those
failures are not a reason to simplify the visible carving again.

A nominal 30° printable slope above the bed can help an underside that rises
continuously from existing material. It does not support a new floating island,
a horizontal curled lip, or all directions of a cupped petal. Inspect the actual
layer paths and attachment sequence. Keep the original form and support only
where needed; compare orientation or split assembly if support removal would
damage a feature. Do not call any of these changes visually acceptable before
actual-mesh comparison and independent review.

## Previous reviewed all-PLA baseline

Use the current-layer PLA for support base and interface, with accessible tree
supports and the reviewed air gaps. Gray throughout the foundation/mat/base,
then one change to black for the remaining model/supports. The pilot uses .16 mm
support Z gaps, .08 mm detail layers and no raft. A new design may need a tested
adjustment, not silent adoption of this number. Preserve a sliced baseline and
its surface comparison before experimenting.

Same-material support can leave scars or require careful cleanup. That is an
explicit physical validation question, not a reason to pretend the digital
prototype is fully validated.

## PETG contact interface option

User screenshot on 24 November 2026 shows PLA Matte + PLA Basic + Generic PETG,
with PETG selected for “Support/raft interface” and Default for base. This is a
modified process, not the hash-reviewed all-PLA slice. No printer controls or
saved approved artifacts were changed in response to that screenshot.

The user's [Bambu mutual-support guide](https://wiki.bambulab.com/en/filament-acc/filament/h2d-pla-and-petg-mutual-support)
was read through the in-app browser on 24 November 2026 after the web fetch tool
could not retrieve it. Its current content includes **P2S-specific cooling
presets**, despite “h2d” in the URL. Do not reject it solely based on the URL.

The guide explains that PLA/PETG's weak mutual bonding can make supports release
more cleanly, and recommends **PETG only at the interface** for a PLA model, not
the entire support base. It explicitly scopes its advice to Bambu PLA Basic and
Bambu PETG HF/PETG Basic, excluding PLA Matte, other listed composites/special
finishes, and third-party PLA/PETG. “Generic PETG” in a profile does not identify
the actual spool chemistry/brand. The screenshot's combination cannot inherit
the guide's tested settings just by selecting that interface dropdown.

For a tested-material trial, follow the guide's current Scenario B and dedicated
P2S preset, then integrate only justified settings into a new project copy.
The guide lists PLA Basic 230°C, PETG HF 265°C (PETG Basic default), a 60°C PEI bed,
PETG volumetric limit 10 mm³/s, and open enclosure door/top. These are **that
guide's specific material settings**, not generic temperatures to apply to matte
PLA or an unknown PETG. Reinspect vendor guidance if products or presets change.

P2S material changes share a nozzle. Check flushing in both directions, keep
foreign support material out of model infill/structural paths, and inspect a
small actual-scale flower-underside coupon for cleanup and layer bonding before
committing the complete frame. Do not copy the dual-nozzle example's switching
times into a P2S estimate. Avoid inventing a universal purge volume; establish it
for the actual pair and verify the resulting bond.

PETG interfaces at several heights add PLA↔PETG swaps even if the visible model
still changes gray→black once. A three-material support trial therefore cannot
claim the all-PLA baseline's one total material change, 6h17m or 30.81 g. Re-slice,
report its actual time/grams/purges and re-review the affected process. Choose
this route only if cleaner surfaces justify the extra time/material.

The practical order is: preserve sculptural shape → minimize accessible supports
without changing visible form → compare same-PLA and any justified interface
trial on an actual-scale difficult section → choose based on the cleaned print.
# Canceled compact PETG trial — 24 November, about 17:45

The user canceled the first Prusament contact-interface trial. Studio confirmed
`0300-400C 174524`; no active job remains. The live camera showed the gray
foundation flat on the bed and orange tangled strands over the prime tower.
The failed GUI slice is retained unchanged. This is physical counterevidence
against treating its earlier digital experimental PASS as print validation.

Do not restart it or copy the failed tower settings into collection jobs. The
user suspected temperature changes; the still image alone cannot establish
that cause. Investigate first PETG extrusion, actual temperature commands,
single-nozzle P2S tower bonding/structure, cooling and transition behavior.
Features described for dual-nozzle machines must be checked in actual P2S paths
before claiming they fix this failure. Preserve PETG contact interfaces per user
preference; do not silently substitute all-PLA supports.

