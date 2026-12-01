"""Experimental individual petal volumes. No printer/publication operation.

This is an unapproved sculptural candidate, not a calibrated print profile.
Each petal has an explicit meridian, two different folded sides, and a returned
edge. No source image luminance or scalar height maximum defines these petals.
"""
import json,hashlib,sys
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np,shapely,trimesh as tm
from scipy.interpolate import PchipInterpolator,splprep,splev
from lxml import etree as E
from paths import ROOT
import build_catalog as b
from remove_false_bottom_rails import manifold,native
from build_floral_rococo import drawing,choose_geometry,aperture_for
from sculpt_botanical_petals import FLOWERS
from sculpt_organic_frame_revision import outline

VERSION=sys.argv[1] if len(sys.argv)>1 else 'v1'
OUT=ROOT/f'build/volumetric-botanical-{VERSION}-2026-11-22';OUT.mkdir(parents=True,exist_ok=True)
PREV=ROOT/'build/continuous-rim-2026-11-22/botanical-garland'
BASE=json.loads((PREV/'checks.json').read_text());D=json.loads((ROOT/'source/designs-current.json').read_text())[4]
SOURCE=Path(BASE['project']);SHA=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
rgb,gold,solid,pix,cx,cy,f0=drawing(D);factor=choose_geometry(D,pix,f0,aperture_for(D))[5]

# Explicit radial meridians at root / throat / bowl / shoulder / crest / return.
# Left and right folds also have independent control heights. The lower bloom
# is pitched and has a different mouth and returning-edge organisation.
POSES=[
 [dict(z=[5.65,5.25,5.65,7.05,8.80,8.32],left=[0,.05,.35,.60,.42,.15],right=[0,.12,.10,.28,.68,.42],bend=[0,-.035,-.085,-.05,.015,.02]),
  dict(z=[5.55,5.05,5.12,5.95,7.50,7.04],left=[0,.15,.48,.45,.25,.05],right=[0,-.08,-.12,.12,.55,.40],bend=[0,.04,.075,.025,-.02,-.025]),
  dict(z=[5.50,5.02,5.16,5.68,6.80,6.45],left=[0,-.05,.18,.60,.75,.36],right=[0,.05,-.12,-.20,.08,.20],bend=[0,-.035,-.10,-.10,-.015,0]),
  dict(z=[5.58,5.05,5.55,6.85,7.72,7.15],left=[0,.10,.40,.80,.65,.28],right=[0,-.06,.05,.12,.40,.25],bend=[0,.025,.06,.085,.025,0]),
  dict(z=[5.62,5.40,6.02,7.85,9.00,8.50],left=[0,.06,.15,.30,.20,.06],right=[0,.12,.55,.90,.60,.22],bend=[0,-.03,-.055,-.035,0,.01])],
 [dict(z=[5.28,5.02,5.40,6.70,7.65,7.18],left=[0,.10,.15,.50,.65,.25],right=[0,-.08,.15,.35,.28,.08],bend=[0,.03,.07,.04,0,0]),
  dict(z=[5.22,4.88,5.02,5.70,6.72,6.25],left=[0,.06,.40,.65,.50,.22],right=[0,-.06,-.10,.05,.20,.12],bend=[0,-.02,-.07,-.04,0,.01]),
  dict(z=[5.20,4.80,4.95,5.85,6.95,6.38],left=[0,-.06,.04,.18,.28,.12],right=[0,.10,.42,.65,.50,.20],bend=[0,.035,.06,.025,-.02,-.02]),
  dict(z=[5.26,4.95,5.60,6.88,7.55,6.92],left=[0,.08,.34,.40,.18,.05],right=[0,-.05,.12,.45,.65,.30],bend=[0,-.035,-.08,-.03,.01,0]),
  dict(z=[5.30,5.12,5.62,6.55,7.35,6.98],left=[0,.10,.40,.65,.40,.20],right=[0,.05,-.05,.08,.32,.16],bend=[0,.02,.07,.08,.025,0])]
]
KNOT=np.array([0,.18,.48,.76,.94,1.])

def ellipsoid(center,radii,subdivisions=3):
 m=tm.creation.icosphere(subdivisions=subdivisions);m.apply_scale(radii);m.apply_translation(center);return m

