"""AUTHOR FLR R14 full own centre/root revision; no selfapproval.
Complete petals retained outside bounded receiving root, full grains not cropped.
"""
from pathlib import Path
import numpy as np,trimesh as tm,shapely,json,hashlib,shutil
from matplotlib.tri import Triangulation
from scipy.interpolate import PchipInterpolator
from skimage.measure import marching_cubes
R=Path('/Users/os/repos/baroque-instax-frames');O=R/'build/botanical-FLR-radial-root-r14-2026-11-23';B=O;B.mkdir(exist_ok=True);F=.0944206008583691
A=R/'quality/author-FLR-broad-interlocking-bodies-a12-2026-11-23/frozen-build';S=R/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png';OP=R/'quality/author-FLR-broad-interlocking-bodies-a12-2026-11-23/frozen-inputs/02-body-centre-operation.json';oldmeta=json.loads((A/'study.json').read_text())
BODY3=R/'build/botanical-FLR-whole-carving-v3-2026-11-23/body-exact-solid.npz';old=np.load(BODY3);ov=old['vertices'];bf=old['faces'];xy=ov[:,:2];cxy=np.array([(1118-627)*F,(628-847)*F]);nx=(xy[:,0]-cxy[0])/3.35;ny=(xy[:,1]-cxy[1])/2.70
# Remove the full original scalar-placeholder hill through a broad smooth
# radial receiving/petal-root pose, never fading at an old centre-mask wall.
# Continuous Gaussian support acts throughout the existing whole corolla;
# explicit artist geometry, no recovered source Z or original-mask approval.
delta=-2.20*np.exp(-(nx*nx+ny*ny));bv=ov.copy();bv[:,2]+=delta;body=tm.Trimesh(bv,bf,process=False);changed=np.any(bv!=ov,1)
inside=np.ones(len(bv),dtype=bool);w=np.exp(-(nx*nx+ny*ny));sourcepoly=shapely.Polygon(json.loads(OP.read_text())['support_polygon_world_mm']);poly=sourcepoly
np.savez_compressed(B/'FLR-body-root-r14-exact.npz',vertices=bv,faces=bf);body.export(B/'FLR-body-root-r14.stl');np.savez_compressed(B/'receiving-root-operation.npz',source_body_vertices=ov,changed_native_vertex_ids=np.flatnonzero(changed),all_native_delta_Z=delta,source_support_world_polygon=np.array(poly.exterior.coords),inside_support=inside,blend=w)
# Actual native front triangle reference, with common original/posed identity.
lo=np.array([(1076-627)*F,(628-883)*F,1.0]);hi=np.array([(1161-627)*F,(628-812)*F,6.5]);cents=body.triangles_center;sel=(body.face_normals[:,2]>1e-6)&(cents[:,0]>lo[0]-.35)&(cents[:,0]<hi[0]+.35)&(cents[:,1]>lo[1]-.35)&(cents[:,1]<hi[1]+.35);frontfaces=bf[sel];finder=Triangulation(bv[:,0],bv[:,1],frontfaces).get_trifinder()
def bodyfront(xs,ys):
 xs=np.asarray(xs);ys=np.asarray(ys);shape=np.broadcast_shapes(xs.shape,ys.shape);xs=np.broadcast_to(xs,shape);ys=np.broadcast_to(ys,shape);q=np.c_[xs.ravel(),ys.ravel()];ids=finder(q[:,0],q[:,1]);assert np.all(ids>=0);t=bv[frontfaces[ids]];a=t[:,0,:2];e=t[:,1,:2]-a;g=t[:,2,:2]-a;qq=q-a;den=e[:,0]*g[:,1]-e[:,1]*g[:,0];u=(qq[:,0]*g[:,1]-qq[:,1]*g[:,0])/den;v=(e[:,0]*qq[:,1]-e[:,1]*qq[:,0])/den;return (t[:,0,2]+u*(t[:,1,2]-t[:,0,2])+v*(t[:,2,2]-t[:,0,2])).reshape(shape)
pitch=.035;axes=[np.arange(lo[j],hi[j]+pitch*.5,pitch) for j in range(3)];X,Y,Z=np.meshgrid(*axes,indexing='ij');front=bodyfront(X[:,:,0],Y[:,:,0]);np.savez_compressed(B/'body-front-reference.npz',new_body_native_face_ids=np.flatnonzero(sel),grid_front_Z=front,grid_origin_XY=lo[:2],pitch=pitch)
dx=X-cxy[0];dy=Y-cxy[1];r=np.sqrt((dx/2.30)**2+(dy/1.72)**2);half=.13*np.sqrt(np.maximum(0,1-r*r));field=np.minimum((1-r)*.30,half-np.abs(Z-(front[:,:,None]-.17))).astype('f4')
# These are own retained FLR bodies, not copied FUR grains. Complete bodies
# receive new poses; selected contact locations are reauthored as whole forms.
changes={1:(1102.0,824.2,1.10,-.04),2:(1110.0,822.4,1.08,-.04),6:(1095.4,826.0,1.05,-.02),27:(1113.0,830.6,.96,-.06),28:(1126.0,827.3,1.02,-.04),35:(1116.2,840.7,1.00,-.10),36:(1126.0,837.7,.94,-.12),58:(1116.3,826.9,.88,-.10),59:(1124.2,834.6,.86,-.16)}
neighbours=[]
def blend_field(ix,val,k=.016):
 old=field[ix];h=np.clip(.5+.5*(old-val)/k,0,1);field[ix]=val*(1-h)+old*h+k*h*(1-h)
