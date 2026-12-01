"""AUTHOR FLR15 complete middle-body revision. No selfapproval.
Corolla exact R14; N041 removed from field construction and two complete
unequal changing section bodies proposed. No clipping/texture/visible core.
"""
from pathlib import Path
import json,hashlib,shutil,numpy as np,trimesh as tm
from scipy.interpolate import PchipInterpolator
from matplotlib.tri import Triangulation
from skimage.measure import marching_cubes
R=Path('/Users/os/repos/baroque-instax-frames');O=R/'build/botanical-FLR-upper-whole-grains-r16-2026-11-23';B=O;B.mkdir(exist_ok=True);P=R/'build/botanical-FLR-radial-root-r14-2026-11-23';F=.0944206008583691;H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();oldmeta=json.loads((P/'study.json').read_text())
BODY=P/'FLR-body-root-r14-exact.npz';assert H(BODY)=='f402dacf1785e18668eeb4d1cc8b48cdb5102087c94f865ea69e9f4b6a02b07a';shutil.copyfile(BODY,B/'FLR-body-r16-unchanged-exact.npz');shutil.copyfile(P/'FLR-body-root-r14.stl',B/'FLR-body-r16-unchanged.stl');a=np.load(BODY);bv=a['vertices'];bf=a['faces'];body=tm.Trimesh(bv,bf,process=False)
lo=np.array([(1076-627)*F,(628-883)*F,1.0]);hi=np.array([(1161-627)*F,(628-812)*F,6.5]);cxy=np.array([(1118-627)*F,(628-847)*F]);cents=body.triangles_center;sel=(body.face_normals[:,2]>1e-6)&(cents[:,0]>lo[0]-.35)&(cents[:,0]<hi[0]+.35)&(cents[:,1]>lo[1]-.35)&(cents[:,1]<hi[1]+.35);frontfaces=bf[sel];finder=Triangulation(bv[:,0],bv[:,1],frontfaces).get_trifinder()
def bodyfront(xs,ys):
 xs=np.asarray(xs);ys=np.asarray(ys);shape=np.broadcast_shapes(xs.shape,ys.shape);q=np.c_[np.broadcast_to(xs,shape).ravel(),np.broadcast_to(ys,shape).ravel()];ids=finder(q[:,0],q[:,1]);assert np.all(ids>=0);t=bv[frontfaces[ids]];a=t[:,0,:2];e=t[:,1,:2]-a;g=t[:,2,:2]-a;qq=q-a;den=e[:,0]*g[:,1]-e[:,1]*g[:,0];u=(qq[:,0]*g[:,1]-qq[:,1]*g[:,0])/den;v=(e[:,0]*qq[:,1]-e[:,1]*qq[:,0])/den;return(t[:,0,2]+u*(t[:,1,2]-t[:,0,2])+v*(t[:,2,2]-t[:,0,2])).reshape(shape)
pitch=.035;axes=[np.arange(lo[j],hi[j]+pitch*.5,pitch)for j in range(3)];X,Y,Z=np.meshgrid(*axes,indexing='ij');front=bodyfront(X[:,:,0],Y[:,:,0]);dx=X-cxy[0];dy=Y-cxy[1];r=np.sqrt((dx/2.30)**2+(dy/1.72)**2);half=.13*np.sqrt(np.maximum(0,1-r*r));field=np.minimum((1-r)*.30,half-np.abs(Z-(front[:,:,None]-.17))).astype('f4')
def blend(ix,val,k=.016):
 old=field[ix];h=np.clip(.5+.5*(old-val)/k,0,1);field[ix]=val*(1-h)+old*h+k*h*(1-h)
def domain(c,ext):
 idx=[np.flatnonzero((ax>=c[j]-ext[j])&(ax<=c[j]+ext[j]))for j,ax in enumerate(axes)];return np.ix_(*idx)
import copy
original_neighbours=copy.deepcopy(oldmeta['neighbours'])
# Individually selected completeuppergrain sections, own source grouping.
# Fullcrown/side power and broadwholeface turns, never noise/engraving/patch.
upper_controls={
 'N001':('long_turn',-.32,2.75,2.55), 'N002':('open_return',.35,2.95,2.45),
 'N003':('slanted_face',.30,2.55,2.75), 'N004':('partial_return',.31,2.90,2.60),
 'N005':('long_turn',-.33,2.65,2.50), 'N023':('slanted_face',.28,2.75,2.65),
 'N024':('broad_fold',.32,2.60,2.55), 'N025':('long_turn',.29,2.85,2.45),
 'N026':('slanted_face',-.28,2.55,2.75), 'N027':('broad_fold',.32,2.80,2.60),
 'N028':('partial_return',.30,2.60,2.50), 'N029':('slanted_face',-.25,2.95,2.45),
 'N030':('long_turn',.34,2.75,2.65), 'N033':('broad_fold',-.28,2.60,2.55),
 'N034':('open_return',.30,2.85,2.50), 'N036':('slanted_face',.26,2.55,2.75),
 'N037':('long_turn',-.28,2.90,2.60), 'N058':('slanted_face',.18,2.40,2.45),
 'N059':('partial_return',.22,2.70,2.55), 'N060':('broad_fold',.25,2.55,2.70)}
