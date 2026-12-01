"""Whole-corolla sculptural study: continuous gathered blades, not radial panels.

This is an unapproved master. It does not alter published models or send a print.
"""
import sys,json,hashlib,shutil
import copy
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np,trimesh as tm,manifold3d as md
from scipy.interpolate import PchipInterpolator,splprep,splev
from lxml import etree as E
VERSION=sys.argv[1] if len(sys.argv)>1 else 'v5'
import model_volumetric_botanical as m
from paths import ROOT
import build_catalog as b
from remove_false_bottom_rails import manifold,native
from sculpt_botanical_petals import FLOWERS
from sculpt_organic_frame_revision import outline
OUT=m.OUT;PREVIOUS=ROOT/'build/volumetric-botanical-v4-2026-11-22'
prior=json.loads((PREVIOUS/'candidate.json').read_text())
NUMBER=int(VERSION[1:])
BOUNDARY_AUDIT=ROOT/'quality/historical-flower-boundary-audit-2026-11-22/proposed-flower-boundaries.json'
if NUMBER>=12:
 BOUNDARY_BYTES=BOUNDARY_AUDIT.read_bytes()
 BOUNDARY_SNAPSHOT=OUT/'source-flower-boundaries.json'
 BOUNDARY_SNAPSHOT.write_bytes(BOUNDARY_BYTES)
 FLOWERS=copy.deepcopy(FLOWERS)
 for f,trace in zip(FLOWERS,json.loads(BOUNDARY_BYTES)['flowers']):f['outline']=trace['outline_px']

def annular_sheet(points,skin):
 n,k,_=points.shape
 if NUMBER>=16:
  # Exact same authored mid-surface, closed as a true geometric neighborhood.
  # Normal-offset skins were found to cross in prior otherwise watertight STLs.
  from thicken_carved_surface import distance_skin
  ids=np.arange(n*k).reshape(n,k);nxt=np.roll(ids,-1,axis=0);a=ids[:,:-1].ravel();b=nxt[:,:-1].ravel();c=nxt[:,1:].ravel();d=ids[:,1:].ravel();surface=tm.Trimesh(points.reshape(-1,3),np.vstack([np.c_[a,b,c],np.c_[a,c,d]]),process=False)
  np.savez_compressed(OUT/f'flower-{CURRENT_FLOWER+1}-authored-middle-surface.npz',vertices=surface.vertices,faces=surface.faces)
  mesh,notes=distance_skin(surface,.64,pitch=.065,surface_step=.055)
  if NUMBER>=17:
   # Preserve exact pre-export geometry for the independent audit. Float32
   # absolute-coordinate STL export collapsed several submicron MC slivers in
   # V16, despite a coherent double-precision solid. Numerical simplification
   # is far below field sampling and is not an artistic preservation tolerance.
   np.savez_compressed(OUT/f'flower-{CURRENT_FLOWER+1}-raw-distance-solid.npz',vertices=mesh.vertices,faces=mesh.faces)
   mesh=native(manifold(mesh).simplify(.00001))
   np.savez_compressed(OUT/f'flower-{CURRENT_FLOWER+1}-final-solid.npz',vertices=mesh.vertices,faces=mesh.faces)
   import io
   serialized=mesh.export(file_type='stl');check=tm.load(io.BytesIO(serialized),file_type='stl',process=False);vertices,inverse=np.unique(check.vertices,axis=0,return_inverse=True);check=tm.Trimesh(vertices,inverse[check.faces],process=False)
   notes['numerical_simplification_tolerance_mm']=.00001;notes['exact_float32_stl_roundtrip']={'watertight':bool(check.is_watertight),'volume':bool(check.is_volume),'winding_consistent':bool(check.is_winding_consistent),'zero_area_faces':int(np.count_nonzero(check.area_faces==0))}
   assert check.is_volume and not np.count_nonzero(check.area_faces==0),notes['exact_float32_stl_roundtrip']
  (OUT/f'flower-{CURRENT_FLOWER+1}-closure.json').write_text(json.dumps(notes,indent=2)+'\n');return mesh
 da=np.roll(points,-1,axis=0)-np.roll(points,1,axis=0)
 dr=np.gradient(points,axis=1);normal=np.cross(da,dr)
 normal/=np.maximum(np.linalg.norm(normal,axis=2,keepdims=True),1e-12)
 if np.median(normal[:,:,2])<0:normal=-normal
 flat=points.reshape(-1,3);normal=normal.reshape(-1,3);skin=skin.reshape(-1,1);N=len(flat)
 vertices=[flat+normal*skin/2,flat-normal*skin/2];faces=[]
 a=np.arange(N).reshape(n,k);c=np.roll(a,-1,axis=0)
 aa=a[:,:-1].ravel();bb=c[:,:-1].ravel();cc=c[:,1:].ravel();dd=a[:,1:].ravel()
 faces.extend([np.c_[aa,bb,cc],np.c_[aa,cc,dd],np.c_[aa,cc,bb]+N,np.c_[aa,dd,cc]+N])
 for edge,sign in [(a[:,0],-1),(a[:,-1],1)]:
  tangent=np.roll(flat[edge],-1,axis=0)-np.roll(flat[edge],1,axis=0)
  tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
  outward=np.cross(tangent,normal[edge])*sign
  if np.median(np.sum(outward*(flat[edge]-flat.mean(0)),axis=1))*sign<0:outward=-outward
  rings=[edge]
  for angle in np.linspace(0,np.pi,7)[1:-1]:
   rings.append(np.arange(n)+sum(len(x) for x in vertices))
   vertices.append(flat[edge]+skin[edge]/2*(np.cos(angle)*normal[edge]+np.sin(angle)*outward))
  rings.append(edge+N)
  for x,y in zip(rings[:-1],rings[1:]):
   faces.extend([np.c_[x,np.roll(x,-1),np.roll(y,-1)],np.c_[x,np.roll(y,-1),y]])
 mesh=tm.Trimesh(np.vstack(vertices),np.vstack(faces),process=False);mesh.fix_normals()
 assert mesh.is_volume
 return mesh