for prior in oldmeta['neighbours']:
 g=json.loads(json.dumps(prior));ident=int(g['id'][1:]);c=np.array(g['center_mm']);rr=np.array(g['radii_mm']);rot=np.array(g['rotation_columns']);x,y=g['posed_locator_px'];c[2]-=.62
 if ident in changes:
  x,y,scale,zshift=changes[ident];rr[:2]*=scale;c[:2]=[(x-627)*F,(628-y)*F];c[2]+=zshift
 # Full outer neighbour is reposed closer to its own receiving root. Changes
 # are translations/cants, not clipped roots or a shifted common dome mesh.
 contact=float(bodyfront(np.array([c[0]]),np.array([c[1]]))[0]);c[2]=contact+.29+[.00,-.025,.04,.015,-.035,.025][ident%6];lower=min(float(g['lower_half_extent']),max(.85,(c[2]-contact+.12)/rr[2]));g['lower_half_extent']=lower;g['new_native_contact_Z_mm']=contact;g.update({'posed_locator_px':[x,y],'center_mm':c.tolist(),'radii_mm':rr.tolist(),'author_revision':'Complete own FLR A12 neighbour reposed down.62mm; selected whole contact positions/footprints explicit, no global grain cropping.'});neighbours.append(g)
 ext=(np.abs(rot)@(rr*np.array([1.5,1.5,lower])))*1.7;idx=[np.flatnonzero((ax>=c[j]-ext[j])&(ax<=c[j]+ext[j])) for j,ax in enumerate(axes)];ix=np.ix_(*idx);q=np.stack([X[ix]-c[0],Y[ix]-c[1],Z[ix]-c[2]],-1)@rot;u=q[...,0]/rr[0];v=q[...,1]/rr[1];wn=q[...,2]/rr[2];u=(u-g['bend']*v*v)/np.maximum(.6,1+g['egg_asymmetry']*v);wn=wn+.15*u*u+.08*v*v-.10*u*v+.075*u-.05*v;wn/=np.where(wn<0,lower,1);power=g['section_power'];normal=np.where(wn>=0,abs(wn)**g['crown_normal_power'],abs(wn)**2);val=(1-(abs(u)**power+abs(v)**power+normal)**(1/power))*min(rr);blend_field(ix,val)
