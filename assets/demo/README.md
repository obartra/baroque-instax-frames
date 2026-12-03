# Photo insertion demo

[![Actual Segmental Arch with simulated coastal photo](photo-insertion-poster.png)](https://obartra.github.io/baroque-instax-frames/#top)

[Watch on the project website](https://obartra.github.io/baroque-instax-frames/#top)
· [MP4](photo-insertion.mp4) · [WebM](photo-insertion.webm)

This is a render of the actual current Segmental Arch and its matching back.
The complete 54 × 86 mm film sheet translates upward through the bottom entry;
its front plane is depth-tested against the assembled model. For this exact
Segmental registration, the image lies 4 mm below the sheet center: its wide
white border is above the image and enters first from below. This differs from
the older demo's film orientation; the registered photograph is not moved to
fit the old caption. The photograph is the cached
[AI-simulated coastal image](../brand/README.md).

The 16-second sequence opens on a close front three-quarter pose, holds, moves
back and turns to the rear. The film slides out, pauses, and slides back in.
The camera then turns forward and moves closer to the exact opening pose.
Each orbit view is rendered from the actual model, with the front photo, paper
back and sheet edges depth-tested against the assembly. The motion has no
deformation, overshoot or invented photo latch.

The poster and first/last unencoded frames are pixel-identical, checked during
rendering. The website keeps the poster over the video until a decoded frame is
ready, crossfades into playback, and restores the same poster at the end.
It plays once when visible. The video sources are attached only when needed;
offscreen and reduced-motion visitors do not load video data. Reduced-motion
visitors see the still poster.
There are no animation buttons or native video controls. The video has no audio.

Rebuild in the project's CAD Python environment, with FFmpeg installed:

```sh
python source/frame_release_presentation.py animation --output assets/demo
```

Run this from the repository root with FFmpeg available on `PATH`. The current
renderer reads the [bound photo registration](../../publishing/v0.4.0-rc.2/PHOTO-REGISTRATION.json),
frozen N3 front and repaired matching back. It applies the original camera,
easing, timing and crop from `source/render_insertion_animation.py`; that older
script is the motion baseline, not the current geometry entry point. Back
negative volumes and installed poses are preserved. Mesh/depth buffers remain
in memory; frames stream directly to the encoders without a frame-cache tree.
The image is 46 × 62 mm within the uncut 54 × 86 × 1.16 mm film.
[Camera, registration, motion and output hashes](current-render-record.json).

This is an actual-mesh presentation, not a physical insertion test. The
[paired digital scope](../../deliverables/slide-in-back-repair-2026-12-02/README.md)
and prototype limitations remain applicable. Gold/white presentation does not
change the saved gray/black print projects. The corrected demo uses a fixed white
finish on rear-facing frame facets and the carrier, with gold front carving and
a white mat. This is an illustrative finish; tiny gold side-edge glints remain
where facets are not rear-facing. The paper follows the exact nominal bottom
loading route checked in the [current review](../../publishing/v0.4.0-rc.2/video-correction/NEW-CORRECTED-VIDEO-REVIEW.json).

Render assets and documentation: [CC0](../../LICENSES/CC0-1.0.txt), within the
project's [license scope](../../LICENSING.md). Rendering code: [MIT](../../LICENSES/MIT.txt).
