"""AUTHOR BLR24: complete circumferential enclosing petal bodies, no core.
All source-located geometry/depth is a new modern miniature interpretation.
This is not recovered anatomy or approved sculpture. No printer action.
"""
from pathlib import Path
import json,hashlib,numpy as np,trimesh as tm,triangle
from scipy.interpolate import PchipInterpolator,CubicSpline
from PIL import Image
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-BLR-enclosing-shell-r24-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
st=np.array([0,.15,.37,.60,.82,1.])
# Each complete petal sweeps a changing circumferential portion of its own
# anisotropic curved flower axis, rather than a bed-parallel blade. Different
# axes/sections/azimuths and longitudinal extents belong to the named roles.
# RZ is signed only at a few distal returns: that is whole middle-surface
# curvature, never an added bead. No common ellipsoid/dome is instantiated.
specs=[
 dict(id='rear-shoulder',y=[988,980,960,932,900,882],x=[1015,1014,1012,1015,1019,1020],z=[3.5,3.5,3.5,3.5,3.6,3.7],rx=[.8,2.1,3.7,4.5,4.0,2.9],rz=[.40,.95,1.45,1.45,.65,-.20],theta=[180,180,180,180,180,180],alpha=[40,55,64,66,65,65],arch=10,thick=.32),
 dict(id='left-outer-return',y=[989,981,965,946,922,904],x=[1014,1013,1014,1016,1018,1018],z=[3.5,3.45,3.45,3.5,3.6,3.7],rx=[.8,2.4,4.3,4.9,4.2,3.4],rz=[.5,1.3,2.05,2.25,1.65,.5],theta=[-80,-85,-88,-89,-78,-65],alpha=[38,45,47,48,42,36],arch=10,thick=.34),
 dict(id='right-outer-return',y=[990,981,967,952,936,920],x=[1019,1020,1020,1020,1021,1020],z=[3.5,3.5,3.5,3.5,3.65,3.8],rx=[.8,2.3,4.4,4.9,4.6,4.1],rz=[.5,1.2,2.0,2.2,1.7,.55],theta=[80,85,88,85,78,70],alpha=[38,45,46,43,38,31],arch=9,thick=.34),
 dict(id='tucked-inner-turn',y=[982,969,950,938,927,920],x=[1015,1014,1012,1010,1010,1014],z=[3.5,3.5,3.55,3.65,3.95,4.15],rx=[.7,1.8,2.8,3.7,3.6,3.0],rz=[.3,.55,.8,.75,.1,-.5],theta=[180,180,180,180,180,180],alpha=[35,48,58,65,68,65],arch=9,thick=.30),
 dict(id='right-convex-tongue',y=[986,978,961,941,920,906],x=[1019,1020,1021,1021,1020,1020],z=[3.5,3.55,3.55,3.6,3.6,3.6],rx=[.7,1.9,3.2,3.7,3.5,3.1],rz=[.45,1.2,1.95,2.2,1.5,.6],theta=[40,40,40,38,35,31],alpha=[35,37,38,39,35,28],arch=11,thick=.34),
 dict(id='left-foreground-wrap',y=[990,984,975,959,940,927],x=[1015,1014,1011,1008,1006,1005],z=[3.20,3.25,3.25,3.25,3.30,3.35],rx=[1.3,2.1,3.1,3.6,3.6,3.0],rz=[1.0,1.6,2.4,2.9,2.6,1.45],theta=[-30,-32,-36,-40,-40,-34],alpha=[55,48,43,45,44,38],arch=10,thick=.36),
 dict(id='main-foreground-wrap',y=[991,986,977,965,951,940],x=[1019,1018,1018,1018,1018,1018],z=[3.5,3.55,3.6,3.6,3.65,3.7],rx=[1.4,2.2,3.4,3.8,3.5,2.7],rz=[1.1,1.8,2.6,3.05,2.65,1.5],theta=[12,12,10,9,7,3],alpha=[58,50,46,44,41,38],arch=11,thick=.38),
]
# Rounded full chart boundary with a short broad basal cap, not a pointed
# triangular root. Source roles are whole bodies; this is no image face mask.
controls=np.array([[-.55,.015],[0,0],[.55,.015],[.88,.09],[1,.30],[1,.64],[.84,.84],[.52,.96],[.10,1],[-.27,.98],[-.67,.91],[-.94,.75],[-1,.43],[-.93,.13]])
a=np.r_[controls,controls[:1]];ss=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))];ss/=ss[-1]
outline=CubicSpline(ss,a,bc_type='periodic')(np.linspace(0,1,260,endpoint=False));outline[:,1]=(outline[:,1]-outline[:,1].min())/np.ptp(outline[:,1]);outline[:,0]/=max(abs(outline[:,0]))
chart=triangle.triangulate({'vertices':outline,'segments':np.c_[np.arange(len(outline)),np.roll(np.arange(len(outline)),-1)]},'pq28a.00008Q');uv=chart['vertices'];ff=chart['triangles'];u=uv[:,0];t=uv[:,1];N=len(uv);# Triangle may split boundary segments at this denser chart resolution.
# Close the actual complete circuit, including every new boundary station;
# never drop faces or guess the firstN input vertices are all boundary.
adj={}
for a,b in chart['segments']:
 adj.setdefault(int(a),[]).append(int(b));adj.setdefault(int(b),[]).append(int(a))
