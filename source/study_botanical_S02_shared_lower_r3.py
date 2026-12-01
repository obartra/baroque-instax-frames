"""AUTHOR shared lower shell gathering, not approved sculpture or print."""
from pathlib import Path
import json,hashlib,numpy as np,trimesh as tm,shapely,triangle
from scipy.interpolate import CubicSpline,RBFInterpolator
from scipy.spatial import cKDTree
from PIL import Image
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
F=.0944206008583691;O=ROOT/'build/botanical-S02-shared-lower-r3-2026-11-23';O.mkdir(exist_ok=True)
S=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png'
def w(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*F,(628-p[:,1])*F]
# Full external shape follows the shared lower carving, including source gray
# between the two returns; it does not add an apron beyond the existing shape.
outline=np.array([(616,1031),(626,1034),(635,1039),(643,1040),(651,1036),(659,1037),(666,1046),(667,1055),(675,1054),(682,1048),(683,1055),(679,1067),(667,1076),(652,1081),(637,1081),(630,1077),(623,1073),(615,1071),(601,1077),(589,1075),(580,1070),(578,1062),(586,1056),(593,1057),(596,1052),(593,1048),(585,1050),(582,1045),(588,1036),(602,1032),(616,1031)],float)
ds=np.r_[0,np.cumsum(np.linalg.norm(np.diff(outline,axis=0),axis=1))];b=CubicSpline(ds/ds[-1],w(outline),bc_type='periodic')(np.linspace(0,1,600,endpoint=False));poly=shapely.Polygon(b);assert poly.is_valid,shapely.is_valid_reason(poly)
# Whole-face semantic control targets, not intensity samples. Broad root,
# C shoulders, returned crests and shared divided central material.
cp=np.array([(616,1035,3.85),(627,1039,3.9),(637,1043,4.05),(650,1041,4.05),(658,1042,4.25),(661,1051,5.0),(663,1061,5.55),(654,1072,5.65),(642,1077,5.35),(632,1075,4.95),(629,1064,4.8),(630,1052,4.5),(621,1044,4.3),(618,1058,5.05),(610,1070,5.5),(598,1071,5.6),(586,1067,5.45),(587,1060,5.1),(597,1057,4.7),(606,1050,4.6),(598,1041,5.05),(588,1044,5.3),(599,1036,4.5),(676,1057,5.1),(672,1066,5.5),(649,1054,4.5),(640,1058,4.35)],float)
field=RBFInterpolator(w(cp[:,:2]),cp[:,2],kernel='thin_plate_spline',smoothing=.035)
# Broad whole changing faces + unequal subsidiary growth sweeps. These are
# explicit material turns, not a texture/noise shell. All Z author inference.
routes=[([(618,1040),(608,1040),(598,1042),(589,1046)],.30,.36), ([(620,1043),(617,1056),(605,1069),(588,1070),(582,1065)],.38,.36), ([(623,1044),(624,1059),(617,1069),(608,1073)],.24,.25), ([(655,1042),(661,1054),(660,1064),(650,1073),(635,1077)],.35,.40), ([(658,1044),(666,1055),(675,1058),(680,1052)],.19,.22), ([(634,1043),(636,1055),(638,1068),(645,1078)],.28,.30), ([(620,1042),(614,1049),(611,1060),(601,1068)],.14,.13), ([(625,1044),(629,1056),(627,1068)],.14,.14), ([(652,1041),(654,1052),(650,1064),(640,1072)],.15,.15), ([(660,1048),(665,1059),(662,1070),(652,1077)],.13,.14)]
xmin,ymin,xmax,ymax=poly.bounds;xx,yy=np.meshgrid(np.arange(xmin,xmax,.035),np.arange(ymin,ymax,.035));q=shapely.contains_xy(poly,xx,yy);xy=np.vstack([b,np.c_[xx[q],yy[q]]]);n=len(b);d=triangle.triangulate(dict(vertices=xy,segments=np.c_[np.arange(n),np.roll(np.arange(n),-1)]),'pYqa.001Q');xy=d['vertices'];f=d['triangles'];z=field(xy)
for k,(path,depth,width)in enumerate(routes):
 p=w(path);ss=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];c=CubicSpline(ss,p,bc_type='natural');tt0=np.linspace(0,ss[-1],500);_,ids=cKDTree(c(tt0)).query(xy);tt=tt0[ids]
 for _ in range(5):
  delta=c(tt)-xy;v1=c(tt,1);v2=c(tt,2);den=np.sum(v1*v1+delta*v2,axis=1);tt=np.clip(tt-np.clip(np.sum(delta*v1,axis=1)/np.where(abs(den)>1e-9,den,1e-9),-.035,.035),0,ss[-1])
 tang=c(tt,1);tang/=np.linalg.norm(tang,axis=1,keepdims=True);norm=np.c_[-tang[:,1],tang[:,0]];cross=np.sum((xy-c(tt))*norm,axis=1);t=tt/ss[-1];g=np.sin(np.pi*t)**.85
 z-=depth*np.exp(-(cross/width)**2)*g;z+=depth*.42*np.exp(-((cross-width*1.1)/(width*.8))**2)*g
