# SPDX-License-Identifier: MIT
"""Package the accepted single-frame sculpture revision and exact slice."""
import hashlib
import json
from pathlib import Path
import shutil
from zipfile import ZipFile, ZIP_DEFLATED
from paths import ROOT, P

ID='06-Shell-and-Acanthus-Sculpted-v4'
study=ROOT/'studies/floral-rococo-1740-1750'
revision=study/'sculpted-shell-v4'
out=Path.home()/'Downloads/Shell-and-Acanthus-Refined'
assert not out.exists(), f'Refusing to overwrite {out}'
report=json.loads((P/'validation'/(ID+'-slicer.json')).read_text())
geometry=json.loads((P/'validation'/(ID+'-geometry.json')).read_text())
assert report['return_code']==0 and report['filament_changes']==[1,0] and not any(report['warning_messages'])
assert geometry['watertight_parts'] and geometry['full_film_concealed'] and geometry['assembly_interference_mm3']<.015
project=P/report['file'];sliced=P/report['sliced_project']
assert hashlib.sha256(project.read_bytes()).hexdigest()==report['sha256']
assert hashlib.sha256(sliced.read_bytes()).hexdigest()==report['sliced_sha256']
assert (revision/'REVIEW.md').is_file(), 'Final actual-mesh reviews must be saved first'
out.mkdir()


def copy(file,relative):
    target=out/relative
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(file,target)


copy(project,'models/'+project.name)
copy(sliced,'sliced/'+sliced.name)
for file in (P/'renders').glob('*.png'):copy(file,'renders/'+file.name)
for file in (P/'validation').glob('*.json'):copy(file,'validation/'+file.name)
copy(revision/'REVIEW.md','REVIEW.md')
copy(revision/'refinement.json','refinement.json')
for name in ['LICENSE','LICENSING.md']:copy(ROOT/name,name)
for file in (ROOT/'LICENSES').glob('*'):copy(file,'LICENSES/'+file.name)
source_files=['build_catalog.py','build_floral_rococo.py','refine_shell_acanthus.py',
              'compare_shell_sculpture.py','render_floral_rococo.py','render_utils.py',
              'render_floral_utils.py','relief_lighting.py','validate_floral_slices.py',
              'paths.py','requirements.txt','printer-settings.json','designs-floral-rococo.json',
              'designs-shell-sculpted-v4.json','package_shell_sculpture.py','LICENSE']
for name in source_files:copy(ROOT/'source'/name,'rebuild/source/'+name)
for relative in ['06-Shell-and-Acanthus-selected.png',
                 'depth-masters/06-Shell-and-Acanthus-sculpture-v1.png',
                 'depth-masters/06-Shell-and-Acanthus-normals-v1.png',
                 'depth-masters/06-Shell-and-Acanthus-surface-height.npy',
                 'depth-masters/06-Shell-and-Acanthus-surface-height.json',
                 'sculpted-shell-v4/'+ID+'-final-height.npy',
                 'sculpted-shell-v4/refinement.json']:
    copy(study/relative,'rebuild/studies/floral-rococo-1740-1750/'+relative)
copy(ROOT/'LICENSE','rebuild/LICENSE')
for file in (ROOT/'LICENSES').glob('*'):copy(file,'rebuild/LICENSES/'+file.name)
readme=f'''# Shell & Acanthus — refined sculpture

2026-11-17. Use this version in place of the first floral Shell & Acanthus prototype. This is a focused refinement of one frame; the other seven designs are unchanged.

Open `sliced/{sliced.name}` in Bambu Studio for the already-sliced two-plate project. The editable native project is `models/{project.name}`. Both contain the matching front and back. Printer profile: Bambu P2S 0.4 mm, PLA, textured PEI. Plate 1 uses white filament 1 for the first 0.36 mm and changes once to black filament 2. Plate 2 is the white back. Confirm actual spool assignments before any print. Reslice for other printers/nozzles/materials.

Front: {report['estimated_minutes'][0]:.1f} minutes, {report['material_g'][0]:.2f} g. Back: {report['estimated_minutes'][1]:.1f} minutes, {report['material_g'][1]:.2f} g. These are slicer estimates. No print has been submitted or started.

Changes: clearer existing curved petal folds on four principal blooms; a rounded raised lip and shallow groove following the upper-left flower's original irregular cup; deeper upper-shell flutes and a softly lifted left shoulder; shallow continuous rail hollow with curved shoulders recessed behind the shell crests. Fine edited channels were rounded after review. The flower outlines, full frame silhouette and modern even mat remain consistent with the parent design.

The white mat and three-magnet back are **exactly identical mesh data** to the previous Shell & Acanthus project, verified in `validation/unchanged-parts.json`. You can reuse that back if already printed. The uncut 86 × 54 mm Instax Mini sheet and nominal 6 × 3 mm magnet arrangement are preserved. Slide the film from the left. Snap four rounded-root forks together gently. Magnet pockets are 6.3 × 3.1 mm with closed floors; let magnet adhesive cure before inserting the photograph.

`renders/Shell-and-Acanthus-Before-After.png` compares actual meshes using identical scale, cameras, materials and lighting. Gold is an inspection material, not a different model. Synthetic picture illustrations are not printed parts. `REVIEW.md` records the independent AI reviews and remaining limitations. This remains a simplified closed-ground bas-relief, not a fully undercut historical carving; the new front has not been physically tested.

Rebuild from the `rebuild/` directory after installing `source/requirements.txt`:

```sh
export BAROQUE_BUILD_DIR="$PWD/build/shell-acanthus-sculpted-v4"
export BAROQUE_DESIGNS_FILE="$PWD/source/designs-shell-sculpted-v4.json"
python source/refine_shell_acanthus.py
python source/build_floral_rococo.py
python source/render_floral_rococo.py
python source/validate_floral_slices.py
```

The saved geometric fields and reference sculptures are included. These edits were made in CAD geometry, with no new image generation or bitmap modification. The original independent artwork was generated with image_gen; no original MakerWorld mesh or user photo was used. Asset/model/documentation license: CC0-1.0 to the extent rights exist. Code: MIT. Application and dependency licenses remain their own.
'''
(out/'README.md').write_text(readme)
manifest={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob('*')) if p.is_file()}
(out/'sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
archive=out.with_suffix('.zip')
with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=6) as z:
    for file in sorted(out.rglob('*')):
        if file.is_file():z.write(file,out.name+'/'+str(file.relative_to(out)))
with ZipFile(archive) as z:assert z.testzip() is None
for relative,digest in manifest.items():assert hashlib.sha256((out/relative).read_bytes()).hexdigest()==digest
print(json.dumps(dict(folder=str(out),archive=str(archive),sliced=str(out/'sliced'/sliced.name),
                      editable=str(out/'models'/project.name),archive_bytes=archive.stat().st_size),indent=2))
