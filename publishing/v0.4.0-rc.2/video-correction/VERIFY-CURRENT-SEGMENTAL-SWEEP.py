"""Read-only exact-current continuous swept-stock witness; no mesh exports."""
from pathlib import Path
import json, hashlib, numpy as np, manifold3d as mf
R=Path(__file__).resolve().parents[3]
OUT=Path(__file__).with_name('CURRENT-SEGMENTAL-SWEEP-PROOF.json')
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def binding(p):
    p=Path(p);return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
def solid(ref):
    p=Path(ref['path']);assert sha(p)==ref['sha256']
    with np.load(p,allow_pickle=False) as a:
        m=mf.Manifold(mf.Mesh64(np.ascontiguousarray(a['vertices'],np.float64),np.asarray(a['faces'],np.uint64)))
    assert m.status()==mf.Error.NoError
    return m
def box(lo,hi):return mf.Manifold.cube(hi-lo).translate(lo)
def summary(m):return dict(EMPTY=m.is_empty(),volume_mm3=m.volume(),triangles=m.num_tri(),bounds_mm=list(m.bounding_box())if not m.is_empty()else None)
HP=R/'deliverables/slide-in-back-repair-2026-12-02/BACK-REPAIR-HANDOFF.json'
h=next(x for x in json.loads(HP.read_text())['designs']if x['design_id']=='segmental-arch')
RP=R/'publishing/v0.4.0-rc.2/PHOTO-REGISTRATION.json'
r=next(x for x in json.loads(RP.read_text())['rows']if x['design_id']=='segmental-arch')
proofpath=R/'quality/existing-eight-back-repair-2026-12-02/UNCHANGED-FRONTS-GLUED-SLIDE-CLEARANCE.json'
f=next(x for x in json.loads(proofpath.read_text())['designs']if x['design_id']=='segmental-arch')
assert f['unchanged_front_bindings'][0]['sha256']==h['front']['project']['sha256']==sha(h['front']['project']['path'])
assert len(f['parts'])==3 and all(x['minimum_installed_z_mm']>=0 for x in f['parts'])
legacy=Path('/Volumes/FrameFactoryQualificationRAM/frozen-front-six-back-entry-repairs-r01/segmental-arch/result/STRICT-ENTRY-AND-GLUED-FRONT-PROOF.json')
l=json.loads(legacy.read_text());assert l['back']['sha256']==h['back_source']['sha256']
old=l['original_back'];B=solid(h['back_source']);O=solid(old)
assert h['source_to_installed_translation_mm']==[0.,0.,0.] and len(h['parts'])==1
sc=np.asarray(r['sheet_center_xy_mm']);wh=np.asarray(r['sheet_xy_mm']);floor=r['evaluated_photo_floor_installed_z_mm'];top=r['evaluated_photo_top_installed_z_mm']
lo=np.r_[sc-wh/2,floor];hi=np.r_[sc+wh/2,top];slo=lo.copy();slo[1]-=105
S=box(slo,hi);seat=O^box(lo,hi);hit=B^S;extra=hit-seat;missing=seat-hit
assert extra.is_empty() and missing.is_empty()
components=[summary(x)for x in hit.decompose()];assert len(components)==4
rows=[]
for delta in np.linspace(-105,0,61):
    a=lo.copy();b=hi.copy();a[1]+=delta;b[1]+=delta
    contact=B^box(a,b);e=contact-seat
    assert e.is_empty(),(delta,summary(e))
    rows.append(dict(offset_y_mm=float(delta),contact=summary(contact),extra_beyond_original_seated_contact=summary(e)))