# Intentional paired curved reverse, no isotropic dilation rounding away the
# source lobes. Boundary extends only the whole existing source projection.
N=len(xy);front=np.c_[xy,z];back=front.copy();skin=.58;back[:,2]-=skin
m0=tm.Trimesh(front,f,process=False)
if np.median(m0.face_normals[:,2])<0:f=f[:,::-1];m0=tm.Trimesh(front,f,process=False)
e=m0.edges;_,ii,cc=np.unique(np.sort(e,axis=1),axis=0,return_inverse=True,return_counts=True);be=e[cc[ii]==1];a,b0=be.T;faces=np.vstack([f,f[:,::-1]+N,np.c_[a,a+N,b0+N],np.c_[a,b0+N,b0]]);v=np.vstack([front,back]);lower=tm.Trimesh(v,faces,process=False);assert lower.is_watertight
np.savez_compressed(O/'shared-lower-front-exact.npz',vertices=front,faces=f);np.savez_compressed(O/'shared-lower-exact.npz',vertices=v,faces=faces);lower.export(O/'S02-shared-lower-r3.stl')
P=ROOT/'build/botanical-S02-accessory-tissue-r2-2026-11-23';parts=[lower]
for name in ['S02-LV1','S02-CENTRE','S02-CENTRE-neck']:
 d=np.load(P/(name+'-exact.npz'));parts.append(tm.Trimesh(d['vertices'],d['faces'],process=False))
d=np.load(ROOT/'build/botanical-S02-whole-fan-r1-2026-11-23/fan-exact-solid.npz');parts.append(tm.Trimesh(d['vertices'],d['faces'],process=False));whole=tm.util.concatenate(parts);np.savez_compressed(O/'whole-group-assembly-exact.npz',vertices=whole.vertices,faces=whole.faces)
box=(450,910,760,1095);lim=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F));fig,axs=plt.subplots(1,3,figsize=(19,8),dpi=150);axs[0].imshow(Image.open(S).crop(box),extent=[lim[0][0],lim[1][0],lim[0][1],lim[1][1]]);axs[0].axis('off')
for ax,l in [(axs[1],None),(axs[2],[.94,0,.342])]:render(ax,[(whole,np.array([.6]*3))],90,-90,width=1300,limits=lim,light_direction=l)
fig.suptitle('S02 shared complete lower carving, unchanged1fan and2leftvolute/boss: AUTHOR unapproved');fig.tight_layout();fig.savefig(O/'source-whole-actual.png');plt.close(fig)
fig,axs=plt.subplots(2,3,figsize=(18,10),dpi=140)
for ax,(name,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',20,-130,None),('right',20,-50,None),('low',8,-90,None),('under',-30,-60,None),('rake',90,-90,[-.94,0,.342])]):render(ax,[(whole,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.tight_layout();fig.savefig(O/'whole-six-actual.png');plt.close(fig)
t=lower.vertices.astype('f4').astype('f8')[lower.faces];(O/'study.json').write_text(json.dumps(dict(status='AUTHOR UNAPPROVED whole shared lower carving; no shape/embedding/export/toolpath approval',source_sha256=hashlib.sha256(S.read_bytes()).hexdigest(),source_outline_px=outline.tolist(),full_face_controls_px_Z=cp.tolist(),source_growth_fields=routes,construction='Complete shared lower leaf/scroll material, not separate rounded floating pieces. Whole curved authored front + matching curved reverse .58mm verticalgap, all outline circuits kept; no isotropicball inflation, extra apron/pad or black exterior fill. ExactsourceXY and numeric Z are modern proposed geometry, not approved source reproduction or inferred unknown antique construction.',native_closed=bool(lower.is_watertight),native_zero=int((lower.area_faces==0).sum()),float32_zero=int((np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)==0).sum()),open_issues=['Visible edgewalls/wholeface/root/source organization require actual whole art review','Fan1 medium/upperfolds knownREVISE; fan3 independent newstudy running','Leftvolute2 andboss2 notapproved; separateassembly notjoined','No calibrated wall, globalembedding, mechanicalfit orprintapproval'],printed=False),indent=2));(O/'generator.py').write_bytes(Path(__file__).read_bytes());print('S02 lower3 done',flush=True)
