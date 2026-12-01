# SPDX-License-Identifier: MIT
"""Deliver the rounded portrait oval prototype and independent horizontal study."""
import hashlib
import json
import shutil
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from paths import ROOT, P

ID = '10-Compact-Portrait-Oval'
out = Path.home()/'Downloads/Compact-Portrait-Oval'
assert not out.exists(), f'Refusing to overwrite {out}'
geometry = json.loads((P/ID/'validation.json').read_text())
slice_report = json.loads((P/'validation'/(ID+'-slicer.json')).read_text())
assert geometry['full_film_concealed'] and geometry['fused_front_single_volume']
assert geometry['watertight_parts'] and geometry['back_projection_hidden']
assert geometry['assembly_interference_mm3'] < .015
assert slice_report['filament_changes'] == [1, 0]
assert not any(slice_report['warning_messages'])
project = P/slice_report['file']
sliced = P/slice_report['sliced_project']
assert hashlib.sha256(project.read_bytes()).hexdigest() == slice_report['sha256']
assert hashlib.sha256(sliced.read_bytes()).hexdigest() == slice_report['sliced_sha256']
out.mkdir()


def copy(path, relative):
    dest = out/relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, dest)


copy(project, 'models/'+project.name)
copy(sliced, 'sliced/'+sliced.name)
for name in ('white-mat.stl', 'black-ornament.stl', 'back.stl'):
    copy(P/ID/name, 'stl/'+name.replace('white-mat', 'gray-mat'))
for path in (P/'renders').glob('*.png'):
    copy(path, 'renders/'+path.name)
for path in (P/'validation').glob('*.json'):
    copy(path, 'validation/'+path.name)
copy(P/ID/'slicer-final.log', 'validation/slicer-debug.log')
copy(ROOT/'studies/independent-horizontal-oval/horizontal-oval-diagonal-v1.png',
     'concepts/Horizontal-Oval-New-Composition.png')
copy(ROOT/'studies/independent-horizontal-oval/generation-prompt.json',
     'concepts/Horizontal-Oval-Generation-Prompt.json')
for name in ('LICENSE', 'LICENSING.md'):
    copy(ROOT/name, name)
for path in (ROOT/'LICENSES').glob('*'):
    copy(path, 'LICENSES/'+path.name)
for name in ('build_catalog.py', 'build_floral_rococo.py', 'paths.py', 'requirements.txt',
             'requirements-depth.txt', 'printer-settings.json', 'designs-compact-portrait-oval.json',
             'render_utils.py', 'render_floral_utils.py', 'relief_lighting.py',
             'render_floral_rococo.py', 'finalize_portrait_oval.py', 'reconstruct_floral_surface.py',
             'estimate_floral_depth.py', 'validate_floral_slices.py', 'package_portrait_oval.py'):
    copy(ROOT/'source'/name, 'rebuild/source/'+name)
for path in (ROOT/'studies/compact-portrait-oval-3d').iterdir():
    if path.is_file():
        copy(path, 'rebuild/studies/compact-portrait-oval-3d/'+path.name)
copy(ROOT/'studies/rounded-oval-pair/portrait-oval-rounded-v1.png',
     'rebuild/studies/rounded-oval-pair/portrait-oval-rounded-v1.png')
