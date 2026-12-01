# SPDX-License-Identifier: MIT
"""Stage two corrected review projects with exact digital-check evidence."""
import json,hashlib,shutil
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from paths import ROOT

BUILD=ROOT/'build/no-false-bottom-rails'
DEST=Path('/Users/os/Downloads/Frame-Rail-Corrections')

def main():
 DEST.mkdir(exist_ok=True);rows=[]
 for slug in ['segmental-arch','botanical-garland']:
  q=BUILD/slug;r=json.loads((q/'checks.json').read_text());p=Path(r['project'])
  assert r['project_sha256']==r['sliced_sha256']==hashlib.sha256(p.read_bytes()).hexdigest()
  assert len(r['plates'])==2 and not any(x['warnings'] for x in r['plates'])
  assert r['added_mm3']<.003 and r['mat_back_bytes_unchanged']
  shutil.copy2(p,DEST/p.name)
  stl=DEST/'STL'/slug;stl.mkdir(parents=True,exist_ok=True)
  for name in ['mat','front-ornament','back']:shutil.copy2(q/(name+'.stl'),stl/(name+'.stl'))
  raw=DEST/'Checks';raw.mkdir(exist_ok=True);shutil.copy2(q/'slice/result.json',raw/(slug+'-slice.json'));shutil.copy2(q/'checks.json',raw/(slug+'-geometry.json'));rows.append(r)
 for name in ['Bottom-Rim-Before-After.png','Corrected-Frames.png']:shutil.copy2(BUILD/name,DEST/name)
 text='''BOTTOM RIM CORRECTIONS — 21 November 2026

These replace the Segmental Arch and Botanical Garland projects in the earlier
Updated-Frame-Designs package, after the user rejected artificial bottom bands.

The correction subtracts the generated inner rail/background band and caps
the remaining bottom surface by the authored source relief. It adds no frame
material. Botanical's reworked flower regions are protected. The exact photo
apertures, gray mats, matching backs and closed socket roofs are retained.

P2S 0.4 mm, PLA, 0.08 mm layers, supports off, no brim.
Plate 1: gray mat and black ornament. Plate 2: unchanged matching black back.
All four plates sliced without warnings. Filament mapping must be checked
against actual spools before a later print. No print was sent or published.

The before/after image uses the actual native meshes. Gold only reveals shape.
These remain unprinted candidates for USER visual review. Earlier historian
approvals do not override the user's rejection or approve this new correction.

The other six projects from the previous package are unchanged by this work.
STL parts use aligned assembly coordinates. Keep mat and ornament aligned if
importing independently; opening the complete 3MF preserves their placement.
'''
 (DEST/'README.txt').write_text(text)
 manifest={str(p.relative_to(DEST)):hashlib.sha256(p.read_bytes()).hexdigest() for p in DEST.rglob('*') if p.is_file() and p.name!='SHA256.json'}
 (DEST/'SHA256.json').write_text(json.dumps(manifest,indent=2)+'\n')
 target=DEST.parent/'Frame-Rail-Corrections.zip'
 with ZipFile(target,'w',ZIP_DEFLATED,compresslevel=6) as z:
  for p in sorted(DEST.rglob('*')):
   if p.is_file():z.write(p,Path(DEST.name)/p.relative_to(DEST))
 with ZipFile(target) as z:
  assert z.testzip() is None
  assert len([p for p in z.namelist() if p.endswith('.3mf')])==2
  assert len([p for p in z.namelist() if p.endswith('.stl')])==6
 print('DELIVERED',target,target.stat().st_size,flush=True)

if __name__=='__main__':main()