def rounded_sheet(points,thickness=.82):
 # Normal offsets and a semicircular border form a real closed thin volume.
 # The returning meridian permits multiple Z values at the same XY location.
 ns,nt,_=points.shape
 ds=np.gradient(points,axis=0);dt=np.gradient(points,axis=1)
 normals=np.cross(ds,dt);normals/=np.maximum(np.linalg.norm(normals,axis=2,keepdims=True),1e-10)
 if normals[ns//2,nt//2,2]<0:normals=-normals
 thickness=np.broadcast_to(thickness,(ns,nt)).reshape(-1,1)
 flat=points.reshape(-1,3);n=normals.reshape(-1,3);N=len(flat);v=[flat+n*thickness/2,flat-n*thickness/2]
 ids=np.arange(N).reshape(ns,nt);a,c,e,f=[x.ravel() for x in [ids[:-1,:-1],ids[1:,:-1],ids[1:,1:],ids[:-1,1:]]]
 faces=[np.c_[a,c,e],np.c_[a,e,f],np.c_[a,e,c]+N,np.c_[a,f,e]+N]
 border=np.r_[ids[0],ids[1:,-1],ids[-1,-2::-1],ids[-2:0:-1,0]];P=len(border)
 tangent=np.roll(flat[border],-1,axis=0)-np.roll(flat[border],1,axis=0);tangent/=np.maximum(np.linalg.norm(tangent,axis=1,keepdims=True),1e-10)
 outward=np.cross(tangent,n[border]);outward/=np.maximum(np.linalg.norm(outward,axis=1,keepdims=True),1e-10)
 center=flat.mean(0)
 if np.median(np.einsum('ij,ij->i',outward,flat[border]-center))<0:outward=-outward
 rings=[border]
 for j,angle in enumerate(np.linspace(0,np.pi,7)[1:-1]):
  rings.append(np.arange(P)+2*N+j*P);v.append(flat[border]+thickness[border]/2*(np.cos(angle)*n[border]+np.sin(angle)*outward))
 rings.append(border+N)
 for x,y in zip(rings[:-1],rings[1:]):
  xp=np.roll(x,-1);yp=np.roll(y,-1);faces.extend([np.c_[x,xp,yp],np.c_[x,yp,y]])
 m=tm.Trimesh(np.vstack(v),np.vstack(faces),process=False);m.fix_normals();assert m.is_watertight and m.is_volume
 return m

def flower_volume(index):
 f=FLOWERS[index];poly,_=outline(f,cx,cy,factor);center=np.array([(f['center'][0]-cx)*factor,(cy-f['center'][1])*factor])
 pts=np.array(f['outline'],float);sp,_=splprep(pts.T,s=.15,per=True);trace=np.array(splev(np.linspace(0,1,6000,endpoint=False),sp)).T
 th=np.arctan2(trace[:,1]-f['center'][1],trace[:,0]-f['center'][0]);rr=np.linalg.norm(trace-f['center'],axis=1)*factor;order=np.argsort(th);th=th[order];rr=rr[order]
 def radius(a):return np.interp(a,np.r_[th[-1]-2*np.pi,th,th[0]+2*np.pi],np.r_[rr[-1],rr,rr[0]])
 seams=np.array(f['seams']);edges=np.r_[seams,seams[0]+2*np.pi];parts=[]
 for k,pose in enumerate(POSES[index]):
  ss,tt=np.meshgrid(np.linspace(-1,1,55),np.linspace(0,1,95),indexing='ij')
  middle=(edges[k]+edges[k+1])/2;half=(edges[k+1]-edges[k])/2
  bend=PchipInterpolator(KNOT,pose['bend'])(tt)
  # The outer silhouette remains the traced flower. A small shared proximal
  # overlap gives continuity under the centre, with separate distal petal lips.
  if VERSION=='v1':width=.42+.58*np.sin(np.pi*np.minimum(tt/.7,1)/2)
  else:width=1.02+.075*np.sin(np.pi*tt)**2
  angular=middle+half*ss*width + bend*np.sin(np.pi*(ss+1)/2)*(1 if VERSION=='v1' else 1.8)
  R=radius(angular)-.43
  radial=PchipInterpolator(KNOT,[0,.22,.58,.86,1,.965])(tt)
  r=1.7+(R-1.7)*radial
  z=PchipInterpolator(KNOT,pose['z'])(tt)
  left=PchipInterpolator(KNOT,pose['left'])(tt);right=PchipInterpolator(KNOT,pose['right'])(tt)
  z+=left*np.maximum(-ss,0)**1.5+right*np.maximum(ss,0)**1.5
  # A pair of differently curved primary grooves ends inside the petal; this
  # is geometric folding, without noise used to disguise weak primary form.
  fold1=.20+.15*np.sin(np.pi*tt);fold2=-.43+.10*np.sin(1.5*np.pi*tt)
  z-=.18*np.exp(-((ss-fold1)/.12)**2)*np.sin(np.pi*tt)**2
  z-=.10*np.exp(-((ss-fold2)/.10)**2)*np.sin(np.pi*tt)**2
  if VERSION!='v1':
   # Locally designed petal hierarchy: a broad front blade covers the lower
   # part of each receding side, rather than five clockwise pinwheel seams.
   order=[-.12,.14,.34,.08,-.08] if index==0 else [-.08,.08,.27,.12,-.12]
   z+=order[k]*np.sin(np.pi*tt)**.65
   # Folds change direction and spacing with the individual blade pose.
   for fold,depth,bend0 in [(-.64,.07,(-1)**k*.22),(.06,.085,.15-.06*k),(.63,.055,-.22+.04*k)]:
    line=fold+bend0*np.sin(np.pi*tt)+.08*np.sin(2*np.pi*tt+k*.6)
    z-=depth*np.exp(-((ss-line)/(.055+.012*(k%3)))**2)*np.sin(np.pi*tt)**1.7
  points=np.stack([center[0]+r*np.cos(angular),center[1]-r*np.sin(angular),z],axis=2)
  thickness=(.82 if index==0 else .78) if VERSION=='v1' else 1.05-.43*np.sin(np.pi*tt/2)**1.4+.08*(k%2)*tt
  m=rounded_sheet(points,thickness);m.export(OUT/f'flower-{index+1}-petal-{k+1}.stl');parts.append(m)
 # A tapered natural calyx joins the petal roots to a real existing stem,
 # rather than supporting every petal with a silhouette-shaped column.
 z0=5.30 if index==0 else 4.95
 parts.append(ellipsoid([*center,z0-.25],[3.35,3.0,1.1]) if VERSION=='v1' else ellipsoid([*center,z0-.90],[3.0,2.7,.95]))
 stem_px=np.array([173,380] if index==0 else [1155,907]);stem=np.array([(stem_px[0]-cx)*factor,(cy-stem_px[1])*factor])
 p0=np.r_[stem,2.70];p1=np.r_[center,z0-.65]
 for t in np.linspace(0,1,18):
  xyz=p0*(1-t)+p1*t;xyz[2]+=.40*np.sin(np.pi*t)
  rad=1.25+.60*t;parts.append(ellipsoid(xyz,[rad,rad,rad*.8],2))
 # Reuse only the existing concept-derived seed head, not the old petal field.
 old=b.read_project_mesh(SOURCE,2);seedpoly=shapely.Point(center).buffer(2.45,quad_segs=48)
 seed=manifold(old)^manifold(b.extrude(seedpoly,z0-.12,10))
 seedmesh=native(seed)
 if VERSION!='v1':
  verts=np.array(seedmesh.vertices,copy=True);verts[:,2]=z0-.10+(verts[:,2]-(z0-.10))*.64;seedmesh.vertices=verts
 parts.append(seedmesh);flower=native(__import__('manifold3d').Manifold.batch_boolean([manifold(m) for m in parts],__import__('manifold3d').OpType.Add))
 flower.export(OUT/f'flower-{index+1}-master.stl')
 return poly,flower,{'id':f'flower-{index+1}','name':f['name'],'center_mm':center.tolist(),'outline_mm':list(poly.bounds),'petal_control_poses':POSES[index],'skin_mm':(.82 if index==0 else .78) if VERSION=='v1' else {'root':1.05,'margin_range':[.62,.70]},'skin_calibrated':False,'stem_attachment_mm':p0.tolist()}

def main():
 mat,old,back=[b.read_project_mesh(SOURCE,i) for i in (1,2,4)];body=manifold(old);records=[];parts=[]
 for i in range(2):
  poly,flower,record=flower_volume(i);parts.append(flower);records.append(record)
  # Clear old flower columns while retaining surrounding stems and architecture.
  region=poly.buffer(.08);body=body-manifold(b.extrude(region,.679,16))
  # The original narrow moulding remains underneath the intentional overlap.
  rim=tm.load(PREV/'reference-rim.stl');body=body+(manifold(rim)^manifold(b.extrude(region,.679,16)))
  body=body+manifold(flower)
 # Preserve existing socket cavities; their surrounding caps are reviewed below,
 # not silently accepted as visible mechanical pads.
 cuts=b.union([b.socket(tuple(p)) for p in BASE['socket_positions_mm']]);body=body-manifold(cuts)
 new=native(body);new.export(OUT/'front-ornament.stl');mat.export(OUT/'mat.stl');back.export(OUT/'back.stl')
 target=OUT/f'Botanical-Garland-Volumetric-{VERSION}.3mf'
 with ZipFile(SOURCE) as z:files={n:z.read(n) for n in z.namelist() if not n.endswith('.gcode') and 'slice_info' not in n}
 files['3D/Objects/object_2.model']=b.write_mesh(new,2)
 cfg=E.fromstring(files['Metadata/model_settings.config']);cfg.find("object[@id='3']/part[@id='2']/mesh_stat").set('face_count',str(len(new.faces)));cfg.find("plate/metadata[@key='plater_name']").set('value','Botanical Garland · volumetric sculpture CANDIDATE');files['Metadata/model_settings.config']=E.tostring(cfg,xml_declaration=True,encoding='UTF-8')
 with ZipFile(target,'w',ZIP_DEFLATED) as z:
  for name,value in files.items():z.writestr(name,value)
 rec={'project':str(target),'project_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'source':str(SOURCE),'source_sha256':SHA,'status':'Unapproved experimental master; not print ready','features':records,'mat_back_unchanged':True,'source_height_fields_used_for_petals':False,'print_started':False,'published':False,'review_required':['whole composition','flower root anatomy','petal lips and sides','moulding continuation','socket caps/fit','topology','supports and removal','historical coherence'],'components':[{'volume_mm3':float(p.volume),'area_mm2':float(p.area)} for p in sorted(new.split(only_watertight=False),key=lambda m:abs(m.volume),reverse=True)]}
 (OUT/'candidate.json').write_text(json.dumps(rec,indent=2)+'\n')
 assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==SHA
 print('EXPERIMENTAL CANDIDATE',target,flush=True)

if __name__=='__main__':main()
