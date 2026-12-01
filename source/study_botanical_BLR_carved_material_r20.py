"""AUTHOR BLR20: complete circumferential enclosing petal bodies, no core.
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
O=ROOT/'build/botanical-BLR-enclosing-shell-r20-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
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
 dict(id='tucked-inner-turn',y=[982,969,950,930,911,903],x=[1015,1014,1012,1010,1010,1014],z=[3.5,3.5,3.55,3.6,3.7,3.7],rx=[.7,1.8,2.8,3.7,3.6,3.0],rz=[.3,.55,.8,.85,.35,-.15],theta=[180,180,180,180,180,180],alpha=[35,48,58,65,68,65],arch=9,thick=.30),
 dict(id='right-convex-tongue',y=[986,978,961,941,920,906],x=[1019,1020,1021,1021,1020,1020],z=[3.5,3.55,3.55,3.6,3.6,3.6],rx=[.7,1.9,3.2,3.7,3.5,3.1],rz=[.45,1.2,1.95,2.2,1.5,.6],theta=[40,40,40,38,35,31],alpha=[35,37,38,39,35,28],arch=11,thick=.34),
 dict(id='left-foreground-wrap',y=[990,984,975,959,940,925],x=[1015,1014,1013,1009,1004,1003],z=[3.20,3.25,3.25,3.25,3.30,3.35],rx=[1.3,2.1,3.1,3.6,3.6,3.0],rz=[1.0,1.6,2.4,2.9,2.6,1.45],theta=[-30,-32,-36,-40,-40,-34],alpha=[55,48,43,45,44,38],arch=10,thick=.36),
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
 'left-foreground-wrap':[(-.55,.18,.057,.14),(-.13,.08,.065,.13),(.30,-.16,.049,.15)],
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
# Five complete parts retained byte/array exact from18. Whole left
# foreground is now a differently posed upperbody/crown; whole inner material
# restored to monotoneY growth with a transverse return rather than an axial
# turning singularity. Source role inference, not a face patch/added occluder.
import shutil
PARENT=ROOT/'build/botanical-BLR-enclosing-shell-r18-2026-11-23'
parts=[]
for sspec in specs:
 name=sspec['id']
 if name=='tucked-inner-turn':parts.append(petal(sspec))
 elif name=='left-foreground-wrap':
  # Entire valid curved18 material advects together through an explicit
  # positive-Jacobian fullspace shear/stretch; root remains at991 and above.
  # No independent new skin normals, sourcecaps, added occluder or patch.
  def advect(v):
   v=v.copy();sy=628-v[:,1]/F;a=np.clip((991-sy)/53,0,1);w=a*a*a*(10+a*(-15+6*a));v[:,0]-=8*F*w;v[:,1]+=13*F*w;return v
  ar=np.load(PARENT/(name+'-exact.npz'));pre=ar['vertices'];vv=advect(pre);m=tm.Trimesh(vv,ar['faces'],process=False);parts.append(m);np.savez_compressed(O/(name+'-exact.npz'),vertices=vv,faces=ar['faces']);m.export(O/(name+'.stl'))
  ar=np.load(PARENT/(name+'-middle.npz'));mid=advect(ar['vertices']);np.savez_compressed(O/(name+'-middle.npz'),vertices=mid,faces=ar['faces'],uv=ar['uv'],boundary_ids=ar['boundary_ids']);np.savez_compressed(O/(name+'-whole-advection-operation.npz'),original_vertices=pre,posed_vertices=vv,faces=m.faces,sourceY_fixed_root=991,sourceY_full_pose=938,source_deltaXY=[-8,-13],monotone_sourceY_derivative_lower_bound=1-13*1.875/53)
  # Original medium displacement is retained as ancestry only: new pose acts
  # on complete middle+front/back/edge, not another normal bank displacement.
  shutil.copy2(PARENT/(name+'-whole-medium-operation.npz'),O/(name+'-prior18-medium-operation.npz'))
 else:
  for suffix in ['-exact.npz','-middle.npz','-whole-medium-operation.npz','.stl']:
   shutil.copy2(PARENT/(name+suffix),O/(name+suffix))
  arr=np.load(O/(name+'-exact.npz'));parts.append(tm.Trimesh(arr['vertices'],arr['faces'],process=False))
raw=tm.util.concatenate(parts);np.savez_compressed(O/'raw-seven-complete-bodies.npz',vertices=raw.vertices,faces=raw.faces)
try:whole=tm.boolean.union(parts,engine='manifold');operation='Manifold union, no filler or small focus'
except Exception as e:whole=raw;operation='Separate complete bodies; union failed '+repr(e)
# Unequal small interlocking interior seed/anther bodies, not observed count.
tuck=parts[3];focus=[];fm=[]
focus_controls=[(1000.1,927.6,.14,.11,.14,-17),(1003.1,926.8,.16,.12,.16,27),(1006.2,927.8,.13,.12,.13,-21),(1008.1,925.3,.15,.11,.16,12),(1010.2,928.2,.14,.12,.14,-15),(1013.0,926.1,.16,.11,.15,21),(1015.1,928.5,.13,.12,.13,-23),(1018.1,927.0,.15,.12,.15,13),(1020.2,929.0,.13,.10,.12,-16),(1022.1,927.9,.14,.11,.14,23),(1005.1,929.5,.14,.12,.15,-12),(1009.2,930.5,.15,.11,.14,19),(1024.5,928.2,.13,.12,.13,-17),(1027.1,927.8,.14,.11,.14,25),(1023.2,930.0,.13,.12,.12,-11),(1026.3,930.7,.13,.10,.13,16)]
for i,(sx,sy,rx,ry,rz,ang)in enumerate(focus_controls):
 origin=np.array([[(sx-627)*F,(628-sy)*F,20.]])
 hits,ids,faces=tuck.ray.intersects_location(origin,[[0,0,-1]],multiple_hits=True)
 assert len(hits),(sx,sy)
 root=float(hits[:,2].max());m=tm.creation.icosphere(subdivisions=3);v=m.vertices.copy();v[:,0]*=rx*(1+.12*v[:,2]);v[:,1]*=ry;v[:,2]*=rz;a=np.radians(ang);v[:,:2]=v[:,:2]@np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]]);v+=np.r_[origin[0,:2],root+rz*.22];m.vertices=v;focus.append(m);fm.append({'sourceXY':[sx,sy],'radii_mm':[rx,ry,rz],'root_tuck_Z':root,'wholebody_centre_Z':root+rz*.22,'inference':'New unequal compact interior anatomy rooted into own full tuck, no literal count/depth assertion.'})
np.savez_compressed(O/'interior-event-raw.npz',vertices=tm.util.concatenate(focus).vertices,faces=tm.util.concatenate(focus).faces)
import manifold3d as md
inputs64=[md.Manifold(md.Mesh64(vert_properties=np.array(m.vertices,dtype='f8',order='C'),tri_verts=np.array(m.faces,dtype='u8',order='C')))for m in parts+focus];assert all(m.status()==md.Error.NoError for m in inputs64)
z64=md.Manifold.batch_boolean(inputs64,md.OpType.Add);assert z64.status()==md.Error.NoError;out64=z64.to_mesh64();whole=tm.Trimesh(np.asarray(out64.vert_properties)[:,:3],np.asarray(out64.tri_verts),process=False);operation='Manifold union of7complete curved petals and16unequal whole interior units; no component filtering/shared board/filler'
(O/'interior-event-controls.json').write_text(json.dumps(fm,indent=2)+'\n')
np.savez_compressed(O/'whole-exact-solid.npz',vertices=whole.vertices,faces=whole.faces);whole.export(O/'BLR-enclosing-shell-r20.stl')
views=[('front',90,-90,None),('left',25,-125,None),('right',25,-55,None),('low front',8,-90,None),('low rear',8,90,None),('under',-35,-70,None),('rake left',90,-90,[-.94,0,.342]),('rake right',90,-90,[.94,0,.342])]
for mode in ['whole','individual']:
 fig,axs=plt.subplots(2,4,figsize=(20,11),dpi=160)
 for i,(ax,(name,e,az,l))in enumerate(zip(axs.flat,views)):
  mesh=whole if mode=='whole'else parts[min(i,6)];render(ax,[(mesh,np.array([.60]*3))],e,az,width=1100,light_direction=l);ax.set_title(name if mode=='whole'else specs[min(i,6)]['id']+' / '+name)
 fig.suptitle('BLR20 enclosing curved full bodies — UNAPPROVED · no core/filler/focus');fig.tight_layout();fig.savefig(O/(mode+'-eight-actual.png'));plt.close(fig)
S=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png';box=(950,868,1086,1000);lim=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F))
fig,axs=plt.subplots(1,3,figsize=(19,7),dpi=165);axs[0].imshow(Image.open(S).crop(box),extent=(lim[0][0],lim[1][0],lim[0][1],lim[1][1]));axs[0].axis('off');axs[0].set_title('Own source, hidden depth unknown')
for ax,l,title in [(axs[1],None,'actual whole front'),(axs[2],[.94,0,.342],'actual opposite rake')]:render(ax,[(whole,np.array([.60]*3))],90,-90,width=1350,light_direction=l,limits=lim);ax.set_title(title)
fig.tight_layout();fig.savefig(O/'source-whole-actual.png');plt.close(fig)
rawsecs=[];fig,axs=plt.subplots(2,3,figsize=(15,9),dpi=155)
for ax,sy in zip(axs.flat,[890,910,930,950,975,988]):
 seg,ids=tm.intersections.mesh_plane(whole,[0,1,0],[0,(628-sy)*F,0],return_faces=True)
 for line in seg:ax.plot(line[:,0],line[:,2],color='#46728e',lw=.65)
 ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(f'Y {sy}');rawsecs.append({'source_Y':sy,'segments_mm':seg.tolist(),'face_ids':ids.tolist()})
fig.suptitle('Actual raw full-bud sections, equal mm axes');fig.tight_layout();fig.savefig(O/'whole-raw-sections.png');plt.close(fig);(O/'raw-sections.json').write_text(json.dumps(rawsecs))
v32=whole.vertices.astype('f4').astype('f8');tt=v32[whole.faces];z32=np.linalg.norm(np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]),axis=1)==0
(O/'study.json').write_text(json.dumps({'status':'AUTHOR unapproved whole new enclosing-body primary proposal, not recovered or approved source master','source':{'path':str(S.relative_to(ROOT)),'sha256':hashlib.sha256(S.read_bytes()).hexdigest()},'specs':specs,'construction':'Seven complete independently shaped circumferential curved petals around their own changing flower axes. Anisotropic axial/radial full sections create enclosing lower/side mass, signed distal radii turn some crowns. Normal paired finite skins and rounded actual edges. No common ellipsoid/bud core instantiated, no source height/brightness/mask, fine noise, added focus, filler or support. Whole source XY/Z/silhouette differs; all numerical depth/sourcehidden anatomy author interpretation.','operation':operation,'whole_chart_outline':controls.tolist(),'longitudinal_stations':st.tolist(),'native':{'faces':len(whole.faces),'vertices':len(whole.vertices),'closed':bool(whole.is_watertight),'zero_area_faces':int((whole.area_faces==0).sum()),'bounds_mm':whole.bounds.tolist()},'float32_zero_area_faces':int(z32.sum()),'limits':['No independent art/source/period/whole frame approval','No all intersections/normal-wall/bound/union/Float32/toolpath/physical fidelity certificate','Source silhouette changed as new proposal; not claimed source preservation','No tiny focus/medium detail added to rescue primary; complete anatomy must pass first'],'printed':False},indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes());print(operation,'faces',len(whole.faces),flush=True)

meta=json.loads((O/'study.json').read_text());meta['r9_changes']='R8 widecircumferentialroottrial created unintended horseshoe opening and is unselected. R9 retains moderate whole-root angles, reauthors both completeforeground lowerbody RX/RZ profiles, lowers entireleftforebody to prevent reemergenttongue, explicitly reauthors each own complete foreground reverse thickness1.65→.54/.56mm without changingforward normaloffset convention; no sharedcore/filler/patchdeletion. Unequal rear/tuck wholeupperhalfgrowth changes retained, no addedfocus or microtexture rescue. All new source/depth/reverse shapes author inference; independent art and engineering needed.';(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n')

meta=json.loads((O/'study.json').read_text());meta['r20_geometry_refinement']='Rounded actual reverse/free-edge bands use48segments instead of12; actual triangle curvature changes, not cosmetic shading normals. Same explicit9wholebody controls and no approval inheritance. Newwhole geometry requires independent assessment.';(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n')

meta=json.loads((O/'study.json').read_text());meta['r20_new_medium']='Seven individually authored complete broad transverse sections changing along whole petal growth. Actual middle displaced along prechange curvednormals; allback/front/freeedges regenerated. No microtexture/engraving/added caps orsharedcore; source relationship is modern mediumcarving interpretation, not imageheight/numericZ recovery or inheritedprimaryPASS. ExactR10base producer retained separately.';(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n')

meta=json.loads((O/'study.json').read_text());meta['r20_medium_revision']='New broad innerchangingsections vanish continuously at complete chartmargin/root/crown preserving R10middleoutline3D, no scallopedlip from11. Completepairedfront/back regenerated, not cosmetic texture or separateengraving/cap.';(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n')

meta=json.loads((O/'study.json').read_text());meta['status']='AUTHOR R15 unapproved complete source-facing material proposal';meta['r20_changes']='Whole inner descending crown/shoulder path reauthored; all complete petal faces/reverses regenerated with unequal source-related longitudinal carving sweeps plus moderate broad medium flow. Compact16wholebody interior event rooted in actual tuck, no common board/filler. Different geometry, no R10 primary approval inherited. Fine-feature preservation in slicing unknown.';(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n')

meta=json.loads((O/'study.json').read_text());meta['r20_changes']='Whole inner petal path has mild natural downward return rather than16extreme reverse; selected own upperedge normal skins.30–.38mm vs.44–.56mm are modern inferredgeometry notcalibratedwalls. Fullforegroundbasal reverse1.65mm held. Unequal completefaceflutes1.65times15, trueparametricchart6.25timesfiner sampling beforeconstructing actualfront/reverse/roundededge, no cosmetics/smoothing/posthoc triangle removal. Need freshwholeart and allcrossing/export/wall/toolpathreview. Notsourceidenticalorprintready.';(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n')

meta=json.loads((O/'study.json').read_text());meta['r20_actual_boundary']='Unlike17invalidopenclosure, uses every Triangle-returned segment station in explicit2-incidence ordered chartboundary circuit. Same declared18 authoredwholecontrol/formulas as17 but actualclosedselected surfaces newlygenerated, no deletion/thresholdrepair.17failedvolumeinventory retained.';(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n')

meta=json.loads((O/'study.json').read_text());meta['r20_changes']='Five complete18 petal meshes/middles/operations/STLs byte-retained. Complete leftforeground sourceposedupperbody now reaches observed rounded crest near987/925 through entire upperhalf axis/radius anatomy, not a coverpatch. Complete innerface growsmonotoneY with own transverse signed-radiusreturn/unequalwholecrown; removes axialbackfoldsingularity. All16interiorunits reauthored as irregular partiallyemerginggroup, sourcecount/Z inferred. NewwholeBooleanusesMesh64, allboundarieskept, no component/face/cavity filtering. Source/root/overlap and completecarving needfreshreview; no18pass inherited.';(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n')

meta=json.loads((O/'study.json').read_text());meta['r20_changes']='Whole leftforeground18 exact curved native body undergoes one declared positive-Jacobian rootfixed fullspace pose (sourceXY−8/−13 towardobserveduppercrest, quinticsourceY991→938) rather than19axis/normal reauthoring thatcreatedpanel-likeedge. Allfront/reverse/freeedge/middleadvecttogether; nominalsourcelongitudinalJacobian>.54009, notfinite-triangleembeddingcertificate. Fiveotherwhole18parts bytefixed; innerpetal19recreatedmonotoneY/crown. Last4wholeinteriorunitssource1023–1027instead1012–1022 join observedunder-righttongueextent; actualpartialemergence mustjudgefresh, notcrop. Noaddedbody/coverpad/componentdeletion; wrong19controlspecsourcehistorynotselectedanatomy. Modernhiddenanatomy/Zinference notpreservationclaim.';(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n')
