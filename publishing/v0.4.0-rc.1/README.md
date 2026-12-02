> Withdrawn draft: the renewed pairs require correction to the original four-peg backs and photo-loading route. These archives are retained as development history, not current print downloads. See [current catalog status](../../docs/CURRENT-CATALOG.md).

# Experimental digital release packaging

`release-manifest.json` is the portable, versioned record for v0.4.0-rc.1. It identifies exact frozen editable projects and their retained model/settings resources, with 0 physically validated renewed pairs. Release notes are in `RELEASE-NOTES.md`.

Validate the portable manifest:

```sh
python3 publishing/v0.4.0-rc.1/export_release.py
```

Validate all exact local source files, actual editable project ZIP structures and all recorded complete model/settings resources:

```sh
python3 publishing/v0.4.0-rc.1/export_release.py --verify-sources
```

Build one design or all eight into an output directory outside the capped repository. Input symlinks are dereferenced and copied as exact regular files; project bytes are checked while streaming. The output is read back and checked before its SHA256 sidecar is written. Outer archives use ZIP_STORED because the 3MF projects are already compressed.

```sh
python3 publishing/v0.4.0-rc.1/export_release.py --design all --output /Volumes/FrameFactoryPilotRAM/Release-v0.4.0-rc.1
python3 publishing/v0.4.0-rc.1/export_release.py --design floral-corners --output /Volumes/FrameFactoryPilotRAM/Release-v0.4.0-rc.1
python3 publishing/v0.4.0-rc.1/export_release.py --verify-archive /absolute/path/Floral-Instax-Frames-v0.4.0-rc.1-floral-corners.zip
```

The sixteen projects total 290,133,249 bytes. Reserve at least 292 MB for the aggregate and at least 59 MB for the largest individual pair, plus the storage policy's safety margin. Build/upload/remove archives sequentially rather than retaining both aggregate and every individual archive. The tool refuses repository output and never uploads or deletes source artifacts.

CI without local research files validates the self-contained versioned manifest. `--verify-sources` is an explicit additional local integrity check, not an assertion that all large source files are committed. The archived v0.2/v0.3 verifiers remain available with `--release legacy` or `--release v0.3.0` respectively.

For community sites that reject Markdown, JSON or extensionless ZIP members, use the platform variant:

```sh
python3 publishing/v0.4.0-rc.1/export_release.py --design all --platform --output /Volumes/FrameFactoryPilotRAM/Release-v0.4.0-rc.1
```

This produces `Floral-Instax-Frames-v0.4.0-rc.1-Community-3MF.zip` with the same sixteen exact 3MF projects, per-design README.txt and SHA256SUMS.txt, and root README.txt, SHA256SUMS.txt, release-manifest.txt and LICENSE.txt. All member filenames end in .3mf or .txt. LICENSE.txt reproduces the repository's CC0 model/documentation license and distinguishes MIT source tooling; source code is not included. The GitHub archive remains unchanged.

For a 256 MB community-site limit, split the collection into two four-design archives:

```sh
python3 publishing/v0.4.0-rc.1/export_release.py --design all --platform --part 1 --output /Volumes/FrameFactoryPilotRAM/Release-v0.4.0-rc.1
python3 publishing/v0.4.0-rc.1/export_release.py --design all --platform --part 2 --output /Volumes/FrameFactoryPilotRAM/Release-v0.4.0-rc.1
```

Part 1 contains Acanthus Gallery, Canted Octagon, Botanical Garland and Cushion Cartouche; Part 2 contains Floral Corners, Landscape Oval, Portrait Oval and Segmental Arch. Each ZIP has its own TXT guide, exact project checksum list, full-collection manifest and CC0 license. Build/upload/remove one part at a time when retaining the full community archive in RAM.
