"""AUTHOR CL19 complete broad face/terminal reauthoring on retained CL18 mother.
New artist geometry, no selfapproval. No image height, core, support or cut.
"""
from pathlib import Path
import json,hashlib,numpy as np,trimesh as tm
from scipy.interpolate import RBFInterpolator,CubicSpline,PchipInterpolator
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
from PIL import Image
P=ROOT/'quality/author-CL-seven-rail-returns-a18-2026-11-23'
O=ROOT/'build/botanical-CL-complete-faces-v19-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
d=np.load(P/'CL18-whole-exact.npz');v,f=tm.remesh.subdivide_loop(d['vertices'],d['faces'],iterations=2)
pre=v.copy();px=np.c_[v[:,0]/F+627,628-v[:,1]/F]
quintic=lambda a:(lambda q:q*q*q*(10-15*q+6*q*q))(np.clip(a,0,1))
# Whole shoulder, descending inner face, scoop and raised asymmetric returned
# crown. These are explicit new artist section displacements in millimetres;
# black/bright source pixels are not read as depth.
tip_controls=np.array([
 [78,932,0],[85,926,0],[100,922,0],[117,922,0],[128,928,0],
 [127,941,0],[118,949,0],[113,963,0],[110,975,0],[96,981,0],[80,977,0],[73,963,0],[74,947,0],
 [112,929,.07],[102,934,.12],[91,940,.09],[83,950,.03],
 [103,940,-.16],[96,945,-.28],[93,950,-.40],[94,954,-.35],
 [100,954,.18],[103,958,.24],[99,962,.18],[92,966,.04],[86,963,-.04],
 [105,967,-.12],[91,973,-.02],
 ],float)
rbf=RBFInterpolator(tip_controls[:,:2],tip_controls[:,2],kernel='thin_plate_spline',smoothing=.08)
support=quintic((px[:,0]-73)/5)*quintic((129-px[:,0])/7)*quintic((px[:,1]-922)/5)*quintic((980-px[:,1])/5)
tip=np.zeros(len(v));a=support>0;tip[a]=rbf(px[a])*support[a]
# The main changing banks cross full broad fan/neck faces. Paths continue past
# the free ends, so this does not fade a new face back to the rejected old hem.
pieces=[
 {'id':'lower-broad-upper-turn','path':[[141,1039],[168,1033],[202,1037],[234,1050],[263,1068]],'width':[7,12,15,15,11],'gain':[0,.65,1,1,.75],'cross':[-1,-.75,-.4,0,.38,.74,1],'z':[0,.01,-.16,-.08,.28,.16,0]},
 {'id':'lower-middle-descending-bank','path':[[150,1047],[176,1044],[203,1053],[224,1071],[232,1103]],'width':[6,10,13,12,8],'gain':[0,.55,1,1,.8],'cross':[-1,-.75,-.36,0,.4,.78,1],'z':[0,-.03,-.22,-.02,.25,.10,0]},
 {'id':'lower-inner-returned-face','path':[[155,1058],[173,1058],[189,1068],[196,1088],[194,1109]],'width':[5,9,11,10,7],'gain':[0,.7,1,1,.75],'cross':[-1,-.76,-.37,0,.37,.76,1],'z':[0,.02,.20,.11,-.16,-.08,0]},
 {'id':'upright-left-full-fold','path':[[148,1034],[167,1008],[181,983],[187,949],[183,923]],'width':[5,8,10,10,7],'gain':[0,.5,.85,1,.8],'cross':[-1,-.76,-.38,.02,.42,.78,1],'z':[0,.01,-.11,-.04,.17,.07,0]},
 {'id':'upright-right-canted-face','path':[[154,1038],[178,1017],[201,994],[219,969],[226,946]],'width':[5,9,11,10,7],'gain':[0,.6,1,1,.7],'cross':[-1,-.76,-.35,0,.4,.77,1],'z':[0,-.02,-.12,.01,.19,.06,0]},
 ]
medium=np.zeros(len(v));ops={}
for spec in pieces:
 path=np.array(spec['path'],float);ts=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))];ts/=ts[-1]
 curve=CubicSpline(ts,path,bc_type='natural');grid=np.linspace(0,1,1400);tt=grid[cKDTree(curve(grid)).query(px)[1]]
 for _ in range(7):
  err=curve(tt)-px;dd=curve(tt,1);den=(dd*dd+err*curve(tt,2)).sum(1);step=(err*dd).sum(1)/np.where(abs(den)>1e-12,den,1);tt=np.clip(tt-np.clip(step,-.02,.02),0,1)
 tangent=curve(tt,1);tangent/=np.linalg.norm(tangent,axis=1)[:,None];normal=np.c_[-tangent[:,1],tangent[:,0]]
 width=PchipInterpolator(ts,spec['width'])(tt);u=((px-curve(tt))*normal).sum(1)/width
 z=np.zeros(len(v));active=(abs(u)<1)&(tt>0)&(tt<1)
 profile=CubicSpline(spec['cross'],spec['z'],bc_type=((1,0.),(1,0.)))
 z[active]=profile(u[active])*PchipInterpolator(ts,spec['gain'])(tt[active]);medium+=z
 ops[spec['id']+'_delta']=z;ops[spec['id']+'_u']=u;ops[spec['id']+'_t']=tt
