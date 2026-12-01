# Renewed Segmental Arch assembly illustration

[![Renewed Segmental Arch with simulated coastal photograph](photo-insertion-poster.png)](photo-insertion.mp4)

[MP4](photo-insertion.mp4) · [WebM](photo-insertion.webm) · [Contact sheet](contact-sheet.png) · [Exact sources and motion](render-record.json)

This eight-second animation uses the **renewed December 1 Segmental Arch** and
its actual matching back. It replaces the obsolete v0.3.0 insertion movie.
All three current positive front volumes are included: source hashes beginning
`63533b7`, `423c3a7`, and `99c5146`; matching back `6468227`. The complete geometry
is rendered at each camera pose without simplification, image retouching or
invented locking parts.

The camera turns from the front to a rear three-quarter view. The actual back
moves rearward, followed by the separate film; the film and back return, then
the camera returns to the opening pose. This is **illustrative exploded
assembly of digitally reviewed geometry**, not physical insertion or snap-lock
proof. No spring deformation, snap force or collision-free assembly path is
claimed. Printing is not authorized by this animation.

The full 54 × 86 mm film is shown at the nominal 1.2 mm room thickness, with the
registered 46 × 62 mm image. This is a room-sized illustrative sheet, not a
measurement of physical film thickness. The working room remains
54.3 × 86.3 × 1.2 mm (portrait rotation of 86.3 × 54.3 × 1.2 mm). The registered
image and sheet positions come from the current masking configuration. The
full film box is depth-tested against the actual meshes at every frame.
The photograph is the cached [AI-simulated coastal image](../brand/README.md).

Intended materials follow the current native height plan: Gray from the bed
through Z = 0.36 mm, Black above that plane, and a Black back. Exact planar
triangle partition changes display material only. Lighting is illustrative,
not calibrated physical PLA appearance.

The poster and first/last unencoded frames are pixel-identical. The video has
no audio, is 448 × 448 pixels at 12 fps, and retains the existing website asset
names. MP4 and WebM are compressed delivery copies; the sources and output
hashes, every frame pose, replaced asset hashes and rendering limitations are
recorded in [render-record.json](render-record.json).

Rebuild from the repository root with the existing numerical runtime and FFmpeg:

```sh
python3 source/frame_factory_python.py source/render_insertion_animation.py --output /Volumes/FrameFactoryPilotRAM/renewed-demo
```

The renderer checks the storage budget, validates source hashes and installed
poses, and streams frames directly to FFmpeg without retaining a frame cache.
Use a temporary output directory, inspect it, and replace the published media
as a separate authorized operation. `FFMPEG` can select another executable.

Render assets and documentation: [CC0](../../LICENSES/CC0-1.0.txt), within the
project's [license scope](../../LICENSING.md). Rendering code:
[MIT](../../LICENSES/MIT.txt).
