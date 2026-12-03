# Building and rendering

The eight-frame collection uses editable front/back projects. The [catalog](CURRENT-CATALOG.md) identifies the matching files; the [package manifest](../publishing/v0.4.0-rc.2/release-manifest.json) records their exact identities. Start with those projects when preparing a print, rather than rebuilding the sculpture.

## Verify and package the collection

Run from the repository root:

```sh
python3 publishing/v0.4.0-rc.2/export_release.py --verify-sources
python3 tools/verify_current_catalog.py
python3 tools/verify_release.py --release v0.4.0-rc.2
python3 tools/verify_overflow_release.py --release v0.4.0-rc.2
```

The [packaging guide](../publishing/v0.4.0-rc.2/README.md) describes per-design and complete-collection exports. Preserve the source projects and their normal/negative parts, positions and printer settings. Generate one disposable archive at a time; exporting does not re-slice, upload or print.

## Presentation renders

Use the project's CAD Python environment and run from the repository root:

```sh
python source/frame_release_gallery.py --output /absolute/output-folder
python source/frame_release_fit_diagrams.py --output /absolute/output-folder
python source/frame_release_back_views.py --output /absolute/output-folder
python source/frame_release_gallery.py --output /absolute/output-folder --contact
python source/frame_release_presentation.py animation --output /absolute/output-folder
```

The renderer reads the actual front and matching back geometry and the recorded photo positions. The [animation notes](../assets/demo/README.md) describe camera motion and the illustrated materials. Keep generated output outside source-model directories and check the workspace storage budget before rendering.

## Developing another style

The [frame factory operating card](FRAME-FACTORY-QUICKSTART.md) covers researched concepts, sculptural masters, photo layout, engineering and independent checks. The delivered collection and its recorded evidence remain separate from new work.
