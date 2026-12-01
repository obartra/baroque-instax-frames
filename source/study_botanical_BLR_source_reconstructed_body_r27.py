"""Explicit paired reverse for artist comparisons. No print-wall certificate."""
import sys,json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt

def main(top_path,contract_path,out_path,cap_path=None):
 top_path=top_path.resolve();contract_path=contract_path.resolve();out_path=out_path.resolve();cap_path=cap_path.resolve() if cap_path else None
 out_path.mkdir(exist_ok=True)
 d=np.load(top_path);top=d['vertices'];faces=d['faces'];xy=top[:,:2]
 edge=np.asarray(json.loads(contract_path.read_text())['study_visible_body_projection_px']);f=.0944206008583691
 poly=shapely.Polygon(np.c_[(edge[:,0]-627)*f,(628-edge[:,1])*f])
 dist=shapely.distance(shapely.points(xy),poly.boundary);q=np.clip(dist/.55,0,1);q=q*q*(3-2*q);gap=.24+.36*q
 m=tm.creation.extrude_triangulation(xy,faces,1.);err,ii=cKDTree(xy).query(m.vertices[:,:2]);assert err.max()<1e-8
 v=m.vertices.copy();front=v[:,2]>.5;v[:,2]=top[ii,2]-np.where(front,0,gap[ii]);m.vertices=v;m.fix_normals(multibody=False)
 topface=np.all(front[m.faces],axis=1);ff=m.faces
 for _ in range(2):v,ff=tm.remesh.subdivide(v,ff);topface=np.repeat(topface,4)
 front=np.zeros(len(v),bool);front[np.unique(ff[topface])]=True
 dist=shapely.distance(shapely.points(v[:,:2]),poly.boundary)
 pinned=(front&(dist>.12))|((~front)&(dist>1.))
 m=tm.Trimesh(v,ff,process=False);lap=tm.smoothing.laplacian_calculation(m,pinned_vertices=np.flatnonzero(pinned));initial=v.copy()
 for _ in range(40):
  n=v+.28*(lap@v-v);free=np.flatnonzero(~pinned);bad=free[~shapely.covers(poly,shapely.points(n[free,:2]))];n[bad,:2]=v[bad,:2];v=n
 m.vertices=v;np.savez_compressed(out_path/'body-exact-solid.npz',vertices=v,faces=ff);m.export(out_path/'body-artist-control.stl')
 items=[(m,np.array([.60]*3))]
 if cap_path:
  d=np.load(cap_path);cap=tm.Trimesh(d['vertices'],d['faces'],process=False);np.savez_compressed(out_path/'cap-exact-solid.npz',vertices=cap.vertices,faces=cap.faces);items.append((cap,np.array([.60]*3)))
 fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
 for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):render(ax,items,e,a,width=1100,light_direction=l);ax.set_title(name)
 fig.suptitle(out_path.name+' · UNAPPROVED');fig.tight_layout();fig.savefig(out_path/'actual-views.png');plt.close(fig)
 inputs=[top_path,contract_path]+([cap_path] if cap_path else [])
 (out_path/'study.json').write_text(json.dumps({'status':'UNAPPROVED closed artist control, not manufacturing or art approval','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in inputs],'construction':'Paired vertical reverse .24mm at complete source margin to .60mm body in .55mm band; both skins subdivided twice. Front interior beyond.12mm and reverse beyond1mm pinned; remaining edge/side rounded40steps lambda.28 within sourceXY. No sampled-neighbor envelope. Nominal vertical gap does not certify normal walls.','watertight':bool(m.is_watertight),'is_volume':bool(m.is_volume),'degenerate_faces':int((m.area_faces==0).sum()),'cap_body_separate_overlapping_volumes':bool(cap_path),'printed':False},indent=2)+'\n');(out_path/'generator.py').write_bytes(Path(__file__).read_bytes())
if __name__=='__main__':main(Path('/Users/os/repos/baroque-instax-frames/build/botanical-BLR-source-front-open-r26-2026-11-23/whole-source-front-open-exact.npz'),Path('/Users/os/repos/baroque-instax-frames/build/botanical-BLR-source-reconstructed-body-r27-2026-11-23/projection-contract.json'),Path('/Users/os/repos/baroque-instax-frames/build/botanical-BLR-source-reconstructed-body-r27-2026-11-23'))
