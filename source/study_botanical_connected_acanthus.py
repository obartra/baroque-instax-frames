"""Whole connected TL gathering, with independently posed anatomical axes.

The source whole-organ boundary and primary hierarchy are distinct from the
old visible-face masks. All Z and section controls are authored proposals.
"""
import json,hashlib,sys
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline,PchipInterpolator,RBFInterpolator
from scipy.spatial import Delaunay,cKDTree
from paths import ROOT
from volumetric_carving_primitives import rounded_height_lamina
from critic_mesh_renderer import render
from render_utils import plt
VERSION=sys.argv[1] if len(sys.argv)>1 else 'v3'
OUT=ROOT/f'build/botanical-connected-acanthus-TL-{VERSION}-2026-11-23';OUT.mkdir(exist_ok=True)
P=ROOT/('quality/source-acanthus-anatomy-2026-11-23/TL-gathering-frozen-source-target.json' if VERSION in ['v1','v2'] else 'quality/source-acanthus-anatomy-2026-11-23/TL-gathering-source-target-v2.json');raw=P.read_bytes();data=json.loads(raw);(OUT/'source-contract.json').write_bytes(raw)
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
outline=world(data['whole_visible_body']['proposed_closed_visible_gathering_projection_px']);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(outline,axis=0),axis=1))];edge=CubicSpline(d,outline,bc_type='periodic')(np.linspace(0,d[-1],1600,endpoint=False));poly=shapely.Polygon(edge);assert poly.is_valid
xx,yy=np.meshgrid(np.arange(poly.bounds[0],poly.bounds[2],.065),np.arange(poly.bounds[1],poly.bounds[3],.065));grid=np.c_[xx.ravel(),yy.ravel()];grid=grid[shapely.contains_xy(poly,grid[:,0],grid[:,1])];rings=[]
for inset in [.015,.035,.065,.105,.16,.23,.30]:
 inside=poly.buffer(-inset)
 for p in ([inside] if inside.geom_type=='Polygon' else inside.geoms):
  if p.is_empty:continue
  line=p.exterior;rings.extend([line.interpolate(u).coords[0] for u in np.linspace(0,line.length,max(20,int(line.length/.045)),endpoint=False)])
xy=np.unique(np.vstack([edge,grid,rings]),axis=0);ff=Delaunay(xy).simplices;ff=ff[shapely.contains_xy(poly.buffer(1e-7),xy[ff].mean(axis=1)[:,0],xy[ff].mean(axis=1)[:,1])]
# Independent primary section poses, equal only at the true common gathering.
# Z, width and left/right face changes are authored, not recovered from tone.
POSES={
'TL-AX-R':([2.5,2.95,3.45,3.80,4.40,4.10],.65,-.35,.15),
'TL-AX-L':([2.8,3.35,4.00,4.50,4.25],.65,-.25,-.35),
'TL-SHARED-SHOULDER':([3.05,3.70,4.00,4.15],.50,-.10,.05),
'TL-L-SWEEP':([3.35,4.25,4.80,4.30],.60,-.35,.15),
'TL-L-SHOULDER':([3.40,4.05,4.50,4.35],.45,-.20,-.15),
'TL-R-SHOULDER':([3.50,3.85,4.10,3.85],.45,-.25,.05),
'TL-R-LOW':([3.10,3.40,3.60,3.45],.32,-.15,.05)}
if int(VERSION[1:])>=4:
 # The shared shoulder is material, not a third narrow flute. Pose two broad
 # axial faces with independent cross-section widths and terminal directions.
 POSES.pop('TL-SHARED-SHOULDER')
 POSES['TL-AX-R']=([2.50,3.00,3.45,4.00,4.55,4.05],1.10,-.55,.25)
 POSES['TL-AX-L']=([2.80,3.35,3.95,4.50,3.80],.90,-.30,-.55)
if int(VERSION[1:])>=6:
 POSES['TL-AX-R']=([2.50,2.95,3.45,3.80,4.20,4.65,5.20,4.55,4.05],1.05,-.45,.15)
 POSES['TL-AX-L']=([2.80,3.35,4.00,4.50,4.25],.80,-.25,-.35)
if int(VERSION[1:])>=7:
 POSES['TL-AX-R']=([2.50,2.95,3.45,3.80,4.20,4.70,5.30,5.00,4.50],1.45,.15,-.65)
if int(VERSION[1:])>=8:
 POSES['TL-R-SHOULDER']=([3.50,4.10,4.95,4.55],.85,-.45,.10)
 POSES['TL-AX-L']=([2.80,3.35,4.00,4.65,5.00,4.45],.85,-.55,.15)
 POSES['TL-L-SHOULDER']=([3.40,4.05,4.60,4.95,4.25],.70,-.40,.10)
if int(VERSION[1:])>=9:
 POSES['TL-R-SHOULDER']=([3.50,3.90,4.45,4.25],.85,-.20,-.35)