v[:,2]+=tip+medium;m=tm.Trimesh(v,f,process=False)
np.savez_compressed(O/'body-exact-solid.npz',vertices=v,faces=f)
np.savez_compressed(O/'whole-face-operations.npz',preoperation_vertices=pre,tip_delta=tip,medium_delta=medium,tip_controls=tip_controls,**ops)
m.export(O/'CL-complete-faces-v19.stl')
old=tm.Trimesh(d['vertices'],d['faces'],process=False)
views=[('front',90,-90,None),('left',25,-125,None),('right',25,-55,None),('low front',8,-90,None),('low rear',8,90,None),('reverse',-90,-90,None),('rake left',90,-90,[-.94,0,.342]),('rake right',90,-90,[.94,0,.342])]
fig,axs=plt.subplots(2,4,figsize=(20,10),dpi=155)
for ax,(name,e,a,l)in zip(axs.flat,views):render(ax,[(m,np.array([.60]*3))],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('CL19 whole actual artist study — UNAPPROVED, no contextual ground');fig.tight_layout();fig.savefig(O/'whole-eight-actual.png');plt.close(fig)
S=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png';box=(25,875,315,1120);lim=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F))
fig,axs=plt.subplots(1,3,figsize=(20,7),dpi=165);axs[0].imshow(Image.open(S).crop(box),extent=(lim[0][0],lim[1][0],lim[0][1],lim[1][1]));axs[0].axis('off');axs[0].set_title('Own source, hidden depth unknown')
for ax,mesh,label in [(axs[1],old,'CL18'),(axs[2],m,'CL19')]:render(ax,[(mesh,np.array([.60]*3))],90,-90,width=1300,limits=lim);ax.set_title(label+' same native XY crop')
fig.tight_layout();fig.savefig(O/'source-parent-new-whole.png');plt.close(fig)
raw=[];fig,axs=plt.subplots(2,3,figsize=(15,9),dpi=155)
for ax,sy in zip(axs.flat,[940,954,970,1038,1070,1090]):
 rr={}
 for mesh,col,label in [(old,'#aaaaaa','CL18'),(m,'#3c789b','CL19')]:
  seg,ids=tm.intersections.mesh_plane(mesh,[0,1,0],[0,(628-sy)*F,0],return_faces=True);rr[label]={'segments_mm':seg.tolist(),'face_ids':ids.tolist()}
  for line in seg:ax.plot(line[:,0],line[:,2],color=col,lw=.65)
 ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(f'source Y {sy}');raw.append({'source_Y':sy,**rr})
fig.suptitle('Raw actual sections, equal native mm axes');fig.tight_layout();fig.savefig(O/'whole-raw-sections.png');plt.close(fig);(O/'raw-sections.json').write_text(json.dumps(raw))
v32=v.astype('f4').astype('f8');t32=v32[f];zeros=np.linalg.norm(np.cross(t32[:,1]-t32[:,0],t32[:,2]-t32[:,0]),axis=1)==0
meta={'role':'AUTHOR, no selfapproval','parent':{'path':str((P/'CL18-whole-exact.npz').relative_to(ROOT)),'sha256':hashlib.sha256((P/'CL18-whole-exact.npz').read_bytes()).hexdigest()},'independent_parent_review':'quality/independent-CL18-whole-sculpture-2026-11-23/REPORT.md','construction':'Retain complete CL18 common mother/branches. Two whole closed Loop subdivision rounds reauthor continuous rounded local surfaces, including source silhouette as a new proposal. Explicit bounded upper C full shoulder/descending-face/scoop/returned-crown displacement plus five own-source full changing fan-face banks. Same delta(XY) on all actual closed branches, no image brightness/height, separate tubes/balls/filler, support geometry, face/component removal or outline crop. Numerical depths are artist inference.','tip_controls_source_XY_deltaZ_mm':tip_controls.tolist(),'full_medium_faces':pieces,'native':{'vertices':len(v),'faces':len(f),'closed':bool(m.is_watertight),'winding':bool(m.is_winding_consistent),'zero_area_faces':int((m.area_faces==0).sum()),'bounds_mm':m.bounds.tolist()},'actual_float32_zero_area_faces':int(zeros.sum()),'body_Z_delta_range_after_loop_mm':[float((tip+medium).min()),float((tip+medium).max())],'limits':['No independent new anatomy/source-territory approval','Loop rounding changes whole geometry and proposed silhouette; no source preservation tolerance/pass inferred','No global intersection/normal wall/installed roots/union/toolpath/physical fidelity certificate','All complete surroundings and source gray ground separate, no connected master'],'printed':False}
(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes());print(json.dumps(meta['native']),flush=True)
