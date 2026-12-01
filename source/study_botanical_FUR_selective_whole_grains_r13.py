"""AUTHOR R13 bounded three-crown reauthoring after independent R12 critique. No self approval.
Retains exact R11 corolla; reconstructs full grains from explicit A8 parameters
at R11 pose, with selected new whole crown/side sections and own-source neighbors.
Source numerical Z, count and hidden root are not known.
"""
from pathlib import Path
import json,hashlib,shutil,numpy as np,trimesh as tm
from matplotlib.tri import Triangulation
from scipy.ndimage import binary_fill_holes
from skimage.measure import marching_cubes
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1];O=R/'build/botanical-FUR-selective-whole-grains-r13-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
A8=R/'quality/author-FUR-crowded-whole-grains-a8-2026-11-23/frozen-build/study.json';BODY=R/'build/botanical-FUR-emergence-faces-v11-2026-11-23/body-exact-solid.npz';OLD=R/'build/botanical-FUR-emergence-faces-v11-2026-11-23/centre-exact-solid.npz';SOURCE=R/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png'
shutil.copy2(BODY,O/'body-exact-solid.npz');d=np.load(BODY);body=tm.Trimesh(d['vertices'],d['faces'],process=False)
# Exact native positive-projected-area front triangles only, in bounded centre
# neighborhood. Outer-side smoothing lies outside this lookup neighborhood.
v=d['vertices'];f=d['faces'];t=v[f];cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);C=np.array([(1063-627)*F,(628-270)*F]);keep=(cross[:,2]>1e-12)&(np.linalg.norm(t[:,:,:2]-C,axis=2).min(1)<4.3);ids=np.unique(f[keep]);remap=np.full(len(v),-1);remap[ids]=np.arange(len(ids));rv=v[ids];rf=remap[f[keep]];finder=Triangulation(rv[:,0],rv[:,1],rf).get_trifinder();np.savez_compressed(O/'R11-native-front-reference.npz',vertices=rv,faces=rf,native_vertex_ids=ids,native_face_ids=np.flatnonzero(keep))
def front(xs,ys):
 shape=xs.shape;q=np.c_[xs.ravel(),ys.ravel()];ii=finder(q[:,0],q[:,1]);assert np.all(ii>=0),q[ii<0][:5];tt=rv[rf[ii]];a=tt[:,0,:2];e=tt[:,1,:2]-a;g=tt[:,2,:2]-a;qq=q-a;den=e[:,0]*g[:,1]-e[:,1]*g[:,0];u=(qq[:,0]*g[:,1]-qq[:,1]*g[:,0])/den;w=(e[:,0]*qq[:,1]-e[:,1]*qq[:,0])/den;return(tt[:,0,2]+u*(tt[:,1,2]-tt[:,0,2])+w*(tt[:,2,2]-tt[:,0,2])).reshape(shape)