w, h = geometry['front_dimensions_mm'][:2]
readme = f'''# Compact Portrait Oval — prototype

The approved rounded portrait composition is implemented as drawing-guided
2.5D sculptural relief with exact CAD photo, mat, clip and magnet geometry.
This is a contemporary floral Rococo-inspired design, not an antique reproduction
or a multi-view 3D scan. The actual-mesh renders show the delivered geometry.

Front: {w:.1f} × {h:.1f} mm, maximum height {geometry['front_bounds_mm'][1][2]:.1f} mm
above the print bed. Assembled depth: {geometry['assembled_depth_mm']:.1f} mm.
The full uncut 54 × 86 mm Instax Mini paper is concealed. The exact 44 × 60 mm
elliptical image aperture displays {geometry['image_area_visible_percent']:.1f}%
of the nominal image area: the oval masks the image corners without cutting film.
The gray mat has a 6.5 mm constant geometric offset and only 0.36 mm layer height.
Its clean boundary is intentional: there are no melted-looking petals over it.

## Open and print

Open `models/{project.name}` as a Bambu Studio project.
It contains TWO matching pieces on TWO plates, with three PLA material slots:
1. Gray internal mat, front plate only.
2. Black ornament, front plate only.
3. White back, back plate only.

The front uses one gray-to-black color change, and the back is single-color.
Choose actual spool assignments before printing. Use this new matched back;
the clip locations differ from earlier oval designs. The supplied slice is
for P2S / 0.4 mm nozzle / PLA / textured PEI. Reslice for different equipment.
Front estimate: {slice_report['estimated_minutes'][0]} min / {slice_report['material_g'][0]} g.
Back estimate: {slice_report['estimated_minutes'][1]} min / {slice_report['material_g'][1]} g.
The project was sliced locally only. No print was submitted or started.

The separate STL mat and ornament share an origin. Import them together as
parts of one multicolor front; do not arrange them as independent objects.

## Assemble

Glue three 6 × 3 mm round magnets into the back's 6.3 × 3.1 mm pockets and
let the adhesive cure. Snap the EMPTY front and matching back together.
Slide the full portrait photo upward from the bottom, narrow edge first,
wide caption border last, to its stop. Do not cut the instant film.
The [illustrated guide](https://github.com/obartra/baroque-instax-frames#print-and-assemble)
shows this same assembly sequence; the portrait opening faces downward for loading.

## Checks and limits

Geometry checks passed: watertight parts and one fused front; four snap
engagements and closed roofs; no assembly interference; full paper concealment;
±0.6 mm image-alignment checks; clear photo channel through 28 insertion positions;
three open magnet pockets with closed floors; and a rear projection hidden
inside the frame outline. The slicer returned success with empty per-plate
warnings. Its raw debug log is included: it records T65535 postamble parser
messages and one floating-fill diagnostic despite successful export.
Rounded-root fork clips retain the earlier gentler PLA geometry. Physical fit,
durability and fine flower texture are not yet verified by a printed prototype.
The carving is connected supported relief, rather than free-standing thin petals.

`concepts/Horizontal-Oval-New-Composition.png` is a separate NEW horizontal study,
not a horizontal adaptation of this portrait sculpture and not a printable model.

## Source and licensing

Assets, models and documentation: CC0-1.0 to the extent rights exist. Code: MIT.
Original independent artwork uses built-in image generation; no MakerWorld mesh
or personal photograph was used. Full prompts and sculpture/normal inputs are
included. Dependencies and Bambu Studio retain their own licenses.

The saved surface field is enough to rebuild without running depth estimation:

```sh
cd rebuild
export BAROQUE_BUILD_DIR="$PWD/build/compact-portrait-oval"
export BAROQUE_DESIGNS_FILE="$PWD/source/designs-compact-portrait-oval.json"
python source/build_floral_rococo.py
python source/finalize_portrait_oval.py
python source/validate_floral_slices.py
```

Install `source/requirements.txt` first. Optional inference scripts require the
separate depth requirements and Python environment. The 3MF includes the saved
P2S process/material snapshot. No printer connection is needed for local slicing.
'''
(out/'README.md').write_text(readme)
manifest = {str(path.relative_to(out)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(out.rglob('*')) if path.is_file()}
(out/'sha256.json').write_text(json.dumps(manifest, indent=2)+'\n')
archive = out.with_suffix('.zip')
with ZipFile(archive, 'w', ZIP_DEFLATED, compresslevel=6) as z:
    for path in sorted(out.rglob('*')):
        if path.is_file():
            z.write(path, out.name+'/'+str(path.relative_to(out)))
with ZipFile(archive) as z:
    assert z.testzip() is None
for relative, digest in manifest.items():
    assert hashlib.sha256((out/relative).read_bytes()).hexdigest() == digest
print(json.dumps(dict(folder=str(out), archive=str(archive), editable=str(out/'models'/project.name),
                      sliced=str(out/'sliced'/sliced.name), files=len(manifest),
                      archive_bytes=archive.stat().st_size), indent=2))
