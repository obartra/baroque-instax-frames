# SPDX-License-Identifier: MIT
"""Deliver the checked compact prototype, source, actual renders and slice."""
import hashlib
import json
import shutil
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from paths import ROOT, P

ID='09-Compact-Shell-and-Acanthus'
out=Path.home()/'Downloads/Compact-Shell-and-Acanthus'
study=ROOT/'studies/compact-shell-acanthus'
assert not out.exists(), f'Refusing to replace {out}'
geometry=json.loads((P/ID/'validation.json').read_text())
slice_report=json.loads((P/'validation'/(ID+'-slicer.json')).read_text())
assert geometry['full_film_concealed'] and geometry['clear_aperture_preserved']
assert geometry['watertight_parts'] and geometry['fused_front_single_volume']
assert geometry['assembly_interference_mm3']<.015
assert slice_report['filament_changes']==[1,0] and not any(slice_report['warning_messages'])
project=P/slice_report['file'];sliced=P/slice_report['sliced_project']
assert hashlib.sha256(project.read_bytes()).hexdigest()==slice_report['sha256']
assert hashlib.sha256(sliced.read_bytes()).hexdigest()==slice_report['sliced_sha256']
assert (study/'REVIEW.md').is_file()
out.mkdir()


def copy(file,relative):
    dest=out/relative;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,dest)


copy(project,'models/'+project.name)
copy(sliced,'sliced/'+sliced.name)
for file in (P/'renders').glob('*.png'):copy(file,'renders/'+file.name)
for file in (P/'validation').glob('*.json'):copy(file,'validation/'+file.name)
copy(study/'REVIEW.md','REVIEW.md')
for name in ['LICENSE','LICENSING.md']:copy(ROOT/name,name)
for file in (ROOT/'LICENSES').glob('*'):copy(file,'LICENSES/'+file.name)
for name in ['build_catalog.py','build_floral_rococo.py','paths.py','requirements.txt',
             'requirements-depth.txt','printer-settings.json','designs-compact-shell.json',
             'render_utils.py','render_floral_utils.py','relief_lighting.py','render_floral_rococo.py',
             'reconstruct_floral_surface.py','estimate_floral_depth.py','validate_floral_slices.py']:
    copy(ROOT/'source'/name,'rebuild/source/'+name)
for file in study.iterdir():
    if file.is_file():copy(file,'rebuild/studies/compact-shell-acanthus/'+file.name)
copy(ROOT/'LICENSE','rebuild/LICENSE')
for file in (ROOT/'LICENSES').glob('*'):copy(file,'rebuild/LICENSES/'+file.name)
w,h=geometry['front_dimensions_mm'][:2]
readme=f'''# Compact Shell & Acanthus — prototype

Front {w:.1f} × {h:.1f} mm, with the full uncut 86 × 54 mm Instax Mini concealed.
The visible image opening remains 60 × 44 mm and the inner mat has a constant
6.5 mm geometric offset. The two upper flowers intentionally overlap that mat;
their varied petals conceal the former round supports. This is a contemporary
Louis XV–inspired frame, not a period reproduction.

Sunflower-like centers use connected low seed texture. The explicit CAD disks
rise at most 0.64 mm above the saved petal bowls, with no free-standing stalks
or large ball-shaped lobes. Fine texture may soften with a 0.4 mm nozzle.

Open `models/{project.name}` as a project in Bambu Studio. It contains both
matching parts on two plates. **Print the new matching back as well:** the four
clips have moved inward, so the previous large back is incompatible. The back
still accepts three glued 6 × 3 mm round magnets in 6.3 × 3.1 mm pockets.
Do not cut the film. Snap the empty frame together, then insert the photo from
the left, narrow border first and wide caption border last, to the firm stop.
The [illustrated assembly guide](https://github.com/obartra/baroque-instax-frames#print-and-assemble)
shows the same two-piece slide-in assembly sequence.

The editable project uses the inherited light/black filament slots. Assign
filament 1 to gray for a gray mat and matching back, or white for a white mat
and back; filament 2 is black. The comparison render uses gray. The front's
light layer is only 0.36 mm, followed by a single change to black.
To keep a white back with a gray mat, assign gray for plate 1 and white for
plate 2 when selecting the actual spools for each separate print.

`sliced/{sliced.name}` is the locally checked P2S 0.4 mm PLA/textured PEI slice.
Front: {slice_report['estimated_minutes'][0]} minutes / {slice_report['material_g'][0]} g.
Back: {slice_report['estimated_minutes'][1]} minutes / {slice_report['material_g'][1]} g.
These are estimates. Check actual spool assignments and reslice for other
equipment. **This compact prototype was sliced only; no print was submitted.**

The validation folder records watertight geometry, a single fused front,
four snap engagements and closed socket roofs, photo clearance at 28 insertion
positions, ±0.6 mm image alignment checks, magnet floors, concealed rear
projection, and the two-plate slice with no reported warnings. Fit and clip
durability remain untested physically. Keep loose magnets away from children
and pets; let suitable magnet adhesive cure before loading film.

`renders/Compact-Shell-Comparison.png` compares actual meshes at the same
physical scale. Gold is an inspection material, and the picture is a synthetic
illustration. `REVIEW.md` records the AI historian and product designer reviews.
`renders/Flower-Support-Section.png` shows a real mesh section beneath a flower.
It depicts the closed CAD volume; the supplied slice uses shells and 15% infill.

To rebuild, install `rebuild/source/requirements.txt`, work inside `rebuild/`,
then run:

```sh
export BAROQUE_BUILD_DIR="$PWD/build/compact-shell"
export BAROQUE_DESIGNS_FILE="$PWD/source/designs-compact-shell.json"
python source/build_floral_rococo.py
python source/render_floral_rococo.py
python source/validate_floral_slices.py
```

The saved surface is sufficient to rebuild the mesh. Optional depth/normal
reconstruction scripts and exact generation prompts are also included. This
is estimated 2.5D relief plus explicit CAD mechanics, not a multi-view 3D scan.
Built-in imagegen generated the independent art; no MakerWorld mesh or personal
photo was used. Assets/models/documentation: CC0-1.0 to the extent rights exist.
Code: MIT. Dependency and application licenses remain their own.
'''
(out/'README.md').write_text(readme)
manifest={str(file.relative_to(out)):hashlib.sha256(file.read_bytes()).hexdigest()
          for file in sorted(out.rglob('*')) if file.is_file()}
(out/'sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
archive=out.with_suffix('.zip')
with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=6) as z:
    for file in sorted(out.rglob('*')):
        if file.is_file():z.write(file,out.name+'/'+str(file.relative_to(out)))
with ZipFile(archive) as z:assert z.testzip() is None
for relative,digest in manifest.items():assert hashlib.sha256((out/relative).read_bytes()).hexdigest()==digest
print(json.dumps(dict(folder=str(out),archive=str(archive),editable=str(out/'models'/project.name),
                      sliced=str(out/'sliced'/sliced.name),archive_bytes=archive.stat().st_size),indent=2))
