# v0.4.0-rc.2 packaging

Eight existing ornamental fronts, unchanged, paired with the current repaired slide-in backs. The source of truth is `deliverables/slide-in-back-repair-2026-12-02/BACK-REPAIR-HANDOFF.json`; RC1 back projects are not inputs. The manifest binds all sixteen exact editable 3MFs and their actual settings.

```sh
python3 publishing/v0.4.0-rc.2/export_release.py --verify-sources
python3 publishing/v0.4.0-rc.2/export_release.py --design segmental-arch --output /absolute/disposable-output
python3 publishing/v0.4.0-rc.2/export_release.py --all --output /absolute/disposable-output
python3 publishing/v0.4.0-rc.2/export_release.py --platform-part 1 --output /absolute/disposable-output
python3 publishing/v0.4.0-rc.2/export_release.py --platform-part 2 --output /absolute/disposable-output
python3 publishing/v0.4.0-rc.2/export_release.py --verify-archive /absolute/path/to/archive.zip
```

Use one archive at a time: export, upload, verify remote size/hash where available, then remove the disposable local ZIP. No copies of source projects or staging trees are created. ZIP entries are streamed as regular files, source SHA checked while writing, then the archive is reopened and every 3MF SHA/CRC is checked. Original project bytes, including normal/negative parts, positions and settings, are preserved. Exporting does not upload or print anything.

For the full archive, the root-authorized `RAM-RELEASE-LEASE.json` permits at most 305,000,000 bytes on `/Volumes/FrameFactoryPilotRAM`, with 16 MiB free remaining. The exporter independently verifies the destination device is an actual `ram://` disk image. Persistent files still pass the normal storage-cap check; the leased RAM archive is uploaded and removed afterward. Other destinations require the full ordinary storage reserve.

The sixteen project files total **287,359,657 bytes**. Reserve 289 MB for the all-eight archive, or 59 MB for the largest individual archive, plus normal workspace headroom. Community parts have 146,076,114 and 141,283,543 project bytes respectively, comfortably below a 256 MB limit. Their members end only in `.3mf` or `.txt`, including guides, checksums, license and manifest. No Markdown, JSON or extensionless members are placed inside community archives.

The preserved printer setup is P2S 0.4 mm PLA: front 0.20 mm first layer / 0.08 mm detail; back 0.20 mm. Supports, tower, raft and brim are off. Fronts retain gray through the base/mat followed by black; backs are black. Gold/white renders are presentation colors only. Users must remap loaded filament slots and re-slice. Other printer models require their own project adaptation and validation; no untested printer-specific Gcode is presented as qualified.

Digital back/loading checks are complete within the recorded scope. Physical fit, insertion force, spring response, glue strength and finish remain prototype checks; this is a digital prerelease. The packaging verification does not create new historical/sculptural or physical approval.

Per-design archive names follow `Floral-Instax-Frames-v0.4.0-rc.2-<design-slug>.zip`; full archive `Floral-Instax-Frames-v0.4.0-rc.2-Editable-3MF.zip`; community `Floral-Instax-Frames-v0.4.0-rc.2-Community-Part-1.zip` and `-Part-2.zip`.

Optional process adapters for P1S, P1P, X1C, A1 and A1 mini are built with `--preset-pack --output /absolute/disposable-output`. This small separate archive contains ten importable process-only JSON profiles and instructions, with official vendor inheritance references; these are not claimed native-sliced/physically qualified jobs. It carries no P2S machine Gcode or heat overrides.