grains=json.loads(A8.read_text())['grains']
# Selected entire grain architectures; no uniform stamping of every crown.
turns={9:('oblique_open_return',.78,[-.12,.22],[.58,.82]),10:('broad_canted_fold',.30,[0,0],[1,1]),14:('oblique_open_return',.70,[-.15,-.20],[.80,.55]),15:('long_turned_face',.30,[-.28,.08],[.48,.93]),16:('slanted_broad_face',.32,[0,0],[1,1]),24:('long_turned_face',.78,[.18,-.08],[.85,.48]),26:('slanted_broad_face',.24,[0,0],[1,1]),33:('oblique_open_return',.62,[-.20,.12],[.58,.76]),46:('slanted_broad_face',-.28,[0,0],[1,1]),1:('slanted_broad_face',.30,[0,0],[1,1]),3:('broad_canted_fold',.36,[0,0],[1,1]),5:('broad_canted_fold',-.31,[0,0],[1,1]),7:('long_turned_face',.56,[-.24,.08],[.48,.85]),18:('slanted_broad_face',-.29,[0,0],[1,1]),20:('broad_canted_fold',.32,[0,0],[1,1])}
for j,g in enumerate(grains,1):
 g['center_mm'][2]-=.60;g['author_status']='R13 reconstructed full A8 parameter body at R11 rigid pose; selected new whole-section controls below; no inherited centre approval'
 g['selected_crown_architecture']=None
 if j in turns:
  kind,amp,offset,width=turns[j];g['selected_crown_architecture']={'type':kind,'amplitude_in_axial_radii':amp,'offcentre_uv':offset,'width_uv':width,'status':'Whole crown/descending shoulder shape, new authored depth; not literal pore or source measured section'}
  if kind in ['slanted_broad_face','broad_canted_fold']:g['crown_normal_power']=3.8;g['section_power']=2.55
 # Crowd source upper neighbors; preserve foreground footprints and root poses.
 if 9<=j<=16 or j in [24,25,36,37,38,39,40,41,45,46,47,48]:
  g['radii_mm'][0]*=1.10;g['radii_mm'][1]*=1.08
  g['whole_upper_footprint_author_gain']=[1.10,1.08]
 # The right hand of the irregular focus, not a hole cut in a common mound.
 if j==46:
  g['source_locator_px']=[1066.0,261.2];g['center_mm'][0]=(1066-627)*F;g['center_mm'][1]=(628-261.2)*F;g['radii_mm'][0]*=.88
 if j==40:
  g['source_locator_px']=[1057.6,263.6];g['center_mm'][0]=(1057.6-627)*F;g['center_mm'][1]=(628-263.6)*F
# Small complete neighboring bodies from own raw source interpretation. These
# are approximate contact/shoulder locators, not a certified extra grain count.
new=[(1055.7,253.4,1.0,1.2,-16,.02),(1061.4,253.7,1.0,.85,25,-.04),(1067.7,255.8,.9,1.1,-20,.04),(1073.0,259.8,.95,1.25,18,-.02),(1069.5,264.6,1.1,.85,-25,-.03),(1055.0,264.0,.75,1.0,20,-.04)]
for j,(sx,sy,a,b,ang,dz) in enumerate(new,49):
 dd=np.array([(sx-1063)*F,(270-sy)*F]);r=np.sqrt((dd[0]/2.04)**2+(dd[1]/2.02)**2);guide=np.sqrt(max(.04,1-r*r));z=3.75+.54*guide-.60+dz;az=np.deg2rad(-ang);n=np.array([.54*dd[0]/(2.04**2*guide),.54*dd[1]/(2.02**2*guide),1.]);n/=np.linalg.norm(n);u=np.array([np.cos(az),np.sin(az),0]);u-=n*(u@n);u/=np.linalg.norm(u);rot=np.stack([u,np.cross(n,u),n],axis=1)
 grains.append({'id':f'FUR-G{j:02d}','source_locator_px':[sx,sy],'half_footprint_px':[a,b],'source_direction_deg':ang,'center_mm':[(sx-627)*F,(628-sy)*F,z],'radii_mm':[a*F*1.65,b*F*1.75,.20+.015*(j%3)],'rotation_columns':rot.tolist(),'egg_asymmetry':.16 if j%2 else-.15,'bend':.18 if j%2 else-.12,'section_power':2.35,'lower_half_extent':2.1,'crown_normal_power':3.3,'selected_crown_architecture':{'type':'slanted_broad_face','amplitude_in_axial_radii':.20 if j%2 else-.22,'offcentre_uv':[0,0],'width_uv':[1,1],'status':'Own source small contact shoulder interpretation; full authored body/depth'},'observed_role':'own_source_small_upper_contact','author_status':'New complete neighbor, not literal recovered count'})