def corolla(i):
 global CURRENT_FLOWER
 CURRENT_FLOWER=i
 f=FLOWERS[i];center=np.array(prior['features'][i]['center_mm']);seams=np.r_[f['seams'],f['seams'][0]+2*np.pi]
 sp,_=splprep(np.array(f['outline']).T,s=.15,per=True);trace=np.array(splev(np.linspace(0,1,6000,endpoint=False),sp)).T
 a=np.arctan2(trace[:,1]-f['center'][1],trace[:,0]-f['center'][0]);r=np.linalg.norm(trace-f['center'],axis=1)*m.factor;o=np.argsort(a);a=a[o];r=r[o]
 theta,t=np.meshgrid(np.linspace(seams[0],seams[-1],420,endpoint=False),np.linspace(0,1,110),indexing='ij')
 # Individual shoulders blend at narrow curved gatherings. No radial seam is
 # a cut, a double edge or a straight wall through the flower centre.
 weights=[];heights=[]
 for j,pose in enumerate(m.POSES[i]):
  mid=(seams[j]+seams[j+1])/2;half=(seams[j+1]-seams[j])/2
  delta=np.arctan2(np.sin(theta-mid),np.cos(theta-mid));local=np.clip(delta/half,-1,1)
  width=.34 if i==0 else .30
  def smooth(v):v=np.clip(v,0,1);return v*v*(3-2*v)
  weight=smooth((half+width/2-np.abs(delta))/width)
  z=PchipInterpolator(m.KNOT,pose['z'])(t)
  z+=PchipInterpolator(m.KNOT,pose['left'])(t)*np.maximum(-local,0)**1.5
  z+=PchipInterpolator(m.KNOT,pose['right'])(t)*np.maximum(local,0)**1.5
  weights.append(weight);heights.append(z)
 weights=np.array(weights);weights/=weights.sum(axis=0)
 z=np.sum(weights*np.array(heights),axis=0)
 radius=np.interp(theta%(2*np.pi)+0,np.r_[a-2*np.pi,a,a+2*np.pi],np.tile(r,3))
 if NUMBER>=14:
  # Preserve the ordered complete contour. Sorting radii by polar angle
  # interleaves separate branches at a non-star-shaped curled lip and creates
  # a false radial wedge. Parameterize the whole ordered boundary instead.
  raw_angle=np.unwrap(np.arctan2(trace[:,1]-f['center'][1],trace[:,0]-f['center'][0]))
  angular_steps=np.abs(np.diff(np.r_[raw_angle,raw_angle[0]+2*np.pi]))
  contour_u=raw_angle[0]+2*np.pi*np.r_[0,np.cumsum(angular_steps[:-1])]/sum(angular_steps)
  target_x=np.interp(theta,np.r_[contour_u-2*np.pi,contour_u,contour_u+2*np.pi],np.tile((trace[:,0]-f['center'][0])*m.factor,3))
  target_y=np.interp(theta,np.r_[contour_u-2*np.pi,contour_u,contour_u+2*np.pi],np.tile((trace[:,1]-f['center'][1])*m.factor,3))
  radius=np.hypot(target_x,target_y)
  target_angle=np.arctan2(target_y,target_x)
  boundary_direction_delta=np.arctan2(np.sin(target_angle-theta),np.cos(target_angle-theta))

 # np.interp's domain is sorted across the three whole periods.
 radial=PchipInterpolator(m.KNOT,[0,.22,.58,.90,1,.991])(t)
 rr=1.65+(radius-(.20 if NUMBER>=12 else .36)-1.65)*radial
 for j,seam in enumerate(seams[:-1]):
  curve=seam+(.105 if j%2 else -.075)*np.sin(np.pi*t)-.07*np.sin(2*np.pi*t)
  d=np.arctan2(np.sin(theta-curve),np.cos(theta-curve))*rr
  z-=(.13+.025*(j%3))*np.exp(-(d/(.60+.06*(j%2)))**2)*np.sin(np.pi*t)**2
 # Different blade turns: broad convex shoulders roll into selected thin lips.
 u=np.clip((t-.62)/.38,0,1);outer=np.clip((t-.79)/.15,0,1);outer=outer*outer*(3-2*outer)
 tip=np.clip((t-.94)/.06,0,1);tip=tip*tip*(3-2*tip)
 crest=np.sum(weights*np.array([.35,.20,.26,.31,.22])[:,None,None],axis=0)
 z+=.60*np.sin(np.pi*u)**1.5-crest*outer+.37*tip
 if NUMBER>=12:
  # Returned faces are internal 3D folds, not amputated silhouette notches.
  # These authored turns correspond to the source-located lower blade rolls;
  # hidden anatomy remains a proposed master, not inferred photographic depth.
  roll=np.clip((t-.82)/.18,0,1);roll=roll*roll*(3-2*roll)
  controls=[(1.55,.19,2.05,1.20),(.43,.18,1.00,.60)] if i==0 else [(2.56,.21,1.30,.80),(.64,.22,1.80,.95)]
  for angle,width,return_mm,lift_mm in controls:
   delta=np.arctan2(np.sin(theta-angle),np.cos(theta-angle));weight=np.exp(-(delta/width)**2)
   if NUMBER>=13 and i==1 and angle==.64:
    # One bounded FLR junction study: spread the fold into its shoulder,
    # retain the full convex outer shoulder before the thinner edge returns.
    weight=np.exp(-(delta/.40)**2);q=np.clip((t-.70)/.30,0,1);q=q*q*(3-2*q)
    rr+=.43*weight*np.exp(-((t-.83)/.13)**2)
    rr-=1.25*weight*q;z+=.50*weight*q
   else:rr-=return_mm*weight*roll;z+=lift_mm*weight*roll
 if NUMBER>=15 and i==0:
  # Local left-petal return: shoulder remains full before a broad continuous
  # curled lip. No planar radial wedge is added as an overlap substitute.
  d=np.arctan2(np.sin(theta-2.92),np.cos(theta-2.92));w=np.exp(-(d/.26)**2)
  rr+=w*PchipInterpolator([0,.70,.82,.90,.96,1],[0,0,.40,.20,-.20,-.65])(t)
  z+=w*PchipInterpolator([0,.70,.82,.90,.96,1],[0,0,.12,.48,.77,.72])(t)
 # A few curved compressions end within each blade instead of engraved spokes.
 for j in range(5):
  mid=(seams[j]+seams[j+1])/2;curve=mid+.09*np.sin(np.pi*t+j*.9)
  d=np.arctan2(np.sin(theta-curve),np.cos(theta-curve))*rr
  z-=(.08+.015*(j%3))*np.exp(-(d/(.34+.035*j))**2)*np.sin(np.pi*t)**1.8
 direction=theta if NUMBER<14 else theta+boundary_direction_delta*radial
 points=np.stack([center[0]+rr*np.cos(direction),center[1]-rr*np.sin(direction),z],axis=2)
 skin=.98-.40*np.sin(np.pi*t/2)**1.3+.07*np.sin(theta+1.2)**2*t
 taper=np.clip((t-.72)/.28,0,1);taper=taper*taper*(3-2*taper)
 skin=skin*(1-taper)+(.39+.11*np.sin(theta+.5+i*.6)**2)*taper
 sheet=annular_sheet(points,skin);sheet.export(OUT/f'flower-{i+1}-continuous-corolla.stl')
 return sheet

