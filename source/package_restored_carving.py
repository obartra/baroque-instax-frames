"""Bundle exact validated local review files without publishing or printing."""
import json,hashlib,shutil,html,datetime
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from paths import ROOT
BUILD=ROOT/'build/restored-carving-2026-11-22'
DEST=Path('/Users/os/Downloads/Restored-Carving-Review-2026-11-22')
CAT=json.loads((ROOT/'catalog/current.json').read_text())['frames']
def dur(seconds):
 m=round(seconds/60);return f'{m//60}h {m%60:02}m'
def main():
 for name in ['Projects','Previews','STL','Audit']:(DEST/name).mkdir(parents=True,exist_ok=True)
 records=[];cards=[];rows=[]
 for f in CAT:
  slug=f['slug'];q=BUILD/slug;r=json.loads((q/'checks.json').read_text());p=Path(r['project']);sha=hashlib.sha256(p.read_bytes()).hexdigest();manifest=json.loads((q/'render-manifest.json').read_text())
  assert sha==r['project_sha256']==r['slice_input_sha256']==manifest['project_sha256']==r['exported_mesh_checks']['sha256'],(slug,'mismatched evidence')
  assert r['slicer_return_code']==0 and len(r['plates'])==2 and all(not x['warning'] for x in r['plates']),slug
  assert r['exported_mesh_checks']['all_meshes_watertight'] and r['exported_mesh_checks']['single_connected_ornament']
  shutil.copy2(p,DEST/'Projects'/p.name)
  pv=DEST/'Previews'/slug;pv.mkdir(exist_ok=True);st=DEST/'STL'/slug;st.mkdir(exist_ok=True)
  for name in ['front.png','oblique.png','bottom-edges.png']:
   assert hashlib.sha256((q/name).read_bytes()).hexdigest()==manifest['images'][name];shutil.copy2(q/name,pv/name)
  for name in ['mat','front-ornament','back']:shutil.copy2(q/(name+'.stl'),st/(name+'.stl'))
  for src,label in [(q/'checks.json','checks'),(q/'slice/result.json','slicer'),(q/'render-manifest.json','renders')]:shutil.copy2(src,DEST/'Audit'/(slug+'-'+label+'.json'))
  support=r.get('removable_support_required',False);back='Use bundled revised back' if not r['existing_back_compatible'] else 'Existing matching back retained';front,backplate=r['plates'];r.update(delivered_project=str(DEST/'Projects'/p.name),review_page=str(DEST/'Review.html'));records.append(r)
  rows.append(f'<tr><td><a href="#{slug}">{html.escape(f["name"])}</a></td><td>{"Restored sculpture" if r["changed"] else "Geometry retained"}</td><td>{"Tree supports on front" if support else "Supports off"}</td><td>{dur(front["seconds"])} / {front["grams"]:.1f} g</td><td>{dur(backplate["seconds"])} / {backplate["grams"]:.1f} g</td><td>{back}</td></tr>')
  cards.append(f'<section id="{slug}"><h2>{html.escape(f["name"])}</h2><p><a href="Projects/{p.name}">Bambu Studio project</a> · {back} · <a href="Audit/{slug}-checks.json">Geometry and version checks</a></p><div class="pair"><a href="Previews/{slug}/front.png"><img src="Previews/{slug}/front.png" alt="Actual mesh front"></a><a href="Previews/{slug}/oblique.png"><img src="Previews/{slug}/oblique.png" alt="Actual mesh oblique"></a></div><img src="Previews/{slug}/bottom-edges.png" alt="Inner and outer bottom edges"></section>')
 shutil.copy2(BUILD/'Botanical-Before-After.png',DEST/'Botanical-Before-After.png')
 (DEST/'Audit.json').write_text(json.dumps(records,indent=2)+'\n')
 text='''RESTORED CARVING REVIEW — 22 November 2026

Local design revision for user visual review. These revised files have NOT
been physically validated, printed, or published. The previous Botanical
Garland source-rim validation specimen was rejected for flat cutout flowers.
Do not reuse the rejected Source-Rim review files for another validation print.

What changed
- Replaced shallow radial flower patches with the earlier sculpted Botanical
  bowls and the original relief fields on the other affected fronts.
- Retained turned petals, cup depth, folds and center detail. Printable
  undersides no longer determine or flatten the visible upper relief.
- Undercut the large flower margins on Botanical Garland, Portrait Oval and
  Cushion Cartouche; material thickens inward into their actual carved bodies.
- Restored the original neighboring carving erased by the blanket patch cut.
  Preserved the architectural moulding behind the flowers. No added outer
  fitting tabs, visible bands, bottom extensions, shelves or aprons.
- Restored one small original low attachment in Cushion Cartouche rather than
  discard the disconnected ornament. Removed empty-border slivers in Portrait
  Oval while explicitly excluding all flower material from that cleanup.

All eight frames checked. Six fronts revised: Botanical Garland, Portrait
Oval, Cushion Cartouche, Canted Octagon, Floral Corners and Landscape Oval.
Segmental Arch and Acanthus Gallery retain their source-rim corrected geometry.

Important printing distinction
The complete source relief does not meet a 30-degree-above-bed underside
limit everywhere. Removable tree supports are configured on the fronts of
Botanical Garland, Portrait Oval, Cushion Cartouche, Canted Octagon and
Landscape Oval. Floral Corners, Segmental Arch and Acanthus Gallery keep
supports off. Support settings are per front object; matching backs remain
support-free. Supports use black PLA, with a 0.16 mm Z separation (Landscape Oval retains
its original tighter 0.08 mm support separation); detected
bridges are excluded where the digital slice permits. Landscape Oval retains
bridge supports and the original support separation to resolve its
unsupported-region warning. Landscape support removal needs particular care.

Every project: P2S, 0.4 mm nozzle, PLA, 0.08 mm layers, 0.20 mm initial layer,
no brim. Plate 1 = gray mat + black ornament. Plate 2 = matching black back.
Exact photo openings, current sizes, mat meshes and matching back meshes
are retained. PORTRAIT OVAL REQUIRES THE BUNDLED REVISED BACK; its original
older back is incompatible. The other seven existing matching backs fit.

Digital evidence
All 16 plates sliced successfully without warning messages. Exported meshes
were checked for watertightness, connected ornament, mat/photo clearance and
back clearance. Upper-surface ray probes check the exported relief against
the source heights, rather than only measuring the flower outlines. Actual
mesh renders show the exact geometry in gray/black, with no depth exaggeration.
Profile-only final changes preserve every other archive entry byte-for-byte;
those proofs bind the preview/geometry evidence to the final project hashes.
These checks do not establish physical surface quality or user visual approval.

Open Review.html for front and low-angle views, bottom-edge inspections,
individual project links, a Botanical before/after comparison and estimates.
CLI slicer estimates below include configured supports; Studio re-slicing can
change purge-tower costs and time. Do not send a print until visual review.

Aligned STL parts are supplied separately. Keep mat and ornament registered
as parts on one front plate; the matching back belongs on its own plate.

ESTIMATES (FRONT / MATCHING BACK)
'''
 for r in records:
  a,c=r['plates'];text+=f"{r['design']}: {dur(a['seconds'])}, {a['grams']:.1f} g / {dur(c['seconds'])}, {c['grams']:.1f} g; "+('front supports on' if r.get('removable_support_required') else 'supports off')+'\n'
 (DEST/'README.txt').write_text(text)
 (DEST/'CHANGELOG.txt').write_text('22 November 2026 — local sculptural repair, not a public release\n\n'+text.split('What changed\n',1)[1].split('Important printing distinction',1)[0]+'\nPrevious physical validation failed user visual acceptance. New visual and physical acceptance remain pending.\n')
 page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Restored carving · design review</title><style>body{font:17px/1.55 system-ui;background:#ede8df;color:#302c27;margin:35px auto;max-width:1250px;padding:0 24px}h1{font-size:38px}h2{font-size:28px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}img{display:block;width:100%;height:auto}section{margin:60px 0;border-top:1px solid #b9afa1;padding-top:20px}table{width:100%;border-collapse:collapse;font-size:15px}td,th{text-align:left;padding:10px;border-bottom:1px solid #c6bdae}a{color:#21566c}.notice{background:#fff4d3;padding:18px;border-left:4px solid #92702a}.scroll{overflow:auto}@media(max-width:750px){.pair{grid-template-columns:1fr}}</style><h1>Restored carving · design review</h1><p>Six fronts rebuilt; two retained. The visible flower relief is preserved independently of the printable underside. These are actual exported meshes, in gray and black, at their real proportions.</p><p class="notice"><strong>Review before another print.</strong> This revision is unprinted and unpublished. Five fronts use removable supports to retain the full sculpture. Portrait Oval requires its bundled revised back. All sixteen plates slice without warnings; physical quality and visual acceptance remain unverified.</p><p><a href="README.txt">Readme and printing details</a> · <a href="CHANGELOG.txt">Changelog</a> · <a href="Audit.json">Exact-version evidence</a></p><h2>Botanical Garland: rejected model and rebuilt sculpture</h2><a href="Botanical-Before-After.png"><img src="Botanical-Before-After.png" alt="Actual-mesh before and after at matched cameras and lighting"></a><div class="scroll"><table><thead><tr><th>Frame</th><th>Change</th><th>Front supports</th><th>Front estimate</th><th>Back estimate</th><th>Matching back</th></tr></thead><tbody>'''+''.join(rows)+'</tbody></table></div>'+''.join(cards)+'</html>'
 (DEST/'Review.html').write_text(page)
 manifests={str(p.relative_to(DEST)):hashlib.sha256(p.read_bytes()).hexdigest() for p in DEST.rglob('*') if p.is_file() and p.name!='SHA256.json'};(DEST/'SHA256.json').write_text(json.dumps(manifests,indent=2)+'\n')
 for name,stl in [('Restored-Carving-Projects-2026-11-22.zip',False),('Restored-Carving-STLs-2026-11-22.zip',True)]:
  p=DEST.parent/name
  with ZipFile(p,'w',ZIP_DEFLATED,compresslevel=4) as z:
   for x in sorted(DEST.rglob('*')):
    rel=x.relative_to(DEST)
    if x.is_file() and (('STL' in rel.parts)==stl or x.name in ['README.txt','CHANGELOG.txt']):z.write(x,Path(DEST.name)/rel)
  with ZipFile(p) as z:assert z.testzip() is None;assert len([n for n in z.namelist() if n.endswith('.stl' if stl else '.3mf')])==(24 if stl else 8)
  print('ARCHIVE',p,p.stat().st_size,flush=True)
 print('READY',DEST,flush=True)
if __name__=='__main__':main()
