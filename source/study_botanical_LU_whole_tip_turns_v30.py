"""AUTHOR whole-terminal curvature continuation; source Z is not recovered.
Complete native surfaces displaced together, not a new fringe or trimmed lip.
"""
from pathlib import Path
import json,hashlib,numpy as np,trimesh as tm
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-LU-whole-tip-turns-v30-2026-11-23';O.mkdir(exist_ok=True)
P=ROOT/'build/botanical-LU-gray-returns-v29-2026-11-23/body-exact-solid.npz';d=np.load(P);v=d['vertices'].copy();ff=d['faces'];front=d['front_face_mask'];F=.0944206008583691;px=np.c_[v[:,0]/F+627,628-v[:,1]/F]
ids=np.unique(ff[front]);tree=cKDTree(px[ids]);xs=np.arange(88,148,.3);ys=np.arange(472,564,.3);X,Y=np.meshgrid(xs,ys);grid=np.c_[X.ravel(),Y.ravel()];dist,nearest=tree.query(grid);field=v[ids[nearest],2].reshape(X.shape)
# Nearest front continuation supplies only the internal control field. No
# outside lattice sample becomes material. Three unequal complete-lobe areas
# include their shared shoulder, front face, gray return and actual free end.
regions=[{'id':'upper full terminal','center_px':[117,493],'halfspan_px':[17,10],'continuation_sigma_px':2.8}, {'id':'middle full terminal','center_px':[116,510],'halfspan_px':[18,11],'continuation_sigma_px':3.4}, {'id':'lower full terminal','center_px':[112,529],'halfspan_px':[17,11],'continuation_sigma_px':3.9}]
numerator=np.zeros_like(field);denominator=np.zeros_like(field)
for r in regions:
 x,y=r['center_px'];a,b=r['halfspan_px'];w=np.exp(-((X-x)/a)**4-((Y-y)/b)**4);target=gaussian_filter(field,r['continuation_sigma_px']/.3,mode='nearest');numerator+=w*(target-field);denominator+=w
# Blend the broad curvature continuations once, without stacking repeated tips.
control=numerator/np.maximum(denominator,1);interp=RegularGridInterpolator((ys,xs),control,bounds_error=False,fill_value=0);delta=interp(px[:,::-1]);v[:,2]+=delta
# Every native branch sharing XY follows the same delta. The projection,
# negative spaces, triangles, and full upper/lower branch are retained.
m=tm.Trimesh(v,ff,process=False);np.savez_compressed(O/'body-exact-solid.npz',vertices=v,faces=ff,front_face_mask=front);m.export(O/'LU-whole-tip-turns-v30.stl');np.savez_compressed(O/'whole-terminal-curvature-operation.npz',x_source_px=xs,y_source_px=ys,old_front_nearest_control_z=field,new_control_delta_z=control,native_delta_z=delta)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=160)
for ax,(title,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('LU30 complete unequal terminal faces/returns · UNAPPROVED');fig.tight_layout();fig.savefig(O/'actual-views.png');plt.close(fig)
# No artificial detail-cut edges are used as actual organ-edge evidence.
fp=px[ff];keep=np.all((fp[:,:,0]>92)&(fp[:,:,0]<139)&(fp[:,:,1]>480)&(fp[:,:,1]<554),axis=1);roi=tm.Trimesh(v,ff[keep],process=False)
fig,axs=plt.subplots(1,3,figsize=(15,7),dpi=165)
for ax,(title,e,a)in zip(axs,[('front',90,-90),('left',35,-125),('right',35,-55)]):render(ax,[(roi,np.array([.6]*3))],e,a,width=1100);ax.set_title(title)
fig.suptitle('Exact fork ROI · artificial cut edges excluded from anatomy · UNAPPROVED');fig.tight_layout();fig.savefig(O/'fork-actual-detail.png');plt.close(fig)
(O/'study.json').write_text(json.dumps({'status':'UNAPPROVED AUTHOR whole terminal curvature proposal','input':str(P.relative_to(ROOT)),'input_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'regions':regions,'construction':'Three unequal whole terminal face/shoulder/gray-return regions use front-field Gaussian broad-curvature continuation. Additive single displacement applied identically to every native front/reverse/return sharingXY. Entire XY silhouette/notches/topology preserved; no new fringe, clipping, repeated lip or changed physical skin by independent reverse shift. Not source-knownZ, independent anatomy and embedding still pending.','native_delta_z_range_mm':[float(delta.min()),float(delta.max())],'outside_change_caveat':'Smooth analytic regional weights have tails; all exact pervertex deltas saved.','printed':False},indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes())
print(delta.min(),delta.max(),flush=True)