def seedhead(i):
 center=np.array(prior['features'][i]['center_mm']);zz=5.57 if i==0 else 5.16
 if VERSION not in ['v5','v6','v7','v8','v9']:
  from model_clustered_seedhead import clustered_seedhead
  return clustered_seedhead(i,OUT,method='planar' if VERSION=='v10' else 'spherical')
 if VERSION not in ['v5','v6','v7']:return enlarged_cluster(i,center)
 # Unequal, irregularly nested convex forms; no rows or radial button border.
 rng=np.random.default_rng(20261122+i);points=[]
 for _ in range(4000):
  p=rng.uniform([-2.12,-1.62],[2.12,1.62]);rho=(p[0]/2.12)**2+(p[1]/1.62)**2
  if rho>.82 or any(np.linalg.norm(p-q)<.52 for q in points):continue
  points.append(p)
 parts=[m.ellipsoid([*center,zz],[2.24,1.77,.66],4)]
 for p in points:
  rho=(p[0]/2.24)**2+(p[1]/1.77)**2;r=rng.uniform(.27,.39)
  e=m.ellipsoid([0,0,0],[r,r*rng.uniform(.65,1.1),rng.uniform(.16,.30)],2)
  e.apply_transform(tm.transformations.rotation_matrix(rng.uniform(-1,1),[0,0,1]));e.apply_translation([*(center+p),zz+.66*np.sqrt(1-rho)-.1]);parts.append(e)
 mesh=native(md.Manifold.batch_boolean([manifold(p) for p in parts],md.OpType.Add));mesh.export(OUT/f'flower-{i+1}-seedhead.stl');return mesh