pitch=.0275;lo=np.array([(1039-627)*F,(628-297)*F,1.75]);hi=np.array([(1092-627)*F,(628-242)*F,5.15]);axes=[np.arange(lo[j],hi[j]+pitch*.5,pitch)for j in range(3)];X,Y,Z=np.meshgrid(*axes,indexing='ij');basin=front(X[:,:,0],Y[:,:,0]);dx=X-C[0];dy=Y-C[1]
root_r=np.sqrt((dx/1.26)**2+(dy/1.33)**2);half=.13*np.sqrt(np.maximum(0,1-root_r*root_r));field=np.minimum((1-root_r)*.30,half-np.abs(Z-(basin[:,:,None]-.15))).astype('f4')
for g in grains:
 c=np.array(g['center_mm']);rr=np.array(g['radii_mm']);rot=np.array(g['rotation_columns']);lower=g['lower_half_extent'];extent=(np.abs(rot)@(rr*np.array([1.7,1.7,max(lower,2.2)])))*1.7;idx=[np.flatnonzero((ax>=c[j]-extent[j])&(ax<=c[j]+extent[j]))for j,ax in enumerate(axes)];ix=np.ix_(*idx);q=np.stack([X[ix]-c[0],Y[ix]-c[1],Z[ix]-c[2]],axis=-1)@rot;u=q[...,0]/rr[0];vv=q[...,1]/rr[1];w=q[...,2]/rr[2];u=(u-g['bend']*vv*vv)/np.maximum(.6,1+g['egg_asymmetry']*vv);w=w+.10*u*u-.065*u*vv+.06*u-.04*vv
 selected=g['selected_crown_architecture']
 if selected:
  typ=selected['type'];amp=selected['amplitude_in_axial_radii'];uu,vv0=selected['offcentre_uv'];su,sv=selected['width_uv'];top=np.clip((w+.15)/.55,0,1);top=top*top*(3-2*top)
  if typ=='canted_cup_face':shape=np.exp(-((u-uu)/su)**2-((vv-vv0)/sv)**2)*(1+.30*u-.20*vv)
  elif typ=='oblique_open_return':shape=np.exp(-((u-uu)/su)**2-((vv-vv0)/sv)**2)*(.40+.60/(1+np.exp(-4*(vv+.05))))
  elif typ=='long_turned_face':shape=np.exp(-((u-uu)/su)**2-((vv-vv0)/sv)**2)*(.65+.35*u)
  elif typ=='broad_canted_fold':shape=np.tanh(2.5*(u+.12))*np.exp(-((vv+.08)/.85)**2)
  else:shape=.75*u+.35*vv+.25*np.maximum(0,u+.1)**2
  w=w+amp*shape*top
 w=w/np.where(w<0,lower,1);p=g['section_power'];normal=np.where(w>=0,abs(w)**g['crown_normal_power'],abs(w)**2);val=(1-(abs(u)**p+abs(vv)**p+normal)**(1/p))*min(rr);old=field[ix];k=.018;h=np.clip(.5+.5*(old-val)/k,0,1);field[ix]=val*(1-h)+old*h+k*h*(1-h)
