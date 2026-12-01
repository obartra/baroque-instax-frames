"""AUTHOR FUT A4 complete own source grain bodies and bounded buried root.
UNAPPROVED. FUR A8 is a computational reference only: no grain locators, sizes,
poses, body target or root dimensions are cloned. Source Z and hidden anatomy
remain author inference. No visible dome/core, raw texture or face deletion.
"""
from pathlib import Path
import json,hashlib,shutil,numpy as np,trimesh as tm,shapely
from matplotlib.tri import Triangulation
from scipy.ndimage import binary_fill_holes
from skimage.measure import marching_cubes
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1];O=R/'build/botanical-FUT-source-grains-a4-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
SOURCE=R/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png'
BODY=R/'build/botanical-FUT-hidden-continuation-v4-2026-11-23/body-exact-solid.npz';MIDDLE=R/'build/botanical-FUT-hidden-continuation-v4-2026-11-23/FUT-authored-middle.npz';HIDDENOP=R/'build/botanical-FUT-hidden-continuation-v4-2026-11-23/hidden-continuation-operation.npz'
# FUT own approximate visible group locators and half-footprints, source px.
# These are not a recovered cell segmentation/count. No FUR/FLR/FUL list used.
RAW=[
(260,168,2.2,4.6,-8,'large_foreground'),(265,171,2.5,3.8,-20,'large_foreground'),(271,168,3.7,4.0,-15,'large_foreground'),(273,175,3.3,3.0,20,'large_foreground'),(279,164,3.0,3.4,-25,'large_foreground'),(279,172,2.7,3.0,20,'large_foreground'),(280,180,2.7,3.2,-10,'large_foreground'),(286,167,2.5,4.4,12,'large_foreground'),(286,176,2.4,3.2,-25,'large_foreground'),(293,168,3.0,3.6,-20,'large_foreground'),(293,176,2.6,3.2,15,'large_foreground'),(300,170,2.4,4.0,10,'large_foreground'),(300,177,2.2,2.9,-20,'large_foreground'),
(260,158,2.4,2.8,-10,'middle_contact'),(264,161,3.0,2.2,10,'middle_contact'),(271,162,2.8,2.4,-25,'middle_contact'),(277,160,2.3,2.5,0,'middle_contact'),(282,158,2.7,2.7,25,'middle_contact'),(289,159,2.8,2.8,-10,'middle_contact'),(296,162,3.2,2.3,25,'middle_contact'),(302,163,2.1,2.7,5,'middle_contact'),(305,159,1.7,2.2,-20,'middle_contact'),(295,156,2.7,2.5,-25,'middle_contact'),(300,155,2.2,2.0,15,'middle_contact'),
(262,151,2.4,2.2,-25,'upper_small'),(267,147,2.1,1.7,15,'upper_small'),(271,144,1.7,1.8,-30,'upper_small'),(276,142,2.1,1.5,20,'upper_small'),(282,143,1.9,1.3,-20,'upper_small'),(287,143,2.1,1.5,10,'upper_small'),(293,145,2.8,1.7,25,'upper_small'),(298,149,2.3,1.7,-15,'upper_small'),(303,153,1.7,1.8,30,'upper_small'),(291,151,2.1,2.1,-20,'upper_small'),(286,153,2.3,2.1,30,'upper_small'),(281,153,2.2,2.2,10,'upper_small'),(275,153,2.4,2.0,-5,'upper_small'),(270,151,2.3,1.7,15,'upper_small'),(269,156,2.5,2.3,-20,'middle_contact'),(274,158,1.6,1.7,20,'middle_contact'),(258,155,1.6,1.7,-10,'upper_small'),(263,146,1.4,1.3,-15,'upper_small'),(277,147,1.5,1.7,30,'upper_small'),(285,148,1.8,1.3,-20,'upper_small'),
(263,177,1.8,2.2,25,'lower_contact'),(269,179,2.2,2.5,-25,'lower_contact'),(288,181,2.0,2.1,10,'lower_contact'),(296,180,1.9,2.0,-25,'lower_contact'),(304,168,1.6,2.3,-15,'side_contact'),(256,163,1.7,2.3,10,'side_contact'),(282,174,1.3,1.8,-15,'middle_contact'),(290,172,1.4,1.6,20,'middle_contact')]
center_px=np.array([281.,162.]);center=np.array([(281-627)*F,(628-162)*F]);pitch=.03
# Bounded CENTRE region only, manually located around own source gathering.
# It is an operation support, not a new physical silhouette/cutting polygon.
operation_outline=np.array([[254,154],[258,146],[268,140],[279,138],[290,140],[301,147],[308,156],[309,166],[304,177],[296,183],[285,186],[273,184],[262,179],[255,170]],float)
operation_poly=shapely.Polygon(np.c_[(operation_outline[:,0]-627)*F,(628-operation_outline[:,1])*F])
FULCONTRACT=R/'build/botanical-FUL-field-body-v38-2026-11-23/projection-contract.json'
ful_edge=np.array(json.loads(FULCONTRACT.read_text())['study_visible_body_projection_px']);ful_poly=shapely.Polygon(np.c_[(ful_edge[:,0]-627)*F,(628-ful_edge[:,1])*F])
d=np.load(MIDDLE);rv=d['vertices'];rf=d['faces'];finder=Triangulation(rv[:,0],rv[:,1],rf).get_trifinder()
def old_front(xs,ys):
 shape=xs.shape;q=np.c_[xs.ravel(),ys.ravel()];ids=finder(q[:,0],q[:,1]);assert np.all(ids>=0),('reference front missing',q[ids<0][:5]);t=rv[rf[ids]];a=t[:,0,:2];e=t[:,1,:2]-a;g=t[:,2,:2]-a;qq=q-a;den=e[:,0]*g[:,1]-e[:,1]*g[:,0];u=(qq[:,0]*g[:,1]-qq[:,1]*g[:,0])/den;w=(e[:,0]*qq[:,1]-e[:,1]*qq[:,0])/den
 return (t[:,0,2]+u*(t[:,1,2]-t[:,0,2])+w*(t[:,2,2]-t[:,0,2])).reshape(shape)