def enlarged_cluster(i,center):
 # Independently traced source envelopes are different: FUL ~7.27x6.42,
 # FLR ~6.33x5.67 mm. They govern primary proportion, not printer tolerances.
 ax,ay=((3.22,2.78) if i==0 else (2.77,2.42)) if VERSION=='v8' else ((3.38,3.06) if i==0 else (3.45,2.74))
 z0,height=(5.74,2.30) if i==0 else (5.12,1.98)
 rng=np.random.default_rng(7722+i);points=[]
 for _ in range(8000):
  p=rng.uniform([-ax,-ay],[ax,ay]);rho=(p[0]/ax)**2+(p[1]/ay)**2
  if rho>.99 or any(np.linalg.norm(p-q)<(.51 if i==0 else .48) for q in points):continue
  points.append(p)
 parts=[m.ellipsoid([*center,z0],[ax*.97,ay*.97,height*.97],4)]
 for j,p in enumerate(points):
  rho=(p[0]/ax)**2+(p[1]/ay)**2
  # Broader irregular scales at the skirt, finer ones at the convex crown.
  rad=rng.uniform(.24,.36)+.14*rho
  e=m.ellipsoid([0,0,0],[rad,rad*rng.uniform(.78,1.23),rng.uniform(.20,.36)],2)
  axis=np.array([p[0]/ax**2,p[1]/ay**2,np.sqrt(max(1-rho,0))/height]);axis/=np.linalg.norm(axis)
  e.apply_transform(tm.geometry.align_vectors([0,0,1],axis));e.apply_translation([*(center+p),z0+height*np.sqrt(max(1-rho,0))-.10]);parts.append(e)
 mesh=native(md.Manifold.batch_boolean([manifold(p) for p in parts],md.OpType.Add));mesh.export(OUT/f'flower-{i+1}-seedhead.stl');return mesh