assert all(len(v)==2 for v in adj.values())
start=0;first=min(adj[start],key=lambda k:np.linalg.norm(uv[k]-outline[1]))
ring=[start,first]
while True:
 nxt0=next(k for k in adj[ring[-1]]if k!=ring[-2])
 if nxt0==start:break
 assert nxt0 not in ring
 ring.append(nxt0)
assert len(ring)==len(adj)
boundary=np.array(ring);nxt=np.roll(np.arange(len(boundary)),-1)
def petal(s):
 vals={k:PchipInterpolator(st,s[k])(t)for k in ['x','y','z','rx','rz','theta','alpha']}
 phi=np.deg2rad(vals['theta']+vals['alpha']*u)
 x=(vals['x']-627)*F+vals['rx']*np.sin(phi)
 # Crown arch changes the whole shoulder longitudinally, not just normals.
 y=(628-vals['y'])*F-s['arch']*F*u*u*(t*t*(3-2*t))
 z=vals['z']+vals['rz']*np.cos(phi)+.07*np.sin(np.pi*t)*(u+.3*u*u)
 q=np.clip((t-.45)/.45,0,1);q=q*q*q*(10-15*q+6*q*q)
 if s['id']=='rear-shoulder':
  y-=(-7*u+2.5*u*u)*F*q;z+=(.18*u+.10*u*u)*q
 if s['id']=='tucked-inner-turn':
  y-=(-4*u+5*np.exp(-((u+.15)/.27)**2))*F*q;z+=(.12*np.sin(np.pi*u)-.07*u)*q
 if s['id']=='tucked-inner-turn':
  # Complete changing inner material, with an inward descending crown and
  # unequal shoulder; no broad shared support seat is instantiated.
  q=np.clip((t-.30)/.70,0,1);q=q*q*(3-2*q)
  z+=q*(.12+.12*u-.16*u*u)
  y-=F*q*(1.8-2.2*u+1.6*u*u+1.1*np.sin(np.pi*(u+.08))+.8*np.cos(2*np.pi*(u-.1)))
 mid=np.c_[x,y,z]
 # Explicit changing broad transverse banks of each complete petal middle.
 # These are full3D medium forms, not engraved texture/added surfacepieces.
 # They move actual whole front/reverse/freeedge coherently; prior primary is
 # not declared exact and new independent whole review is required.
 raw_middle=mid.copy();rn=tm.Trimesh(mid,ff,process=False).vertex_normals
 grow=np.maximum(0,np.sin(np.pi*t))**1.2*np.maximum(0,1-u*u)**1.25
 if s['id']=='main-foreground-wrap':
  c=.10+.13*np.sin(np.pi*t);bank=.17*np.cos(np.pi*(u-c))-.14*np.exp(-((u-.35+.12*np.sin(np.pi*t))/.23)**2)-.12*np.exp(-((u+.40-.1*t)/.26)**2)
 elif s['id']=='left-foreground-wrap':
  bank=.145*np.cos(np.pi*(u+.13))-.13*np.exp(-((u-.28+.10*t)/.25)**2)-.09*np.exp(-((u+.42-.08*t)/.28)**2)
 elif s['id']=='right-convex-tongue':
  bank=.18*np.cos(np.pi*(u-.16))-.14*np.exp(-((u+.34-.22*t)/.33)**2)
 elif s['id']=='rear-shoulder':
  bank=.17*np.cos(np.pi*(u+.09))-.18*np.exp(-((u+.20+.18*np.sin(np.pi*t))/.40)**2)
 elif s['id']=='tucked-inner-turn':
  bank=.15*np.tanh(2.8*(u+.18+.13*np.sin(np.pi*t)))+.07*np.cos(np.pi*u)
 elif s['id']=='left-outer-return':
  bank=.13*np.cos(np.pi*(u+.12))-.11*np.exp(-((u-.32+.18*t)/.36)**2)
 else:
  bank=.115*np.cos(np.pi*(u-.09))-.10*np.exp(-((u+.35-.13*t)/.38)**2)
 # Complete changing cross-sections, with deliberately unequal narrow carving
 # sweeps following each whole petal axis. Not source brightness or noise.
 # Principal enclosing body is not considered cured by these sweeps alone.
 routes={
 'main-foreground-wrap':[(-.62,.15,.050,.13),(-.29,.12,.067,.12),(.09,-.08,.060,.14),(.43,-.12,.051,.12)],
 'left-foreground-wrap':[(-.67,.16,.065,.12),(-.43,.13,.085,.12),(-.18,.08,.095,.13),(.10,-.10,.085,.13),(.36,-.16,.075,.12),(.60,-.18,.055,.13)],
 'right-convex-tongue':[(-.47,.20,.058,.15),(-.03,.10,.067,.14),(.40,-.13,.042,.13)],
 'rear-shoulder':[(-.51,.18,.044,.16),(-.08,-.13,.051,.15),(.39,-.18,.043,.17)],
 'tucked-inner-turn':[(-.50,.11,.048,.15),(-.11,.15,.060,.14),(.31,-.12,.045,.17)],
 'left-outer-return':[(-.36,.13,.045,.16),(.14,-.12,.052,.15),(.55,-.20,.036,.16)],
 'right-outer-return':[(-.49,.18,.036,.17),(-.04,-.14,.052,.16),(.38,-.13,.043,.15)]}
 flutes=np.zeros(len(t))
 for start,turn,depth,width in routes[s['id']]:
  route=start+turn*(1-np.cos(np.pi*t))*.5
  flutes-=depth*np.exp(-((u-route)/width)**2)
  flutes+=depth*.31*np.exp(-((u-route-width*1.2)/(width*1.4))**2)
 growth=np.sin(np.pi*np.minimum(t,.98)/1.65)**.8*np.maximum(0,1-u*u)**.9
 form=bank*grow*.85+flutes*growth*1.65
 mid+=rn*form[:,None]
 np.savez_compressed(O/(s['id']+'-whole-medium-operation.npz'),original_middle=raw_middle,full_medium_middle=mid,full_section_displacement_mm=form,chart_uv=uv,faces=ff)
 surf=tm.Trimesh(mid,ff,process=False);norm=surf.vertex_normals
 thick=s['thick']*(.82+.18*np.sin(np.pi*t)**2)
 # Explicit complete carved reverse of each foreground organ: broader solid
 # basal/neck section recedes to the original finite crown edge. Not a common
 # filler/core/support added between the seven petals.
 if s['id'] in ['left-foreground-wrap','main-foreground-wrap']:
  thick=PchipInterpolator([0,.18,.42,.72,1],[1.65,1.45,.95,.62,s['thick']])(t)
 forward=s['thick']*(.82+.18*np.sin(np.pi*t)**2)/2
 front=mid+norm*forward[:,None];back=mid-norm*(thick-forward)[:,None]
 verts=[front,back];faces=[ff,ff[:,::-1]+N];q=((front+back)/2)[boundary];bn=norm[boundary];rad=thick[boundary]/2;tan=np.roll(q,-1,axis=0)-np.roll(q,1,axis=0);tan/=np.linalg.norm(tan,axis=1)[:,None];out=np.cross(tan,bn);out/=np.linalg.norm(out,axis=1)[:,None];prev=boundary
 for k in range(1,48):
  angle=np.pi*k/48;ring=q+np.cos(angle)*bn*rad[:,None]+np.sin(angle)*out*rad[:,None];off=sum(map(len,verts));ids=np.arange(off,off+len(q));verts.append(ring);faces.extend([np.c_[prev,ids,ids[nxt]],np.c_[prev,ids[nxt],prev[nxt]]]);prev=ids
 ids=boundary+N;faces.extend([np.c_[prev,ids,ids[nxt]],np.c_[prev,ids[nxt],prev[nxt]]]);m=tm.Trimesh(np.vstack(verts),np.vstack(faces),process=False);m.fix_normals()
 np.savez_compressed(O/(s['id']+'-middle.npz'),vertices=mid,faces=ff,uv=uv,boundary_ids=boundary)
 np.savez_compressed(O/(s['id']+'-exact.npz'),vertices=m.vertices,faces=m.faces);m.export(O/(s['id']+'.stl'));return m