def root_operation(xs,ys):
 shape=xs.shape;xy=np.c_[xs.ravel(),ys.ravel()];points=shapely.points(xy);inside=shapely.covers(operation_poly,points);distance=shapely.distance(points,operation_poly.boundary).reshape(shape);inside=inside.reshape(shape);w=np.where(inside,np.clip(distance/.35,0,1),0.);w=w*w*w*(10-15*w+6*w*w)
 # Preserve the complete existing FUL/FUT continuation and its .45mm outer
 # transition; this is an operation exclusion, never a new cut or growth.
 signed=shapely.distance(points,ful_poly.boundary)*np.where(shapely.covers(ful_poly,points),1.,-1.);safe=np.clip((-signed-.56)/.25,0,1);safe=safe*safe*safe*(10-15*safe+6*safe*safe);w*=safe.reshape(shape)
 dx=(xs-center[0])/2.35;dy=(ys-center[1])/2.05
 # Authored compact unequal curved rooting surface, no source-recovered Z.
 target=3.33-.08*(dx*dx+dy*dy)+.055*dx-.20*dy+.035*dx*dy
 # Reference queries only needed inside actual centre operation support.
 delta=np.zeros(shape);active=w>0
 if np.any(active):delta[active]=w[active]*np.minimum(0,target[active]-old_front(xs[active],ys[active]))
 return delta,w,target

