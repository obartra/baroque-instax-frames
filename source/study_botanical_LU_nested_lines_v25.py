"""Evaluate subordinate source-specific lines on FINAL dense LU23 body.
Preserve its existing rounded-edge closure, not a reclosed coarse front.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
out=ROOT/'build/botanical-LU-nested-lines-v25-2026-11-23';out.mkdir(exist_ok=True)
bp=ROOT/'build/botanical-LU-fan-bodies-v23-2026-11-23/body-exact-solid.npz';tp=ROOT/'build/botanical-LU-fan-bodies-v23-surface-2026-11-23/LU-authored-middle.npz';cp=ROOT/'quality/source-LU-whole-body-2026-11-23/frozen-LU-connected-visible-body-proposal.json';lp=ROOT/'build/botanical-LU-nested-lines-v24-surface-2026-11-23/study.json'
b=np.load(bp);d=np.load(tp);top=d['vertices'];xy=top[:,:2];ff=d['faces'];edge=np.asarray(json.loads(cp.read_text())['study_visible_body_projection_px']);f=.0944206008583691;poly=shapely.Polygon(np.c_[(edge[:,0]-627)*f,(628-edge[:,1])*f]);dist=shapely.distance(shapely.points(xy),poly.boundary);u=np.clip(dist/.55,0,1);gap=.24+.36*u*u*(3-2*u)
m=tm.creation.extrude_triangulation(xy,ff,1.);err,ii=cKDTree(xy).query(m.vertices[:,:2]);assert err.max()<1e-8;v=m.vertices.copy();fv=v[:,2]>.5;v[:,2]=top[ii,2]-np.where(fv,0,gap[ii]);m.vertices=v;m.fix_normals(multibody=False);ff=m.faces;front=np.all(fv[ff],axis=1)
for _ in range(2):v,ff=tm.remesh.subdivide(v,ff);front=np.repeat(front,4)
assert np.array_equal(ff,b['faces']);v=b['vertices'].copy();front_ids=np.unique(ff[front]);seam=np.intersect1d(front_ids,np.unique(ff[~front]));coords=v[front_ids,:2];delta=np.zeros(len(front_ids));paths=json.loads(lp.read_text())['source_paths']
for rec in paths:
 a=np.asarray(rec['source_path_px']);xy=np.c_[(a[:,0]-627)*f,(628-a[:,1])*f];k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))];k/=k[-1];curve=CubicSpline(k,xy,bc_type='natural');ts=np.linspace(0,1,2500);q=curve(ts);dist,ids=cKDTree(q).query(coords);u=ts[ids];w=np.interp(u,k,rec['halfwidth_mm']);dep=np.interp(u,k,rec['depth_mm']);cut=-dep*np.exp(-2*(dist/w)**2)*np.sin(np.pi*u)**.45;delta=np.minimum(delta,cut)
# Fine lines stop before the actual free margin; no notch/chisel extending
# a cut through a rounded silhouette. Fade across.15mm to zero at seam.
edge_dist=shapely.distance(shapely.points(coords),poly.boundary);fade=np.clip(edge_dist/.15,0,1);fade=fade*fade*(3-2*fade);delta*=fade;v[front_ids,2]+=delta;v[seam]=b['vertices'][seam]
m=tm.Trimesh(v,ff,process=False);assert m.is_watertight and m.is_winding_consistent;np.savez_compressed(out/'body-exact-solid.npz',vertices=v,faces=ff,front_face_mask=front);m.export(out/'LU-nested-lines-v25.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(title,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('Complete LU with subordinate source line proposal · UNAPPROVED');fig.tight_layout();fig.savefig(out/'actual-views.png');plt.close(fig)
(out/'study.json').write_text(json.dumps({'status':'UNAPPROVED whole new fine-line carving, no inherited completeart/manufacturingapproval','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [bp,tp,cp,lp]],'construction':'Replayed exactLU23closure indexing; retain complete final dense body, reverse and roundededge. Evaluate nine distinct source-located unequal roundedU subsidiary face lines directly on its dense finalfront only; sourceboundary fade.15mm and actualfrontsideseampositionsfixed. Allfaceindices/XYunchanged. Sourcepathdimensions/locators are authorproposals, not recoveredfineZ or printercalibration. Fine line morphology/sourceownership and wholeprimarymedium relationship must be independently reviewed. Native thickness/intersection/toolpathsremainunknown.','source_paths':paths,'max_actual_delta_mm':float(abs(v-b['vertices']).max()),'printed':False},indent=2)+'\n');(out/'generator.py').write_bytes(Path(__file__).read_bytes())