# Five whole18 primary/side/foreground bodies retained; new complete rear
# shoulder layering and whole inner21 petal are deliberate new geometry.
import shutil,manifold3d as md,copy
PARENT=ROOT/'build/botanical-BLR-enclosing-shell-r18-2026-11-23';INNER=ROOT/'build/botanical-BLR-enclosing-shell-r21-2026-11-23'
# A superelliptic whole material chart has a genuinely broad rounded crown,
# rather than narrowing each complete rear shoulder into one triangular tip.
ph=np.linspace(0,2*np.pi,520,endpoint=False);co=np.cos(ph);si=np.sin(ph);outline=np.c_[np.sign(co)*np.sqrt(abs(co)),(1+np.sign(si)*np.sqrt(abs(si)))/2]
chart=triangle.triangulate({'vertices':outline,'segments':np.c_[np.arange(len(outline)),np.roll(np.arange(len(outline)),-1)]},'pq28a.00008Q');uv=chart['vertices'];ff=chart['triangles'];u=uv[:,0];t=uv[:,1];N=len(uv)
adj={}
for aa,bb in chart['segments']:adj.setdefault(int(aa),[]).append(int(bb));adj.setdefault(int(bb),[]).append(int(aa))
assert all(len(a)==2 for a in adj.values());ring=[0,adj[0][0]]
while True:
 nn=next(a for a in adj[ring[-1]]if a!=ring[-2])
 if nn==0:break
 assert nn not in ring;ring.append(nn)
