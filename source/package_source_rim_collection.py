# SPDX-License-Identifier: MIT
"""Package audited native models and actual-mesh visual evidence for review."""
import json,hashlib,shutil,html
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from paths import ROOT

BUILD=ROOT/'build/source-rim-collection'
DEST=Path('/Users/os/Downloads/Source-Rim-Frame-Review')
CAT=json.loads((ROOT/'catalog/current.json').read_text())['frames']
DS=json.loads((ROOT/'source/designs-current.json').read_text())

def main():
 for name in ['Projects','Previews','STL','Audit','Source-Art']:(DEST/name).mkdir(parents=True,exist_ok=True)
 records=[]
 for f,d in zip(CAT,DS):
  slug=f['slug'];q=BUILD/slug;r=json.loads((q/'checks.json').read_text());p=Path(r['project']);sha=hashlib.sha256(p.read_bytes()).hexdigest();m=json.loads((q/'render-manifest.json').read_text())
  assert sha==r['project_sha256']==r['slice_input_sha256']==m['project_sha256']
  assert r['exported_contour_audit']['project_sha256']==sha and all(not x['warnings'] for x in r['plates'])
  shutil.copy2(p,DEST/'Projects'/p.name)
  for n in ['front.png','oblique.png','edge-review.png','low-angle.png']:
   assert hashlib.sha256((q/n).read_bytes()).hexdigest()==m['files'][n]
   pv=DEST/'Previews'/slug;pv.mkdir(exist_ok=True);shutil.copy2(q/n,pv/n)
  stl=DEST/'STL'/slug;stl.mkdir(exist_ok=True)
  for n in ['mat','front-ornament','back']:shutil.copy2(q/(n+'.stl'),stl/(n+'.stl'))
  shutil.copy2(q/'checks.json',DEST/'Audit'/(slug+'-checks.json'));shutil.copy2(q/'slice/result.json',DEST/'Audit'/(slug+'-slicer.json'))
  shutil.copy2(ROOT/d['depth_file'],DEST/'Source-Art'/(slug+'.png'));records.append(r)
 for name in ['Collection-front.png','Collection-oblique.png']:shutil.copy2(BUILD/name,DEST/name)
 (DEST/'Audit.json').write_text(json.dumps(records,indent=2)+'\n')
 text='''SOURCE-RIM FRAME REVIEW — 21 November 2026

Supersedes the earlier Updated-Frame-Designs and Frame-Rail-Corrections local
review bundles. No print was submitted and no public release was changed.

All eight designs were checked against their source art at the inner rim and
outer silhouette. The audit found added bands or fitting tabs on seven designs.
Floral Corners was clear and its project is unchanged.

The revised files remove generated bands/tabs and align the continuous inner
rim with the actual source border. Complete flower crossings are protected.
Canted Octagon and Cushion Cartouche retain their original inner rims; their
corrections address only outer fitting tabs. The other five corrected designs
also have their inner borders aligned and cleaned.
Original carved rails that are present in the source are retained. No arbitrary
height-field threshold was used to erase a genuine source rim.

Four carvings are uniformly larger to conceal the photo carrier with the
natural carving outline, without local tabs. Exact photo openings remain
unchanged. Overhang slopes retain the confirmed 30-degree-above-bed convention.

IMPORTANT: PORTRAIT OVAL NEEDS THE NEW MATCHING BACK ON PLATE2.
Two clip positions were adjusted beneath the carving. Its old back does not
match this front. The other seven existing matching backs remain compatible.

P2S 0.4mm, PLA, 0.08mm layers, supports off, no brim. Plate 1 is gray mat/black
ornament; plate 2 is the matching black back. All 16 plates sliced without
warnings. New versions are unprinted review candidates. Verify actual AMS
mapping before any later print. Gold in previews only reveals geometry.

Open Review.html for full fronts, obliques, before/after edge details, low-angle
base views, original source art, individual projects and exact sizes.
Projects/*.3mf preserve assembly placement. Aligned STL parts are available in
the companion STL archive; keep mat and ornament aligned when importing.

SIZES AND DIGITAL PRINT ESTIMATES
'''
 def dur(sec):
  m=round(sec/60);return f'{m//60}h{m%60:02}m'
 for r in records:
  a,c=r['plates'];text+=f"{r['design']}: {r['dimensions_mm'][0]:.1f}x{r['dimensions_mm'][1]:.1f}mm, carving +{r['carving_growth_percent']:g}%; front {dur(a['seconds'])}/{a['grams']:.2f}g, back {dur(c['seconds'])}/{c['grams']:.2f}g. "+('Existing back compatible.' if r['existing_back_compatible'] else 'NEW BACK REQUIRED.')+'\n'
 (DEST/'README.txt').write_text(text)
 cards=[];summary=[]
 for r in records:
  slug=r['slug'];name=html.escape(r['design']);a=r['source_audit'];issues=[]
  if a['inward_material_mm3']>.5:issues.append('inner band')
  if a['outward_material_mm3']>.5:issues.append('outer fit tab')
  issue=' + '.join(issues) or 'clear; unchanged'
  back='Existing back retained' if r['existing_back_compatible'] else 'NEW MATCHING BACK REQUIRED — plate 2'
  summary.append(f'<tr><td><a href="#{slug}">{name}</a></td><td>{issue}</td><td>+{r["carving_growth_percent"]:g}%</td><td>{r["dimensions_mm"][0]:.1f} × {r["dimensions_mm"][1]:.1f} mm</td><td>{back}</td></tr>')
  cards.append(f'''<section id="{slug}"><h2>{name}</h2><p>{html.escape(issue)} · {back} · <a href="Projects/{Path(r['project']).name}">Bambu Studio project</a></p><div class="pair"><a href="Previews/{slug}/front.png"><img src="Previews/{slug}/front.png" alt="Actual mesh front"></a><a href="Previews/{slug}/oblique.png"><img src="Previews/{slug}/oblique.png" alt="Actual mesh oblique"></a></div><a href="Previews/{slug}/edge-review.png"><img src="Previews/{slug}/edge-review.png" alt="Before and after edge audit"></a><a href="Previews/{slug}/low-angle.png"><img src="Previews/{slug}/low-angle.png" alt="Low angle inner and outer edge inspection"></a><details><summary>Original source art</summary><img src="Source-Art/{slug}.png" alt="Original source study"></details></section>''')
 page='''<!doctype html><html><meta charset="utf-8"><title>Source-rim frame review</title><style>body{font:17px/1.5 system-ui;background:#f0ece4;color:#202020;margin:30px auto;max-width:1250px;padding:0 24px}h1{font-size:38px}h2{font-size:28px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:15px}img{display:block;width:100%;height:auto}section{margin:65px 0;border-top:1px solid #bbb;padding-top:20px}table{width:100%;border-collapse:collapse}td,th{padding:10px;border-bottom:1px solid #bbb;text-align:left}a{color:#185c7d}summary{cursor:pointer;padding:12px;background:#e2dbcc}.notice{background:#fff5d8;padding:18px;border-left:4px solid #ad7b19}</style><h1>Source-rim frame review</h1><p>All eight audited. Seven corrected; Floral Corners unchanged. Actual mesh renders, with diagnostic gold to make the shape visible. Projects retain gray/black PLA.</p><p class="notice"><strong>Unprinted review candidates.</strong> Four carvings grow uniformly by 3.4–8.2%; photo apertures remain exact. Portrait Oval needs its new matching back on plate 2. All 16 plates slice without warnings. Nothing was sent to a printer or published.</p><p><a href="README.txt">Readme and estimates</a> · <a href="Audit.json">Exact-version checks</a></p><table><thead><tr><th>Frame</th><th>Issue found</th><th>Carving size</th><th>New outer dimensions</th><th>Back</th></tr></thead><tbody>'''+''.join(summary)+'</tbody></table>'+''.join(cards)+'</html>'
 (DEST/'Review.html').write_text(page)
 manifest={str(p.relative_to(DEST)):hashlib.sha256(p.read_bytes()).hexdigest() for p in DEST.rglob('*') if p.is_file() and p.name!='SHA256.json'}
 (DEST/'SHA256.json').write_text(json.dumps(manifest,indent=2)+'\n')
 for name,stl in [('Source-Rim-Frames.zip',False),('Source-Rim-STLs.zip',True)]:
  target=DEST.parent/name
  with ZipFile(target,'w',ZIP_DEFLATED,compresslevel=6) as z:
   for p in sorted(DEST.rglob('*')):
    if p.is_file() and (('STL' in p.relative_to(DEST).parts)==stl or p.name in ['README.txt','SHA256.json']):z.write(p,Path(DEST.name)/p.relative_to(DEST))
  with ZipFile(target) as z:
   assert z.testzip() is None
   assert len([n for n in z.namelist() if n.endswith('.stl' if stl else '.3mf')])==(24 if stl else 8)
  print('ARCHIVE',target,target.stat().st_size,flush=True)
 print('COMPLETE',DEST,flush=True)

if __name__=='__main__':main()