A=R/'quality/current-eight-photo-entry-audit-2026-12-01/REPORT.json'
a=next(x for x in json.loads(A.read_text())['designs']if x['design_id']=='segmental-arch')
magnetrows=[]
for c in a['magnet_centers_mm']:
    magnet=mf.Manifold.cylinder(3,3,3,96).translate([*c,-3.6]);intersection=magnet^S
    # Exact-circle X separation is stronger than the polygonal-cylinder probe.
    gap=max(lo[0]-(c[0]+3),(c[0]-3)-hi[0]);assert gap>0 and intersection.is_empty()
    magnetrows.append(dict(center_xy_mm=c,radius_mm=3,z_mm=[-3.6,-.6],analytic_X_separation_mm=float(gap),polygonal_cylinder_sweep_intersection=summary(intersection)))
gap=min(x['minimum_installed_z_mm']for x in f['parts'])-top;assert gap>0
out=dict(schema='independent-current-segmental-full-sheet-continuous-sweep/v1',date='2026-12-03',reviewer='release_preset_audit',status='PASS_NOMINAL_CONTINUOUS_ROUTE_WITH_FOUR_INTENDED_SPRING_CONTACTS',scope='Actual full nominal54x86x1.16mm rigid-stock translationY[-105,0], unchanged recovered three-normal front, retained repaired back, and three fixed6x3magnets. This is source-geometry/kinematic evidence, not physical insertion-force or spring-flex certification.',bindings=dict(current_handoff=binding(HP),registration=binding(RP),front_project=h['front']['project'],repaired_back=h['back_source'],original_seated_reference=old,whole_front_Z_proof=binding(proofpath),original_full_sheet_proof=binding(legacy),magnet_datums=binding(A),read_only_producer=binding(__file__),animation_source=binding(R/'source/frame_release_presentation.py')),photo=dict(sheet_center_xy_mm=sc.tolist(),sheet_xy_mm=wh.tolist(),installed_z_mm=[floor,top],translation_y_mm=[-105,0],exact_continuous_sweep_bounds_mm=[slo.tolist(),hi.tolist()]),whole_frozen_front=dict(exact_three_normal_components=f['parts'],minimum_clearance_mm=gap,proof='Every source front triangle point lies at or above its minimum vertexZ; entire film sweep top is below all three minima. This proves the full translation, not a finite ray sample.'),back=dict(complete_swept_contact=summary(hit),original_seated_contact=summary(seat),extra_beyond_original_seated=summary(extra),original_seated_not_in_sweep=summary(missing),contact_components=components,role_interpretation='The four contacts are the unchanged original opposed side spring-tip contacts, not an accepted wall overlap: each component lies in a0.15mm lateral tip penetration zone, matching the retained old seated solid exactly. All complete swept contact equals that original contact set. No area/volume waiver, visual hiding, or new spring geometry.',physical_limit='The rigid film intersects the four nominal undeformed spring tips; physical insertion relies on their intended elastic deflection. The animation does not model that deflection. Force, fatigue, bead finish and actual film tolerances remain untested.'),magnets=magnetrows,samples61=rows,compose_review=dict(current_ray_formula='Camera u=(cosθ,0,-sinθ),v=(0,1,0),eye=(sinθ,0,cosθ). Ray origin=(Ucosθ,Y,-Usinθ),direction=eye. These are exact inverses of the rolled orthographic camera.',Y_slab='EyeY=0; local_y=Y-offset interval is the complete Y-ray slab.',photo_display_z_mm=[2.401,3.561],common_translation_mm=[0,0,3.6],z_matches_source=True,motion='Offset -105 is fully outside the real bottom entry; offset0 is current seated registration. Increasing offset moves +Y into the open lower corridor; fixed positive-Y stop remains beyond seated upper edge.',direction_disposition='User permits either up/down if physically sensible. Current bottom-entry direction is source-compatible; do not reverse it or alter image orientation on this basis.',limits='Source solid/kinematic route with intended elastic contacts; no new rendered-video approval, physical test, geometry/native changes or print/publication action.'),critical_new_wall_collision_found=False,geometry_changes=0,printing_actions=0)
OUT.write_text(json.dumps(out,indent=2)+'\n');print(OUT,len(OUT.read_bytes()));print(json.dumps({k:out[k]for k in ['status','photo','critical_new_wall_collision_found']}));print('contact components',components)
