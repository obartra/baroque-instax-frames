# SPDX-License-Identifier: MIT
"""Package the reviewed Botanical Garland prototype without replacing releases."""
import hashlib
import json
import shutil
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from paths import ROOT, P

ID='16-Rocaille-Botanical-Garland-Sculpted-v3'
OLD='16-Rocaille-Botanical-Garland'
STUDY=ROOT/'studies/botanical-sculpture-v3'


def main():
    dest=Path.home()/'Downloads/Botanical-Garland-Sculpted-Petals'
    archive=dest.with_suffix('.zip')
    assert not dest.exists() and not archive.exists(), 'Preserve existing deliveries'
    geometry=json.loads((P/ID/'validation.json').read_text())
    sliced=json.loads((P/'validation'/(ID+'-slicer.json')).read_text())
    review=json.loads((STUDY/'final-review.json').read_text())
    assert review['historian']=='accepted_for_prototype' and review['printing']=='accepted_for_prototype'
    assert geometry['watertight_parts'] and geometry['fused_front_single_volume']
    assert geometry['full_film_concealed'] and geometry['closed_socket_roofs_checked']
    assert geometry['assembly_interference_mm3']<.015
    assert sliced['filament_changes']==[1,0] and not any(sliced['warning_messages'])
    project=P/sliced['file'];slice_project=P/sliced['sliced_project']
    assert hashlib.sha256(project.read_bytes()).hexdigest()==sliced['sha256']
    assert hashlib.sha256(slice_project.read_bytes()).hexdigest()==sliced['sliced_sha256']
    back=json.loads((P/'validation'/(ID+'-back-toolpaths.json')).read_text())
    assert not back['missing_cross_section_components'] and not back['missing_functional_regions']
    dest.mkdir()
    def copy(path,relative):
        target=dest/relative;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(path,target)
    copy(project,'models/'+project.name)
    copy(slice_project,'sliced/'+slice_project.name)
    for name in ['black-ornament.stl','white-mat.stl','back.stl']:
        copy(P/ID/name,'meshes/'+('gray-mat.stl' if name=='white-mat.stl' else name))
    for f in (P/'renders').glob('*.png'):copy(f,'renders/'+f.name)
    for f in (P/'validation').glob('*.json'):copy(f,'validation/'+f.name)
    copy(P/ID/'slicer-final.log','validation/slicer-final.log')
    for f in STUDY.glob('*'):
        if f.is_file():copy(f,'rebuild/'+str(f.relative_to(ROOT)))
    for f in (ROOT/'studies/botanical-sculpture-v2').glob('*review.md'):
        copy(f,'reviews/first-iteration/'+f.name)
    copy(ROOT/'build/botanical-sculpture-v2/renders/Botanical-Garland-Before-After.png',
         'reviews/first-iteration/Before-After.png')
    for f in STUDY.glob('*review.md'):copy(f,'reviews/'+f.name)
    copy(STUDY/'final-review.json','reviews/final-review.json')
    for f in (ROOT/'docs/assembly').glob('*'):
        if f.suffix in ('.png','.svg','.json'):copy(f,'assembly/'+f.name)
    for name in ['LICENSE','LICENSING.md']:copy(ROOT/name,name)
    for f in (ROOT/'LICENSES').glob('*'):copy(f,'LICENSES/'+f.name)
    names=['build_catalog.py','build_floral_rococo.py','paths.py','requirements.txt',
           'printer-settings.json','designs-botanical-sculpture-v3.json','sculpt_botanical_petals.py',
           'render_utils.py','render_floral_utils.py','relief_lighting.py','render_floral_rococo.py',
           'finalize_portrait_oval.py','finalize_period_catalog.py','validate_floral_slices.py',
           'verify_back_toolpaths.py','compare_botanical_petals.py','package_botanical_petals.py']
    for name in names:copy(ROOT/'source'/name,'rebuild/source/'+name)
    copy(ROOT/'source/LICENSE','rebuild/source/LICENSE')
    copy(ROOT/'LICENSE','rebuild/LICENSE')
    for f in (ROOT/'LICENSES').glob('*'):copy(f,'rebuild/LICENSES/'+f.name)
    baseline=ROOT/'build/period-catalog-six'/(OLD+'-Instax-Mini-3-Magnets.3mf')
    copy(baseline,'rebuild/build/period-catalog-six/'+baseline.name)
    parent=next(d for d in json.loads((ROOT/'source/designs-period-eight.json').read_text()) if d['id']==OLD)
    (dest/'rebuild/source/designs-botanical-parent.json').write_text(json.dumps([parent],indent=2)+'\n')
    for f in (ROOT/'studies/period-catalog-six').glob(OLD+'*'):
        # Cached inputs, inferred depth and provenance are included; no network
        # inference or API credentials are needed to rebuild the final model.
        if f.is_file():copy(f,'rebuild/'+str(f.relative_to(ROOT)))
    copy(ROOT/'studies/period-catalog-six/historical-sources.json','historical-sources.json')
    provenance='''This prototype revises Botanical Garland from the new eight-frame catalog.
The approved AI-generated master is retained; two flowers receive explicitly
traced CAD petal bowls, curved channels and low irregular connected seed relief.
Historical research: The Met 1971.206.34, design attributed to Meissonnier, ca1735
(public-domain image), and Getty's Louis Style: French Frames1610–1792.
See historical-sources.json for direct sources and input generation records
inside rebuild/studies/. No MakerWorld mesh or personal photograph is used.
The complete frame is a modern Louis XV-inspired composition, not a replica
or an authenticated historical design. Closed supported relief and photographic
mat/film carrier are modern adaptations. New model/assets/docs CC0-1.0 to the
extent rights exist; code MIT. Third-party software and research retain rights.
'''
    (dest/'PROVENANCE.txt').write_text(provenance)
    (dest/'README.md').write_text(f'''# Botanical Garland — sculpted petals prototype

The two principal diagonal flowers now have individually shaped petal bowls,
rounded lips and short curved overlap channels. A second actual-mesh review
replaced button-like centers with low irregular connected seed relief and
softened doubled petal margins. The before/after comparison uses identical
cameras, materials and scale. Gold is an inspection material.

Open [the editable two-plate project](models/{project.name}) in Bambu Studio.
Plate 1: **ornament + mat**. Plate 2: **matching back**. Choose your own print
materials. The mat is only
0.36mm thick, with one color change on the front. No print was submitted.

Footprint remains **114.3×96.0mm**. The photo opening remains **60×44mm**,
the even mat offset **6.5mm**, and the full **86×54mm Instax Mini stays uncut**
and concealed from the front. Assembled depth is {geometry['assembled_depth_mm']:.2f}mm.
The mat, outer outline and entire back are byte-identical to the preceding
Botanical Garland: its matching three-magnet back remains compatible.

## Assembly

![1–2: print two plates and glue three magnets](assembly/01-print.png)
![3–4: snap the empty frame and slide in the whole photo](assembly/02-assemble.png)
![5: place on a magnet-attracting surface](assembly/03-load-and-display.png)

Use three Ø6×3mm magnets in the rear Ø6.3×3.1mm pockets. Your intended
once-only assembly can be glued at the clip joints after seating the empty
frame; let the adhesive cure before inserting the photo. Support the rails
while seating the clips. Slide the photo from the left, narrow border first,
caption border trailing, to the firm stop. The illustration palette is an
example; it does not prescribe your filament choices.

## Checks and limits

The exact P2S 0.4mm PLA project is sliced locally: front
**{sliced['estimated_minutes'][0]}min / {sliced['material_g'][0]}g**, back
**{sliced['estimated_minutes'][1]}min / {sliced['material_g'][1]}g** (estimates).
The saved profile uses a textured PEI bed, 0.20mm first layer, 0.08mm following
layers, two walls, 15% gyroid infill and no supports. Reslice for other equipment.
Both plate warning fields are empty; the retained raw log contains nonfatal
T65535 processor diagnostics. It is not a diagnostic-free log.

Geometry checks pass for watertight parts, a single fused front, four closed
socket roofs, zero assembly interference, photo insertion at 28 positions and
±0.6mm image alignment. Back extrusion paths were checked at all
{back['layers_checked']} sliced layers, with no omitted islands above the audit
threshold or missing functional regions. These checks do not establish physical
fit, adhesive performance, strength or exact fine-texture reproduction. The
unchanged clip design only needs to survive first assembly for your glued use.
No physical test of this revision has occurred. Reviews are independent AI-role
design assessments, not human historical certification.

## Rebuild

Install `rebuild/source/requirements.txt`, then work in `rebuild/`:

```sh
export BAROQUE_BUILD_DIR="$PWD/build/botanical-sculpture-v3"
export BAROQUE_DESIGNS_FILE="$PWD/source/designs-botanical-sculpture-v3.json"
python source/build_floral_rococo.py
python source/finalize_period_catalog.py
python source/validate_floral_slices.py
python source/verify_back_toolpaths.py --all
```

The cached final height field rebuilds without AI inference. To regenerate the
explicit flower geometry first, run
`python source/sculpt_botanical_petals.py --parent-config source/designs-botanical-parent.json`.
Regenerate the comparison with `python source/compare_botanical_petals.py`;
its preceding native 3MF is included in `rebuild/build/period-catalog-six/`.
All final renders are included. Source code MIT;
new model/assets/docs CC0-1.0 to the extent rights exist. See PROVENANCE.txt.
''')
    entries=[(f.relative_to(dest),hashlib.sha256(f.read_bytes()).hexdigest())
             for f in sorted(dest.rglob('*')) if f.is_file()]
    (dest/'SHA256SUMS.txt').write_text(''.join(f'{digest}  {name}\n' for name,digest in entries))
    with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=6) as z:
        for f in sorted(dest.rglob('*')):
            if f.is_file():z.write(f,Path(dest.name)/f.relative_to(dest))
    with ZipFile(archive) as z:assert z.testzip() is None
    print(json.dumps(dict(folder=str(dest),archive=str(archive),files=len(entries)+1,
        archive_bytes=archive.stat().st_size,archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest()),indent=2))


if __name__=='__main__':main()
