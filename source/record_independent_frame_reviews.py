"""Bind real blocking critiques and supplemental evidence without inventing passes."""
import hashlib,json,shutil
from html import escape
from pathlib import Path
from paths import ROOT
from check_frame_quality_gates import evaluate

DAY='2026-11-22'
QUALITY=ROOT/'quality'
DEST=Path.home()/'Downloads'/('Frame-Quality-Review-'+DAY)
DEST.mkdir(exist_ok=True)
CAT=json.loads((ROOT/'catalog/current.json').read_text())['frames']
DS=json.loads((ROOT/'source/designs-current.json').read_text())
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
roles=['historical','sculptural','manufacturing']
data={role:read(QUALITY/f'independent-{role}-{DAY}/findings.json') for role in roles}
history={d['slug']:d for d in data['historical']['designs']}
sculpture={d['slug']:d for d in data['sculptural']['designs']}
manufacture={d['design']:d for d in data['manufacturing']['findings']}
references=read(QUALITY/f'independent-historical-{DAY}/references.json')
statuses=[];cards=[]
for f,d in zip(CAT,DS):
 slug=f['slug'];mp=QUALITY/'reviews'/(slug+'.json');m=read(mp)
 evidence=QUALITY/f'critic-evidence-{DAY}'/slug;em=read(evidence/'manifest.json')
 assert em['project_sha256']==m['artifacts']['print_project']['sha256']==digest(m['artifacts']['print_project']['path'])
 assert history[slug]['native_project']['sha256']==em['project_sha256']
 assert sculpture[slug]['project_sha256']==em['project_sha256']
 assert manufacture[slug]['project_sha256']==em['project_sha256']
 def add(key,path):
  p=Path(path);assert p.is_file(),p
  m['artifacts'][key]={'path':str(p),'sha256':digest(p)}
 add('concept',ROOT/d['concept_file'])
 for name,record in em['views'].items():
  assert digest(record['path'])==record['sha256'],(slug,name)
  add('turntable' if name=='all_edges' else name,record['path'])
 add('toolpath_critical',QUALITY/f'independent-manufacturing-{DAY}'/(slug+'-critical-paths.png'))
 m['independent_review_reports']={}
 for role,review in [('historian',history[slug]),('sculptor',sculpture[slug]),('manufacturing',manufacture[slug])]:
  folder=QUALITY/f"independent-{'historical' if role=='historian' else 'sculptural' if role=='sculptor' else 'manufacturing'}-{DAY}"
  add(role+'_report',folder/'REPORT.md');add(role+'_findings',folder/'findings.json')
  m['independent_review_reports'][role]={'decision':review['verdict'],'report_artifact':role+'_report','findings_artifact':role+'_findings','formal_gate_pass':False,'calibration_performed':False,'note':'Real independent blocking critique. Formal per-criterion approval remains absent; no verdict is upgraded by the geometry author.'}
 for name in ['ADDENDUM-expanded-evidence.md','ADDENDUM-findings.json']:
  p=QUALITY/f'independent-historical-{DAY}'/name
  if p.exists():add('historian_'+name.split('.')[0],p)
 m['references']=[]
 for ref in references:
  if ref['id'] not in history[slug]['refs']:continue
  image=ref['images_inspected'][0];key='reference_'+ref['id'];imagepath=QUALITY/f'independent-historical-{DAY}'/image['file'];assert digest(imagepath)==image['sha256'];add(key,imagepath)
  m['references'].append({'id':ref['id'],'institution':ref['institution'],'object_id':ref['object_number'],'date':ref['date'],'url':ref['url'],'detail_inspected':image['detail'],'source_image_artifact':key,'primary_source_verified':True,'limits':ref['limits'],'feature_mapping':history[slug]['mapping']})
 m['status']='REVISE: actual independent sculpture findings on all eight; no prototype or publication approval'
 m['technical_evidence_passed']=False
 m['technical_evidence_status']={'slicing':'all plates completed without slicer warnings','version_binding':'independently reproduced for native/export/sliced geometry and all sixteen G-code files','topology':'unresolved native-index versus merged/export-tolerance discrepancy; former blanket watertightness claim is not accepted','manufacturing_fidelity':manufacture[slug]['verdict']}
 m['target_continuity']='Current mapped source illustration is recorded; no approved 3D master exists. Differing legacy concept sheets are not silently substituted.'
 mp.write_text(json.dumps(m,indent=2)+'\n')
 reports={t:evaluate(m,mp.parent,t) for t in ['prototype','publish']}
 for t,report in reports.items():(mp.parent/(slug+'-'+t+'-gate.json')).write_text(json.dumps(report,indent=2)+'\n');assert report['status']=='blocked'
 status={'design':f['name'],'slug':slug,'manifest':str(mp),'historian':history[slug]['verdict'],'sculptor':sculpture[slug]['verdict'],'manufacturing':manufacture[slug]['verdict'],'technical_mesh_and_slice_checks':'slice/version identity verified; topology and fidelity unresolved','prototype_gate':'blocked','publication_gate':'blocked','prototype_blockers':reports['prototype']['blockers'],'publication_blockers':reports['publish']['blockers']}
 statuses.append(status)
 cards.append(f'''<article id="{slug}"><h2>{escape(f['name'])}</h2><p><b>Historical: {status['historian']} · Sculpture: {status['sculptor']} · Manufacturing: {status['manufacturing']}</b></p><p>{escape(history[slug]['whole'])}</p><p><b>Strongest sculpture concern:</b> {escape(sculpture[slug]['strongest'])}</p><p><b>Process concern:</b> {escape(manufacture[slug]['observation'])}</p><a href="critic-evidence-{DAY}/{slug}/front_clay.png"><img loading="lazy" src="critic-evidence-{DAY}/{slug}/front_clay.png" alt="Actual current mesh in neutral clay"></a><p>{' · '.join(f'<a href="critic-evidence-{DAY}/{slug}/{name}.png">{label}</a>' for name,label in [('oblique_left','Left oblique'),('oblique_right','Right oblique'),('bottom_edges','Complete bottom edges'),('principal_details','Whole motifs / opposite raking'),('critical_sections','Exact sections'),('all_edges','All eight edge views')])} · <a href="independent-manufacturing-{DAY}/{slug}-critical-paths.png">Actual toolpaths</a></p></article>''')
 (QUALITY/'current-gate-status.json').write_text(json.dumps(statuses,indent=2)+'\n')

