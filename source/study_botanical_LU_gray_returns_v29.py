"""AUTHOR: restore whole gray returned-face extent by deforming complete LU.
The source outline is a new, approximate observation, not measured hidden Z.
All native surfaces share the same smooth XY warp; no flat fringe is appended.
"""
import json, hashlib
from pathlib import Path
import numpy as np, trimesh as tm
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree
from PIL import Image
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt

OUT=ROOT/'build/botanical-LU-gray-returns-v29-2026-11-23';OUT.mkdir(exist_ok=True)
INPUT=ROOT/'build/botanical-LU-complete-branch-v28-2026-11-23/body-exact-solid.npz'
CONTRACT=ROOT/'quality/source-LU-whole-body-2026-11-23/frozen-LU-connected-visible-body-proposal.json'
SOURCE=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png'
f=.0944206008583691
old=np.asarray(json.loads(CONTRACT.read_text())['study_visible_body_projection_px'],float)
new=old.copy()
# Follow the outside of the light gray turned blade, rather than the lit
# front edge within it. Ambiguous blurred contact with ground remains declared.
updates={54:[129,490],55:[128,496],56:[120,500],57:[124,500],
58:[130,504],59:[131,510],60:[127,516],61:[120,520],
62:[123,521],63:[126,524],64:[125,529],65:[118,534],66:[111,541]}
for i,p in updates.items():new[i]=p
moving=np.array(sorted(updates));local=old[moving]
grid=np.array([[x,y] for x in np.arange(92,146,4) for y in np.arange(476,558,4)],float)
dist=cKDTree(local).query(grid)[0]
pins=grid[dist>7]
controls=np.vstack([old[50:69],pins]);values=np.vstack([new[50:69]-old[50:69],np.zeros_like(pins)])
# The displacements are small, and both broad lamina sides/closed turns must
# follow them. TPS is a deformation of the volume, not a projected new face.
rbf=RBFInterpolator(controls,values,kernel='thin_plate_spline',smoothing=0)
d=np.load(INPUT);v=d['vertices'].copy();px=np.c_[v[:,0]/f+627,628-v[:,1]/f]
delta=np.zeros_like(px);ids=np.flatnonzero((px[:,0]>92)&(px[:,0]<146)&(px[:,1]>476)&(px[:,1]<558))
for batch in np.array_split(ids,max(1,len(ids)//15000)):
    q=px[batch];edge=np.minimum.reduce([q[:,0]-92,146-q[:,0],q[:,1]-476,558-q[:,1]])
    fade=np.clip(edge/5,0,1);fade=fade*fade*(3-2*fade)
    delta[batch]=rbf(q)*fade[:,None]
q=px+delta;v[:,0]=(q[:,0]-627)*f;v[:,1]=(628-q[:,1])*f
ff=d['faces'];front=d['front_face_mask'];a=px[ff[front]];b=q[ff[front]]
cross=lambda p:(p[:,1,0]-p[:,0,0])*(p[:,2,1]-p[:,0,1])-(p[:,1,1]-p[:,0,1])*(p[:,2,0]-p[:,0,0])
ca,cb=cross(a),cross(b);valid=np.abs(ca)>1e-10
assert np.all(ca[valid]*cb[valid]>0),'warp flips projected front'
np.savez_compressed(OUT/'body-exact-solid.npz',vertices=v,faces=ff,front_face_mask=front)
np.savez_compressed(OUT/'warp-controls-and-native-delta.npz',control_source_px=controls,control_displacement_px=values,native_displacement_px=delta)
m=tm.Trimesh(v,ff,process=False);m.export(OUT/'LU-gray-returns-v29.stl')
contract={'status':'AUTHOR approximate complete visible return ownership; independent source review pending','old_proposal_unchanged':str(CONTRACT.relative_to(ROOT)),'source':'The smooth gray outside faces of the three inward-fork lobes are part of the blade, not ground and not thin front-line endpoints. Black slits remain outside. Boundary/hidden depth uncertain in blurred contact.','study_visible_body_projection_px':new.tolist(),'changed_source_outline_stations':updates,'construction':'Same native complete curved body and topology. Smooth 2D TPS whole-volume deformation moves front/reverse/rounded return together. No new surface strip, no flat skirt, no trimming to old outline. Z unchanged.','max_native_xy_displacement_mm':float(np.linalg.norm(delta,axis=1).max()*f),'minimum_positive_projected_area_ratio':float((cb[valid]/ca[valid]).min())}
(OUT/'new-visible-return-proposal.json').write_text(json.dumps(contract,indent=2)+'\n')
fig,ax=plt.subplots(figsize=(7,9),dpi=160);ax.imshow(Image.open(SOURCE));ax.plot(*old.T,color='red',lw=.6,label='prior approximate proposal');ax.plot(*new.T,color='cyan',lw=.8,label='new gray-return proposal');ax.set_xlim(99,137);ax.set_ylim(551,480);ax.set_xticks(np.arange(100,138,5));ax.set_yticks(np.arange(480,552,5));ax.grid(alpha=.25);ax.legend(fontsize=7);fig.tight_layout();fig.savefig(OUT/'source-return-ownership-comparison.png');plt.close(fig)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=160)
for ax,(title,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):
    render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('Complete LU29 · whole gray-return deformation · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED AUTHOR whole new LU','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [INPUT,CONTRACT,SOURCE]],'body_bounds_mm':m.bounds.tolist(),'watertight':bool(m.is_watertight),'winding':bool(m.is_winding_consistent),'printed':False,**contract},indent=2)+'\n')
(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
print(contract['max_native_xy_displacement_mm'],contract['minimum_positive_projected_area_ratio'])