controls=[];values=[];records=[];curves={}
for unit in data['hierarchy']:
 ident=unit['id'];author_path=unit['source_path_px']
 if int(VERSION[1:])>=6 and ident=='TL-AX-R':author_path=[[455,260],[470,247],[483,226],[491,204],[497,185],[500,174],[502,166],[500,158],[500,152]]
 if int(VERSION[1:])>=8 and ident=='TL-AX-L':author_path=[[455,246],[461,228],[464,207],[462,191],[460,178],[460,164]]
 if int(VERSION[1:])>=8 and ident=='TL-L-SHOULDER':author_path=[[460,224],[452,202],[444,182],[444,176],[444,168]]
 path=world(author_path);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))];k/=k[-1];curve=CubicSpline(k,path,bc_type='natural');curves[ident]=curve
 if ident not in POSES:continue
 heights,width,left,right=POSES[ident];zcurve=PchipInterpolator(k,heights);ts=np.linspace(0,1,70);pp=curve(ts);tangent=curve(ts,1);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);normal=np.c_[-tangent[:,1],tangent[:,0]]
 for j,t in enumerate(ts):
  for side in [-1.,-.5,0,.5,1.]:
   point=pp[j]+normal[j]*width*side
   if not poly.contains(shapely.Point(point)):continue
   z=float(zcurve(t)+(left if side<0 else right)*abs(side)**1.5*np.sin(np.pi*t)**.7);controls.append(point);values.append(z)
 records.append({'id':ident,'source_path_px':unit['source_path_px'],'author_spine_xy_px':author_path,'authored_z_mm':heights,'section_half_width_mm':width,'left_face_delta_mm':left,'right_face_delta_mm':right})
controls=np.array(controls);values=np.array(values);smoothing=.035 if VERSION=='v1' else .50;rbf=RBFInterpolator(controls,values,kernel='thin_plate_spline',smoothing=smoothing);z=rbf(xy);assert z.min()>1.0 and z.max()<6.0,(z.min(),z.max())
def curve_field(ident):
 c=curves[ident];tt=np.linspace(0,1,1000);pp=c(tt);_,ix=cKDTree(pp).query(xy);t=tt[ix]
 for _ in range(10):
  delta=c(t)-xy;first=c(t,1);second=c(t,2);h=np.sum(first*first+delta*second,axis=1);step=np.sum(delta*first,axis=1)/np.where(abs(h)>1e-10,h,1e-10);t=np.clip(t-np.clip(step,-.02,.02),0,1)
 tangent=c(t,1);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);normal=np.c_[-tangent[:,1],tangent[:,0]];cross=np.sum((xy-c(t))*normal,axis=1);dist=np.linalg.norm(xy-c(t),axis=1);return t,cross,dist
# This is a structural face crease inside a continuous shoulder, not a slit.
t,cross,dist=curve_field('TL-CENTRAL-CLEFT');z-=.48*np.exp(-(dist/.34)**2)*(.55+.45*np.sin(np.pi*t))
# Substantial turned lower margin, with a broad convex shoulder and inward scoop.
t,cross,dist=curve_field('TL-L-UNDERROLL');window=.55+.45*np.sin(np.pi*t);z+=.48*np.exp(-(dist/.43)**2)*window;z-=.27*np.exp(-((cross+.48)/.31)**2)*window*np.exp(-(dist/1.3)**4)
# Unequal broad terminal turn; no identical knobs or microtexture overlay.
t,cross,dist=curve_field('TL-R-TOP-TURN')
if 4<=int(VERSION[1:])<6:
 z+=.95*np.exp(-(dist/.65)**2)*np.sin(np.pi*t)**.7
 z-=.32*np.exp(-((cross+.70)/.48)**2)*np.sin(np.pi*t)*np.exp(-(dist/1.25)**4)
elif int(VERSION[1:])<4:z+=.24*np.exp(-(dist/.40)**2)*np.sin(np.pi*t)
if VERSION=='v5':
 # Bounded terminal experiment: keep the successful V3 shoulder, root and
 # left return point-for-point outside the principal right face. Replace the
 # former narrow raised strip with broad authored longitudinal sections.
 old=np.load(ROOT/'build/botanical-connected-acanthus-TL-v3-2026-11-23/authored-mid-surface.npz')['vertices'];assert np.array_equal(old[:,:2],xy)
 px=xy[:,0]/.0944206008583691+627;py=628-xy[:,1]/.0944206008583691
 stations=np.array([151,158,166,174,186,205]);centerx=PchipInterpolator(stations,[500,500,502,500,497,491])(np.clip(py,151,205));centerz=PchipInterpolator(stations,[3.95,4.45,5.10,4.65,4.00,3.55])(np.clip(py,151,205));cross=(px-centerx)*.0944206008583691/.95
 patch=centerz-.35*np.maximum(-cross,0)**1.6-.10*np.maximum(cross,0)**1.6
 def smooth(q):q=np.clip(q,0,1);return q*q*(3-2*q)
 blend=smooth((px-484)/5)*smooth((516-px)/4)*(1-smooth((py-196)/11));z=old[:,2]+blend*(patch-old[:,2])
mesh=rounded_height_lamina(np.c_[xy,z],ff,.65);mesh.export(OUT/'TL-connected-gathering.stl');np.savez_compressed(OUT/'authored-mid-surface.npz',vertices=np.c_[xy,z],faces=ff)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):render(ax,[(mesh,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle('TL connected gathering · authored whole-lamina primary poses · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-volume-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED whole connected gathering primary-form study','source_sha256':hashlib.sha256(raw).hexdigest(),'mesh_sha256':hashlib.sha256((OUT/'TL-connected-gathering.stl').read_bytes()).hexdigest(),'pose_controls':records,'surface_z_range_mm':[float(z.min()),float(z.max())],'structural_crease':'internal .48mm proposed scoop, no through slot','lower_return':'broad .48mm shoulder and adjacent .27mm scoop, not thin engraved ray','no_fine_veins_or_texture_added':True,'source_whole_outline_is_proposed_not_final_cutting_mask':True,'hidden_root_partition_inferred':True,'skin_nominal_vertical_mm':.65,'printed':False,'open_issues':['Installed root and neighboring scroll overlap pending','No physical calibration or support/fit proof','Exact master anatomy requires independent review']},indent=2)+'\n')