assert len(ring)==len(adj);boundary=np.array(ring);nxt=np.roll(np.arange(len(boundary)),-1)
parts=[];part_names=[];new_rears=[]
for ss in specs:
 name=ss['id']
 if name=='rear-shoulder':
  left=copy.deepcopy(ss);left.update(y=[988,980,961,938,907,887],x=[1015,1014,1009,1003,1002,1006],rx=[.8,1.7,3.1,3.7,3.0,2.15],rz=[.4,.95,1.4,1.6,.75,-.30],theta=[180,180,180,180,180,180],alpha=[38,48,57,61,58,54],z=[3.5,3.5,3.5,3.55,3.7,3.9],arch=10)
  right=copy.deepcopy(ss);right.update(y=[989,981,963,943,916,897],x=[1017,1019,1022,1026,1029,1030],rx=[.8,1.8,3.2,3.6,2.7,1.8],rz=[.4,.9,1.4,1.5,.65,-.34],theta=[172,172,170,170,168,166],alpha=[35,43,51,55,52,47],z=[3.5,3.5,3.6,3.75,4.0,4.2],arch=9)
  for tag,sp in [('rear-left-whole',left),('rear-right-whole',right)]:
   m=petal(sp);parts.append(m);part_names.append(tag);new_rears.append(dict(id=tag,full_control=sp))
   for suffix in ['-exact.npz','-middle.npz','-whole-medium-operation.npz','.stl']:shutil.copy2(O/(name+suffix),O/(tag+suffix))
 elif name=='left-foreground-wrap':
  # Entire source-role petal reauthored with broad-crown material chart, not
  # old19 pointed-axis panel or20shear/extra occluding cover.
  parts.append(petal(ss));part_names.append(name)
 elif name=='tucked-inner-turn':
  for suffix in ['-exact.npz','-middle.npz','-whole-medium-operation.npz','.stl']:shutil.copy2(INNER/(name+suffix),O/(name+suffix))
  d=np.load(O/(name+'-exact.npz'));parts.append(tm.Trimesh(d['vertices'],d['faces'],process=False));part_names.append(name)
 else:
  for suffix in ['-exact.npz','-middle.npz','-whole-medium-operation.npz','.stl']:shutil.copy2(PARENT/(name+suffix),O/(name+suffix))
  d=np.load(O/(name+'-exact.npz'));parts.append(tm.Trimesh(d['vertices'],d['faces'],process=False));part_names.append(name)
