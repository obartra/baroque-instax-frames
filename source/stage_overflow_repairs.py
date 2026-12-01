# SPDX-License-Identifier: MIT
"""Deliver checked, unpublished repair candidates and an explicit reprint list."""
import json,hashlib,shutil
from datetime import datetime
from zoneinfo import ZoneInfo
from zipfile import ZipFile,ZIP_DEFLATED
from paths import ROOT
import build_catalog as b
from pathlib import Path
OUT=Path.home()/'Downloads/Frame-Overflow-Repairs';OUT.mkdir(exist_ok=True)
BUILD=ROOT/'build/collection-overflow-revision';AUDIT=ROOT/'build/collection-overflow-audit'
CAT=json.loads((ROOT/'catalog/current.json').read_text())['frames'];LOOKUP={f['id']:f for f in CAT}
DS=json.loads((ROOT/'source/designs-collection-mat-overflow-v2.json').read_text())
BG=json.loads((ROOT/'source/designs-botanical-mat-overflow-v4.json').read_text())[0]
entries=[]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stage(d,build,oldid,preview):
 f=LOOKUP[oldid];folder=OUT/f['slug'];folder.mkdir(exist_ok=True)
 project=build/(d['id']+'-Instax-Mini-3-Magnets.3mf')
 geometry=json.loads((build/'validation'/(d['id']+'-geometry.json')).read_text())
 slicer=json.loads((build/'validation'/(d['id']+'-slicer.json')).read_text())
 assert digest(project)==slicer['sha256']
 assert not any(slicer['warning_messages']) and slicer['return_code']==0
 assert geometry['mat_symmetric_difference_mm3']<.002 and geometry['back_symmetric_difference_mm3']<.002
 assert geometry['ornament_removed_mm3']<.02
 native=folder/(f['slug']+'-Restored-Overflow-P2S.3mf');shutil.copy2(project,native)
 sliced=folder/(f['slug']+'-Restored-Overflow-Sliced.3mf');src=build/slicer['sliced_project'];assert digest(src)==slicer['sliced_sha256'];shutil.copy2(src,sliced)
 shutil.copy2(preview,folder/'Before-and-After.png')
 source=AUDIT/(oldid+'-source-boundaries.png')
 if source.exists():shutil.copy2(source,folder/'Source-Boundary-Check.png')
 for obj,name in [(geometry,'geometry-checks.json'),(slicer,'slicer-checks.json')]:(folder/name).write_text(json.dumps(obj,indent=2)+'\n')
 # Reuse unchanged original mat/back STL bytes, replacing only the ornament.
 with ZipFile(ROOT/f['stl']['archive']) as z:parts={n:z.read(n) for n in ('mat.stl','back.stl')}
 parts['front-ornament.stl']=b.read_project_mesh(project,2).export(file_type='stl')
 for name,data in parts.items():(folder/name).write_bytes(data)
 guide=f'''{f['name']} — restored overflow revision, NOT PRINTED OR PUBLISHED\n\nPrint the revised FRONT on plate 1. Reuse your existing matching back.\nThe black petals are solidly supported on the unchanged 0.68 mm gray mat.\nP2S 0.4 mm, PLA, 0.20 mm first layer then 0.08 mm layers; supports off, no brim.\nChoose the actual AMS slots before sending. Slot 1 is gray mat; slot 2 is black ornament and back.\nThe 3MF includes the matching back on plate 2 for completeness; it does not need reprinting for this change.\n\nSTL import: import mat.stl and front-ornament.stl together as aligned parts of ONE object.\nRetain original coordinates. They print together as one physical front.\nback.stl is a separate physical part. Mat/back STL bytes are copied unchanged from the original distributed archive.\n\nSlicer estimate for the front: {slicer['estimated_minutes'][0]} minutes, {slicer['material_g'][0]} g.\nNo slicer warnings. Digital validation and actual-mesh renders passed; revised physical print is still pending.\nDo not use a CAD render as a photograph of a completed print.\n\nSource: https://github.com/obartra/baroque-instax-frames\nModels: CC0-1.0 within the repository LICENSING.md scope.\n'''
 (folder/'Print-notes.txt').write_text(guide)
 stl=folder/(f['slug']+'-Restored-Overflow-STL.zip')
 with ZipFile(stl,'w',ZIP_DEFLATED) as z:
  for name,data in parts.items():z.writestr(name,data)
  z.writestr('README.txt',guide)
  z.writestr('export-record.json',json.dumps(dict(design=f['name'],source_sha256=digest(native),parts_sha256={n:hashlib.sha256(data).hexdigest() for n,data in parts.items()},unchanged_original_mat_and_back=True),indent=2))
 rec=dict(design=f['name'],slug=f['slug'],original_id=oldid,revision_id=d['id'],status='prepared and sliced; not printed or published',reprint='front only, to recover the original ornament overlap',republish_models=True,existing_back_compatible=True,mat_symmetric_difference_mm3=geometry['mat_symmetric_difference_mm3'],back_symmetric_difference_mm3=geometry['back_symmetric_difference_mm3'],ornament_removed_mm3=geometry['ornament_removed_mm3'],restored_overlap_area_mm2=geometry['petal_overlap_area_mm2'],project=str(native),sliced_project=str(sliced),preview=str(folder/'Before-and-After.png'),stl=str(stl),front_estimated_minutes=slicer['estimated_minutes'][0],front_grams=slicer['material_g'][0],slicer_warnings=slicer['warning_messages'],supports=False,brim=False,physical_test=False,print_started=False,published=False,project_sha256=digest(native),sliced_sha256=digest(sliced))
 entries.append(rec);print('STAGED',f['name'],flush=True)
