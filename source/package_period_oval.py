# SPDX-License-Identifier: MIT
"""Package the checked period-grounded oval, source and local-only slice."""
import hashlib
import json
import shutil
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from paths import ROOT, P

ID = '11-Period-Floral-Portrait-Oval'
out = Path.home()/'Downloads/Period-Floral-Portrait-Oval'
assert not out.exists(), f'Refusing to overwrite {out}'
g = json.loads((P/ID/'validation.json').read_text())
s = json.loads((P/'validation'/(ID+'-slicer.json')).read_text())
audit = json.loads((P/'validation'/(ID+'-back-toolpaths.json')).read_text())
assert all(g[k] for k in ('watertight_parts', 'full_film_concealed',
                         'clear_aperture_preserved', 'fused_front_single_volume', 'back_projection_hidden'))
assert g['assembly_interference_mm3'] < .015
assert s['return_code'] == 0 and s['filament_changes'] == [1, 0]
assert not any(s['warning_messages']) and not s['print_started']
assert not audit['missing_cross_section_components'] and not audit['missing_functional_regions']
assert audit['gcode_sha256'] == hashlib.sha256((P/ID/'slice-final/plate_2.gcode').read_bytes()).hexdigest()
project, sliced = P/s['file'], P/s['sliced_project']
assert hashlib.sha256(project.read_bytes()).hexdigest() == s['sha256']
assert hashlib.sha256(sliced.read_bytes()).hexdigest() == s['sliced_sha256']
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
copy(P/ID/'prior-back-compatibility.json', 'validation/prior-back-compatibility.json')
for name in ('LICENSE', 'LICENSING.md'):
    copy(ROOT/name, name)
for path in (ROOT/'LICENSES').glob('*'):
    copy(path, 'LICENSES/'+path.name)
for name in ('build_catalog.py', 'build_floral_rococo.py', 'paths.py', 'requirements.txt',
             'requirements-depth.txt', 'printer-settings.json', 'designs-period-portrait-oval.json',
             'render_utils.py', 'render_floral_utils.py', 'relief_lighting.py',
             'render_floral_rococo.py', 'finalize_portrait_oval.py', 'reconstruct_floral_surface.py',
             'estimate_floral_depth.py', 'refine_period_oval.py', 'validate_floral_slices.py',
             'verify_back_toolpaths.py', 'package_period_oval.py'):
    copy(ROOT/'source'/name, 'rebuild/source/'+name)
for path in (ROOT/'studies/period-grounded-ovals').rglob('*'):
    if path.is_file():
        copy(path, 'rebuild/studies/period-grounded-ovals/'+str(path.relative_to(ROOT/'studies/period-grounded-ovals')))
w, h = g['front_dimensions_mm'][:2]
log = (P/ID/'slicer-final.log').read_text()
diagnostics = ('The debug log contains additional diagnostics; review it with the supplied slice.\n'
               if log.strip() else '')