def body_front(xs,ys):return old_front(xs,ys)+root_operation(xs,ys)[0]
d=np.load(BODY);original=d['vertices'];bv=original.copy();delta,weight,target=root_operation(bv[:,0],bv[:,1]);bv[:,2]+=delta;outside=weight==0;assert np.array_equal(bv[outside],original[outside]);assert np.array_equal(bv[:,:2],original[:,:2]);hidden=np.load(HIDDENOP)['native_delta'];touched_hidden=(weight>0)&(abs(hidden)>1e-10)
# This operation must not change the existing hidden-contact deformation.
assert not np.any(touched_hidden),('centre support touched hidden continuation',int(touched_hidden.sum()))
np.savez_compressed(O/'FUT-body-centre-root-exact.npz',vertices=bv,faces=d['faces']);tm.Trimesh(bv,d['faces'],process=False).export(O/'FUT-body-centre-root.stl');np.savez_compressed(O/'body-centre-operation.npz',changed_ids=np.flatnonzero(weight>0),delta_Z=delta[weight>0],blend=weight[weight>0],target_front_Z=target[weight>0],source_operation_outline_px=operation_outline)
bodyop={'role':'AUTHOR NEW BOUNDED FUT CENTRE ROOT, NOT APPROVED','input_body_sha256':hashlib.sha256(BODY.read_bytes()).hexdigest(),'reference_middle_sha256':hashlib.sha256(MIDDLE.read_bytes()).hexdigest(),'source_operation_outline_px':operation_outline.tolist(),'support':'Only inside approximate own source centre envelope; quintic inward distance/.35mm, multiplied by independent exclusion over original FUL visibility plus .56mm (ramping .25mm farther out) to preserve complete V4 hidden continuation/transition. Actual native hidden-delta support reaches .5434159959mm beyond the proposed foreground boundary; .56mm exclusion covers that interpolated support. Operation support only, no new cut or organ silhouette.','target_front_Z_mm':'3.33−.08(nx²+ny²)+.055nx−.20ny+.035nxny, nx,ny from FUT281,162 in2.35/2.05mm units; new artist depth','method':'Exact prior front PL barycentric reference; bounded operation ONLY lowers old scalar centre peaks toward authored inclined root target, never raises a new common seat. Same deltaZ(XY) moves every native branch, faces/XY unchanged. No body triangle deletion.','outside_bitwise_equal':True,'outside_vertices':int(outside.sum()),'operation_support_vertices':int((weight>0).sum()),'changed_vertices':int(np.count_nonzero(delta)), 'exactly_unchanged_vertices':int(np.count_nonzero(delta==0)),'delta_range_mm':[float(delta.min()),float(delta.max())],'changed_hidden_continuation_vertices':int(touched_hidden.sum()),'hidden_continuation_input_sha256':hashlib.sha256(HIDDENOP.read_bytes()).hexdigest(),'limits':'No normal wall/intersection/installed/source-depth approval'};(O/'body-centre-operation.json').write_text(json.dumps(bodyop,indent=2)+'\n')
lo=np.array([(250-627)*F,(628-191)*F,.8]);hi=np.array([(314-627)*F,(628-136)*F,6.2]);axes=[np.arange(lo[j],hi[j]+pitch*.5,pitch)for j in range(3)];X,Y,Z=np.meshgrid(*axes,indexing='ij');basin=body_front(X[:,:,0],Y[:,:,0]);dx=X-center[0];dy=Y-center[1]
# Shared curved buried root is smaller than whole visible centre. Analytic
# intended top lies below the actual new front by .025mm; verify native later.
root_r=np.sqrt((dx/1.64)**2+(dy/1.45)**2);half=.12*np.sqrt(np.maximum(0,1-root_r*root_r));root_field=np.minimum((1-root_r)*.30,half-np.abs(Z-(basin[:,:,None]-.145)));field=root_field.astype('f4');grains=[]
for i,(sx,sy,a,b,ang,role) in enumerate(RAW):
 dd=np.array([(sx-281)*F,(162-sy)*F]);r=np.sqrt((dd[0]/2.5)**2+(dd[1]/2.2)**2);guide=np.sqrt(max(.08,1-r*r))
 # FUT's own raised inclined cluster: upper groups recede, foreground stands
 # larger. This guide sets poses only; no dome primitive is instantiated.
 guide_z=3.16+.022*(sy-140)+.30*guide
 z=guide_z
 if role=='large_foreground':z+=.020
 if role=='upper_small':z-=.070
 lateral=(1.47 if r>.80 or role in ['large_foreground','lower_contact','side_contact'] else 1.76)+[.04,-.02,.07,.00,-.035,.025][i%6]
 rz=(.34+.03*np.sqrt(a*b)) if role=='large_foreground' else(.25+.035*np.sqrt(a*b))
 n=np.array([.34*dd[0]/(2.5**2*guide),.34*dd[1]/(2.2**2*guide),1.]);n/=np.linalg.norm(n);az=np.deg2rad(-ang);u=np.array([np.cos(az),np.sin(az),0.]);u-=n*np.dot(u,n);u/=np.linalg.norm(u);v=np.cross(n,u);rotation=np.stack([u,v,n],axis=1);cant=[-.19,.27,-.31,.12,.24,-.15,.34,-.22,.08][i%9];c,ss=np.cos(cant),np.sin(cant);rotation=rotation@np.array([[1,0,0],[0,c,-ss],[0,ss,c]])
 is_side=role in ['large_foreground','lower_contact','side_contact'] or r>.77
 contact_z=float(body_front(np.array([(sx-627)*F]),np.array([(628-sy)*F]))[0])
 # A4 full bodies sit close to their local petal/root contacts. The .25 guide
 # contribution is an authored whole-cluster pose, not recovered depth.
 z=.75*contact_z+.25*z+.14+[.00,-.035,.025,.055,-.015,.04][i%6]
 # Each complete grain reaches its own actual new petal/root surface; roots
 # turn inward only after entering that body, never as exposed tube supports.
 lower=max(1.25,(z-contact_z+.17)/(rz*max(.65,rotation[2,2])))+[.04,0,.08,.02][i%4]
 g={'id':f'FUT-G{i+1:02d}','source_locator_px':[sx,sy],'approx_half_footprint_px':[a,b],'source_direction_deg':ang,'observed_role':role,'centre_mm':[(sx-627)*F,(628-sy)*F,z],'radii_mm':[a*F*lateral,b*F*lateral,rz],'rotation_columns':rotation.tolist(),'egg_asymmetry':[-.21,.14,.25,-.12,.19,-.24,.08][i%7],'bend':[.17,-.26,.12,.23,-.15,.28][i%6],'section_power':[2.35,2.6,2.2,2.75,2.45][i%5],'crown_normal_power':[3.5,2.9,3.8,3.2,4.0,3.1,3.6][i%7],'lower_extent':lower,'root_role':'whole lower body reaches petal then curves into buried gathering','root_contact_reference_Z_mm':contact_z,'buried_root_xy_turn_mm':(-.30*dd).tolist(),'source_limit':'Approximate visible group locator/half footprint only, not exact cell count/ownership. All Z/axes/cant/section/root are author adaptation.'};grains.append(g)
 pos=np.array(g['centre_mm']);rr=np.array(g['radii_mm']);extent=(np.abs(rotation)@(rr*np.array([1.5,1.5,lower])))*1.5+np.r_[abs(np.array(g['buried_root_xy_turn_mm'])),0.];idx=[np.flatnonzero((ax>=pos[j]-extent[j])&(ax<=pos[j]+extent[j]))for j,ax in enumerate(axes)];ix=np.ix_(*idx);rootturn=np.clip((contact_z-Z[ix])/.23,0,1);rootturn=rootturn*rootturn*(3-2*rootturn);shift=np.array(g['buried_root_xy_turn_mm']);q=np.stack([X[ix]-pos[0]-shift[0]*rootturn,Y[ix]-pos[1]-shift[1]*rootturn,Z[ix]-pos[2]],axis=-1)@rotation;u=q[...,0]/rr[0];vv=q[...,1]/rr[1];w=q[...,2]/rr[2];u=(u-g['bend']*vv*vv)/np.maximum(.6,1+g['egg_asymmetry']*vv);w=w+.09*u*u-.075*u*vv+.045*u-.055*vv;w=w/np.where(w<0,lower,1);power=g['section_power'];norm=np.where(w>=0,abs(w)**g['crown_normal_power'],abs(w)**2);val=(1-(abs(u)**power+abs(vv)**power+norm)**(1/power))*min(rr);old=field[ix];k=.016;blend=np.clip(.5+.5*(old-val)/k,0,1);field[ix]=val*(1-blend)+old*blend+k*blend*(1-blend)