for d in DS:stage(d,BUILD,d['id'].removesuffix('-Mat-Overflow-v2'),BUILD/'renders'/(LOOKUP[d['id'].removesuffix('-Mat-Overflow-v2')]['slug']+'-before-after.png'))
stage(BG,ROOT/'build/botanical-mat-overflow-v4','16-Rocaille-Botanical-Garland-Sculpted-v3',ROOT/'build/botanical-mat-overflow-v4/renders/Botanical-Garland-Restored-Overflow-Comparison.png')
entries.sort(key=lambda e:next(i for i,f in enumerate(CAT) if f['name']==e['design']))
for e in entries:e['visual_impact']='small edge loss' if e['design'] in ('Cushion Cartouche','Landscape Oval') else 'more visible missing petal overlap'
unaffected=[]
for name in ('Segmental Arch','Acanthus Gallery'):
 f=next(f for f in CAT if f['name']==name);folder=OUT/f['slug'];folder.mkdir(exist_ok=True)
 shutil.copy2(AUDIT/(f['id']+'-source-boundaries.png'),folder/'Source-Boundary-Check.png')
 shutil.copy2(ROOT/f['views']['front'],folder/'Existing-Model-Front.png')
 unaffected.append(dict(design=name,reprint_for_this_issue=False,republish_geometry_for_this_issue=False,reason='Manual source-boundary overlay and actual CAD preview review found no flower crossing the mat boundary; no missing inward petal silhouette identified.'))