# Entire new foreground bodies/contacts, replacing three smooth shield groups.
# Source grouping is approximate and not a literal grain count. Per-form full
# longitudinal width, centre curvature, section face and root all change.
FG=[
('L1',1101.2,854.7,5.7,3.7,-28,4.34,[.34,.44,.39,.31],[-.10,.03,.11,-.02],'sloping_two-shoulder'),
('L2',1108.8,859.4,4.9,3.3,15,4.44,[.28,.40,.42,.27],[.05,-.08,.04,.13],'offcentre_scoop'),
('L3',1103.5,865.4,5.0,2.8,-5,4.24,[.24,.35,.39,.25],[-.05,.07,.03,-.06],'turned_lower_face'),
('M1',1119.0,852.8,4.5,3.3,35,4.42,[.26,.41,.36,.25],[.06,.11,-.06,-.04],'slanted_broad_face'),
('M2',1125.3,858.4,4.9,3.6,-30,4.49,[.28,.38,.44,.25],[-.08,.03,.12,-.03],'offcentre_scoop'),
('M3',1120.9,864.5,3.9,2.9,12,4.29,[.24,.37,.34,.24],[.03,-.05,.10,.04],'unequal_convex_fold'),
('R1',1137.8,856.8,5.3,3.6,-20,4.36,[.25,.43,.36,.24],[.10,-.06,.08,-.02],'turned_upper_shoulder'),
('R2',1142.0,863.0,4.5,3.1,20,4.30,[.23,.36,.41,.24],[-.04,.09,.02,-.06],'sloping_two-shoulder'),
('R3',1135.4,867.4,4.4,2.9,-25,4.17,[.25,.34,.39,.23],[.03,-.08,.08,.04],'turned_lower_face'),
]
foreground=[]
for k,(id,sx,sy,a,b,ang,zmid,widths,zarch,role) in enumerate(FG):
 contact=float(bodyfront(np.array([(sx-627)*F]),np.array([(628-sy)*F]))[0]);c=np.array([(sx-627)*F,(628-sy)*F,contact+.43+[.00,.025,-.025,.04,-.02,.01][k%6]]);theta=np.deg2rad(-ang);rot=np.array([[np.cos(theta),-np.sin(theta),0],[np.sin(theta),np.cos(theta),0],[0,0,1.]])
 aa=a*F*1.13;bb=b*F*1.16;rz=.28+.025*(k%3);lower=min([2.15,2.35,1.95][k%3],max(1.2,(c[2]-contact+.15)/rz));radius0=np.array([.72,1.10,1.0,.68])
 # Four interior longitudinal section stations, implicit endpoints close fully.
 knots=np.array([-1.,-.62,-.20,.30,.66,1.]);widthvals=np.r_[.02,np.array(widths)/max(widths),.02];heightvals=np.array([.02,.80,1.,.93,.73,.02]);centerZ=np.r_[0.,zarch,0.];bend=[-.18,.14,-.12,.22,-.16,.12,-.2,.16,-.1][k]
 wi=PchipInterpolator(knots,widthvals);he=PchipInterpolator(knots,heightvals);cz=PchipInterpolator(knots,centerZ);extent=np.array([aa*1.4,bb*1.7,rz*lower*1.4]);worldext=np.abs(rot)@extent;idx=[np.flatnonzero((ax>=c[j]-worldext[j])&(ax<=c[j]+worldext[j]))for j,ax in enumerate(axes)];ix=np.ix_(*idx);q=np.stack([X[ix]-c[0],Y[ix]-c[1],Z[ix]-c[2]],-1)@rot;u=q[...,0]/aa;uu=np.clip(u,-1,1);v=q[...,1]/bb-bend*(uu*uu-.35);width=np.maximum(wi(uu),.02);height=np.maximum(he(uu),.02);zz=q[...,2]/rz-cz(uu)-.17*uu+.07*uu*uu
 # Own whole upper section architecture changes broad faces and shoulders;
 # no drilled cutter/noise. A selected scoop is an open turned whole surface,
 # not a circular hole or fine detail on the old shield.
 if role=='offcentre_scoop':zz+=.22*np.exp(-.5*((uu-.13)/.43)**2)*np.exp(-.5*((v+.16)/.50)**2)-.09*v
 elif role in ['sloping_two-shoulder','slanted_broad_face']:zz+=.16*uu-.13*v+.08*uu*v
 elif role in ['turned_lower_face','turned_upper_shoulder']:zz+=-.16*uu+.13*v+.10*uu*v
 else:zz+=.10*uu*uu-.13*uu*v+.06*v
 zscaled=zz/np.where(zz<0,lower,1);p=[2.35,2.7,2.2,2.6][k%4];qpow=[2.7,3.1,2.5,2.9][k%4];cross=(abs(v/width)**p+abs(zscaled/height)**qpow)**(1/p);val=np.minimum(1-abs(u),1-cross)*min(aa,bb,rz);blend_field(ix,val,.014)
 foreground.append({'id':'FLR14-'+id,'source_center_px':[sx,sy],'source_half_footprint_px':[a,b],'source_angle_deg':ang,'center_mm':c.tolist(),'radii_mm':[aa,bb,rz],'rotation_columns':rot.tolist(),'longitudinal_stations':knots.tolist(),'full_width_profile':widthvals.tolist(),'full_height_profile':heightvals.tolist(),'whole_center_section_Z_profile':centerZ.tolist(),'side_bend':bend,'lower_whole_body_extent':lower,'whole_upper_face_architecture':role,'section_power':p,'positive_normal_power':qpow,'source_status':'Own new unequal complete foreground body/contact within source group. Approximate ownership/numeric Z/count not recovered.'})