field=np.minimum(field,Z-(basin[:,:,None]-.27));filled=binary_fill_holes(field>0)&(field<=0);field[filled]=pitch*.5
verts,faces,_,_=marching_cubes(field,0,spacing=(pitch,)*3,allow_degenerate=False);verts=verts.astype(np.float64)+lo;m=tm.Trimesh(verts,faces,process=False)
if m.volume<0:m.invert()
np.savez_compressed(O/'FUT-centre-exact.npz',vertices=m.vertices,faces=m.faces);m.export(O/'FUT-centre.stl');np.savez_compressed(O/'raw-implicit-field.npz',field=field,origin=lo,pitch=pitch)
meta={'role':'AUTHOR ONLY, UNAPPROVED; cannot self-approve','scope':'A4 compact contact-relative whole-cluster pose, no upward body operation; full grain rounded lower bodies curl into buried gathering with conservative implicit subgrid bounds. Own FUT complete centre and bounded source-field placeholder/root replacement. FUT4 rest of body and original paired hidden continuation unchanged outside documented envelope; root separately reauthors forwardfan.','source':{'path':str(SOURCE.relative_to(R)),'sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'centre_locators':'Own FUT RAW list,52approxvisiblegroups, not scaled/cloned FUR/FUL/FLR geometry or literal cell count.','source_numeric_Z':None},'author_predecessor':'A1 unselected sparse dots/exposed seat; A2 unselected raised shared body/long basal forms. A3 unselected long exposed lower grain palisade. A4 only lowers old scalar body peaks and reposes complete own grains close to local contacts (.75 contactZ +.25 own guideZ +.14 plus unequal offsets); no inherited keep.','computational_reference_only':'FUR A8 full bent-grain implicit body/root method; all positions/footprints/poses/target/root/group hierarchy below are FUT own.','grains':grains,'visible_primary':'Unequal complete grain bodies only; source own grouping with full artist footprints, on new compact contact-relative poses .75contactZ +.25*(3.16+.022*(sourceY−140)+.30*guide and unequal group offsets)+.14 plus individual offsets, not a transformed old flower centre. Nominal source half-footprints are approximate visible face locators; full hidden footprints/overlaps are authored and must be checked against source, not claimed measurements. Hemisphere guide not instantiated; no visible dome/button/core or luminance/noise field.','buried_root':'Curved compact1.64×1.45mm radii about actual new bodyfront−.145 with<=.12halfheight, analytic intended top bodyfront−.025. Curved closure bodyfront−.27. Author contact/depth, not recovered or wall certificate.','body_operation':'body-centre-operation.json / body-centre-operation.npz','sampling':{'pitch_mm':pitch,'origin_mm':lo.tolist(),'shape':list(field.shape),'enclosed_cells_filled':int(filled.sum()),'method':'.016mm contact smooth union of full bodies plus buried root; inaccessible enclosed negative cells filled as authored interior; marching cubes no degenerate, no face deletion, local vertices converted float64 BEFORE origin','STL_guard_applied':False},'centre_bounds_mm':m.bounds.tolist(),'centre_faces':len(m.faces),'centre_vertices':len(m.vertices),'native_inventory_only':{'closed':bool(m.is_watertight),'components':len(m.split(only_watertight=False)),'volume_mm3':float(m.volume)},'inputs':[{'path':str(p.relative_to(R)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in[BODY,MIDDLE,HIDDENOP,FULCONTRACT,SOURCE,Path(__file__)]],'limits':['No independent art or manufacturing approval','No exact global crossings/normal-wall/union certification','No STL representability/toolpath/physical pass','Approximate grain locators and hidden roots are interpretation, not known source volumes','Whole changed centre and root need actual independent review; body/forwardfan/pairedcontext remain unapproved'],'printed':False};(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n');shutil.copy2(__file__,O/'generator.py')
im=Image.open(SOURCE).convert('RGB').crop((250,136,314,191)).resize((1024,880));dr=ImageDraw.Draw(im)
for g in grains:
 x,y=g['source_locator_px'];x=(x-250)*16;y=(y-136)*16;color='#ffd335'if g['observed_role']=='large_foreground'else'#47d3e3'if g['observed_role']=='upper_small'else'#f09cc4';dr.ellipse((x-2,y-2,x+2,y+2),fill=color);dr.text((x+2,y-10),g['id'].split('G')[1],fill=color)
im.save(O/'FUT-own-source-grain-locators.png');print(json.dumps({'centre_bounds':m.bounds.tolist(),'triangles':len(m.faces),'body_operation':bodyop},indent=2),flush=True)
