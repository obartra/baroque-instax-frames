#!/usr/bin/env python3
"""Prepare current release copy/data while preserving the approved site presentation.

No mesh processing, uploads, deployment or printing. The Pages builder consumes
these files with --readme/--catalog, so preparation cannot silently promote the
withdrawn catalog. The approved original prose/layout remains the starting point.
"""
from pathlib import Path
import argparse, copy, hashlib, json, re
ROOT = Path(__file__).resolve().parents[2]
RELEASE = 'v0.4.0-rc.2'
BASE = 'https://github.com/obartra/baroque-instax-frames/releases/download/' + RELEASE + '/'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def build(output):
    output.mkdir(parents=True, exist_ok=True)
    handoff_path = ROOT/'deliverables/slide-in-back-repair-2026-12-02/BACK-REPAIR-HANDOFF.json'
    handoff = json.loads(handoff_path.read_text())
    previous = json.loads((ROOT/'catalog/current.json').read_text())
    rows = {row['design_id']:row for row in handoff['designs']}
    frozen = json.loads((ROOT/'quality/existing-eight-back-repair-2026-12-02/EXISTING-EIGHT-FRONTS-FREEZE.json').read_text())
    revisions = {row['design_id']:row['revision'] for row in frozen['designs']}
    catalog = copy.deepcopy(previous)
    catalog.update(release=RELEASE, status='DIGITALLY_CHECKED_PROTOTYPE_RELEASE_PHYSICAL_TEST_PENDING',
                   physically_validated_pairs=0, physical_quality_validated=False,
                   formal_publish_gate_granted=False,
                   full_pack_url=BASE+'Floral-Instax-Frames-'+RELEASE+'-Editable-3MF.zip',
                   downloadable_current_release=False, qualified_renewed_pairs=0,
                   release_scope='Unchanged existing fronts with digitally checked repaired slide-in backs. Physical fit and finish pending.',
                   package_handoff={'path':str(handoff_path.relative_to(ROOT)), 'sha256':sha(handoff_path)})
    for obsolete in ['withdrawal_reason','full_pack_url_scope','draft_release_verified_at','package_audit']:
        catalog.pop(obsolete,None)
    for f in catalog['frames']:
        row = rows[f['slug']]
        assert f['editable_projects']['front']['sha256']==row['front']['project']['sha256'], f['slug']+' front identity mismatch'
        f['revision'] = revisions[f['slug']] + '+slide-in-back-repair-2026-12-02'
        f['download_url'] = BASE+'Floral-Instax-Frames-'+RELEASE+'-'+f['slug']+'.zip'
        f['entry_side_front_view'] = row['entry_side']
        f['positioning_snap_count'] = row['snap_count']
        f['back_filament_grams'] = row['back_filament_grams']
        match=re.fullmatch(r'(\d+)m (\d+)s',row['back_print_time']); assert match
        f['back_minutes']=int(match[1])+int(match[2])/60
        f['front_estimate_scope']='Retained front native-trial estimate; editable fronts require re-slicing for the selected printer and filament.'
        f['back_estimate_scope']='Exact repaired P2S 0.4 mm, PLA 0.20 mm native slice; physical fit and finish pending.'
        f['current_qualification']=row['status']
        f['editable_projects']['front']={'path':str(Path(row['front']['project']['delivery_link']).relative_to(ROOT)), 'sha256':row['front']['project']['sha256']}
        f['editable_projects']['back']={'path':str(Path(row['back_editable']['path']).relative_to(ROOT)), 'sha256':row['back_editable']['sha256']}
        f['handoff']={'path':str(handoff_path.relative_to(ROOT)), 'sha256':sha(handoff_path),'design_id':f['slug']}
        f['views'] = f['presentation_views']
        binding=ROOT/'renders/presentation'/(f['slug']+'-bindings.json')
        if binding.exists():
            f['presentation_bindings']={'path':str(binding.relative_to(ROOT)),'sha256':sha(binding)}
            f['view_sha256']={k:sha(ROOT/v) for k,v in f['views'].items()}
        else:
            f.pop('view_sha256',None)
            f.pop('presentation_bindings',None)
    readme=(Path(__file__).with_name('approved-original-README.md')).read_text()
    def replace(old,new):
        nonlocal readme
        assert old in readme,old[:70]
        readme=readme.replace(old,new)
    replace('[Download all eight designs — 3MF, STL or complete pack](https://github.com/obartra/baroque-instax-frames/releases/latest)',
            '[Download all eight designs — editable 3MF projects](https://github.com/obartra/baroque-instax-frames/releases/tag/'+RELEASE+')')
    start=readme.index('[Two-color P2S project pack — all eight frames]')
    end=readme.index('<a name="choose-a-frame"></a>')
    readme=readme[:start]+f'''[Two-color P2S project pack — all eight frames]({catalog['full_pack_url']}):
separate editable front and matching back projects, with the mat/base in one
filament slot and ornament/back in the other.
[Other Bambu printer process presets]({BASE}Floral-Instax-Frames-{RELEASE}-Printer-Presets.zip)
provide starting settings for P1S, P1P, X1 Carbon, A1 and A1 mini. Select the
matching printer, nozzle and filament profiles, then re-slice.

**{RELEASE} keeps the finished fronts and restores slide-in photo loading.**
Use each front's matching repaired back. The back stays glued in place while
the photograph slides in and out. [Release and compatibility notes](https://github.com/obartra/baroque-instax-frames/releases/tag/{RELEASE}) ·
[Changelog](CHANGELOG.md). The repaired backs passed focused digital checks;
physical insertion, retention and finish checks are pending.

'''+readme[end:]
    start=readme.index('Each **3MF includes both matching parts on two plates**.')
    end=readme.index('<details>',start)
    readme=readme[:start]+'''Each download includes **separate editable front and matching back 3MF projects**.
Open each as a project in Bambu Studio to retain its geometry, modifiers and
material assignments. Print the back separately.

For another printer, select its actual printer, nozzle and filament profiles
and re-slice. The supplied preset is **Bambu P2S · 0.4 mm**. [Print setup and color-change guide](docs/PRINTING.md).

'''+readme[end:]
    start=readme.index('- **Details near the edges:**');end=readme.index('</details>',start)
    readme=readme[:start]+'''The shaped apertures and overflowing petals mask different amounts of the image.
Check each frame's front and photo-fit views before choosing a photograph with
important details near the edges. Every design retains the full, uncut film sheet.

'''+readme[end:]
    start=readme.index('| Preview | Design & files | More views |');end=readme.index('<a name="print-and-assemble"></a>',start)
    table=['| Preview | Design & files | More views |','| --- | --- | --- |']
    for f in catalog['frames']:
        v=f['views'];w,h=f['dimensions_mm'][:2]
        table.append(f'| [<img src="{v["angle"]}" width="200" alt="{f["name"]} angled view">]({v["angle"]}) | **{f["name"]}**<br>{f["orientation"].capitalize()} · {w:.1f} × {h:.1f} mm<br>**[Download 3MF pair]({f["download_url"]})** | [Front]({v["front"]}) · [Angled]({v["angle"]})<br>[Back]({v["back"]}) · [Photo fit]({v["fit"]}) |')
    readme=readme[:start]+'\n'.join(table)+'''\n\nKeep fronts and backs paired by design. The new backs are matched to these
finished fronts; earlier backs and withdrawn RC1 packages are not substitutes.

'''+readme[end:]
    replace('The reinforced inner mat is **0.68 mm thick**—seven layers at the supplied settings.',
            'The inner mat/base is **0.36 mm thick**—three layers at the supplied front settings.')
    replace('Landscape photos enter from the **left**; portrait photos enter from the\n**bottom**. The wide caption border trails behind.',
            'Landscape photos enter from the **left**, except Canted Octagon, which loads\nfrom the **right**; portrait photos enter from the **bottom**. Entry directions\nare viewed from the front. Follow each matching back\'s photo-fit view.')
    replace('The joints only need to engage once and may be glued after seating; let adhesive\ncure before loading the photo.',
            'The snaps position the back; glue the mating surfaces permanently, keeping\nadhesive out of the photo channel, spring slots and magnet pockets. Let it cure\nbefore loading the photo. Acanthus uses two positioning snaps; the other backs use three.')
    replace('Viewed from behind, landscape entry appears on the\n**right** (the left when seen from the front); portrait entry stays below.',
            'Viewed from behind, the entry direction is reversed left-to-right;\nportrait entry stays below. Canted Octagon is the landscape exception.')
    replace('**3MF:** supplied Bambu P2S · 0.4 mm profile. **STL:** use your own printer, nozzle and filament profiles',
            '**3MF:** supplied Bambu P2S · 0.4 mm profile; select and re-slice for any other printer')
    replace('Supplied 3MF: 0.20 mm first layer, then 0.08 mm','Front: 0.20 mm first layer, then 0.08 mm; back: 0.20 mm')
    replace('0.68 mm · seven layers with the supplied settings','0.36 mm · three layers with the supplied front settings')
    replace('keep the matching parts, plates and material assignments','keep the parts, modifiers and material assignments')
    start=readme.index('**Two-color STL front:**');end=readme.index('**Let the plate cool**',start)
    readme=readme[:start]+'''**Two-color front:** use the first filament from the bed through the completed
mat/base, then change once to the ornament color. At the supplied heights, finish
**layer 3 at 0.36 mm**, then change **before layer 4 at 0.44 mm**. The saved
example is gray then black, with black backs; the gold frame and white mat in
these renders illustrate alternative colors. Keep supports, brim, raft and prime
tower off. Re-slice editable files and check the material preview before printing.
[Color-change instructions](docs/PRINTING.md).

'''+readme[end:]
    replace('The dashed outline follows the uncut film beneath the retaining edges; arrows',
            'The outline follows the uncut film beneath the retaining edges; arrows')
    replace('Steps 3–4: snap the empty frame together, glue joints if needed, then slide in the full photo, narrow border first.',
            'Steps 3–4: seat and glue the empty matching pair, let it cure, then slide the whole photo through its registered entry.')
    # Historical source links remain unchanged; no new provenance or style claims.
    (output/'README.md').write_text(readme)
    (output/'catalog.json').write_text(json.dumps(catalog,indent=2)+'\n')
    report={'approved_presentation_baseline':'bd8148c5339f51104ff485f3a4b6d2ace341af5f',
            'readme_sha256':sha(output/'README.md'),'catalog_sha256':sha(output/'catalog.json'),
            'handoff_sha256':sha(handoff_path),'scope':'Site source overlay only; current global README/catalog unchanged. No deployment.',
            'prose_changes':['Current downloads and compatibility','Current dimensions and material boundary','Current glue/slide entry instructions','Factual preset and digital/physical scope'],
            'preserved':['Original heading/intro/order/style/template/CSS/JavaScript','Gold frame and white mat presentation','Original 16-second animation behavior; media supplied separately'],
            'required_media':['renders/presentation/'+f['slug']+'-'+v+'.png' for f in catalog['frames'] for v in ['front','angle','back','fit']],
            'pending_media_review':['Current assembly illustrations','Current complete-film-fit overview','Original-timing photo-insertion media','Actual repaired-back preview poses']}
    (output/'SITE-SOURCE-BINDINGS.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'output':str(output),'frames':len(catalog['frames']),'bytes':sum(p.stat().st_size for p in output.iterdir() if p.is_file())}))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path(__file__).with_name('site-source'))
    args=parser.parse_args();build(args.output.resolve())
