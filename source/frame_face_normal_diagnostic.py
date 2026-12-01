#!/usr/bin/env python3
"""Read-only exact-binary Decimal normals for specifically bound flagged faces.
Does not filter faces, repair geometry or approve manufacture. Optional actual
view raster comparisons change only cached normals on an in-memory mesh copy.
"""
from pathlib import Path
import argparse,decimal,hashlib,json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from critic_mesh_renderer import render
from render_utils import camera,plt
# Mesh loaders vary by artifact; NPZ has exact vertices/faces.
import trimesh as tm
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--issue',type=Path,required=True);p.add_argument('--views',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
def ref(p):p=Path(p).resolve();return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
k=json.loads(a.issue.read_text());v=json.loads(a.views.read_text());src=k['candidate'];assert ref(src['path'])['sha256']==src['sha256'];npz=np.load(src['path']);m=tm.Trimesh(npz['vertices'],npz['faces'],process=False);ids=np.array(k['all_actual_candidate_face_ids']);old=m.face_normals.copy();fixed=old.copy();rows=[]
with decimal.localcontext()as c:
 c.prec=100;D=decimal.Decimal.from_float
 for i in ids:
  t=[[D(float(z))for z in row]for row in m.triangles[i]];u=[t[1][j]-t[0][j]for j in range(3)];w=[t[2][j]-t[0][j]for j in range(3)];cross=[u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]];norm=sum(x*x for x in cross).sqrt();n=[float(x/norm)for x in cross]if norm else[0.,0.,0.];fixed[i]=n;rows.append(dict(face_id=int(i),old_normal=old[i].tolist(),exact_binary_cross=[str(x)for x in cross],cross_norm=str(norm),normal=n,exactly_collinear=not bool(norm),vertices=m.triangles[i].tolist()))
assert np.isfinite(fixed).all();q=m.copy();q._cache['face_normals']=fixed;a.output.mkdir(exist_ok=False,parents=True);checks=[]
for row in v['views']:
 e,az=row['camera'];roi=row.get('world_locator');T=camera(e,az)[3]
 if roi is None:pts=np.einsum('ni,ij->nj',m.vertices,T)
 else:pts=np.einsum('ni,ij->nj',np.array([[x,y,z]for x in[roi[0][0],roi[1][0]]for y in[roi[0][1],roi[1][1]]for z in[roi[0][2],roi[1][2]]]),T)
 lim=pts[:,:2].min(0)-.5,pts[:,:2].max(0)+.5;fig,ax=plt.subplots();buffers=[]
 for mm in [m,q]:
  ax.clear();buffers.append(render(ax,[(mm,np.array([.58,.59,.60]))],e,az,limits=lim,width=1000,return_buffers=True))
 plt.close(fig);x,y=buffers;diff=np.any(x['rgb']!=y['rgb'],axis=2);dmask=np.isfinite(x['depth'])^np.isfinite(y['depth']);common=np.isfinite(x['depth'])&np.isfinite(y['depth']);depthdiff=common&(x['depth']!=y['depth']);out=dict(id=row['id'],camera=row['camera'],world_locator=roi,rgb_changed_pixels=int(diff.sum()),depth_coverage_changed_pixels=int(dmask.sum()),depth_value_changed_pixels=int(depthdiff.sum()),cached_normal_changed_faces=len(ids),mesh_arrays_unchanged=np.array_equal(q.vertices,m.vertices)and np.array_equal(q.faces,m.faces));checks.append(out);print(row['id'],out['rgb_changed_pixels'],out['depth_coverage_changed_pixels'],flush=True)
report=dict(status='READONLY_EXACT_NORMAL_AND_FINITE_RASTER_EFFECT_DIAGNOSTIC_NOT_ADOPTION_OR_MANUFACTURING_APPROVAL',issue=ref(a.issue),views=ref(a.views),mesh=src,faces=rows,all_views=checks,all_input_faces_retained=True,actual_mesh_arrays_unchanged=True,exactly_collinear_count=sum(x['exactly_collinear']for x in rows),method='100-digit Decimal cross of exact stored binary64 vertices; no area threshold. Only explicitly flagged face-normal cache entries changed on in-memory copy for paired renderer comparison. Original mesh/renderer/view files unchanged. All view poses/locators used at1000px. Exact pixel result bounded to these poses/scale, not physical finish.',renderer=ref(Path(__file__).resolve().parent/'critic_mesh_renderer.py'),producer=ref(__file__),print_authorized=False)
(a.output/'NORMAL-DIAGNOSTIC.json').write_text(json.dumps(report,indent=2)+'\n')