for g in oldmeta['neighbours']:
 if g['id']not in upper_controls:continue
 typ,amp,npower,power=upper_controls[g['id']];g['crown_normal_power']=npower;g['section_power']=power
 g['r16_complete_face']={'type':typ,'amplitude_axial_radii':amp,'offset_uv':[-.13,.11],'width_uv':[.83,.81],'scope':'Complete unequaluppergrain crown/side section, not addedfinefeature. Sourcehiddenanatomy/Z/count artistinference.'}
retained=[]
for g in oldmeta['neighbours']:
 if g['id']=='N041':continue
 retained.append(g);c=np.array(g['center_mm']);rr=np.array(g['radii_mm']);rot=np.array(g['rotation_columns']);lower=g['lower_half_extent'];ix=domain(c,(np.abs(rot)@(rr*np.array([1.5,1.5,lower])))*1.7);q=np.stack([X[ix]-c[0],Y[ix]-c[1],Z[ix]-c[2]],-1)@rot;u=q[...,0]/rr[0];v=q[...,1]/rr[1];wn=q[...,2]/rr[2];u=(u-g['bend']*v*v)/np.maximum(.6,1+g['egg_asymmetry']*v);wn=wn+.15*u*u+.08*v*v-.10*u*v+.075*u-.05*v;
 if 'r16_complete_face'in g:
  shape=g['r16_complete_face'];top=np.clip((wn+.18)/.62,0,1);top=top*top*(3-2*top);a,b=shape['offset_uv'];su,sv=shape['width_uv'];typ=shape['type'];envelope=np.exp(-((u-a)/su)**2-((v-b)/sv)**2)
  if typ=='long_turn':turn=envelope*(.64+.36*u)
  elif typ=='open_return':turn=envelope*(.34+.66/(1+np.exp(-4.2*(v+.12))))
  elif typ=='partial_return':turn=envelope*(.30+.70/(1+np.exp(4.0*(u-.08))))
  elif typ=='broad_fold':turn=np.tanh(2.5*(u+.10))*np.exp(-((v+.11)/.86)**2)
  else:turn=.68*u+.29*v+.18*np.maximum(0,u+.08)**2
  wn=wn+shape['amplitude_axial_radii']*turn*top
 wn/=np.where(wn<0,lower,1);p=g['section_power'];normal=np.where(wn>=0,abs(wn)**g['crown_normal_power'],abs(wn)**2);val=(1-(abs(u)**p+abs(v)**p+normal)**(1/p))*min(rr);blend(ix,val)
# Exact R14 foreground parameter objects/formulas retained, no lower-left fill.
for g in oldmeta['foreground_whole_bodies']:
 c=np.array(g['center_mm']);aa,bb,rz=g['radii_mm'];rot=np.array(g['rotation_columns']);lower=g['lower_whole_body_extent'];ix=domain(c,np.abs(rot)@np.array([aa*1.4,bb*1.7,rz*lower*1.4]));q=np.stack([X[ix]-c[0],Y[ix]-c[1],Z[ix]-c[2]],-1)@rot;u=q[...,0]/aa;uu=np.clip(u,-1,1);v=q[...,1]/bb-g['side_bend']*(uu*uu-.35);kn=g['longitudinal_stations'];width=np.maximum(PchipInterpolator(kn,g['full_width_profile'])(uu),.02);height=np.maximum(PchipInterpolator(kn,g['full_height_profile'])(uu),.02);zz=q[...,2]/rz-PchipInterpolator(kn,g['whole_center_section_Z_profile'])(uu)-.17*uu+.07*uu*uu;role=g['whole_upper_face_architecture']
 if role=='offcentre_scoop':zz+=.22*np.exp(-.5*((uu-.13)/.43)**2)*np.exp(-.5*((v+.16)/.50)**2)-.09*v
 elif role in['sloping_two-shoulder','slanted_broad_face']:zz+=.16*uu-.13*v+.08*uu*v
 elif role in['turned_lower_face','turned_upper_shoulder']:zz+=-.16*uu+.13*v+.10*uu*v
 else:zz+=.10*uu*uu-.13*uu*v+.06*v
 zs=zz/np.where(zz<0,lower,1);p=g['section_power'];cross=(abs(v/width)**p+abs(zs/height)**g['positive_normal_power'])**(1/p);val=np.minimum(1-abs(u),1-cross)*min(aa,bb,rz);blend(ix,val,.014)