field=np.minimum(field,Z-(basin[:,:,None]-.29));filled=binary_fill_holes(field>0)&(field<=0);field[filled]=pitch*.5
unguarded=field.copy();epsilon=5e-6;near=np.abs(field)<epsilon;original_values=field[near].copy();field[near]=np.where(field[near]<0,-epsilon,epsilon)
np.savez_compressed(O/'numeric-construction-guard.npz',indices=np.argwhere(near),old_values=original_values,new_values=field[near],epsilon=epsilon,unguarded_field=unguarded)
vv,ff,_,_=marching_cubes(field,0,spacing=(pitch,)*3,allow_degenerate=False);vv=vv.astype('f8')+lo;m=tm.Trimesh(vv,ff,process=False)
if m.volume<0:m.invert()
np.savez_compressed(O/'centre-exact-solid.npz',vertices=m.vertices,faces=m.faces);m.export(O/'FUR-centre-r13.stl');np.savez_compressed(O/'raw-implicit-field.npz',field=field,origin=lo,pitch=pitch);shutil.copy2(__file__,O/'generator.py')
# Basic numerical float32 inventory only, no repair/deletion or export pass.
v32=m.vertices.astype('f4').astype('f8');tt=v32[m.faces];area2=np.linalg.norm(np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]),axis=1);dup=np.any(np.all(tt[:,0]==tt[:,1],axis=1)|np.all(tt[:,1]==tt[:,2],axis=1)|np.all(tt[:,2]==tt[:,0],axis=1));numerical={'float32_zero_area_faces':int(np.count_nonzero(area2==0)),'float32_repeated_vertex_face_present':bool(dup),'minimum_float32_doubled_area_mm2':float(area2.min()),'max_vertex_float32_distance_mm':float(np.linalg.norm(v32-m.vertices,axis=1).max()),'native_zero_area_faces':int(np.count_nonzero(m.area_faces==0)),'native_closed':bool(m.is_watertight),'native_components':len(m.split(only_watertight=False)),'native_volume_mm3':float(m.volume),'note':'Basic serialization inventory, not independent manufacturing/export approval. No face/component deletion/repair.'};(O/'numerical-STL-inventory.json').write_text(json.dumps(numerical,indent=2)+'\n')
meta={'role':'AUTHOR R13 no selfapproval','source':{'path':str(SOURCE),'sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'numeric_Z':None,'observation':'Unequal cupped/turned upper faces and small close contacts surround irregular dark focus about1062–1066,y261–264. Foreground has unequal changing broad articulations. Not every grain a drilled cup; count/hidden ownership unknown.'},'body_unchanged':{'path':str(BODY),'sha256':hashlib.sha256(BODY.read_bytes()).hexdigest(),'frozen_copy_bitwise_equal':(O/'body-exact-solid.npz').read_bytes()==BODY.read_bytes()},'inputs':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in[A8,BODY,OLD,SOURCE,Path(__file__)]],'grains':grains,'new_geometry':'Selected15 complete original grains acquire new broad asymmetrical crown/side section architecture, selected upper whole footprints enlarged;6 own-source small complete neighbors. Full A8 parameters retained otherwise at R11 rigid−.6mm pose. No source texture/noise/visible common core/dome or uniform holes. No drilling subtraction: selected full implicit upper section is reauthored, lower body retained. New hidden root follows exact native R11 front below .02mm intended top; no corolla modification. All depths/control amplitudes author inference.','sampling':{'pitch_mm':pitch,'origin_mm':lo.tolist(),'shape':list(field.shape),'filled_enclosed_cells':int(filled.sum()),'method':'Full implicit bodies, .018mm contact smoothmax, compact buried curved root, closure exactnativefront−.29mm; original negative enclosed cells filled; float64 BEFORE origin addition; no face deletion'},'triangles':len(m.faces),'bounds_mm':m.bounds.tolist(),'numerical_inventory':numerical,'limits':['No selfapproval/independent art verdict','New actual full grains, groups, contacts/roots and wholeflower require independent assessment','No closed-body union/normal wall/global intersection/toolpath/physical/print or publication approval','R11 body byte-retained, no inherited whole art approval for new centre relationship']};(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n')
im=Image.open(SOURCE).convert('RGB').crop((1038,244,1091,297)).resize((1060,1060));dr=ImageDraw.Draw(im)
for g in grains:
 x,y=g['source_locator_px'];x=(x-1038)*20;y=(y-244)*20;color='#ffd32f'if g['selected_crown_architecture']else'#79d9e4';dr.ellipse((x-3,y-3,x+3,y+3),fill=color);dr.text((x+3,y-12),g['id'].split('G')[1],fill=color)
im.save(O/'source-own-grain-controls.png');print(json.dumps({'triangles':len(m.faces),'bounds':m.bounds.tolist(),'numerical':numerical},indent=2),flush=True)

# Explicit new revision provenance; parent geometry remains frozen.
meta=json.loads((O/'study.json').read_text());meta['r13_specific_changes']={'parent':'quality/author-FUR-selective-whole-grains-r12-2026-11-23','independent_rejection':'quality/sculptural-target-botanical-2026-11-22/FUR-r12-centre-2026-11-23/REPORT.md','three_full_grains':{'G10':'broad canted unequal face instead of full exposed cup','G15':'offcentre elongated shallow partial return, not full eyelet','G46':'slanted broad shoulder toward irregular focus instead of exposed cup'},'all_other_author_controls':'Same explicit whole R12 controls; full field reconstructed, not a topology preservation assertion','numeric_guard':'Before MC lift abs(field)<5e-6 to same sign epsilon, zeros positive; all sites/raw old field archived. New construction only, not an engineering/visual tolerance/pass.'};(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n')
