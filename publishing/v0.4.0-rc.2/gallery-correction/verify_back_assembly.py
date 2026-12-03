"""Read-only measured current triangle sections. No geometry output or repairs."""
from pathlib import Path
import json,hashlib,gc,zipfile,xml.etree.ElementTree as ET
import numpy as np,manifold3d as mf
from frame_native_source_readback import mesh_arrays,transform
R=Path(__file__).resolve().parents[3];O=Path(__file__).parent
HP=R/'deliverables/slide-in-back-repair-2026-12-02/BACK-REPAIR-HANDOFF.json';FP=R/'quality/existing-eight-back-repair-2026-12-02/EXISTING-EIGHT-FRONTS-FREEZE.json';CP=R/'quality/original-working-back-compatibility-2026-12-01/REPORT.json';RP=R/'publishing/v0.4.0-rc.2/PHOTO-REGISTRATION.json'
H=json.loads(HP.read_text());F=json.loads(FP.read_text());C=json.loads(CP.read_text());P=json.loads(RP.read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def binding(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def load(ref):
 p=Path(ref['path']);assert sha(p)==ref['sha256'],p
 with np.load(p,allow_pickle=False)as a:return a['vertices'].copy(),a['faces'].copy()
def solid(v,f):
 m=mf.Manifold(mf.Mesh64(np.ascontiguousarray(v,np.float64),np.asarray(f,np.uint64)));assert m.status()==mf.Error.NoError,m.status();return m
def union(ms):return mf.Manifold.batch_boolean(ms,mf.OpType.Add)
def csunion(ms):return mf.CrossSection.batch_boolean(ms,mf.OpType.Add)
rows=[]
for h in H['designs']:
 slug=h['design_id'];f=next(x for x in F['designs']if x['design_id']==slug);c=next(x for x in C['designs']if x['design_id']==slug)['current_renewed_pair'];p=next(x for x in P['rows']if x['design_id']==slug)
 shift=np.asarray(h['source_to_installed_translation_mm']);pos=[];neg=[]
 for part in h['parts']:
  v,faces=load(part['source']);m=solid(v+shift,faces);(neg if part['role']=='negative_part'else pos).append(m)
 B=union(pos);B=B-union(neg)if neg else B
 comps=B.decompose(); z0=float(shift[2]);bearing=B.slice(z0-.001)
 sites=[q['center_xy_mm']for q in c['actual_current_pair_snap_profiles']]
 if slug=='acanthus-gallery':sites=[[46.5,10.62120430774818],[3.5,-34.37879569225182]]
 zs=[.001,.2,.5,1.,2.,4.25];sections={z:[]for z in zs};refs=[]
 def take(v,faces):
  m=solid(v,faces)
  for z in zs:sections[z].append(m.slice(z))
 if slug=='segmental-arch':
  ref=h['front']['project'];assert sha(ref['path'])==ref['sha256'];refs.append(ref)
  with zipfile.ZipFile(ref['path'])as z:
   root=ET.fromstring(z.read('3D/3dmodel.model'));payload=z.read('3D/Objects/object_1.model')
   for comp in root.findall('.//{*}component'):
    v,faces=mesh_arrays(payload,comp.attrib['objectid']);t=transform(comp.attrib.get('transform'));take(v@t[:3,:3].T+t[:3,3],faces);del v,faces;gc.collect()
 else:
  for part in f['front_positive_inputs']:
   refs.append(part['source']);v,faces=load(part['source']);take(v,faces);del v,faces;gc.collect()
 S={z:csunion(val)for z,val in sections.items()};bearing_overlap=(bearing^S[.001]).area()
 sr=[]
 for xy in sites:
  window=mf.CrossSection.square([10,10]).translate([xy[0]-5,xy[1]-5]);pr=[]
  for z in [0.2,0.5,1.,2.,4.25]:
   peg=B.slice(z)^window;front=S[z]^window
   # Local front stock within 0.8 mm of physical peg cross-section; overlap may be snap interference.
   ring=(peg.offset(.8)-peg)^front
   pr.append(dict(z_mm=z,back_peg_area_mm2=peg.area(),front_stock_in_10mm_window_mm2=front.area(),front_stock_within_0p8mm_of_peg_mm2=ring.area(),peg_front_interference_area_mm2=(peg^front).area()))
  sr.append(dict(center_xy_mm=xy,sections=pr))
 row=dict(design_id=slug,front_bindings=refs,back_parts=h['parts'],installed_translation_mm=h['source_to_installed_translation_mm'],print_to_installed_translation_mm=h['print_to_installed_translation_mm'],connected_back_components=[dict(volume_mm3=m.volume(),bounds_mm=list(m.bounding_box()),triangles=m.num_tri())for m in comps],back_total_volume_mm3=B.volume(),source_bearing_plane_installed_z_mm=z0,projected_back_bearing_at_z_minus_0p001_vs_front_at_z0p001_overlap_mm2=bearing_overlap,snap_count=h['snap_count'],snap_sections=sr,photo_plane=dict(sheet_center_xy_mm=p['sheet_center_xy_mm'],floor_mm=p['evaluated_photo_floor_installed_z_mm'],top_mm=p['evaluated_photo_top_installed_z_mm']),native_review=h['independent_native_review'],physical_validation=False)
 rows.append(row);(O/'BACK-ASSEMBLY-MEASUREMENTS.json').write_text(json.dumps(dict(schema='independent-current-back-assembly-section-audit/v1',status='IN_PROGRESS',bindings=[binding(x)for x in [HP,FP,CP,RP,Path(__file__)]],rows=rows),indent=2)+'\n');print(slug,'components',len(comps),'bearingOverlap',bearing_overlap,'snapstock',[[round(s['front_stock_within_0p8mm_of_peg_mm2'],3)for s in k['sections']]for k in sr],flush=True)
 del B,pos,neg,comps,S,sections;gc.collect()
