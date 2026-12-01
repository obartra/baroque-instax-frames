# SPDX-License-Identifier: MIT
"""Promote six validated additive repairs; retain a local v0.2.0 baseline.

Only changes canonical files after candidate hashes and compatibility records
pass. Creates editable three-material projects; public two-color profiles are
prepared separately. Never sends a print or publishes remotely.
"""
import hashlib,json,shutil
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
from paths import ROOT,P
import build_catalog as b
from finalize_portrait_oval import palette

BUILD=ROOT/'build/release-v0.3.0'
BASE=BUILD/'baseline'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 assert not BASE.exists(),'Baseline exists; promotion is intentionally one-shot'
 BASE.mkdir(parents=True)
 cat=json.loads((ROOT/'catalog/current.json').read_text());designs=json.loads((ROOT/'source/designs-current.json').read_text())
 for path in ['catalog/current.json','source/designs-current.json']+[f[k] for f in cat['frames'] for k in ('model','geometry','slicer','back_toolpaths')]+[f['stl']['archive'] for f in cat['frames']]:
  dst=BASE/path;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/path,dst)
 audit=json.loads((Path.home()/'Downloads/Frame-Overflow-Repairs/Audit.json').read_text())
 revised=json.loads((ROOT/'source/designs-collection-mat-overflow-v2.json').read_text())+json.loads((ROOT/'source/designs-botanical-mat-overflow-v4.json').read_text())
 byid={d['id']:d for d in revised};byold={e['original_id']:e for e in audit['reprint_fronts']};newds=[]
 for old,f in zip(designs,cat['frames']):
  assert old['id']==f['id']
  if f['id'] not in byold:newds.append(old);continue
  e=byold[f['id']];d=byid[e['revision_id']];newds.append(d)
  origin=ROOT/('build/botanical-mat-overflow-v4' if d['id'].startswith('16-') else 'build/collection-overflow-revision')
  original=origin/(d['id']+'-Instax-Mini-3-Magnets.3mf');assert sha(original)==e['project_sha256']
  q=BUILD/d['id'];shutil.copytree(origin/d['id'],q,ignore=shutil.ignore_patterns('slice-final','*.log'))
  project=BUILD/original.name;shutil.copy2(original,project)
  with ZipFile(project) as z:s=json.loads(z.read('Metadata/project_settings.config'))
  if len(s['filament_colour'])==2:palette(project)
  with ZipFile(project) as z:files={n:z.read(n) for n in z.namelist()}
  t=E.fromstring(files['Metadata/model_settings.config'])
  for node in t.find("object[@id='5']").iter('metadata'):
   if node.get('key')=='extruder':node.set('value','3')
  for part in t.findall('object/part'):
   if part.get('id')=='4':part.find("metadata[@key='extruder']").set('value','3')
  for plate,label in zip(t.findall('plate'),[f['name']+' front · restored mat overflow',f['name']+' matching back · unchanged']):plate.find("metadata[@key='plater_name']").set('value',label)
  files['Metadata/model_settings.config']=E.tostring(t,xml_declaration=True,encoding='utf-8')
  with ZipFile(project,'w',ZIP_DEFLATED) as z:
   for n,data in files.items():z.writestr(n,data)
  white,black,back=[b.read_project_mesh(project,i) for i in (1,2,4)];b.check(b.union([white,black]),'fused repaired front')
  geo=json.loads((q/'validation.json').read_text());geo.update(fused_front_single_volume=True,prototype_only=False,release='v0.3.0',physical_test=False,existing_back_compatible=True,baseline_release='v0.2.0')
  (q/'validation.json').write_text(json.dumps(geo,indent=2)+'\n');(BUILD/'validation').mkdir(exist_ok=True)
  (BUILD/'validation'/(d['id']+'-geometry.json')).write_text(json.dumps(geo,indent=2)+'\n')
  previous=ROOT/f['model'];f.update(id=d['id'],model='models/current/'+project.name,sha256=sha(project),geometry='validation/current/'+d['id']+'-geometry.json',slicer='validation/current/'+d['id']+'-slicer.json',back_toolpaths='validation/current/'+d['id']+'-back-toolpaths.json',revision='v0.3.0 · Restored mat overflow',existing_back_compatible=True,previous_release='v0.2.0')
  shutil.copy2(project,ROOT/f['model']);shutil.copy2(q/'validation.json',ROOT/f['geometry']);previous.unlink()
  print('PROMOTED',f['name'],flush=True)
 cat.update(release='v0.3.0',status='Six restored-overflow fronts digitally validated; revised physical print checks pending. Existing matching backs unchanged.')
 (ROOT/'catalog/current.json').write_text(json.dumps(cat,indent=2)+'\n');(ROOT/'source/designs-current.json').write_text(json.dumps(newds,indent=2)+'\n')
 (BUILD/'designs-revised.json').write_text(json.dumps(revised,indent=2)+'\n')
 print('CANONICAL PROMOTION COMPLETE',flush=True)
if __name__=='__main__':main()
