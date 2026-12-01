"""AUTHOR FUT A6 substantive whole-centre study on untouched exact BODY7.
Own source roles/locators; full unequal turned grain bodies. No selfapproval.
New hidden root uses actual native uppermost front/next reverse interval; no
body edits, common visible dome, face deletion or source brightness-derived Z.
"""
from pathlib import Path
import json,hashlib,shutil,numpy as np,trimesh as tm,shapely
from scipy.ndimage import binary_fill_holes
from skimage.measure import marching_cubes
from PIL import Image,ImageDraw
R=Path('/Users/os/repos/baroque-instax-frames');O=R/'build/botanical-FUT-coherent-gathering-a9-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
BODY=R/'build/botanical-FUT-combined-whole-v7-2026-11-23/body-exact-solid.npz';OWN=R/'quality/author-FUT-complete-grains-a5-2026-11-23/frozen-build/study.json';SOURCE=R/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png';shutil.copy2(BODY,O/'body-exact-solid.npz');D=np.load(BODY);bv=D['vertices'];bf=D['faces'];T=bv[bf];C=np.array([(281-627)*F,(628-162)*F]);cross=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);keep=(abs(cross[:,2])>1e-12)&(np.linalg.norm(T[:,:,:2]-C,axis=2).min(1)<4.9);TR=T[keep];native_ids=np.flatnonzero(keep);orientation=np.sign(cross[keep,2]);tree=shapely.STRtree(shapely.polygons(TR[:,:,:2]));np.savez_compressed(O/'native-interval-reference-triangles.npz',triangles=TR,native_face_ids=native_ids,orientation=orientation)
def interval(xs,ys,with_ids=False):
 shape=xs.shape;q=np.c_[xs.ravel(),ys.ravel()];pi,ti=tree.query(shapely.points(q),predicate='intersects');t=TR[ti];a=t[:,0,:2];e=t[:,1,:2]-a;g=t[:,2,:2]-a;qq=q[pi]-a;den=e[:,0]*g[:,1]-e[:,1]*g[:,0];u=(qq[:,0]*g[:,1]-qq[:,1]*g[:,0])/den;w=(e[:,0]*qq[:,1]-e[:,1]*qq[:,0])/den;z=t[:,0,2]+u*(t[:,1,2]-t[:,0,2])+w*(t[:,2,2]-t[:,0,2]);front=np.full(len(q),-np.inf);positive=orientation[ti]>0;np.maximum.at(front,pi[positive],z[positive]);reverse=np.full(len(q),-np.inf);negative=(orientation[ti]<0)&(z<front[pi]-1e-7);np.maximum.at(reverse,pi[negative],z[negative]);assert np.all(np.isfinite(front)&np.isfinite(reverse)),('uncovered interval',q[~np.isfinite(reverse)][:5]);assert np.all(front>reverse)
 if with_ids:
  fi=np.full(len(q),-1);ri=fi.copy();hit=positive&(abs(z-front[pi])<1e-8);fi[pi[hit]]=native_ids[ti[hit]];hit=negative&(abs(z-reverse[pi])<1e-8);ri[pi[hit]]=native_ids[ti[hit]];return front.reshape(shape),reverse.reshape(shape),fi.reshape(shape),ri.reshape(shape)
 return front.reshape(shape),reverse.reshape(shape)
import copy
A6=R/'quality/author-FUT-upper-hierarchy-a6-2026-11-23/frozen-build/study.json';grains=copy.deepcopy(json.loads(A6.read_text())['grains']);changed=[]
upper_ids=set([25,26,27,28,29,30,31,32,33,34,35,36,37,38,41,42,43,44,53,54,55,56,57,58])
for g in grains:
 i=int(g['id'].split('G')[1])
 if i not in upper_ids and i<=58:continue
 sx,sy=g['source_locator_px'];rx=(sx-281)/23.;ry=(sy-150)/12.;rot=np.array(g['rotation_columns']);ax=g['radii_mm'][2];front=g['contact_front_Z_mm']
 # Explicit coherent complete-grain gathering: new crown/side height hierarchy
 # independent of localcorolla bumps. No common visible supporting dome.
 crown=3.56-.12*rx*rx-.11*ry*ry+.032*rx-.025*ry+[.018,-.023,.009,-.012,.027][i%5]
 g['centre_mm'][2]=crown-ax*max(.65,rot[2,2])*.82
 g['authored_centre_above_local_front_mm']=g['centre_mm'][2]-front
 g['lower_half_extent']=max(1.20,(g['centre_mm'][2]-front+.16)/(ax*max(.65,rot[2,2])))
 dd=np.array([(sx-281)*F,(162-sy)*F]);g['buried_root_inward_shift_mm']=(-.10*dd).tolist()
 g['a7_whole_gathering_crown_target_mm']=crown;g['a7_author_operation']='Complete uppergrain crown/centre/lowerextent and full exposed lowerbody inward curvature, not addition of tinycaps or visible platform.';changed.append(g['id'])
