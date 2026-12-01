"""AUTHOR BLR25 full intrinsic radial material volumes, not accepted sculpture."""
from pathlib import Path
import json,hashlib,numpy as np,trimesh as tm,triangle,copy,manifold3d as md
from scipy.interpolate import PchipInterpolator
from PIL import Image
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-BLR-intrinsic-volumes-r25-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
st=np.array([0,.15,.37,.60,.82,1.])
specs=[{'id': 'rear-shoulder', 'y': [988, 980, 960, 932, 900, 882], 'x': [1015, 1014, 1012, 1015, 1019, 1020], 'z': [3.5, 3.5, 3.5, 3.5, 4.55, 4.85], 'rx': [0.8, 2.1, 3.7, 4.5, 4.0, 2.9], 'rz': [0.42, 0.95, 1.45, 1.45, 0.65, 0.42], 'theta': [180, 180, 180, 180, 180, 180], 'alpha': [40, 55, 64, 66, 65, 65], 'arch': 10, 'thick': 0.32}, {'id': 'left-outer-return', 'y': [989, 981, 965, 946, 922, 904], 'x': [1014, 1013, 1014, 1016, 1018, 1018], 'z': [3.5, 3.45, 3.45, 3.5, 3.6, 3.7], 'rx': [0.8, 2.4, 4.3, 4.9, 4.2, 3.4], 'rz': [0.5, 1.3, 2.05, 2.25, 1.65, 0.5], 'theta': [-80, -85, -88, -89, -78, -65], 'alpha': [38, 45, 47, 48, 42, 36], 'arch': 10, 'thick': 0.34}, {'id': 'right-outer-return', 'y': [990, 981, 967, 952, 936, 920], 'x': [1019, 1020, 1020, 1020, 1021, 1020], 'z': [3.5, 3.5, 3.5, 3.5, 3.65, 3.8], 'rx': [0.8, 2.3, 4.4, 4.9, 4.6, 4.1], 'rz': [0.5, 1.2, 2.0, 2.2, 1.7, 0.55], 'theta': [80, 85, 88, 85, 78, 70], 'alpha': [38, 45, 46, 43, 38, 31], 'arch': 9, 'thick': 0.34}, {'id': 'tucked-inner-turn', 'y': [982, 969, 950, 938, 927, 920], 'x': [1015, 1014, 1012, 1010, 1010, 1014], 'z': [3.5, 3.5, 3.55, 3.65, 4.55, 4.85], 'rx': [0.7, 1.8, 2.8, 3.7, 3.6, 3.0], 'rz': [0.42, 0.55, 0.8, 0.75, 0.42, 0.42], 'theta': [180, 180, 180, 180, 180, 180], 'alpha': [35, 48, 58, 65, 68, 65], 'arch': 9, 'thick': 0.3}, {'id': 'right-convex-tongue', 'y': [986, 978, 961, 941, 920, 906], 'x': [1019, 1020, 1021, 1021, 1020, 1020], 'z': [3.5, 3.55, 3.55, 3.6, 3.6, 3.6], 'rx': [0.7, 1.9, 3.2, 3.7, 3.5, 3.1], 'rz': [0.45, 1.2, 1.95, 2.2, 1.5, 0.6], 'theta': [40, 40, 40, 38, 35, 31], 'alpha': [35, 37, 38, 39, 35, 28], 'arch': 11, 'thick': 0.34}, {'id': 'left-foreground-wrap', 'y': [990, 984, 975, 959, 940, 927], 'x': [1015, 1014, 1011, 1008, 1006, 1005], 'z': [3.2, 3.25, 3.25, 3.25, 3.3, 3.35], 'rx': [1.3, 2.1, 3.1, 3.6, 3.6, 3.0], 'rz': [1.0, 1.6, 2.4, 2.9, 2.6, 1.45], 'theta': [-30, -32, -36, -40, -40, -34], 'alpha': [55, 48, 43, 45, 44, 38], 'arch': 10, 'thick': 0.36}, {'id': 'main-foreground-wrap', 'y': [991, 986, 977, 965, 951, 940], 'x': [1019, 1018, 1018, 1018, 1018, 1018], 'z': [3.5, 3.55, 3.6, 3.6, 3.65, 3.7], 'rx': [1.4, 2.2, 3.4, 3.8, 3.5, 2.7], 'rz': [1.1, 1.8, 2.6, 3.05, 2.65, 1.5], 'theta': [12, 12, 10, 9, 7, 3], 'alpha': [58, 50, 46, 44, 41, 38], 'arch': 11, 'thick': 0.38}]
ph=np.linspace(0,2*np.pi,520,endpoint=False);co=np.cos(ph);si=np.sin(ph);outline=np.c_[np.sign(co)*np.sqrt(abs(co)),(1+np.sign(si)*np.sqrt(abs(si)))/2]
ch=triangle.triangulate({'vertices':outline,'segments':np.c_[np.arange(len(outline)),np.roll(np.arange(len(outline)),-1)]},'pq28a.00010Q');uv=ch['vertices'];ff=ch['triangles'];u=uv[:,0];t=uv[:,1];N=len(uv)
adj={}
for aa,bb in ch['segments']:adj.setdefault(int(aa),[]).append(int(bb));adj.setdefault(int(bb),[]).append(int(aa))
assert all(len(a)==2 for a in adj.values());ring=[0,adj[0][0]]
while True:
 nn=next(a for a in adj[ring[-1]]if a!=ring[-2])
 if nn==0:break
 assert nn not in ring;ring.append(nn)
