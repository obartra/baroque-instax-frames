# GitHub Pages — renewed experimental collection

The site reads the root [README](../README.md), [current catalog](../catalog/current.json) and design-specific [notes](frame-notes.json). The current consumer version is **v0.4.0-rc.1 — EXPERIMENTAL DIGITAL REVIEW**, with zero physically validated renewed pairs. The prior v0.3.0 remains a separate stable release. The updated `source/write_current_readme.py` refreshes only the marked frame table from this catalog and preserves reviewed release and assembly prose.

Each design page links to a versioned release ZIP containing separate editable front and matching-back projects. No local absolute symlink is a public download. Images use real repository-relative paths to the exact handoff-bound PNGs already retained in the working source; those 32 image files must be tracked for a portable checkout. The builder checks their identity through the catalog verifier and creates responsive lossless WebP derivatives. Front, left oblique, right oblique and bottom views share one selector. Cameras and framing vary, so sizes must be compared numerically.

The hero loads the actual-mesh illustrative rear-assembly demonstration, keeps a still poster during loading and for reduced motion, and plays once when visible. The animation assets and exact input record live in [assets/demo](../assets/demo/README.md). It is not a validated snap or film-insertion motion. This digital demonstration does not prove physical insertion, snaps or print quality. Source, poster and playback verification must match the renewed pair before deployment.

The home page and eight design pages retain distinct search titles, canonical URLs, sharing metadata, CreativeWork/CollectionPage structured data, a sitemap and the Search Console verification tag. No physical review ratings, reproduction authentication or physical qualification are claimed. Release links are pinned to v0.4.0-rc.1; current projects are not the previous two-plate 3MF or STL packs.

## Build and check

Use the existing Pages runtime and its `website/requirements.txt` dependencies:

```sh
python tools/verify_current_catalog.py
python tools/build_pages.py --output /path/to/scratch/site
```

The default output remains `dist/` for the [Pages workflow](../.github/workflows/pages.yml). An explicit output path allows a RAM scratch volume without allocating a second site in the repository. The chosen output folder is replaced during the build; use a dedicated scratch directory. The builder checks nine pages, responsive assets, metadata, anchors, current download links and sitemap coverage. The catalog verifier's optional `--local-artifacts` streams hashes of all 16 local editable aliases when the full working sources are available.

The [Pages workflow](../.github/workflows/pages.yml) builds pushes to main and deploys through GitHub Actions; pull requests build without deployment. A local build, an upload and a publicly available release are distinct states. Check the actual release downloads, deployed content, mobile layout and renewed demonstration after publication.

Code/theme: [MIT](../LICENSES/MIT.txt). Images/docs: [CC0](../LICENSES/CC0-1.0.txt), within the [license scope](../LICENSING.md).