pitch=.0275;lo=np.array([(250-627)*F,(628-191)*F,0.8]);hi=np.array([(314-627)*F,(628-136)*F,5.6]);axes=[np.arange(lo[j],hi[j]+pitch*.5,pitch)for j in range(3)];X,Y,Z=np.meshgrid(*axes,indexing='ij');front,reverse,frontids,reverseids=interval(X[:,:,0],Y[:,:,0],True);assert np.min(front-reverse)>.15
# Entire hidden root volume is inside the actual native closed vertical
# interval. This is not a full visible supporting dome or collar.
dx=X-C[0];dy=Y-C[1];rootr=np.sqrt((dx/1.52)**2+(dy/1.48)**2);field=np.minimum.reduce([np.broadcast_to((1-rootr)*.40,Z.shape),front[:,:,None]-.05-Z,Z-(reverse[:,:,None]+.09)]).astype('f8')
for g in grains:
 sx,sy=g['source_locator_px'];fz=g['contact_front_Z_mm'];rot=np.array(g['rotation_columns']);lower=g['lower_half_extent'];shape=g['whole_crown_architecture']
 c=np.array(g['centre_mm']);rr=np.array(g['radii_mm']);shift=np.array(g['buried_root_inward_shift_mm']);ext=(np.abs(rot)@(rr*np.array([1.7,1.7,lower])))*1.65+np.r_[abs(shift),0];idx=[np.flatnonzero((ax>=c[j]-ext[j])&(ax<=c[j]+ext[j]))for j,ax in enumerate(axes)];ix=np.ix_(*idx);inside=np.clip((c[2]+.025-Z[ix])/max(.24,c[2]-fz+.20),0,1);inside=inside*inside*(3-2*inside);q=np.stack([X[ix]-c[0]-shift[0]*inside,Y[ix]-c[1]-shift[1]*inside,Z[ix]-c[2]],axis=-1)@rot;uu=q[...,0]/rr[0];vv=q[...,1]/rr[1];ww=q[...,2]/rr[2];uu=(uu-g['bend']*vv*vv)/np.maximum(.6,1+g['egg_asymmetry']*vv);ww=ww+.085*uu*uu-.07*uu*vv+.035*uu-.045*vv
 if shape:
  top=np.clip((ww+.15)/.55,0,1);top=top*top*(3-2*top);a0,b0=shape['offset_uv'];su,sv=shape['width_uv'];typ=shape['type'];amp=shape['amplitude_axial_radii']
  if typ=='offcentre_cup':turn=np.exp(-((uu-a0)/su)**2-((vv-b0)/sv)**2)*(1+.25*uu-.15*vv)
  elif typ=='open_return':turn=np.exp(-((uu-a0)/su)**2-((vv-b0)/sv)**2)*(.35+.65/(1+np.exp(-4*(vv+.1))))
  elif typ=='long_turn':turn=np.exp(-((uu-a0)/su)**2-((vv-b0)/sv)**2)*(.65+.35*uu)
  elif typ=='broad_fold':turn=np.tanh(2.4*(uu+.12))*np.exp(-((vv+.08)/.85)**2)
  else:turn=.72*uu+.32*vv+.2*np.maximum(0,uu+.1)**2
  ww=ww+amp*turn*top
 # Complete broad lowergrain shoulder, continuous axial section, not a
 # separate commoncore/supportmass or surface grain texture. New full body.
 if int(g['id'].split('G')[1])in upper_ids or int(g['id'].split('G')[1])>58:
  qlower=np.clip(-ww/lower,0,1);bulge=1+.95*np.maximum(0,np.sin(np.pi*qlower))**.72
  uu=uu/bulge;vv=vv/bulge
 ww=ww/np.where(ww<0,lower,1);p=g['section_power'];norm=np.where(ww>=0,abs(ww)**g['crown_normal_power'],abs(ww)**2);val=(1-(abs(uu)**p+abs(vv)**p+norm)**(1/p))*min(rr);oldfield=field[ix];k=.015;h=np.clip(.5+.5*(oldfield-val)/k,0,1);field[ix]=val*(1-h)+oldfield*h+k*h*(1-h)