record=dict(updated_at=datetime.now(ZoneInfo('America/New_York')).isoformat(),scope='All eight current frame designs; restore source-art flower/ornament overflow lost at the mat boundary',root_cause='The shared relief footprint subtracted the entire inner mat polygon; saved height fields also flattened the mat zone. Botanical v3 explicitly froze that zone during petal authoring.',repair='Preserve source-traced crossing contours and restore depth relief, with solid foundation on the mat and clear photo aperture. Keep existing ornament, mat, back and hardware geometry.',reprint_fronts=entries,unaffected=unaffected,total_reprint_estimated_minutes=round(sum(e['front_estimated_minutes'] for e in entries),1),total_reprint_grams=round(sum(e['front_grams'] for e in entries),2),priority_reprint_order=['Botanical Garland','Portrait Oval','Canted Octagon','Floral Corners','Cushion Cartouche','Landscape Oval'],publication_status='local candidates only; canonical public files and live listings not changed',publication_plan=['Replace six affected native 3MFs and their front-ornament STL files; keep mat/back geometry.','Regenerate affected STL archives, 3MF/STL/Complete release bundles, and supplemental all-eight two-color P2S pack.','Replace the corresponding model files/archives on MakerWorld and Printables; update affected draft profiles.','Replace the existing Botanical Garland print profile with its revised candidate after a matching physical print/photo check. Last local publication record has only that profile live; other seven drafts unpublished.','Regenerate six front/angled previews, eight-design overview, website/catalog hashes and estimates, and replace outdated affected images in listing galleries/article as needed.','Photograph revised fronts with their existing matching backs and verify fit before presenting them as physically tested revised profiles.'],publication_evidence=dict(github_latest_checked='https://github.com/obartra/baroque-instax-frames/releases/tag/v0.2.0',github_verified_date='2026-11-20',model_library_profile_status_source='publishing/STATUS.md and publishing/PRINT-PROFILES.md, recorded 2026-11-18; not reverified live in this pass'))
(OUT/'Audit.json').write_text(json.dumps(record,indent=2)+'\n');(ROOT/'publishing/overflow-repair-audit.json').write_text(json.dumps(record,indent=2)+'\n')
lines=['FRAME OVERFLOW REPAIR AUDIT','', 'All eight designs checked. Six revised fronts are prepared, sliced and digitally validated. None of these revised fronts has been printed or published.','', 'REPRINT AND REPLACE DOWNLOADS — FRONT ONLY']
for e in entries:lines.append(f"- {e['design']}: {e['front_estimated_minutes']} min, {e['front_grams']} g; no supports or slicer warnings; reuse matching back; {e['visual_impact']}.")
lines+=['','NO REPRINT / GEOMETRY REPLACEMENT FOR THIS ISSUE','- Segmental Arch','- Acanthus Gallery','',f"All six fronts: {record['total_reprint_estimated_minutes']} minutes (~{record['total_reprint_estimated_minutes']/60:.1f} hours), {record['total_reprint_grams']} g. Slicer estimates, not measured durations.",'','WHAT CHANGED',record['root_cause'],record['repair'],'','REPUBLISHING WORK STILL REQUIRED']
lines+=['- '+s for s in record['publication_plan']]
lines+=['','The public models have not yet been replaced. These are local repair candidates. Revised physical surface quality and assembly still need checking; exact matching back/mat geometry was verified unchanged.','The old printed fronts remain in the print history; preparation does not count as a reprint.','', 'See each design folder for editable/sliced 3MFs, aligned STL ZIP, actual-mesh before/after view, source-boundary check, and validation reports.']
(OUT/'Read-me-first.txt').write_text('\n'.join(lines)+'\n')
from html import escape
rows=''.join('<tr><td>'+escape(e['design'])+'</td><td>Reprint front · replace download</td><td>'+str(e['front_estimated_minutes'])+' min / '+str(e['front_grams'])+' g</td><td>'+escape(e['visual_impact'])+'</td></tr>' for e in entries)
rows+=''.join('<tr><td>'+escape(e['design'])+'</td><td>No change for this issue</td><td>—</td><td>Flowers do not cross the clipping boundary</td></tr>' for e in unaffected)
cards=''.join('<article><h2>'+escape(e['design'])+'</h2><a href="'+e['slug']+'/Before-and-After.png"><img src="'+e['slug']+'/Before-and-After.png" alt="Actual CAD before and after restoration"></a><p><a href="'+e['slug']+'/Source-Boundary-Check.png">Source outline check</a> · <a href="'+e['slug']+'/'+Path(e['project']).name+'">Editable P2S project</a> · <a href="'+e['slug']+'/geometry-checks.json">Geometry proof</a> · <a href="'+e['slug']+'/slicer-checks.json">Slicing proof</a></p></article>' for e in entries)
html='<!doctype html><meta charset="utf-8"><title>Frame overflow repair audit</title><style>body{font:16px/1.5 system-ui;max-width:1100px;margin:40px auto;padding:0 22px;color:#252525;background:#faf9f6}h1{line-height:1.15}table{border-collapse:collapse;width:100%;font-size:14px}td,th{text-align:left;border-bottom:1px solid #ccc;padding:10px}article{margin-top:40px}img{width:100%;height:auto}a{color:#12618b}.status{padding:16px;background:#ece7dc;border-radius:8px}</style><h1>Frame overflow repair audit</h1><p class="status">Six corrected fronts are prepared and sliced. No revised front has been printed or republished. Reuse the existing matching backs.</p><p>The shared clipping rule removed source flowers where they crossed onto the mat. The revision restores those silhouettes and supports them directly on the unchanged 0.68 mm mat. Photo openings and mating hardware remain clear.</p><table><tr><th>Design</th><th>Action</th><th>Front estimate</th><th>Extent</th></tr>'+rows+'</table><p>All six fronts: '+str(record['total_reprint_estimated_minutes'])+' minutes, '+str(record['total_reprint_grams'])+' g. All slices passed without warnings; supports and brim off. Geometry checks confirm unchanged mat/back volumes and preserved existing ornament within numerical tolerance. Physical checks of revised print quality are still pending.</p><h2>Republishing scope</h2><p>Replace the six affected 3MF/ornament STL files and associated profiles, regenerate the all-eight download packs and affected renders/catalog metadata, then update GitHub, MakerWorld, and Printables. The public files remain unchanged in this audit. See <a href="Read-me-first.txt">the complete notes</a> and <a href="Audit.json">machine-readable audit</a>.</p>'+cards
(OUT/'Review.html').write_text(html)