assert len(ring)==len(adj);boundary=np.array(ring);nxt=np.roll(np.arange(len(boundary)),-1)
def petal(sp,name):
 vv={k:PchipInterpolator(st,sp[k])(t)for k in ['x','y','z','rx','rz','theta','alpha']};phi=np.deg2rad(vv['theta']+vv['alpha']*u)
 front_lambda=.80 if sp['id']in ['rear-shoulder','tucked-inner-turn']else 1.04;back_lambda=1.10 if front_lambda<1 else .70
 routes={'main-foreground-wrap':[(-.64,.14,.07,.11),(-.43,.10,.085,.11),(-.18,.12,.095,.12),(.06,-.08,.09,.12),(.31,-.12,.085,.11),(.58,-.18,.065,.12)],'left-foreground-wrap':[(-.64,.16,.065,.12),(-.40,.13,.085,.12),(-.15,.08,.095,.13),(.12,-.10,.085,.13),(.37,-.16,.075,.12),(.60,-.18,.055,.13)]}
 rr=routes.get(sp['id'],[(-.55,.12,.045,.16),(-.14,.14,.055,.15),(.27,-.12,.05,.17),(.59,-.17,.035,.17)])
 form=np.zeros(N)
 for start,turn,dep,wi in rr:
  route=start+turn*(1-np.cos(np.pi*t))*.5;form-=dep*np.exp(-((u-route)/wi)**2);form+=dep*.35*np.exp(-((u-route-wi*1.1)/(wi*.95))**2)
 form*=np.sin(np.pi*t)**.85*np.maximum(0,1-u*u)**.8
 # Unequal broad full material banks, distinct from subsidiary channels.
 form+=(.12*np.sin(np.pi*(u+.12))-.10*np.exp(-((u-.28+.12*t)/.34)**2))*np.sin(np.pi*t)**1.1*np.maximum(0,1-u*u)
 def layer(lam):
  x=(vv['x']-627)*F+lam*vv['rx']*np.sin(phi)
  y=(628-vv['y'])*F-sp['arch']*F*u*u*(t*t*(3-2*t))
  z=vv['z']+lam*vv['rz']*np.cos(phi)+form
  return np.c_[x,y,z]
 front=layer(front_lambda);back=layer(back_lambda);middle=(front+back)/2
 # Smooth actual border around intrinsic volume, not normal-thickening the
 # entire high-curvature sheet. All faces/boundaries are constructed upfront.
 midmesh=tm.Trimesh(middle,ff,process=False);norm=midmesh.vertex_normals;qq=middle[boundary];D=(front-back)[boundary]/2;tan=np.roll(qq,-1,axis=0)-np.roll(qq,1,axis=0);tan/=np.linalg.norm(tan,axis=1,keepdims=True);out=np.cross(tan,norm[boundary]);out/=np.linalg.norm(out,axis=1,keepdims=True)
 verts=[front,back];faces=[ff,ff[:,::-1]+N];prev=boundary
 for k in range(1,32):
  a=np.pi*k/32;pos=qq+np.cos(a)*D+np.sin(a)*out*.085;off=sum(map(len,verts));ids=np.arange(off,off+len(pos));verts.append(pos);faces.extend([np.c_[prev,ids,ids[nxt]],np.c_[prev,ids[nxt],prev[nxt]]]);prev=ids
 ids=boundary+N;faces.extend([np.c_[prev,ids,ids[nxt]],np.c_[prev,ids[nxt],prev[nxt]]]);m=tm.Trimesh(np.vstack(verts),np.vstack(faces),process=False);m.fix_normals()
 np.savez_compressed(O/(name+'-exact.npz'),vertices=m.vertices,faces=m.faces);np.savez_compressed(O/(name+'-front-back-middle.npz'),front=front,back=back,middle=middle,faces=ff,uv=uv,front_lambda=front_lambda,back_lambda=back_lambda,whole_medium_displacement=form);m.export(O/(name+'.stl'));return m
