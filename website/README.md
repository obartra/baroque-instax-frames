# GitHub Pages

A small static site built from the root [README](../README.md), using the
[Segmental Arch project icon](../assets/brand/README.md) and the current catalog
images. It has no framework, hosted database, tracking or external fonts.

## One source of content

`tools/build_pages.py` reads the README on every build. The frame table, model
links, print settings, illustrated steps, photo-fit explanation and license
sections are not copied into a second set of page content. `source/write_current_readme.py` refreshes the marked model table from the catalog while preserving the original README prose. Direct README edits are reflected in the next site build.

The theme and navigation live here. The hero uses a small pre-rendered actual-mesh
video: it starts on the still poster, pulls back and turns around, removes and
reinserts the photo, then returns to the identical close front pose. The 16-second
sequence plays once when visible. A still overlay stays in place until a decoded
video frame is ready and returns at the end, avoiding a blank loading swap.
The poster and first/last source frames are pixel-identical. Reduced-motion
visitors get the still poster. There are no animation buttons or native video controls.
JavaScript turns the README's individual view links into one shared selector
above the collection. Front, Angled, Back and Photo fit update all eight previews
and their enlargement links together. Native radio controls support keyboard
navigation. Without JavaScript, the individual image links and downloads remain
available. JavaScript attaches the video sources only when the intro is visible and reduced
motion is not requested. The still has a high-priority image preload; offscreen
and reduced-motion visits do not fetch the video. The animation uses the current front and matching back.

The assembly guide and each design page link to public print-sharing pages
and the repository print/fit template. Design-specific report links prefill
the issue title; opening a link does not submit anything.

## Search and sharing

The collection has a descriptive Instax Mini search title, a canonical URL,
Open Graph and large-card sharing metadata, and CollectionPage / ItemList
structured data. The wide sharing preview is rendered from the current
Segmental Arch model by `source/render_social_preview.py`.

The README's shape guide compares the visible image area for rectangles, shaped
corners and ovals; its rounded percentages come from the checked catalog. Each
design page gives its own crop percentage and three visual alternatives, with
context about orientation and crop rather than a list of every other design.
Comparison choices live in `frame-notes.json` and are checked for valid targets.

Eight static design pages under `frames/<slug>/` are generated from
`catalog/current.json` and the design-specific notes in `frame-notes.json`.
Dimensions, depth, print-time estimates, file links and views come from the
catalog. These pages have distinct titles, descriptions and CreativeWork file
metadata; they do not claim commercial offers or review ratings. The catalog
links to them, and `sitemap.xml` includes all nine canonical URLs. The build
checks metadata, JSON-LD, internal page/asset links, downloads and the sitemap.
The sitemap also lists the current four render views on each design page and
the collection overview and intro still. These 34 image entries point to the
same full-size assets shown on the site. Builds check that each asset exists.
Page metadata identifies a representative image, with explicit social image
dimensions and alternative text for the design pages.

The Google Search Console verification meta tag lives in the home template and
must remain present after verification. The site's project-directory
`robots.txt` is not the host-root robots file; submit the sitemap in Search
Console to make discovery explicit. The site adds no visitor-tracking script.
3MF downloads point to versioned release ZIPs containing the front and matching back projects. The catalog separates `presentation_views` (original gold/white gallery styling) from the unchanged engineering review views. Source and detailed
documentation links open the corresponding repository files.

## Build locally

```sh
python -m venv .venv-pages
.venv-pages/bin/pip install -r website/requirements.txt
.venv-pages/bin/python tools/build_pages.py
python -m http.server 8000 --directory dist
```

Open `http://localhost:8000`. The generated `dist/` folder is ignored by Git.
The build validates image files, section anchors and all eight model links.
Image, video, CSS and JavaScript filenames include their content hashes to avoid
serving an older cached version after a new deployment.
Only the used image assets are packaged, as lossless WebP derivatives. Responsive
320, 480, 640 and 960 pixel variants let phones and catalog cards load smaller previews;
Mobile `sizes` values follow the actual 88% content width and two-column card
gaps; enlargement links still open the full-size site image. The shared view selector
updates these responsive sources along with each preview. Original
renders and model files remain unchanged. The page paper is the same
`#f6f4ee` as the front/angled render canvases. Rear and rear-fit views use that same canvas; assembly illustrations
have their own matching surrounds. No image is recolored to match the theme.

## Automatic publishing

The current gallery is rendered from frozen front meshes, Boolean-resolved
matching backs and the bound RC2 photo registration. Rebuild display candidates
in the existing CAD environment with `source/frame_release_gallery.py --output
<candidate-folder>`, then run `source/frame_release_fit_diagrams.py --output
<candidate-folder>` and the gallery command again with `--contact`. Do not
regenerate models or the insertion animation for this operation.

Front remains the unchanged orthographic view. Angled uses the original 220 mm
perspective camera with equal physical axes and a whole-object crop check.
Back shows the separate matching back and its installed magnets. Photo fit is
an assembled rear technical diagram: subdued actual-front silhouette, literal
carrier contours, dashed whole-film boundary and the registered entry arrow.
The collection overview uses its own shallow perspective view. Review all eight
at card and full sizes before promoting the images and catalog view hashes;
`publishing/v0.4.0-rc.2/gallery-correction/promote_gallery.py` checks the scoped
review and preserves all non-view catalog fields, site copy/style and animation.

[The Pages workflow](../.github/workflows/pages.yml) builds on every push to
`main` and deploys the static output to
<https://obartra.github.io/baroque-instax-frames/>. Pull requests build and check
the page without publishing. GitHub Pages must use the GitHub Actions build type.
The deployment environment exposes the live URL in GitHub Actions.

Code and theme: [MIT](../LICENSES/MIT.txt). Project images and documentation:
[CC0](../LICENSES/CC0-1.0.txt), within the project's [license scope](../LICENSING.md).