# Record the audit without changing the confirmed printed/completed history.
ledger=Path('/Users/os/Documents/Codex/2026-11-18/new-realtime-voice-chat/frame-print-history.json');h=json.loads(ledger.read_text())
h['overflow_repair_audit']=dict(report=str(OUT/'Audit.json'),notes=str(OUT/'Read-me-first.txt'),reprint_fronts=[e['design'] for e in entries],unaffected_designs=[e['design'] for e in unaffected],all_existing_backs_reusable=True,physical_reprints_completed=False,republished=False,updated_at=record['updated_at'])
h['reprint_queue']=entries
for e in entries:
 h.setdefault('preferred_revisions',{})[e['design']]=e
 h.setdefault('design_progress',{}).setdefault(e['design'],{})['overflow_revision']='prepared and sliced; revised front not printed; original print history retained'
existing={(e.get('design'),e.get('revision_id')) for e in h.setdefault('prepared_jobs',[])}
for e in entries:
 if (e['design'],e['revision_id']) not in existing:h['prepared_jobs'].append(e)
ledger.write_text(json.dumps(h,indent=2)+'\n')
for name in ('LICENSE','LICENSING.md','PROVENANCE.txt'):shutil.copy2(ROOT/name,OUT/name)
with ZipFile(OUT/'Six-Frame-Overflow-Repair-Candidates.zip','w',ZIP_DEFLATED,compresslevel=1) as z:
 for name in ('LICENSE','LICENSING.md','PROVENANCE.txt','Review.html'):z.write(OUT/name,name)
 for e in entries:
  folder=OUT/e['slug']
  for p in sorted(folder.iterdir()):
   if p.suffix!='.stl':z.write(p,p.relative_to(OUT))
 z.write(OUT/'Read-me-first.txt','Read-me-first.txt');z.write(OUT/'Audit.json','Audit.json')
with ZipFile(OUT/'Six-Frame-Overflow-Repair-Candidates.zip') as z:assert z.testzip() is None
print('DELIVERY COMPLETE',OUT,flush=True)
print('FRONT TOTAL',record['total_reprint_estimated_minutes'],'minutes',record['total_reprint_grams'],'grams',flush=True)
