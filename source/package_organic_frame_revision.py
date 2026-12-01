# SPDX-License-Identifier: MIT
"""Verify and stage the complete review delivery; never operates a printer."""
import json,hashlib,shutil,sys
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from paths import ROOT
import build_catalog as b

OUT=ROOT/'build/organic-petals-v2'
DEST=Path('/Users/os/Downloads/Updated-Frame-Designs')
CAT=json.loads((ROOT/'catalog/current.json').read_text())['frames']

def verify():
 records=[]
 for f in CAT:
  q=OUT/f['slug'];p=q/(f['slug']+'-Updated-Petals.3mf');r=json.loads((q/'checks.json').read_text())
  sha=hashlib.sha256(p.read_bytes()).hexdigest();assert sha==r['project_sha256']==r['slice_input_sha256']
  assert len(r['plates'])==2 and all(not x['warnings'] for x in r['plates'])
  with ZipFile(p) as z,ZipFile(r['source']) as old:
   assert z.testzip() is None
   assert all(z.read(f'3D/Objects/object_{i}.model')==old.read(f'3D/Objects/object_{i}.model') for i in (1,4))
   settings=json.loads(z.read('Metadata/project_settings.config'))
   assert settings['enable_support']=='0' and settings['brim_type']=='no_brim'
   assert settings['printer_model']=='Bambu Lab P2S' and settings['nozzle_diameter']==['0.4']
   assert settings['layer_height']=='0.08'
  for i in (1,2,4):b.check(b.read_project_mesh(p,i),f['name']+str(i))
  r.update(all_three_meshes_watertight_and_single_volume=True,mat_back_bytes_unchanged=True,printer='Bambu Lab P2S 0.4 mm',layer_height_mm=.08,supports=False,brim=False)
  (q/'checks.json').write_text(json.dumps(r,indent=2)+'\n');records.append(r)
  print('VERIFIED',f['name'],flush=True)
 (OUT/'checks.json').write_text(json.dumps(records,indent=2)+'\n')
 return records

def stage(records):
 manifest=json.loads((OUT/'Review-manifest.json').read_text())
 assert {r['slug']:r['project_sha256'] for r in records}=={r['slug']:r['sha256'] for r in manifest},'previews are not bound to final models'
 assert all(hashlib.sha256(Path(r['project']).read_bytes()).hexdigest()==r['project_sha256'] for r in records)
 DEST.mkdir(exist_ok=True);(DEST/'Projects').mkdir(exist_ok=True);(DEST/'STL').mkdir(exist_ok=True);(DEST/'Previews').mkdir(exist_ok=True)
 for r in records:
  q=OUT/r['slug'];shutil.copy2(r['project'],DEST/'Projects'/Path(r['project']).name)
  stl=DEST/'STL'/r['slug'];stl.mkdir(exist_ok=True)
  for n in ('mat','front-ornament','back'):shutil.copy2(q/(n+'.stl'),stl/(n+'.stl'))
 for p in OUT.glob('*.png'):shutil.copy2(p,DEST/'Previews'/p.name)
 for n in ('checks.json','Review-manifest.json','Cushion-Underside-Proof.json'):
  shutil.copy2(OUT/n,DEST/n)
 readme='''UPDATED FRAME DESIGNS — LOCAL REVIEW REVISION

Eight complete two-plate Bambu Studio projects, each with its matching back.
Plate 1: light gray mat and black ornament. Plate 2: black back.
Bambu Lab P2S, 0.4 mm nozzle, PLA, 0.08 mm layers, supports off, no brim.
Each current project was sliced locally on both plates. No print was sent.

This revision replaces the rejected blocked/clipped flower repairs. The
principal flowers on Botanical Garland and Portrait Oval, and the corner
flowers and central acanthus leaves on Cushion Cartouche, were resculpted.
The other five designs retain the preceding corrected geometry; Segmental
Arch and Acanthus Gallery needed no overlap change. All mats, photo openings,
back fits, socket cavities and closed socket roofs are retained.

Over-mat ornaments grow from local 30-degree-above-bed undersides (60 degrees
from vertical), with no mat-grounded pillars. Thin edges and variable petal
surfaces replace rolled rims and padded overlaps. No central support cone.
Centers are deliberately stylized, integrated radial relief rather than
antique-quality botanical carving. The historian-role review is an AI design
critique, not an attribution or physical certification.

Open Projects/*.3mf in Bambu Studio to inspect or reslice. Check actual filament
and AMS mapping before any later print. The included STL parts share aligned
coordinates; import mat and ornament as parts of one multicolor front if
reconstructing from STL. Do not rotate/center each part independently.

Previews render the exact model meshes. Gold in inspection views is diagnostic;
actual project colors are gray and black. All files in this revision are
unprinted. No release or public listing has been updated by this work.

PRINT ESTIMATES (front includes both gray and black PLA):
'''
 def duration(s):
  minutes=round(s/60);return f'{minutes//60}h {minutes%60:02}m'
 for r in records:
  a,c=r['plates'];readme+=f"{r['design']}: front {duration(a['seconds'])}, {a['grams']:.2f} g; back {duration(c['seconds'])}, {c['grams']:.2f} g. No slicer warnings.\n"
 (DEST/'README.txt').write_text(readme)
 print('STAGED',DEST,flush=True)

if __name__=='__main__':
 records=json.loads((OUT/'checks.json').read_text()) if '--stage' in sys.argv else verify()
 stage(records)