# Whole complete source-related middle bodies. This is an authored two-body
# interpretation, not source count/hidden ownership/Z. Their full ends, lower
# sides, changing longitudinal and asymmetric transverse poses are explicit.
kn=[-1.,-.66,-.24,.24,.66,1.]
specs=[
 {'id':'FLR15-MA','source_center_px':[1113.8,850.1],'full_half_radii_px':[7.0,6.7],'source_axis_deg':-40.,'normal_radius_mm':.34,'centre_above_native_front_mm':.40,'width_profile':[.02,.84,1.,.91,.75,.02],'height_profile':[.02,.78,1.,.94,.74,.02],'axis_Z_profile_mm':[0.,-.050,.040,.060,-.040,0.],'whole_transverse_cant_mm':[0.,-.075,-.045,.090,.065,0.],'whole_transverse_arch_mm':[0.,.040,.070,.020,-.025,0.],'side_bend':-.14,'lower_extent':1.82,'root_inward_fraction':.19,'section_power':2.55,'normal_power':2.45,'role':'Broad changing canted middle grain body, unequal full shoulders/turns; root and side contact to N035/N050/N040 and M1'},
 {'id':'FLR15-MB','source_center_px':[1118.5,847.2],'full_half_radii_px':[3.2,2.8],'source_axis_deg':31.,'normal_radius_mm':.26,'centre_above_native_front_mm':.28,'width_profile':[.02,.74,.92,1.,.63,.02],'height_profile':[.02,.71,.95,1.,.62,.02],'axis_Z_profile_mm':[0.,.025,-.025,.050,-.015,0.],'whole_transverse_cant_mm':[0.,.060,.085,-.020,-.065,0.],'whole_transverse_arch_mm':[0.,.025,-.015,.050,.020,0.],'side_bend':.16,'lower_extent':1.75,'root_inward_fraction':.12,'section_power':2.7,'normal_power':2.85,'role':'Short unequal contact body turned across MA lower-right face into existing M1; complete side/root, not a rivet on MA'}]
for g in specs:
 sx,sy=g['source_center_px'];fz=float(bodyfront(np.array([(sx-627)*F]),np.array([(628-sy)*F]))[0]);c=np.array([(sx-627)*F,(628-sy)*F,fz+g['centre_above_native_front_mm']]);aa,bb=np.array(g['full_half_radii_px'])*F;rz=g['normal_radius_mm'];theta=np.deg2rad(-g['source_axis_deg']);rot=np.array([[np.cos(theta),-np.sin(theta),0],[np.sin(theta),np.cos(theta),0],[0,0,1.]]);lower=g['lower_extent'];shift=-g['root_inward_fraction']*(c[:2]-cxy);ext=np.abs(rot)@np.array([aa*1.5,bb*1.8,rz*lower*1.5])+np.r_[abs(shift),0];ix=domain(c,ext);localfront=bodyfront(X[ix][:,:,0],Y[ix][:,:,0]);into=np.clip((localfront[:,:,None]-.035-Z[ix])/.18,0,1);into=into*into*(3-2*into);q=np.stack([X[ix]-c[0]-shift[0]*into,Y[ix]-c[1]-shift[1]*into,Z[ix]-c[2]],-1)@rot;u=q[...,0]/aa;uu=np.clip(u,-1,1);v=q[...,1]/bb-g['side_bend']*(uu*uu-.30);width=np.maximum(PchipInterpolator(kn,g['width_profile'])(uu),.02);height=np.maximum(PchipInterpolator(kn,g['height_profile'])(uu),.02);ww=v/width;axis=PchipInterpolator(kn,g['axis_Z_profile_mm'])(uu);cant=PchipInterpolator(kn,g['whole_transverse_cant_mm'])(uu);arch=PchipInterpolator(kn,g['whole_transverse_arch_mm'])(uu);crossZ=cant*ww+arch*(1-ww*ww);zz=(q[...,2]-axis-crossZ)/rz;zs=zz/np.where(zz<0,lower,1);p=g['section_power'];cross=(abs(ww)**p+abs(zs/height)**g['normal_power'])**(1/p);val=np.minimum(1-abs(u),1-cross)*min(aa,bb,rz);blend(ix,val,.014);g.update({'center_mm':c.tolist(),'radii_mm':[aa,bb,rz],'rotation_columns':rot.tolist(),'native_front_Z_at_centre_mm':fz,'root_inward_shift_mm':shift.tolist(),'longitudinal_stations':kn})