readme = f'''# Period Floral Portrait Oval — prototype

Historically grounded French floral Rococo design, informed by documented
early/mid Louis XV carving. The visible front is a new oval composition. The
Instax support, clips, magnets and printed material are modern adaptations.

Front: {w:.1f} × {h:.1f} mm, maximum height {g['front_bounds_mm'][1][2]:.1f} mm above
the print bed; assembled depth {g['assembled_depth_mm']:.1f} mm. Full uncut
54 × 86 mm Instax Mini film is concealed. The exact 44 × 60 mm elliptical
opening shows {g['image_area_visible_percent']:.1f}% of the nominal image area;
the oval masks picture corners without requiring film cutting.
The clean gray mat is a constant 6.5 mm offset and only 0.36 mm thick.

## Files and printing

Open `models/{project.name}` as a Bambu Studio project.
Two plates contain two matching pieces:
- Front: slot 1 gray mat, then slot 2 black ornament, with one color change.
- Back: slot 3 white PLA, with no color changes.

Use the supplied matching back. The previous Compact Portrait Oval back fits
the snap positions mechanically but can show beyond this new silhouette.
A black back is an optional spool-color choice if side-view contrast matters;
white remains the saved default. Assign actual spools before printing.

The supplied sliced project is for P2S / 0.4 mm nozzle / PLA / textured PEI:
front {s['estimated_minutes'][0]} min / {s['material_g'][0]} g;
back {s['estimated_minutes'][1]} min / {s['material_g'][1]} g.
Local slicing completed with empty per-plate warning messages.
{diagnostics}No print was submitted or started. Reslice for other equipment.
The separate gray and black STL meshes share an origin and form a single front;
import them together as parts, not as independently arranged objects.

## Assembly

Glue three 6 × 3 mm round magnets into the rear 6.3 × 3.1 mm pockets and let
the adhesive cure. Snap the EMPTY front and back together, then insert the full
portrait photo upward from the bottom, narrow border first and caption border
last, to the firm stop. Keep the instant film uncut.
The [illustrated assembly guide](https://github.com/obartra/baroque-instax-frames#print-and-assemble)
shows the same two-piece slide-in sequence.

## Sculpture and checks

Estimated depth/normal reconstruction provides the relief foundation. The saved
CAD field then articulates existing broad flower folds and shell flutes, recesses
selected carved grounds and retains tested socket roofs. A narrow curved inner
moulding separates the sculpture from the uninterrupted mat. Motif positions and
the exact photo opening are preserved. This is closed, column-supported sculptural
relief, with no free-standing stamens or true carved undercuts. It is not a scan
or a literal reconstruction of a documented antique oval.

Geometry checks passed: watertight parts and single fused front, four snap
engagements and closed roofs, no assembly interference, film clearance at 28
insertion positions, ±0.6 mm image alignment checks, three clear magnet pockets
with closed floors, and a hidden front-view back projection. The raw reports and
slicer log are included. Separate plate slices localized the floating-fill debug
diagnostic to the back; the front did not emit it. A CAD/toolpath comparison at
all {audit['layers_checked']} back layers found no omitted cross-section islands
above 0.12 mm² and no missing functional fork, spring or magnet regions. The
minimum functional-region path-buffer coverage was {100*audit['minimum_functional_coverage']:.1f}%.
This verifies path presence, not exact extrusion volume or structural strength.
`renders/Back-Toolpath-Sections.png` shows four representative sections.
Physical fit, clip durability, magnetic stability and
fine carving resolution remain untested. White backing can be visible obliquely.

## Historical source and rights

The primary visual carving reference is The Metropolitan Museum of Art,
1971.206.34: *Picture frame (cadre)*, design attributed to Juste Aurèle Meissonnier,
French, ca. 1735, carved and gilded beechwood:
https://www.metmuseum.org/art/collection/search/209073
The Met identifies the supplied reference photograph as public domain.
Its rectangular design informs carving vocabulary; this oval does not copy its
outline, heraldic program or dimensions. Getty's *Louis Style: French Frames,
1610–1792* guide, particularly the Louis XV section, informed floral/shell/scroll
relationships: https://www.getty.edu/art/exhibitions/french_frames/LFF_Online_Gallery_Graphics.pdf

New models, generated assets and documentation: CC0-1.0 to the extent rights exist.
Code: MIT. The Met reference retains its public-domain identification. Other
linked source texts and software retain their own rights. No MakerWorld mesh
or personal photograph was used. Exact image-generation prompts, sources and
review records are included under `rebuild/studies/period-grounded-ovals`.

## Rebuild

Install `rebuild/source/requirements.txt`, then:
```sh
cd rebuild
export BAROQUE_BUILD_DIR="$PWD/build/period-portrait-oval"
export BAROQUE_DESIGNS_FILE="$PWD/source/designs-period-portrait-oval.json"
python source/build_floral_rococo.py
python source/finalize_portrait_oval.py
python source/validate_floral_slices.py
python source/verify_back_toolpaths.py
```
The final saved surface field is sufficient; no image generation or depth model
is needed for rebuilding. Optional inference/refinement scripts are included.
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
for name, digest in manifest.items():
    assert hashlib.sha256((out/name).read_bytes()).hexdigest() == digest
print(json.dumps(dict(folder=str(out), archive=str(archive), editable=str(out/'models'/project.name),
                      sliced=str(out/'sliced'/sliced.name), files=len(manifest),
                      archive_bytes=archive.stat().st_size), indent=2))