(O/'whole-new-rear-shoulder-controls.json').write_text(json.dumps(new_rears,indent=2))
# Compact unequal, canted complete bodies, artist-inferred anatomical focus;
# not source-observed count or hidden Z. Each whole crown/side/reverse remains.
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
# Source-specific subsidiary fanning of the main complete foreground face.
# This is actual full-volume medium geometry; neither the old whole exact
# nor its prior bounded keep is inherited for this newly deformed body.
name='main-foreground-wrap';k=part_names.index(name);prior=parts[k];ar=np.load(PARENT/(name+'-middle.npz'));uv0=ar['uv'];mid0=ar['vertices'];ff0=ar['faces'];bd=ar['boundary_ids'];nt=len(mid0);uu=uv0[:,0];tt0=uv0[:,1];nn=tm.Trimesh(mid0,ff0,process=False).vertex_normals
newpaths=[(-.53,.13,.080,.105),(-.08,.10,.095,.11),(.27,-.11,.085,.10),(.64,-.17,.055,.12)];shift=np.zeros(nt)
for start,turn,dep,wi in newpaths:
 route=start+turn*(1-np.cos(np.pi*tt0))*.5
 shift-=dep*np.exp(-((uu-route)/wi)**2);shift+=dep*.35*np.exp(-((uu-route-wi*1.1)/(wi*.95))**2)