# No whole-grain silhouette clipping, common closure plane, crop or cavity fill.
# Full implicit bodies close at their authored natural ends and union with root.
unguarded=field.copy();epsilon=5e-6;near=abs(field)<epsilon;old_values=field[near].copy();field[near]=np.where(field[near]<0,-epsilon,epsilon);np.savez_compressed(B/'numeric-construction-guard.npz',old_field=unguarded,indices=np.argwhere(near),old_values=old_values,new_values=field[near],epsilon=epsilon)
v,f,_,_=marching_cubes(field,0,spacing=(pitch,)*3,allow_degenerate=False);v=v.astype(np.float64)+lo;m=tm.Trimesh(v,f,process=False)
if m.volume<0:m.invert()
np.savez_compressed(B/'FLR-centre-r14-exact.npz',vertices=m.vertices,faces=m.faces);m.export(B/'FLR-centre-r14.stl');np.savez_compressed(B/'sampled-implicit-field.npz',field=field,origin=lo,pitch=pitch);shutil.copyfile(S,B/'original-full-source.png')
D={'role':'AUTHOR only, no selfapproval','status':'New FLR R14 complete own centre/receivingroot proposal, not approved master','source':{'path':str(S),'sha256':hashlib.sha256(S.read_bytes()).hexdigest(),'numerical_Z':None,'own_observation':'Unequal close granular whole bodies, selected larger foreground group subfaces, small irregular upper interval1118..1124/828..835; no literal count or drilled focus.'},'body_operation':{'input':str(A/'FLR-body-centre-basin-exact.npz'),'input_sha256':hashlib.sha256((A/'FLR-body-centre-basin-exact.npz').read_bytes()).hexdigest(),'same_native_faces_and_allXY':bool(np.array_equal(bf,old['faces']) and np.array_equal(bv[:,:2],ov[:,:2])),'outside_expanded_authored_receiving_root_vertices_bitwise_unchanged':bool(np.array_equal(bv[~inside],ov[~inside])),'outside_vertices':int((~inside).sum()),'changed_vertices':int(changed.sum()),'deltaZ_range_mm':[float(delta.min()),float(delta.max())],'formula':'deltaZ=-(.68+.065nx-.045ny+.04nxny)*quintic(inwarddistance/.80), zero outside old source receiving polygon buffered .65mm as NEW authored root-transition support; all front/reverse/branches move together, no exterior petal cropping, platform, pad or new silhouette','source_support_note':'New .65mm outward support buffer is an inferred receiving-root transition over existing native material, not an approved source boundary, additive pad or manufacturing tolerance. All outer petals beyond it remain exact.', 'limits':'Bounded new root sculpture. Triangle interiors can straddle zero-weight vertices; not a strict continuous polygon clipping or independent preservation verdict.'},'foreground_whole_bodies':foreground,'neighbours':neighbours,'whole_centre_pose':'Complete own FLR A12 neighbors reposed−.62mm with selected own upper contacts; three old smooth shields replaced by9 unequal complete own longitudinal section bodies. No FUR grain geometry/poses imported.','root':'Compact curved shared root XY2.30/1.72, halfheight<=.13 around actualnewbodyfront−.17, intended upperbound−.04. Hidden inferred root, no exposed full centre core.','sampling':{'pitch_mm':pitch,'origin':lo.tolist(),'shape':list(field.shape),'method':'Whole implicit bodies/smooth contacts and buried root, no global closure-plane crop, no cavity filling, no deletion of output components/faces. Float64 before origin.','numeric_guard':'None. Exact Float32 STL inventory separately reported; art not a technical pass.'},'bounds_mm':m.bounds.tolist(),'centre_faces':len(m.faces),'inputs':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [A/'study.json',A/'FLR-body-centre-basin-exact.npz',OP,S,Path(__file__)]},'limits':['New bodyroot and whole centre/contacts require independent source/actual art and geometry review.','No global shortest-wall, calibrated PLA, assembly, support, connected-union, physical or print approval.','No automatic cavity/component suppression or tolerance-based technical waiver.']};(B/'study.json').write_text(json.dumps(D,indent=2)+'\n');shutil.copyfile(__file__,B/'generator.py');print('body changed',changed.sum(),'centre',len(m.vertices),len(m.faces),m.bounds,flush=True)

D['body_operation']={'input':str(BODY3),'input_sha256':hashlib.sha256(BODY3.read_bytes()).hexdigest(),'same_all_XY_and_faces':bool(np.array_equal(bv[:,:2],ov[:,:2])and np.array_equal(bf,old['faces'])),'formula':'All-branch continuous whole-corolla deltaZ=-2.2*exp(-((X-centreX)/3.35)^2-((Y-centreY)/2.70)^2). Repose original body3 full scalar-placeholder hill and adjoining actual petal roots, no closed locator-mask fade, added collar/rim/pad or new silhouette. All depths artist inference.','changed_native_vertices':int(changed.sum()),'delta_range_mm':[float(delta.min()),float(delta.max())],'outside_exact_preservation_claim':False,'source_polygon_role':'Retained old source-centre locator for diagnostic comparison only, NOT the new operation support/boundary.'};D['whole_centre_pose']='All complete own unequal FLR neighbor/foreground bodies are individually posed relative to actual new native receiving front, with finite rounded lower extent towards contact; no whole-grain crop or added visible core. Source-count/hidden Z unknown.';D['sampling']['numeric_guard']='Explicit same-sign abs(field)<5e-6 lift before marching cubes. All old field/sites/values archived, no inherited topology or epsilon-as-distance claim.';D['inputs'][str(BODY3)]=hashlib.sha256(BODY3.read_bytes()).hexdigest();(B/'study.json').write_text(json.dumps(D,indent=2)+'\n')
