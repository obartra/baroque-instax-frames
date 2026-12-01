"""Publish no changes: package exact sliced/reviewed files for local inspection."""
import json,hashlib,shutil,html
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from paths import ROOT
BUILD=ROOT/'build/continuous-rim-2026-11-22'
DEST=Path('/Users/os/Downloads/Continuous-Rim-Frame-Review-2026-11-22')
CAT=json.loads((ROOT/'catalog/current.json').read_text())['frames']
def dur(s):
 m=round(s/60);return f'{m//60}h {m%60:02}m'
def main():
 for name in ['Projects','Previews','STL','Audit']:(DEST/name).mkdir(parents=True,exist_ok=True)
 records=[];cards=[];rows=[]
 for f in CAT:
  slug=f['slug'];q=BUILD/slug;r=json.loads((q/'checks.json').read_text());p=Path(r['project']);sha=hashlib.sha256(p.read_bytes()).hexdigest();manifest=json.loads((q/'render-manifest.json').read_text())
  assert sha==r['project_sha256']==r['slice_input_sha256']==manifest['project_sha256']==r['exported_mesh_checks']['sha256'],(slug,'evidence is for a different project')
  assert r['slicer_return_code']==0 and len(r['plates'])==2 and all(not x['warning'] for x in r['plates']),slug
  assert r['exported_mesh_checks']['all_meshes_watertight'] and r['exported_mesh_checks']['single_connected_ornament']
  assert r['exported_mesh_checks']['exposed_rim_rays']>50
  shutil.copy2(p,DEST/'Projects'/p.name);pv=DEST/'Previews'/slug;pv.mkdir(exist_ok=True);st=DEST/'STL'/slug;st.mkdir(exist_ok=True)
  for n in ['front.png','oblique.png','bottom-edges.png']:
   assert hashlib.sha256((q/n).read_bytes()).hexdigest()==manifest['images'][n];shutil.copy2(q/n,pv/n)
  for n in ['mat','front-ornament','back']:shutil.copy2(q/(n+'.stl'),st/(n+'.stl'))
  for src,label in [(q/'checks.json','checks'),(q/'slice/result.json','slicer'),(q/'render-manifest.json','renders')]:shutil.copy2(src,DEST/'Audit'/(slug+'-'+label+'.json'))
  support=r.get('removable_support_required',False);back='Use bundled revised back' if not r['existing_back_compatible'] else 'Existing matching back retained';front,bp=r['plates'];r.update(delivered_project=str(DEST/'Projects'/p.name),review_page=str(DEST/'Review.html'));records.append(r)
  rows.append(f'<tr><td><a href="#{slug}">{html.escape(f["name"])}</a></td><td>{"Tree supports on front" if support else "Supports off"}</td><td>{dur(front["seconds"])} / {front["grams"]:.1f} g</td><td>{dur(bp["seconds"])} / {bp["grams"]:.1f} g</td><td>{back}</td></tr>')
  cards.append(f'<section id="{slug}"><h2>{html.escape(f["name"])}</h2><p><a href="Projects/{p.name}">Bambu Studio project</a> · {back} · <a href="Audit/{slug}-checks.json">Checks and hashes</a></p><div class="pair"><a href="Previews/{slug}/front.png"><img src="Previews/{slug}/front.png" alt="Actual mesh front"></a><a href="Previews/{slug}/oblique.png"><img src="Previews/{slug}/oblique.png" alt="Actual mesh low angle"></a></div><img src="Previews/{slug}/bottom-edges.png" alt="Inner and outer bottom edges"></section>')
 comparison=BUILD/'Rim-Comparison.png';shutil.copy2(comparison,DEST/comparison.name)
 shutil.copy2(ROOT/'docs/FRAME-QUALITY-GATES.md',DEST/'FRAME-QUALITY-GATES.md')
 shutil.copy2(ROOT/'quality/current-gate-status.json',DEST/'Quality-Gate-Status.json')
 shutil.copytree(ROOT/'quality/reviews',DEST/'Quality-Manifests',dirs_exist_ok=True)
 (DEST/'Audit.json').write_text(json.dumps(records,indent=2)+'\n')
 notes='''INNER RIM CORRECTION — LOCAL REVIEW — 22 November 2026

Not printed, physically validated, or published. The stricter historical,
concept/master, independent critique and physical quality gates are incomplete.
All eight projects are blocked under that standard; digital mesh/slicer passes
do not override it. See FRAME-QUALITY-GATES.md and Quality-Gate-Status.json.
All eight projects are held
for user visual review. This supersedes the previous Restored-Carving review
as a print candidate, not as a public release.

Issue
The restoration mixed up the source-image empty-space contour, the actual
CAD mat reserve, and flower-cleanup masks. It clipped some portions of the
inner architectural moulding and left other portions buried under the
carving height field. A solid somewhere under the relief was insufficient
proof that the black border remained visibly intact.

Correction
- Restored the existing narrow 1.8 mm bead/cove moulding at the actual inner
  architectural rail. Its profile is retained rather than widened.
- Recovered original inner-rail geometry where prior cleanup erased it.
- Revealed the bead profile in exposed stretches; complete flower footprints
  and their existing source relief are protected from that operation.
- Kept the bead below existing flower surfaces. Low petal tips are not raised,
  flattened, or replaced by moulding.
- Preserved two small original Cushion Cartouche stem attachments from the
  prior mesh rather than drop disconnected ornament or add a new support shelf.
- Removed obsolete inward oval rim remnants at the flower junctions while
  explicitly preserving complete flower geometry.
- No exterior fitting extensions, bottom aprons or widened frame outlines.
  Segmental Arch and Acanthus Gallery retain their existing visible rail
  treatment; only tiny rim continuity differences are filled there.

Mat and back mesh bytes are unchanged from the preceding review candidates.
Exact photo apertures remain unchanged. Portrait Oval still requires the
bundled revised back; the other seven older matching backs remain compatible.

Validation
Actual exported projects were checked for watertight meshes, one substantial
connected ornament, photo/mat/back clearances, retained flower surface heights,
and continuous exposed moulding. Separate ray probes confirm the bead is not
merely buried below other relief. The original outer silhouette bounds all
new geometry. Hashes tie each actual-mesh preview and slicer result to its
project. Negligible near-coplanar numerical Boolean residuals are recorded.
These are digital checks, not approval of appearance or physical print quality.

P2S, 0.4 mm nozzle, PLA, 0.08 mm layers, 0.20 mm initial layer, no brim.
Plate 1: gray mat + black ornament. Plate 2: matching black back.
The five prior front support profiles are preserved (Botanical Garland,
Cushion Cartouche, Canted Octagon, Portrait Oval, Landscape Oval); backs remain
support-free. Other three fronts have supports off. All 16 plates slice with
no warning messages. CLI estimates can differ from Studio purge-tower costs.

Open Review.html for front and oblique previews, inner/outer bottom-edge
close-ups, individual projects and estimates. Keep aligned STL mat and
ornament as parts of one object; back belongs on a separate plate.
Do not send a print until the user approves the actual-mesh appearance.
'''
 (DEST/'README.txt').write_text(notes);(DEST/'CHANGELOG.txt').write_text(notes)
 page='''<!doctype html><meta charset="utf-8"><title>Inner rim correction · unprinted review</title><style>body{font:17px system-ui;background:#eee9df;color:#292925;max-width:1500px;margin:40px auto;padding:0 22px}h1{font-size:38px}a{color:#23536d}img{max-width:100%;height:auto}.pair{display:grid;grid-template-columns:1fr 1fr;gap:12px}table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:left;padding:12px;border-bottom:1px solid #bdb8af}section{margin:65px 0}p{line-height:1.55}.hold{padding:18px;background:#fff6df;border-left:5px solid #846329}</style><h1>Inner rim correction</h1><p class="hold">Unprinted actual-mesh review. All eight projects remain on hold for your visual approval. Nothing has been published or sent to the printer.</p><p>The narrow moulding is restored as a visible border around the mat. Complete sculpted flowers cross in front of it. The rim no longer gets clipped by flower masks or buried under the rail height field. Existing photo openings, mats and matching backs are retained.</p><p><a href="README.txt">Full change notes</a> · <a href="Audit.json">Digital evidence</a> · <a href="FRAME-QUALITY-GATES.md">Stricter review protocol</a> · <a href="Quality-Gate-Status.json">Pending quality gates</a></p><img src="Rim-Comparison.png" alt="Previous and corrected actual-mesh rim comparison"><h2>Projects and slicer estimates</h2><p>P2S · 0.4 mm · PLA · 0.08 mm layers. All 16 plates slice without warnings. Five fronts retain removable supports. Portrait Oval requires the bundled revised back. Physical validation pending.</p><table><tr><th>Frame</th><th>Front supports</th><th>Front time / mass</th><th>Back time / mass</th><th>Back compatibility</th></tr>'''+''.join(rows)+'</table>'+''.join(cards)
 (DEST/'Review.html').write_text(page)
 hashes={str(p.relative_to(DEST)):hashlib.sha256(p.read_bytes()).hexdigest() for p in DEST.rglob('*') if p.is_file() and p.name!='SHA256.json'};(DEST/'SHA256.json').write_text(json.dumps(hashes,indent=2)+'\n')
 archives=[]
 for label,names in [('Projects',['Projects','Previews','Audit','Review.html','README.txt','CHANGELOG.txt','Audit.json','SHA256.json','Rim-Comparison.png','FRAME-QUALITY-GATES.md','Quality-Gate-Status.json','Quality-Manifests']),('STLs',['STL','README.txt','CHANGELOG.txt','Audit.json','FRAME-QUALITY-GATES.md','Quality-Gate-Status.json','Quality-Manifests'])]:
  target=DEST.parent/f'Continuous-Rim-Frame-{label}-2026-11-22.zip'
  with ZipFile(target,'w',ZIP_DEFLATED,compresslevel=5) as z:
   for name in names:
    base=DEST/name
    for p in (sorted(base.rglob('*')) if base.is_dir() else [base]):
     if p.is_file():z.write(p,str(p.relative_to(DEST)))
  with ZipFile(target) as z:assert z.testzip() is None
  archives.append({'path':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'bytes':target.stat().st_size})
 print(json.dumps({'review':str(DEST/'Review.html'),'archives':archives,'projects':len(records)},indent=2))
if __name__=='__main__':main()