shift*=np.sin(np.pi*tt0)**.9*np.maximum(0,1-uu*uu)**.9;dm=nn*shift[:,None];vv=prior.vertices.copy();assert len(vv)==2*nt+47*len(bd)
vv[:nt]+=dm;vv[nt:2*nt]+=dm
for j in range(47):vv[2*nt+j*len(bd):2*nt+(j+1)*len(bd)]+=dm[bd]
parts[k]=tm.Trimesh(vv,prior.faces,process=False);np.savez_compressed(O/(name+'-exact.npz'),vertices=vv,faces=prior.faces);np.savez_compressed(O/(name+'-middle.npz'),vertices=mid0+dm,faces=ff0,uv=uv0,boundary_ids=bd);parts[k].export(O/(name+'.stl'));np.savez_compressed(O/(name+'-new-whole-medium-field.npz'),old_vertices=prior.vertices,new_vertices=vv,faces=prior.faces,whole_middle_shift=dm,source_material_uv=uv0)
(O/'main-foreground-new-medium-curves.json').write_text(json.dumps({'controls':newpaths,'maximum_corresponding_vertex_displacement_mm':float(np.linalg.norm(vv-prior.vertices,axis=1).max()),'construction':'Whole old volume/front/reverse/edges coherently displace through same explicit source-material curvefield; not cosmetic normals or isolated surface engraving. Sourcehierarchy modern interpretation, newwhole requiresreview.'},indent=2))
raw=tm.util.concatenate(parts+focus);np.savez_compressed(O/'raw-complete-assembly.npz',vertices=raw.vertices,faces=raw.faces)
mi=[md.Manifold(md.Mesh64(vert_properties=np.array(m.vertices,dtype='f8',order='C'),tri_verts=np.array(m.faces,dtype='u8',order='C')))for m in parts+focus];assert all(m.status()==md.Error.NoError for m in mi)
u=md.Manifold.batch_boolean(mi,md.OpType.Add);assert u.status()==md.Error.NoError;d=u.to_mesh64();whole=tm.Trimesh(np.asarray(d.vert_properties)[:,:3],np.asarray(d.tri_verts),process=False)
np.savez_compressed(O/'whole-exact-solid.npz',vertices=whole.vertices,faces=whole.faces);whole.export(O/'BLR-enclosing-shell-r21.stl')
(O/'interior-event-controls.json').write_text(json.dumps(controls,indent=2))
views=[('front',90,-90,None),('left',25,-125,None),('right',25,-55,None),('low front',8,-90,None),('low rear',8,90,None),('under',-35,-70,None),('rake left',90,-90,[-.94,0,.342]),('rake right',90,-90,[.94,0,.342])]
fig,axs=plt.subplots(2,4,figsize=(20,11),dpi=150)
for ax,(name,e,az,l)in zip(axs.flat,views):render(ax,[(whole,np.array([.6]*3))],e,az,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('BLR24 whole new inner receiving petal and compact group; UNAPPROVED');fig.tight_layout();fig.savefig(O/'whole-eight-actual.png');plt.close(fig)
S=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png';box=(950,868,1086,1000);lim=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F))
fig,axs=plt.subplots(1,3,figsize=(19,7),dpi=165);axs[0].imshow(Image.open(S).crop(box),extent=(lim[0][0],lim[1][0],lim[0][1],lim[1][1]));axs[0].axis('off');axs[0].set_title('Own source; depth unknown')
for ax,l,title in [(axs[1],None,'actual whole front'),(axs[2],[.94,0,.342],'actual opposing rake')]:render(ax,[(whole,np.array([.6]*3))],90,-90,width=1350,light_direction=l,limits=lim);ax.set_title(title)
fig.tight_layout();fig.savefig(O/'source-whole-actual.png');plt.close(fig)
secs=[];fig,axs=plt.subplots(2,4,figsize=(18,9),dpi=140)
for ax,sy in zip(axs.flat,[890,910,925,931,936,950,975,988]):
 seg,ids=tm.intersections.mesh_plane(whole,[0,1,0],[0,(628-sy)*F,0],return_faces=True)
 for line in seg:ax.plot(line[:,0],line[:,2],color='#46728e',lw=.6)
 ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(f'Y {sy}');secs.append(dict(sourceY=sy,segments_mm=seg.tolist(),native_face_ids=ids.tolist()))
fig.tight_layout();fig.savefig(O/'whole-raw-sections.png');plt.close(fig);(O/'raw-sections.json').write_text(json.dumps(secs))
v32=whole.vertices.astype('f4').astype('f8');tt=v32[whole.faces];z32=np.linalg.norm(np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]),axis=1)==0
meta=dict(status='AUTHOR UNAPPROVED BLR24; not selected/printable; full new inner receiving petal and anatomical group need whole art review',source_sha256=hashlib.sha256(S.read_bytes()).hexdigest(),construction='Three entire18 side/outer bodies byte-retained. Complete leftforeground source crown reauthored with broad returned material chart; mainforeground entire volume receives explicit new subsidiary fanning. Rear shield replaced by two complete overlapping, unequal broad rounded-crown rear shoulder petals; inner21 curved petal retained. Whole inner petal monotone sourceY path reauthored with broad upward/distal transverse return; no axial backfold, separate lip rail, common base, board, filler, cover or added occluder. Compact24unequal complete inclined curved anther-like units with actual receiving first-interval registered proximal body and continuous distal emergence. Finite axis intervals not all-triangle contact/wall proof. No new visible platform or extra cover. Count, hidden anatomy and all numeric XYZ are disclosed modern artist inference, not recovered source detail. All raw bodies and all Boolean boundaries retained. No face/shell/cavity filtering.',changed_full_petal=specs[3],new_complete_left_foreground=specs[5],new_rear_controls=new_rears,control_paths='interior-event-controls.json',native=dict(vertices=len(whole.vertices),faces=len(whole.faces),closed=bool(whole.is_watertight),zero_area=int((whole.area_faces==0).sum())),float32_zero_area=int(z32.sum()),engineering_hold=True,printed=False)
(O/'study.json').write_text(json.dumps(meta,indent=2));(O/'generator.py').write_bytes(Path(__file__).read_bytes());print('BLR24 done',meta['native'],meta['float32_zero_area'],flush=True)