def stem_join(index=0,sheet=None):
 # Source-observed foreground stem, independently measured in native mesh.
 # Last surviving landmark px154,373 has topZ6.021, not the old leaf-side Z2.7.
 pixel=np.array([[154,373],[166,367],[185,335],[195,304]],float)
 zcontrols=[5.66,6.12,5.24,4.97];w0=.70;h0=.48
 if VERSION not in ['v5','v6']:
  pixel=np.array([[155.875,376.198],[166,370],[185,335],[195,304]],float)
  zcontrols=[5.36,5.95,5.24,4.97];w0=.43;h0=.36
 if index==1:
  pixel=np.array([[1110,945],[1118,929],[1124,905],[1124,875]],float)
  zcontrols=[6.42,6.52,5.36,4.75] if VERSION=='v7' else [6.42,5.55,4.25,4.30];w0=.52;h0=.40
 xy=np.c_[(pixel[:,0]-m.cx)*m.factor,(m.cy-pixel[:,1])*m.factor]
 C=np.c_[xy,zcontrols];t=np.linspace(0,1,110);u=1-t
 path=u[:,None]**3*C[0]+3*(u*u*t)[:,None]*C[1]+3*(u*t*t)[:,None]*C[2]+t[:,None]**3*C[3]
 tangent=np.gradient(path,axis=0);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
 side=np.cross(tangent,[0,0,1]);side/=np.linalg.norm(side,axis=1,keepdims=True);up=np.cross(side,tangent)
 a=np.linspace(0,2*np.pi,70,endpoint=False);width=w0+(1.82-w0)*np.sin(t*np.pi/2)**1.5;height=h0+(.76-h0)*t
 ring=path[:,None,:]+side[:,None,:]*width[:,None,None]*np.cos(a)[None,:,None]+up[:,None,:]*height[:,None,None]*np.sin(a)[None,:,None]
 envelope_shift=np.zeros(len(t))
 if VERSION not in ['v5','v6','v7','v8'] and sheet is not None:
  # The entire root section must turn behind the blade, not breach its front.
  # Ray intersections are against the actual lower petal triangles, not an
  # image-height surrogate. Keep a small finite hidden joining overlap.
  raw=ring.reshape(-1,3);origins=np.c_[raw[:,:2],np.full(len(raw),-10.)]
  hits,ids,_=sheet.ray.intersects_location(origins,np.tile([0,0,1.],(len(raw),1)),multiple_hits=True)
  low=np.full(len(raw),np.inf);np.minimum.at(low,ids,hits[:,2])
  allowance=(low-raw[:,2]+.12).reshape(len(t),len(a))
  envelope_shift=np.minimum(0,np.min(allowance,axis=1))
  # Conservative smoothing may move the root farther underneath, never above
  # the sampled envelope. It does not change any corolla vertex.
  from scipy.ndimage import gaussian_filter1d
  envelope_shift=np.minimum(envelope_shift,gaussian_filter1d(envelope_shift,1.2))
  ring[:,:,2]+=envelope_shift[:,None];path[:,2]+=envelope_shift
 V=ring.reshape(-1,3);faces=[];n=len(a);k=np.arange(n);l=(k+1)%n
 for j in range(len(t)-1):faces.extend([np.c_[j*n+k,j*n+l,(j+1)*n+l],np.c_[j*n+k,(j+1)*n+l,(j+1)*n+k]])
 V=np.vstack([V,path[0],path[-1]]);faces.extend([np.c_[np.full(n,len(V)-2),l,k],np.c_[np.full(n,len(V)-1),(len(t)-1)*n+k,(len(t)-1)*n+l]])
 mesh=tm.Trimesh(V,np.vstack(faces),process=False);mesh.fix_normals();assert mesh.is_volume
 data={'pixel_controls':pixel.tolist(),'world_controls':C.tolist(),'actual_centerline_samples':path.tolist(),'corolla_envelope_shift_mm':envelope_shift.tolist(),'source_z_evidence':'quality/sculptural-target-botanical-2026-11-22/stem-interface','hidden_route_inferred':True,'not_an_approved_anatomical_master':True}
 (OUT/f'flower-{index+1}-root-curve.json').write_text(json.dumps(data,indent=2)+'\n')
 if index==0:(OUT/'root-curve.json').write_text(json.dumps(data,indent=2)+'\n')
 mesh.export(OUT/f'flower-{index+1}-swept-root.stl');return mesh