parts=[];part_names=[];actual_specs=[]
for sp in specs:
 if sp['id']=='rear-shoulder':
  left=copy.deepcopy(sp);left.update(y=[988,980,961,938,907,887],x=[1015,1014,1009,1003,1002,1006],rx=[.8,1.7,3.1,3.7,3.0,2.15],rz=[.5,.95,1.4,1.6,.75,.5],theta=[180]*6,alpha=[38,48,57,61,58,54],z=[3.5,3.5,3.5,3.55,4.55,4.85],arch=10)
  right=copy.deepcopy(sp);right.update(y=[989,981,963,943,916,897],x=[1017,1019,1022,1026,1029,1030],rx=[.8,1.8,3.2,3.6,2.7,1.8],rz=[.5,.9,1.4,1.5,.65,.5],theta=[172,172,170,170,168,166],alpha=[35,43,51,55,52,47],z=[3.5,3.5,3.6,3.75,4.65,4.95],arch=9)
  todo=[('rear-left-whole',left),('rear-right-whole',right)]
 else:todo=[(sp['id'],sp)]
 for name,ss in todo:parts.append(petal(ss,name));part_names.append(name);actual_specs.append(dict(name=name,controls=ss))
(O/'whole-material-controls.json').write_text(json.dumps(actual_specs,indent=2))
xy=[(1000,932),(1003,930),(1006,929),(1009,929.4),(1012,928.4),(1015,929),(1018,929.6),(1021,929.8),(1024,930.2),(1027,931.5),(1001.5,934.5),(1004.3,932.7),(1007.2,932.2),(1010,931.6),(1013.2,931.9),(1016,932.4),(1019.3,932.1),(1022.2,933),(1025,933.4),(1028,934),(1007,935),(1012,934.6),(1017,935),(1023,935.3)]
focus=[];controls=[];tuck=parts[part_names.index('tucked-inner-turn')]
for i,(sx,sy)in enumerate(xy):
 m=tm.creation.icosphere(subdivisions=3);a=m.vertices.copy();tt=(a[:,2]+1)/2;side=[-.8,.5,-.4,.7,.1][i%5];length=[7.,8.,6.,8.5,7.5][i%5];rx=[.20,.23,.19,.22,.21][i%5];ry=[.14,.15,.13,.145,.135][i%5]
 ax=(sx+side*(1-tt)-627)*F;ay=(628-(sy+length*(1-tt)))*F
 origins=np.c_[ax,ay,np.full(len(ax),20.)];hits,ids,_=tuck.ray.intersects_location(origins,np.tile([0,0,-1],(len(ax),1)),multiple_hits=True)
 upper=np.full(len(ax),np.nan);lower=upper.copy()
 for idx in np.unique(ids):
  zz=np.unique(hits[ids==idx,2])[::-1];assert len(zz)>=2,(i,int(idx));upper[idx]=zz[0];lower[idx]=zz[1]
 assert np.isfinite(upper).all(),('No actual receiving interval, no bay fill',i)
 gap=upper-lower;assert(gap>0).all();q=np.clip((tt-.55)/.45,0,1);flow=q*q*q*(10+q*(-15+6*q));mid=(upper+lower)/2;axisZ=mid+flow*(gap/2+.28)
 # Full lower-body crosssections fit the finite receiving interval at their
 # axes; this is not an all-triangle contact/normalwall certificate.
 rv=np.minimum(.42*gap,ry);tangentY=length*F;tangentZ=.55;norm=np.sqrt(tangentY*tangentY+tangentZ*tangentZ)
 v=np.c_[ax+rx*a[:,0]*(.65+.35*tt),ay-rv*a[:,1]*tangentZ/norm,axisZ+rv*a[:,1]*tangentY/norm]
 v[:,0]+=rx*.14*(a[:,1]*a[:,1]-.2)*np.sin(np.pi*tt);m.vertices=v;focus.append(m)
 np.savez_compressed(O/('focus-%02d-exact.npz'%i),vertices=v,faces=m.faces)
 np.savez_compressed(O/('focus-%02d-receiving-intervals.npz'%i),axis_xy=np.c_[ax,ay],source_lower_route_param=tt,actual_first_interval_upper=upper,actual_first_interval_lower=lower,axis_Z=axisZ)
 controls.append(dict(source_visible_crownXY=[sx,sy],whole_root_sourceXY=[sx+side,sy+length],crown_radii_mm=[rx,ry],whole_route='Full inclined curved body has proximal55percent in actual receiving first interval; distal complete crown emerges continuously, no short berry/added cap. Axis queries finite only.',min_axis_interval_mm=float(gap.min()),source_count_depth_unknown=True))
