# SPDX-License-Identifier: MIT
"""Package eight reviewed, matched printable pairs and their reproducible sources."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from paths import ROOT, P


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    config=Path(os.environ['BAROQUE_DESIGNS_FILE']).resolve()
    ds=json.loads(config.read_text())
    assert len(ds)==8
    reviews=json.loads((ROOT/'studies/period-catalog-six/final-reviews.json').read_text())
    out=Path(os.environ.get('BAROQUE_DELIVERY_DIR',Path.home()/'Downloads/Rococo-Instax-Eight-Frames'))
    assert not out.exists(), f'Refusing to overwrite {out}'
    validated=[]
    for d in ds:
        ID=d['id']
        g=json.loads((P/ID/'validation.json').read_text())
        s=json.loads((P/'validation'/(ID+'-slicer.json')).read_text())
        a=json.loads((P/'validation'/(ID+'-back-toolpaths.json')).read_text())
        project=P/s['file']; sliced=P/s['sliced_project']
        assert all(g[k] for k in ('watertight_parts','full_film_concealed','clear_aperture_preserved','fused_front_single_volume','back_projection_hidden','closed_socket_roofs_checked'))
        assert g['assembly_interference_mm3']<.015 and g['insertion_positions_checked']==28
        assert len(g['snap_positions_mm'])==4 and len(g['magnet_centers_mm'])==3
        assert g['mat_height_mm']==.36 and g['mat_width_mm']==6.5
        assert s['return_code']==0 and s['filament_changes']==[1,0] and not any(s['warning_messages'])
        assert not s['print_submitted'] and not s['print_started']
        assert not a['missing_cross_section_components'] and not a['missing_functional_regions']
        assert a['gcode_sha256']==sha(P/ID/'slice-final/plate_2.gcode')
        assert a['back_stl_sha256']==sha(P/ID/'back.stl')
        assert a['geometry_report_sha256']==sha(P/ID/'validation.json')
        assert s['sha256']==sha(project) and s['sliced_sha256']==sha(sliced)
        review=reviews['designs'][ID]
        assert review['historian']=='accepted_for_prototype' and review['product_design']=='accepted_for_prototype'
        assert review['detail_render_sha256']==sha(P/'renders'/(ID+'-actual-detail.png'))
        validated.append((d,g,s,a,project,sliced))
    out.mkdir(parents=True)
    def copy(src,dest):
        target=out/dest;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,target)
    rows=[]
    for d,g,s,a,project,sliced in validated:
        ID=d['id']
        copy(project,'models/'+project.name)
        copy(sliced,'sliced/'+sliced.name)
        for f in ('white-mat.stl','black-ornament.stl','back.stl'):
            copy(P/ID/f,'stl/'+ID+'/'+f.replace('white-mat','gray-mat'))
        copy(P/ID/'slicer-final.log','validation/'+ID+'-slicer-debug.log')
        w,h,z=g['front_dimensions_mm']
        rows.append(f'| [{d["name"]}](models/{project.name}) | {w:.1f} × {h:.1f} | {g["assembled_depth_mm"]:.1f} | {g["image_area_visible_percent"]:.1f}% | {s["estimated_minutes"][0]} / {s["estimated_minutes"][1]} |')
    for path in (P/'renders').glob('*'):
        if path.is_file():copy(path,'renders/'+path.name)
    for path in (P/'validation').glob('*.json'):
        copy(path,'validation/'+path.name)
    for name in ('LICENSE','LICENSING.md'):
        copy(ROOT/name,name)
    for path in (ROOT/'LICENSES').glob('*'):
        if path.is_file():copy(path,'LICENSES/'+path.name)
    names=['build_catalog.py','build_floral_rococo.py','paths.py','requirements.txt','requirements-depth.txt',
           'printer-settings.json','render_utils.py','render_floral_utils.py','relief_lighting.py',
           'render_floral_rococo.py','finalize_portrait_oval.py','finalize_period_catalog.py',
           'render_period_catalog.py','estimate_floral_depth.py','reconstruct_floral_surface.py',
           'refine_period_catalog.py','validate_floral_slices.py','verify_back_toolpaths.py',
           'integrate_retained_oval_roof.py','designs-period-portrait-oval.json',
           'make_period_assembly_instructions.py','make_assembly_instructions.py','assembly_steps.py',
           'package_period_catalog.py']
    for name in names:copy(ROOT/'source'/name,'rebuild/source/'+name)
    copy(ROOT/'source/LICENSE','rebuild/source/LICENSE')
    copy(config,'rebuild/source/'+config.name)
    copy(ROOT/'models/PLA-Clip-Fit-Test.3mf','fit-test/PLA-Clip-Fit-Test.3mf')
    for d in ds:
        for key in ('concept_file','depth_file','normal_file','surface_file','final_surface_file','refinement_record'):
            if d.get(key):
                copy(ROOT/d[key],'rebuild/'+d[key])
    copy(ROOT/'source/refine_period_oval.py','rebuild/source/refine_period_oval.py')
    for path in (ROOT/'studies/period-catalog-six').rglob('*'):
        if path.is_file():copy(path,'rebuild/'+str(path.relative_to(ROOT)))
    for relative in ('studies/period-grounded-ovals/references/Met-1971.206.34-front.jpg',
                     'studies/period-grounded-ovals/sculpture-master-v1.png',
                     'studies/period-grounded-ovals/11-Period-Floral-Portrait-Oval-final-height.npy'):
        copy(ROOT/relative,'rebuild/'+relative)
    for path in (ROOT/'studies/period-grounded-ovals').glob('*.json'):
        copy(path,'rebuild/studies/period-grounded-ovals/'+path.name)
    copy(ROOT/'studies/independent-horizontal-oval/generation-prompt.json',
         'rebuild/studies/independent-horizontal-oval/generation-prompt.json')
    # Existing vector assembly sheets illustrate this same two-piece mechanism.
    for path in (P/'instructions').glob('*'):
        if path.is_file():
            copy(path,'instructions/'+path.name)
    table='\n'.join(rows)
    readme=f'''# Eight floral Rocaille Instax Mini frames — prototype collection

![Actual printable meshes](renders/Eight-Rocaille-Frames-Actual-Meshes.png)

Eight compact compositions using historically grounded French floral Rococo
carving. Each editable 3MF contains its own matching two-piece front/back pair
on two plates. All support a FULL UNCUT 86 × 54 mm Instax Mini sheet. Use each
design's matching back; carriers are not interchangeable.

| Editable 3MF | Front W × H, mm | Assembled depth, mm | Nominal image visible | Front / back minutes |
|---|---:|---:|---:|---:|
{table}

## Printing and assembly

Open a file from `models/` as a Bambu Studio PROJECT, retaining its materials and
plates. Plate 1: slot 1 mat, 0.36 mm thick, followed by slot 2 ornament, one
material change. Plate 2: slot 3 matching back, no material changes. Choose your
own print colors and assign actual spools before printing. The mat is INSIDE
the frame at a constant 6.5 mm normal offset. No backing projects outside the
front-view silhouette; the carrier can remain visible at oblique angles.
STL mat/ornament parts share an origin and must be imported
together as parts of one front, not separately arranged objects.

The `sliced/` projects are locally sliced for Bambu P2S / 0.4 mm nozzle / PLA /
textured PEI, with fine 0.08 mm layers above the first layer. Reslice for other
equipment. No print has been submitted or started.

The illustrated sheets use the actual Floral Corners and Segmental Arch
silhouettes; the other shapes assemble the same way. Join the empty pieces,
then slide in the full uncut film, narrow border first and caption border last.
The joints only need to engage once and may be glued after seating. The
illustration palette is an example, not a prescribed filament choice.

![Steps 1–2: print the matching two plates, then glue three magnets and let cure.](instructions/01-print.png)

![Steps 3–4: snap the empty frame together, glue joints if needed, then slide in the whole uncut photo.](instructions/02-assemble.png)

![Step 5: place on a magnet-attracting surface. Fridge context is proportionate; the separate detail is enlarged.](instructions/03-load-and-display.png)

## Reviews and verification

Historian and product-design AI review passes covered each drawing and actual
mesh. The retained iteration records include rejected aperture proportions,
exposed octagon snap pads, lower arch socket caps and the retained portrait
oval's small upper-left cap, plus their corrections.
Reviews are qualitative design judgments, not independent human authentication.

All eight passed watertight/single-volume front checks, four closed socket roofs
and snap engagements, zero mated interference within tolerance, film clearance
at 28 insertion positions, image coverage at ±0.6 mm misalignment, three open
magnet pockets with closed floors, and front-view concealment of the whole film
and carrier. The compact octagon's support lands are cropped below the film
channel, with its fork roots kept intact. Existing folds continue over smoothly
curved socket supports rather than flat mechanical pads.

Local slicing passed for both plates of every model, with expected [1, 0] color
changes and empty per-plate warning fields. Raw debug logs are included; these
can contain additional slicer diagnostics. The actual CAD cross sections and
extrusion paths were compared at EVERY back layer, checking all four forks,
four photo springs and three magnet regions. See per-design JSON reports and
section plots. This confirms path presence; it does not establish exact
extrusion volume, physical strength, clip longevity or magnetic stability.
These new variants still require a physical prototype.

## Historical sources and rights

The main visual carving reference is The Metropolitan Museum of Art's
[1971.206.34, *Picture frame (cadre)*](https://www.metmuseum.org/art/collection/search/209073),
design attributed to Juste Aurèle Meissonnier, French, ca.1735. The Met identifies
the supplied photograph as public domain. It informed carving vocabulary,
not a facsimile of its enormous rectangular outline or heraldic program.
Getty's [*Louis Style: French Frames 1610–1792*](https://www.getty.edu/art/exhibitions/french_frames/LFF_Online_Gallery_Graphics.pdf),
especially its Louis XV section, informed floral/shell/scroll relationships.
Shape-constrained apertures, mats, plastic relief, clips and magnets are modern
adaptations. These are new designs grounded in period vocabulary, not copies
of six documented antique frames. No MakerWorld mesh or personal photo is used.

New models, generated assets and documentation: CC0-1.0 to the extent rights
exist. Code: MIT. The Met photograph retains its public-domain identification;
linked research and software retain their own rights. Exact built-in image_gen
prompts, selected artwork, normal maps, estimated surfaces, refined final CAD
fields and review history are in `rebuild/studies/period-catalog-six/`.

## Rebuild

Install `rebuild/source/requirements.txt`, then run from `rebuild/`:
```sh
export BAROQUE_BUILD_DIR="$PWD/build/period-catalog-six"
export BAROQUE_DESIGNS_FILE="$PWD/source/{config.name}"
python source/build_floral_rococo.py
python source/finalize_period_catalog.py
python source/render_period_catalog.py
python source/validate_floral_slices.py
python source/verify_back_toolpaths.py --all
```
Saved final height fields suffice for rebuilding the meshes. Image generation
and depth inference are optional earlier authoring steps, not rebuild needs.
The slicer step additionally requires local Bambu Studio (or BAMBU_STUDIO path).
`sha256.json` records every delivered file's digest.
'''
    (out/'README.md').write_text(readme)
    (out/'PROVENANCE.txt').write_text('''EIGHT FLORAL ROCAILLE INSTAX FRAMES — CREATION RECORD

The six non-oval designs are new compositions generated using the approved
French floral Rococo family and a documented historical carving reference.
The portrait oval retains its approved composition, with a local upper-left
socket-roof correction. The landscape oval preserves its independently
approved diagonal composition, translated into the same carving vocabulary.

The main historical visual input is The Metropolitan Museum of Art's public-
domain photograph of1971.206.34, Picture frame(cadre), design attributed to
Juste Aurele Meissonnier, French, ca.1735:
https://www.metmuseum.org/art/collection/search/209073
Its carving grammar informed these new miniature compositions; their outlines,
dimensions and photographic features are modern adaptations. Getty's Louis
Style guide supplied curatorial context. Linked research retains its own rights.

Built-in image_gen generated the concept/sculpture masters and surface normal
maps. Exact prompts and input-role records are included. Cached historical
and generated references are distinguished. No MakerWorld ornamental or back
mesh is read by this build. No personal photograph is included.

Relative depth and screened-Poisson normal integration estimate a relief field;
local CAD refinement rounds selected lips and preserves existing folds over
socket supports. Exact apertures, mats, mouldings, opaque foundations, snap
cavities, photo channels and three-magnet backs are independently constructed
CAD. Each master is scaled uniformly in XY, never stretched along one axis.
This is closed supported2.5D relief, not a scan or multi-view reconstruction.

Actual mesh renders show the supplied geometry; ideal generated studies show
the intended carving direction. Historian/product-design AI reviews are
qualitative judgments, not human authentication or museum endorsement. Eight
models passed geometry and local slicing checks; actual fit and durability
still require printed prototypes. No print was submitted or started.

New designs/assets/docs: CC0-1.0 to the extent rights exist. Source code: MIT.
The Met photograph retains its identified public-domain status; third-party
software and linked research retain their own licenses. See LICENSING.md.
''')
    (out/'photos').mkdir(exist_ok=True)
    (out/'photos/README.md').write_text('No personal photographs are included. Add a separate permission/license record with any contributed print photographs.\n')
    # Exercise the most changed compact mechanism from the delivered source
    # tree, with only delivered art/height inputs and an isolated output dir.
    import numpy as np
    import trimesh as tm
    for d in ds:
        for key in ('concept_file','depth_file','normal_file','surface_file','final_surface_file','refinement_record'):
            if d.get(key):assert (out/'rebuild'/d[key]).is_file(),(d['id'],key)
    with tempfile.TemporaryDirectory(prefix='rocaille-source-check-') as temp:
        check_env=dict(os.environ,BAROQUE_BUILD_DIR=temp,
                       BAROQUE_DESIGNS_FILE=str(out/'rebuild/source'/config.name))
        check_id=ds[0]['id']
        with (out/'validation/source-rebuild.log').open('w') as log:
            subprocess.run([sys.executable,'source/build_floral_rococo.py',check_id],
                           cwd=out/'rebuild',env=check_env,stdout=log,stderr=subprocess.STDOUT,check=True)
        checks=[]
        for name in ('white-mat.stl','black-ornament.stl','back.stl'):
            expected=tm.load(P/check_id/name,force='mesh')
            rebuilt=tm.load(Path(temp)/check_id/name,force='mesh')
            def vertices(mesh):
                v=np.round(mesh.vertices,5)
                return v[np.lexsort(v.T[::-1])]
            assert len(expected.faces)==len(rebuilt.faces) and np.array_equal(vertices(expected),vertices(rebuilt)),name
            assert abs(expected.volume-rebuilt.volume)<1e-4
            checks.append(dict(part=name,vertices=len(rebuilt.vertices),triangles=len(rebuilt.faces),
                               delivered_and_rebuilt_vertex_sets_identical_to_mm=.00001,
                               volume_difference_mm3=abs(expected.volume-rebuilt.volume)))
        (out/'validation/self-contained-rebuild.json').write_text(json.dumps(
            dict(design=check_id,source='Delivered rebuild tree in isolated output directory',
                 all_eight_referenced_input_sets_present=True,parts=checks),indent=2)+'\n')
    manifest={str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file()}
    (out/'sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
    archive=out.with_suffix('.zip')
    with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=6) as z:
        for path in sorted(out.rglob('*')):
            if path.is_file():z.write(path,out.name+'/'+str(path.relative_to(out)))
    with ZipFile(archive) as z:assert z.testzip() is None
    assert all(sha(out/name)==digest for name,digest in manifest.items())
    models_archive=out.with_name(out.name+'-3MF').with_suffix('.zip')
    with ZipFile(models_archive,'w',ZIP_DEFLATED,compresslevel=6) as z:
        for path in sorted((out/'models').glob('*.3mf')):
            z.write(path,out.name+'/'+path.name)
        z.writestr(out.name+'/READ-ME.txt',
            'Eight editable Bambu Studio projects. Open as PROJECT to retain both plates and materials.\n'
            'Plate 1: gray mat(slot 1), black ornament(slot 2); one color change.\n'
            'Plate 2: matching white PLA back(slot 3). Assign actual spools.\n'
            'Three6x3mm magnets per back. Keep Instax Mini film whole.\n'
            'P2S0.4mm PLA profile; reslice for other equipment. Prototype fit still needs testing.\n'
            'The full bundle contains STLs, sliced projects, illustrated assembly, source, renders and checks.\n')
    with ZipFile(models_archive) as z:assert z.testzip() is None
    summary=dict(folder=str(out),archive=str(archive),files=len(manifest),archive_bytes=archive.stat().st_size,
                 models_archive=str(models_archive),models_archive_bytes=models_archive.stat().st_size,
                 editable_projects=len(list((out/'models').glob('*.3mf'))),sliced_projects=len(list((out/'sliced').glob('*.3mf'))),
                 print_started=False)
    (P/'validation/delivery.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