# Actual local reverse is the failure-closed lower bound for the entire
# newly authored root, not a post-export deletion or a constant floor.
# Explicit newly authored NATURAL seedhead receptacle, unlike previous
# buried-only root: source-guided whole changing longitudinal/transverse face.
# This is disclosed new whole head anatomy, not a claim of recoveredhiddenZ.
# It is confined to the seedhead, never supports corolla/freepetals/rim.
from scipy.interpolate import PchipInterpolator
sy=628-Y/F;sx=X/F+627;st=np.array([139.,145.,153.,163.,174.,181.]);cc=PchipInterpolator(st,[282,281,280,281,283,282])(np.clip(sy,139,181));rr=PchipInterpolator(st,[.5,13,22,24,18,4])(np.clip(sy,139,181));hh=PchipInterpolator(st,[3.08,3.22,3.31,3.47,3.39,3.20])(np.clip(sy,139,181));uu=(sx-cc)/rr
head=np.minimum.reduce([(1-uu*uu)*.32,(sy-139)*F,(181-sy)*F,hh-.22*uu*uu-Z,Z-(front[:,:,None]-.12)])
prehead=field.copy();kk=.025;hhblend=np.clip(.5+.5*(field-head)/kk,0,1);field=head*(1-hhblend)+field*hhblend+kk*hhblend*(1-hhblend)
np.savez_compressed(O/'whole-receptacle-construction.npz',pre_receptacle_field=prehead,receptacle_field=head,combined_field=field,origin=lo,pitch=pitch,source_Y_stations=st)
field=np.minimum(field,Z-(reverse[:,:,None]+.09));filled=np.zeros(field.shape,dtype=bool);unguarded=field.copy();sites=np.argwhere(np.abs(field)<5e-6);field=np.where(np.abs(field)<5e-6,np.where(field>=0,5e-6,-5e-6),field)
verts,faces,_,_=marching_cubes(field,0,spacing=(pitch,)*3,allow_degenerate=False);verts=verts.astype('f8')+lo;m=tm.Trimesh(verts,faces,process=False)
if m.volume<0:m.invert()
np.savez_compressed(O/'centre-exact-solid.npz',vertices=m.vertices,faces=m.faces);m.export(O/'FUT-centre-a9.stl');np.savez_compressed(O/'raw-implicit-field.npz',field=field,origin=lo,pitch=pitch);np.savez_compressed(O/'actual-native-interval-grid.npz',X=X[:,:,0],Y=Y[:,:,0],front_Z=front,reverse_Z=reverse,front_native_face_ids=frontids,reverse_native_face_ids=reverseids)
fz,bz=interval(m.vertices[:,0],m.vertices[:,1]);clear=m.vertices[:,2]-bz;assert clear.min()>.065,('actual new root below reverse safety',clear.min());inside=m.vertices[:,2]<fz;np.savez_compressed(O/'actual-native-root-vertex-intervals.npz',centre_vertex_ids=np.arange(len(m.vertices)),front_Z=fz,reverse_Z=bz,reverse_clearance=clear,below_front=inside)
v32=m.vertices.astype('f4').astype('f8');tri=v32[m.faces];area2=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1);numerical={'native_faces':len(m.faces),'native_vertices':len(m.vertices),'native_closed':bool(m.is_watertight),'native_components':len(m.split(only_watertight=False)),'native_zero_area_faces':int((m.area_faces==0).sum()),'native_volume_mm3':float(m.volume),'float32_zero_area_faces':int((area2==0).sum()),'max_float32_vertex_distance_mm':float(np.linalg.norm(v32-m.vertices,axis=1).max()),'scope':'Basic author native/float32 inventory; no deletion/repair/independent export or manufacturing approval.'};(O/'numerical-inventory.json').write_text(json.dumps(numerical,indent=2)+'\n')
meta={'role':'AUTHOR FUT A9 coherent whole upper gathering trial; not source anatomy/depth recovery or selfapproval','source':{'path':str(SOURCE),'sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest()},'body_unchanged':{'path':str(BODY),'sha256':hashlib.sha256(BODY.read_bytes()).hexdigest()},'A6_grains_input':{'path':str(A6),'sha256':hashlib.sha256(A6.read_bytes()).hexdigest()},'grains':grains,'changed_controls':changed,'construction':'A9 adds explicit full source-guided changing natural seedhead receptacle inside seedheadonly, not buried-only root. Visible anatomy new/needsreview; no nocoreclaim. A8 additionally reauthors complete broad axial lowergrain shoulders, not separatecore/pad; same owncrownfaces. Full59 uppergrain bodies reposed with explicit continuous crown-height hierarchy in physicalcoordinates, ownunequalturns/sections retained, lowerhalf shift towardgathering starts in exposedlowerbody ratherthan only belowcorollafront. No new visible core/dome/collar/pad/focusgrains or changedcorolla. Forecontrols unchanged, no finaltriangleequalityclaim. No cavityfill/face/componentdeletion. Rawnew implicitfield and small signpreserving constructionguard archived. This is a newartproposal, notlocalpatchapproved.','numerical_inventory':numerical,'sampling':{'pitch_mm':pitch,'origin_mm':lo.tolist(),'shape':list(field.shape),'filled_enclosed_cells':0,'guard_scalar_epsilon':5e-6,'guard_grid_sites':len(sites),'guard_distance_bound_claimed':False},'root_finite_vertex_min_reverse_clearance_mm':float(clear.min()),'printed':False};(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n');np.savez_compressed(O/'numeric-construction-guard.npz',raw_unguarded_field=unguarded,guard_site_indices=sites,origin=lo,pitch=pitch);shutil.copy2(__file__,O/'generator.py');print(json.dumps(numerical),flush=True)