if '--corollas-only' in sys.argv:
 for i in range(2):
  corolla(i);print('COROLLA BUILT',i+1,flush=True)
 sys.exit(0)

mat,old,back=[b.read_project_mesh(m.SOURCE,i) for i in (1,2,4)];body=manifold(old);rim=tm.load(m.PREV/'reference-rim.stl')
for i in range(2):
 sheet=corolla(i);seed=seedhead(i)
 if i==0:
  if VERSION=='v5':
   rootpath=PREVIOUS/'flower-1-swept-root.stl';shutil.copy2(rootpath,OUT/rootpath.name);root=tm.load(OUT/rootpath.name)
  else:root=stem_join(0,sheet)
 else:
  # Hold this root unchanged while comparing corolla/seed only. Its separate
  # anatomy and fit remain unresolved, never inherited as an approval.
  if VERSION in ['v5','v6']:
   oldflower=tm.load(PREVIOUS/'flower-2-master.stl');oldpetals=[tm.load(PREVIOUS/f'flower-2-petal-{j}.stl') for j in range(1,6)]
   root=native(manifold(oldflower)-md.Manifold.batch_boolean([manifold(p) for p in oldpetals],md.OpType.Add))
  else:root=stem_join(1,sheet)
 flower=native(md.Manifold.batch_boolean([manifold(p) for p in [sheet,seed,root]],md.OpType.Add));flower.export(OUT/f'flower-{i+1}-master.stl')
 poly,_=outline(FLOWERS[i],m.cx,m.cy,m.factor);region=manifold(b.extrude(poly.buffer(.08),.679,16));body=(body-region)+(manifold(rim)^region)+manifold(flower)
body=body-manifold(b.union([b.socket(tuple(p)) for p in m.BASE['socket_positions_mm']]))
new=native(body);new.export(OUT/'front-ornament.stl');mat.export(OUT/'mat.stl');back.export(OUT/'back.stl')
target=OUT/f'Botanical-Garland-Volumetric-{VERSION}.3mf'
with ZipFile(m.SOURCE) as archive:files={n:archive.read(n) for n in archive.namelist() if not n.endswith('.gcode') and 'slice_info' not in n}
files['3D/Objects/object_2.model']=b.write_mesh(new,2);cfg=E.fromstring(files['Metadata/model_settings.config']);cfg.find("object[@id='3']/part[@id='2']/mesh_stat").set('face_count',str(len(new.faces)));cfg.find("plate/metadata[@key='plater_name']").set('value','Botanical Garland · continuous corolla STUDY');files['Metadata/model_settings.config']=E.tostring(cfg,xml_declaration=True,encoding='UTF-8')
with ZipFile(target,'w',ZIP_DEFLATED) as archive:
 for n,value in files.items():archive.writestr(n,value)
rec=dict(prior);rec.update(project=str(target),project_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),previous_candidate=prior['project'],status='Unapproved whole-corolla sculpture experiment; root and mechanical defects remain open',changed_scope=['Both complete corollas and irregular seed clusters'],mat_back_unchanged=True)
if VERSION=='v6':
 rec['previous_candidate']=str(ROOT/'build/volumetric-botanical-v5-2026-11-22/Botanical-Garland-Volumetric-v5.3mf')
 rec['changed_scope']=['Upper-left inferred hidden join anchored to the actual surviving source stem']
 rec['frozen_v5_assets']={}
 for name in ['flower-1-continuous-corolla.stl','flower-2-continuous-corolla.stl','flower-1-seedhead.stl','flower-2-seedhead.stl','flower-2-master.stl']:
  digest=hashlib.sha256((OUT/name).read_bytes()).hexdigest();assert digest==hashlib.sha256((ROOT/'build/volumetric-botanical-v5-2026-11-22'/name).read_bytes()).hexdigest();rec['frozen_v5_assets'][name]=digest