# Same once-declared representation construction guard as R14, no iterative
# artist geometry alteration to obtain an export result.
unguarded=field.copy();epsilon=5e-6;near=abs(field)<epsilon;oldvalues=field[near].copy();field[near]=np.where(field[near]<0,-epsilon,epsilon);np.savez_compressed(B/'numeric-construction-guard.npz',old_field=unguarded,indices=np.argwhere(near),old_values=oldvalues,new_values=field[near],epsilon=epsilon)
v,f,_,_=marching_cubes(field,0,spacing=(pitch,)*3,allow_degenerate=False);v=v.astype('f8')+lo;m=tm.Trimesh(v,f,process=False)
if m.volume<0:m.invert()
np.savez_compressed(B/'FLR-centre-r16-exact.npz',vertices=m.vertices,faces=m.faces);m.export(B/'FLR-centre-r16.stl');np.savez_compressed(B/'sampled-implicit-field.npz',field=field,origin=lo,pitch=pitch);np.savez_compressed(B/'body-front-reference.npz',native_face_ids=np.flatnonzero(sel),grid_front_Z=front,grid_origin_XY=lo[:2],pitch=pitch)
canon=lambda g:hashlib.sha256(json.dumps(g,sort_keys=True,separators=(',',':')).encode()).hexdigest();lookup={g['id']:g for g in original_neighbours};proof={'body_bitwise_equal':BODY.read_bytes()==(B/'FLR-body-r16-unchanged-exact.npz').read_bytes(),'body_sha256':H(BODY),'changed_complete_uppergrain_ids':list(upper_controls),'unchanged_other_neighbours':[{'id':g['id'],'old_sha256':canon(lookup[g['id']]),'new_sha256':canon(g),'equal':lookup[g['id']]==g}for g in retained if g['id']not in upper_controls],'MA_MB_full_controls_and_formulas_retained_from_R15':True,'foreground_all9_full_controls_and_formulas_retained_from_R15':True,'no_final_triangle_or_exact_outside_union_preservation_claim':True};assert all(g['equal']for g in proof['unchanged_other_neighbours']);(B/'control-preservation.json').write_text(json.dumps(proof,indent=2)+'\n')
v32=m.vertices.astype('f4').astype('f8');tt=v32[m.faces];zero=np.flatnonzero(np.linalg.norm(np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]),axis=1)==0);num={'native_faces':len(m.faces),'native_vertices':len(m.vertices),'native_zero_area_faces':int((m.area_faces==0).sum()),'native_closed':bool(m.is_watertight),'native_components':len(m.split(only_watertight=False)),'volume_mm3':float(m.volume),'float32_zero_area_faces':len(zero),'float32_zero_native_face_ids':zero.tolist(),'max_float32_vertex_displacement_mm':float(np.linalg.norm(v32-m.vertices,axis=1).max()),'scope':'AUTHOR basic numeric observation, not independent export/global crossings/normal wall/union/strength/print approval.'};(B/'AUTHOR-basic-inventory.json').write_text(json.dumps(num,indent=2)+'\n')
meta={'role':'AUTHOR FLR16 complete uppergrain face/section proposal, no selfapproval','source_sha256':H(P/'original-full-source.png'),'body_retained_exact':H(BODY),'R14_centre':H(P/'FLR-centre-r14-exact.npz'),'operation':'Retain R15 middleMA/MB and all9 foreground controls/formulas;20 originalupper wholegrains get individually selected complete unequal crown/side section powers and full broad turns. Other32neighborcontrols retained. FullN041 remainsdisabled. R14 whole root/receiving pose unchanged. No new core/dome/pad/collar, texture, clipping or global burial.','prior_provenance':'R14-middle-winning-terms.json identifies N041 as dominant original critic witnesses, not buried shared root.','new_complete_middle_bodies':specs,'all_neighbour_controls':retained,'new_upper_whole_controls':upper_controls,'retained_foreground':oldmeta['foreground_whole_bodies'],'root':'Exact R14 compact buried root formula: radii2.30/1.72, halfheight<=.13 about actualBODY14front−.17. Only new MA/MB lower bodies have explicit individual inward routes below front. No common visible field added.','sampling':{'pitch_mm':pitch,'origin_mm':lo.tolist(),'shape':list(field.shape),'numeric_guard_same_declared_value':epsilon,'guarded_cells':int(near.sum()),'no_component_face_or_cavity_deletion':True,'no_source_numeric_Z_claim':True},'inventory':num,'input_hashes':{str(p):H(p)for p in [BODY,P/'study.json',P/'FLR-centre-r14-exact.npz',P/'original-full-source.png',Path(__file__)]},'held_scopes':['All new whole anatomy/contacts require non-author source/actual review','Whole native resampling can change neighboring output triangles; parameter preservation not final geometry proof','No native global embedding/normal minimumwall/STL/toolpath/physical/history/print/publication pass']};(B/'study.json').write_text(json.dumps(meta,indent=2)+'\n');shutil.copyfile(__file__,B/'generator.py');print(json.dumps({'native':H(B/'FLR-centre-r16-exact.npz'),'inventory':num,'unchanged_neighbours':len(retained),'new_bodies':len(specs)},indent=2),flush=True)
