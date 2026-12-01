"""AUTHOR whole-terminal curvature continuation; source Z is not recovered.
Complete native surfaces displaced together, not a new fringe or trimmed lip.
"""
from pathlib import Path
import json,hashlib,numpy as np,trimesh as tm
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.interpolate import RegularGridInterpolator,LinearNDInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-LU-whole-tip-turns-v32-2026-11-23';O.mkdir(exist_ok=True)
P=ROOT/'build/botanical-LU-gray-returns-v29-2026-11-23/body-exact-solid.npz';d=np.load(P);v=d['vertices'].copy();ff=d['faces'];front=d['front_face_mask'];F=.0944206008583691;px=np.c_[v[:,0]/F+627,628-v[:,1]/F]
ids=np.unique(ff[front]);tree=cKDTree(px[ids]);xs=np.arange(88,148,.3);ys=np.arange(472,564,.3);X,Y=np.meshgrid(xs,ys);grid=np.c_[X.ravel(),Y.ravel()];dist,nearest=tree.query(grid)
local=ids[(px[ids,0]>86)&(px[ids,0]<150)&(px[ids,1]>470)&(px[ids,1]<566)]
# Actual front nodal values are continuously interpolated, avoiding nearest-
# lattice subtraction noise on the new front. Delaunay outside/concave bays is
# only an author continuation control; it does not become material.
u,ii=np.unique(px[local],axis=0,return_index=True);reference=LinearNDInterpolator(u,v[local[ii],2]);old=reference(grid);missing=~np.isfinite(old);old[missing]=v[ids[nearest[missing]],2];field=old.reshape(X.shape)
# Nearest front continuation supplies only the internal control field. No
# outside lattice sample becomes material. Three unequal complete-lobe areas
# include their shared shoulder, front face, gray return and actual free end.
regions=[{'id':'upper full terminal','center_px':[117,493],'halfspan_px':[17,10],'continuation_sigma_px':3.0,'cross_flow_sigma_px':.8,'root_to_tip_direction':[1,-.65]}, {'id':'middle full terminal','center_px':[116,510],'halfspan_px':[18,11],'continuation_sigma_px':3.5,'cross_flow_sigma_px':1.0,'root_to_tip_direction':[1,-.45]}, {'id':'lower full terminal','center_px':[112,529],'halfspan_px':[17,11],'continuation_sigma_px':3.1,'cross_flow_sigma_px':1.05,'root_to_tip_direction':[1,-.75]}]
def continuation(r):
 # Anisotropic whole-face continuation follows each lobe's own root-to-tip
 # direction. Preserve transverse broad shoulders; V31 isotropic blur lost them.
 u=np.array(r['root_to_tip_direction'],float);u/=np.linalg.norm(u);v=np.array([-u[1],u[0]])
 along=np.linspace(-3,3,25);across=np.linspace(-3,3,11);result=np.zeros_like(field);den=0.
 iy,ix=np.indices(field.shape,dtype=float)
 for a in along:
  for b in across:
   offset=a*r['continuation_sigma_px']*u+b*r['cross_flow_sigma_px']*v;weight=np.exp(-.5*(a*a+b*b));result+=weight*map_coordinates(field,[iy+offset[1]/.3,ix+offset[0]/.3],order=1,mode='nearest');den+=weight
 return result/den
numerator=np.zeros_like(field);denominator=np.zeros_like(field)
for r in regions:
 x,y=r['center_px'];a,b=r['halfspan_px'];w=np.exp(-((X-x)/a)**4-((Y-y)/b)**4);target=continuation(r);numerator+=w*(target-field);denominator+=w
# Blend the broad curvature continuations once, without stacking repeated tips.
# Sample smooth targets and analytic whole-lobe blend at each actual native
# point, not a nearest field-difference lattice that can leave raster ridges.
weights=[];targets=[]
for r in regions:
 x,y=r['center_px'];a,b=r['halfspan_px'];weights.append(np.exp(-((px[:,0]-x)/a)**4-((px[:,1]-y)/b)**4));targets.append(RegularGridInterpolator((ys,xs),continuation(r),bounds_error=False,fill_value=np.nan)(px[:,::-1]))
weights=np.array(weights);targets=np.array(targets);original=reference(px);delta=np.zeros(len(v));valid=np.isfinite(original)&np.all(np.isfinite(targets),axis=0);delta[valid]=((weights[:,valid]*(targets[:,valid]-original[valid])).sum(0)/np.maximum(weights[:,valid].sum(0),1));control=numerator/np.maximum(denominator,1);v[:,2]+=delta
# Every native branch sharing XY follows the same delta. The projection,
# negative spaces, triangles, and full upper/lower branch are retained.
m=tm.Trimesh(v,ff,process=False);np.savez_compressed(O/'body-exact-solid.npz',vertices=v,faces=ff,front_face_mask=front);m.export(O/'LU-whole-tip-turns-v32.stl');np.savez_compressed(O/'whole-terminal-curvature-operation.npz',x_source_px=xs,y_source_px=ys,old_front_nearest_control_z=field,new_control_delta_z=control,native_delta_z=delta)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=160)
for ax,(title,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('LU32 complete unequal terminal faces/returns · UNAPPROVED');fig.tight_layout();fig.savefig(O/'actual-views.png');plt.close(fig)
# No artificial detail-cut edges are used as actual organ-edge evidence.
fp=px[ff];keep=np.all((fp[:,:,0]>92)&(fp[:,:,0]<139)&(fp[:,:,1]>480)&(fp[:,:,1]<554),axis=1);roi=tm.Trimesh(v,ff[keep],process=False)
fig,axs=plt.subplots(1,3,figsize=(15,7),dpi=165)
for ax,(title,e,a)in zip(axs,[('front',90,-90),('left',35,-125),('right',35,-55)]):render(ax,[(roi,np.array([.6]*3))],e,a,width=1100);ax.set_title(title)
fig.suptitle('Exact fork ROI · artificial cut edges excluded from anatomy · UNAPPROVED');fig.tight_layout();fig.savefig(O/'fork-actual-detail.png');plt.close(fig)
(O/'study.json').write_text(json.dumps({'status':'UNAPPROVED AUTHOR whole terminal curvature proposal','input':str(P.relative_to(ROOT)),'input_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'regions':regions,'construction':'Three unequal whole terminal face/shoulder/gray-return regions use actual native front nodal continuous-linear reference plus anisotropic root-to-tip broad-curvature continuation that retains transverse shoulders sampled separately at native points. V31 isotropic trial weakened root-to-tip medium anatomy and is unselected; V32 follows unequal lobe directions, preserving transverse shoulders. Unlike unselectedV30, no nearest-control difference lattice is subtracted from nativefront, preventing raster residual. Outside convexhull controls are nearest extended only as an author control, never material. Additive single displacement applied identically to every native front/reverse/return sharingXY. Entire XY silhouette/notches/topology preserved; no new fringe, clipping, repeated lip or changed physical skin by independent reverse shift. Not source-knownZ, independent anatomy and embedding still pending.','native_delta_z_range_mm':[float(delta.min()),float(delta.max())],'outside_change_caveat':'Smooth analytic regional weights have tails; all exact pervertex deltas saved.','printed':False},indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes())
print(delta.min(),delta.max(),flush=True)