# Standalone local evidence package; original native projects remain unchanged.
for folder in [f'critic-evidence-{DAY}',*[f'independent-{role}-{DAY}' for role in roles]]:
 shutil.copytree(QUALITY/folder,DEST/folder,dirs_exist_ok=True)
for name in ['current-gate-status.json','REPAIR-PLAN-2026-11-22.md']:
 p=QUALITY/name
 if p.exists():shutil.copy2(p,DEST/name)
html='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Independent frame quality review</title><style>body{max-width:1100px;margin:35px auto;padding:0 20px;background:#faf9f6;color:#222;font:16px/1.5 system-ui}h1{line-height:1.15}article{padding-top:25px;margin-top:35px;border-top:1px solid #aaa}img{max-width:650px;width:100%;height:auto}.hold{background:#f6e1d9;padding:20px;border:2px solid #a43}a{color:#155d85}</style><h1>Independent frame quality review</h1><p class="hold"><b>All eight candidates remain rejected or unresolved. None is approved to print or publish.</b><br>These are actual current mesh diagnostics, not corrected replacement models. Real flower cups/folds survive in several designs, but perimeter walls, root transitions and visual hierarchy still need correction. Successful slicing did not validate those qualities.</p><p>Three separate AI reviewers examined historical composition, sculpture and actual manufacturing evidence. No blind reviewer calibration or current physical validation has occurred. Separate AI reviews are not human certification.</p><p>'''+' · '.join(f'<a href="independent-{role}-{DAY}/REPORT.md">{role.title()} report</a>' for role in roles)+''' · <a href="REPAIR-PLAN-2026-11-22.md">Correction plan and diagnosed cause</a></p><p>Native dimensions and 10 mm rulers are included; on-screen scale varies. Neutral clay and opposite raking lighting disable the earlier terrain-shadow approximation. Current source illustrations are identified, but there is no frozen approved sculptural master. Historical object comparisons carry their stated period, material and scale limits.</p>'''+''.join(cards)+'</html>'
html=html.replace('Correction plan and diagnosed cause</a></p>',f'Correction plan and diagnosed cause</a> · <a href="independent-historical-{DAY}/ADDENDUM-expanded-evidence.md">Historian addendum after full diagnostics</a></p>')
(DEST/'Review.html').write_text(html)
old=Path.home()/'Downloads'/('Continuous-Rim-Frame-Review-'+DAY)
if old.is_dir():
 shutil.copy2(QUALITY/'current-gate-status.json',old/'Quality-Gate-Status.json')
 p=old/'Review.html';s=p.read_text();marker='<!-- independent-review-link -->'
 if marker not in s:
  banner=f'''{marker}<div style="padding:20px;background:#f6e1d9;border:2px solid #a43;margin:20px"><b>Independent reviews completed: all eight still on hold.</b> Substantive sculpture defects and manufacturing uncertainties remain. <a href="../Frame-Quality-Review-{DAY}/Review.html">Open the complete independent review and neutral mesh diagnostics.</a></div>'''
  s=s.replace('<body>','<body>'+banner,1) if '<body>' in s else s.replace('</style>','</style>'+banner,1) if '</style>' in s else s+banner;p.write_text(s)
print('All eight actual critiques recorded; all gates remain blocked. Review:',DEST/'Review.html')