elif VERSION=='v7':
 rec['previous_candidate']=str(ROOT/'build/volumetric-botanical-v6-2026-11-22/Botanical-Garland-Volumetric-v6.3mf')
 rec['changed_scope']=['Refined FUL surviving-stem profile and independent FLR curved blade/stalk join; removed obsolete FLR petal/seed residual']
 rec['frozen_v5_assets']={}
 for name in ['flower-1-continuous-corolla.stl','flower-2-continuous-corolla.stl','flower-1-seedhead.stl','flower-2-seedhead.stl']:
  digest=hashlib.sha256((OUT/name).read_bytes()).hexdigest();assert digest==hashlib.sha256((ROOT/'build/volumetric-botanical-v5-2026-11-22'/name).read_bytes()).hexdigest();rec['frozen_v5_assets'][name]=digest
elif VERSION not in ['v5','v6','v7']:
 previous='v7' if VERSION=='v8' else ('v8' if VERSION=='v9' else ('v9' if VERSION=='v10' else ('v10' if VERSION=='v11' else f'v{NUMBER-1}')))
 rec['previous_candidate']=str(ROOT/f'build/volumetric-botanical-{previous}-2026-11-22/Botanical-Garland-Volumetric-{previous}.3mf')
 rec['changed_scope']=['Different substantial convex irregular clustered flower centres, using source-traced envelopes','FLR root lowered under its blade to remove the V7 exposed strap'] if VERSION=='v8' else (['Centre envelope refinement against corrected source tracing','Both root upper envelopes turn underneath actual petal lower triangles; no corolla changes'] if VERSION=='v9' else ['Individually formed irregular interlocking centre scales and exact source-traced envelope; root/corollas frozen'])
 rec['frozen_v5_assets']={}
 for name in ['flower-1-continuous-corolla.stl','flower-2-continuous-corolla.stl']:
  digest=hashlib.sha256((OUT/name).read_bytes()).hexdigest()
  if NUMBER<12:
   assert digest==hashlib.sha256((ROOT/'build/volumetric-botanical-v5-2026-11-22'/name).read_bytes()).hexdigest();rec['frozen_v5_assets'][name]=digest
 if NUMBER>=12:
  rec.pop('frozen_v5_assets',None);rec['changed_scope']=['Corrected full proposed source flower silhouettes, distinguishing internal rolled folds from free edges','Explicit internal lower/right petal returns; original fringes cleared only inside proposed flower ownership','Root envelopes recomputed under revised actual corollas; centres unchanged from V11']
  rec['source_boundary_audit']={'path':str(BOUNDARY_SNAPSHOT),'upstream_path':str(BOUNDARY_AUDIT),'sha256':hashlib.sha256(BOUNDARY_BYTES).hexdigest(),'status':'Proposed manual source correspondence, no approved cutting tolerance'}
  for i in range(2):
   p,_=outline(FLOWERS[i],m.cx,m.cy,m.factor);rec['features'][i]['outline_mm']=list(p.bounds)
   name=f'flower-{i+1}-seedhead.stl';assert hashlib.sha256((OUT/name).read_bytes()).hexdigest()==hashlib.sha256((ROOT/'build/volumetric-botanical-v11-2026-11-22'/name).read_bytes()).hexdigest()
 if NUMBER==13:
  rec['changed_scope']=['Only FLR lower-right returned junction: broader convex shoulder, tapered internal return; root underside envelope recomputed','Both seedheads and complete FUL master remain exact V12 bytes; legacy body unchanged']
  rec['frozen_v12_assets']={}
  for name in ['flower-1-continuous-corolla.stl','flower-1-swept-root.stl','flower-1-master.stl','flower-1-seedhead.stl','flower-2-seedhead.stl']:
   digest=hashlib.sha256((OUT/name).read_bytes()).hexdigest();assert digest==hashlib.sha256((ROOT/'build/volumetric-botanical-v12-2026-11-22'/name).read_bytes()).hexdigest();rec['frozen_v12_assets'][name]=digest
if NUMBER>=14:rec['changed_scope']=['Ordered full-contour corolla parameterization replaces angle-sorted multi-branch radii; preserves source returns as complete curves, not radial interpolation wedges','Legacy body/centre defects remain; not the new whole master']
rec.pop('frozen_v2_master_sha256',None);rec.pop('frozen_v3_master_sha256',None)
(OUT/'candidate.json').write_text(json.dumps(rec,indent=2)+'\n');print('UNAPPROVED STUDY',target,flush=True)