raw=tm.util.concatenate(parts+focus);np.savez_compressed(O/'raw-full-assembly.npz',vertices=raw.vertices,faces=raw.faces)
mi=[md.Manifold(md.Mesh64(vert_properties=np.array(m.vertices,dtype='f8',order='C'),tri_verts=np.array(m.faces,dtype='u8',order='C')))for m in parts+focus];assert all(m.status()==md.Error.NoError for m in mi);z=md.Manifold.batch_boolean(mi,md.OpType.Add);assert z.status()==md.Error.NoError;d=z.to_mesh64();whole=tm.Trimesh(np.asarray(d.vert_properties)[:,:3],np.asarray(d.tri_verts),process=False);np.savez_compressed(O/'whole-exact-solid.npz',vertices=whole.vertices,faces=whole.faces);whole.export(O/'BLR-intrinsic-volume-r25.stl')
box=(950,868,1086,1000);lim=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F));S=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png';fig,axs=plt.subplots(1,3,figsize=(19,7),dpi=160);axs[0].imshow(Image.open(S).crop(box),extent=[lim[0][0],lim[1][0],lim[0][1],lim[1][1]]);axs[0].axis('off')
for ax,l in [(axs[1],None),(axs[2],[.94,0,.342])]:render(ax,[(whole,np.array([.6]*3))],90,-90,width=1350,limits=lim,light_direction=l)
fig.suptitle('BLR25 complete intrinsic material volumes, NEW UNAPPROVED geometry');fig.tight_layout();fig.savefig(O/'source-whole-actual.png');plt.close(fig)
fig,axs=plt.subplots(2,4,figsize=(20,11),dpi=145)
for ax,(name,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',23,-130,None),('right',23,-50,None),('low',8,-90,None),('rear low',8,90,None),('under',-30,-60,None),('rake L',90,-90,[.94,0,.342]),('rake R',90,-90,[-.94,0,.342])]):render(ax,[(whole,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.tight_layout();fig.savefig(O/'whole-eight-actual.png');plt.close(fig)
fig,axs=plt.subplots(2,4,figsize=(20,11),dpi=135)
for ax,m,name in zip(axs.flat,parts,part_names):render(ax,[(m,np.array([.6]*3))],27,-100,width=1000);ax.set_title(name+' complete actual raw volume')
fig.tight_layout();fig.savefig(O/'individual-eight-actual.png');plt.close(fig)
tt=whole.vertices.astype('f4').astype('f8')[whole.faces];(O/'study.json').write_text(json.dumps(dict(status='AUTHOR NEW UNAPPROVED radial volumes, no21/18passes inherited',source_sha256=hashlib.sha256(S.read_bytes()).hexdigest(),construction='Complete intrinsic elliptical radial coordinate volumes with positive radii/radial factors rather than thick normal offsets that cross curvature axes. Source anatomy/XYZ/skin/back artist inference. Everypetal new fullbody; no shellfilter/facet deletion/no wide sharedcore/support. Whole foreground receiving routes queried against actualnewinnerbody, finiteaxes not allcontact proof.',native=dict(vertices=len(whole.vertices),faces=len(whole.faces),zeros=int((whole.area_faces==0).sum()),closed=bool(whole.is_watertight)),float32_zeros=int((np.linalg.norm(np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]),axis=1)==0).sum()),printed=False),indent=2));(O/'generator.py').write_bytes(Path(__file__).read_bytes());print('BLR25 complete',flush=True)
