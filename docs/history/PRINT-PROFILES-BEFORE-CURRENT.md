# Print profiles

## v0.4.0-rc.2 — current digital prerelease

Use the [RC2 matching editable projects](../../publishing/v0.4.0-rc.2/README.md) for the eight preserved fronts and repaired slide-in backs. RC1 backs are withdrawn. Gold frames and white mats in the renders are illustration colors; the saved projects retain gray through the front base/mat, one black transition, and a black back.

| Printer / nozzle | Supplied setup | Qualification scope |
| --- | --- | --- |
| Bambu Lab P2S / 0.4 mm | Exact per-design editable front and matching repaired back | Saved project identity/settings checked; focused digital back/loading checks. Physical acceptance pending. |
| P1S, P1P, X1 Carbon, A1, A1 mini / 0.4 mm | Separate process-only Front 0.08 mm / Back 0.20 mm JSON adapters | Official-profile inheritance checked; unsliced adaptation starting points. No model-specific native or physical qualification on these printers. |

The P2S front settings are 0.20 mm first layer / 0.08 mm detail; the back is 0.20 mm. PLA, 220°C nozzle and 55°C textured plate are the saved P2S values. Supports, prime tower, raft and brim are off. Four preserved front projects contain embedded P2S slices (Acanthus, Landscape, Segmental and Cushion); the other four are editable-only. All must be re-sliced for the actual printer and material before use. Embedded preset names are legacy labels; the effective settings in the [preset audit](../../publishing/v0.4.0-rc.2/PRESET-AND-PAIR-AUDIT.json) and project settings determine behavior.

For another printer, import the [small process adapters](../../publishing/v0.4.0-rc.2/printer-presets/README.txt), select the exact official machine/nozzle and appropriate PLA profile, and retain every normal/negative part and supplied orientation. The adapters do not replace machine startup/end Gcode, filament temperatures or cooling. Check printable area, all layers, sockets, loading channel and material changes after slicing. Do not scale hardware or send P2S Gcode to another machine. Without AMS, configure and verify the required manual material change.

The current downloads are raw projects and configuration adapters, not eight new MakerWorld Handy/app profiles or physically tested presets. New app profiles need actual matching print results and photographs. Legacy profile photos document their original versions only. See the [current catalog](../CURRENT-CATALOG.md) and [RC2 manifest](../../publishing/v0.4.0-rc.2/release-manifest.json) for exact pair identities and scoped limits.

To export the separate process adapter pack:

```sh
python3 publishing/v0.4.0-rc.2/export_release.py --preset-pack --output /absolute/disposable-output
```

The exporter does not upload or print. Keep one disposable export at a time within the workspace storage budget.

## Superseded profile and publication history

The following December 1–2 / v0.3.0 notes are retained history. Their RC1 links, withdrawn-state summaries and rebuild commands do not supersede the RC2 directions above.

# Current renewed raw projects and legacy app profiles

## Current correction — December 2, 2026

**Do not use RC1 as a current renewed download or app-profile release.** The RC1 GitHub release and renewed MakerWorld revision were returned to draft; Printables' original wording/cover/84 files were restored with the two RC1 archives removed. The original approved website presentation is live again. These restoration actions do not complete the eight-design renewal or approve new profiles.

No renewed frame has physical acceptance; Segmental's engineering package is complete, but all digital role reviews are complete; current user prototype approval remains absent. Keep the published legacy profile and original physical photographs clearly historical. Root has verified the original public MakerWorld v0.3.0 listing/legacy profile; Printables live confirmation remains blocked by Cloudflare. See [current restoration status](../../publishing/STATUS.md#current-restoration-state--december-2-2026) and [the exact action ledger](../../publishing/v0.4.0-rc.1/PUBLICATION.json).

**The December 1 release/profile instructions below are retained historical records and are superseded by this correction. Do not follow their RC1 download/export recommendation.**

Updated December 1, 2026. **v0.4.0-rc.1 provides sixteen separate editable projects, not eight new Handy/app profiles.** All renewed pairs have scoped digital reviews and zero physical validations. Use the [versioned prerelease](https://github.com/obartra/baroque-instax-frames/releases/tag/v0.4.0-rc.1), each matching current back, and the [current printing guide](../PRINTING.md). Re-slice for the actual printer and material.

The existing Botanical app profile has been relabeled **LEGACY v0.2.0 Botanical Garland · original 2 plates**; its model/settings were not replaced. New app profiles require matching physical results and photographs. No new profile is represented as physically tested. The table and rebuild commands below are retained v0.3.0 history and must not be used to package the renewed collection. Use the [current release exporter](../../publishing/v0.4.0-rc.1/README.md).

## Retained v0.3.0 profile history

# MakerWorld profiles and current raw projects

Updated 2026-11-20 for v0.3.0. All eight current editable two-color projects are included in the [release pack](https://github.com/obartra/baroque-instax-frames/releases/download/v0.3.0/Floral-Instax-Frames-v0.3.0-Two-Color-P2S.zip). Each contains two plates, previews, gray-mat slot 1 and black-ornament/back slot 2. Colors are examples.

| Design | Front / back estimate | Revised state |
| --- | --- | --- |
| Canted Octagon | 136.7 / 54.7 min | Restored front; revised print evidence pending |
| Segmental Arch | 206.8 / 58.9 min | Geometry unchanged from v0.2.0 |
| Cushion Cartouche | 179.5 / 56.3 min | Restored front; revised print evidence pending |
| Floral Corners | 182.6 / 56.3 min | Restored front; revised print evidence pending |
| Botanical Garland | 170.8 / 56.3 min | Restored front; revised print evidence pending |
| Acanthus Gallery | 170.5 / 56.3 min | Geometry unchanged from v0.2.0 |
| Portrait Oval | 200.1 / 55.2 min | Restored front; revised print evidence pending |
| Landscape Oval | 161.5 / 54.7 min | Restored front; revised print evidence pending |

Fresh local Bambu Studio slicing passed for the exact eight current candidates: two plates, one front material change, none on the back and no per-plate warnings. First-layer and mat-boundary heights were checked. [Hashes and per-design results](../../publishing/profile-candidates-validation.json) bind these exports to the current canonical models. This run did not submit a print or establish physical print quality.

## App-profile migration

The published Botanical Garland profile [4170210](https://makerworld.com/en/models/3636176-rococo-instax-mini-magnetic-frames-8-designs#profileId-4170210) and its real photos document **legacy v0.2.0 geometry**. Its photographs do not verify the restored v0.3.0 front. Use the versioned v0.3.0 raw project for the correction.

The seven previously saved drafts were also prepared from v0.2.0. Replace affected draft files and descriptions with these current candidates before publishing them. The raw download release is separate from claiming a revised app profile is physically tested. No new matching real-print photographs were supplied during this release.

Before publishing a revised app profile, check its actual printed front with its matching back and an uncut film sheet; add original matching result photographs; use the full exported `MakerWorld-Upload.3mf` with two plates and previews; and record the final public profile URL. CAD previews remain labeled as renders. Earlier drafts and the legacy profile are not recorded as new v0.3.0 app-profile publications.

## Rebuild

```sh
python tools/prepare_makerworld_profiles.py --output /path/to/current-profile-candidates
python tools/package_two_color_profiles.py --candidates /path/to/current-profile-candidates --output /path/to/Floral-Instax-Frames-v0.3.0-Two-Color-P2S.zip
```

These tools prepare, check and package files. They never upload or start a print.
