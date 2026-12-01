"""V3 experiment: a continuous P01/P02 gathering; other petal masters frozen."""
import sys,json,hashlib,shutil
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np,trimesh as tm,shapely,manifold3d as md
from scipy.interpolate import PchipInterpolator,splprep,splev
from lxml import etree as E
VERSION=sys.argv[1] if len(sys.argv)>1 else 'v3'
saved=sys.argv[:];sys.argv=['model_volumetric_botanical',VERSION]
import model_volumetric_botanical as m
sys.argv=saved
from paths import ROOT
import build_catalog as b
from remove_false_bottom_rails import manifold,native
from sculpt_botanical_petals import FLOWERS
from sculpt_organic_frame_revision import outline

OUT=m.OUT;V2=ROOT/'build/volumetric-botanical-v2-2026-11-22';prior=json.loads((V2/'candidate.json').read_text())
f=FLOWERS[0];poly,_=outline(f,m.cx,m.cy,m.factor);center=np.array(prior['features'][0]['center_mm'])
sp,_=splprep(np.array(f['outline']).T,s=.15,per=True);trace=np.array(splev(np.linspace(0,1,6000,endpoint=False),sp)).T
angle=np.arctan2(trace[:,1]-f['center'][1],trace[:,0]-f['center'][0]);radius=np.linalg.norm(trace-f['center'],axis=1)*m.factor;order=np.argsort(angle);angle=angle[order];radius=radius[order]
def R(a):return np.interp(a,np.r_[angle[-1]-2*np.pi,angle,angle[0]+2*np.pi],np.r_[radius[-1],radius,radius[0]])
ss,tt=np.meshgrid(np.linspace(0,1,170),np.linspace(0,1,110),indexing='ij')
start,end=f['seams'][0],f['seams'][2]
theta=start+(end-start)*ss
theta+=.10*np.sin(np.pi*ss)*np.sin(np.pi*tt)-.045*np.sin(2*np.pi*ss)*np.sin(np.pi*tt)**2
radial=PchipInterpolator(m.KNOT,[0,.22,.58,.86,1,.975] if VERSION=='v3' else [0,.22,.58,.90,1,.991])(tt)
rr=1.65+(R(theta)-.36-1.65)*radial
# Two differently posed shoulders meet through a continuous, broad saddle.
# There is no free edge, slit or doubled border along the shared gathering.
theta_seam=f['seams'][1]+.105*np.sin(np.pi*tt)-.07*np.sin(2*np.pi*tt)
w=np.clip((theta-theta_seam+.34)/.68,0,1);w=w*w*(3-2*w)
Z=[]
for k in [0,1]:
 pose=m.POSES[0][k];z=PchipInterpolator(m.KNOT,pose['z'])(tt)
 local=(theta-f['seams'][k])/(f['seams'][k+1]-f['seams'][k]);local=np.clip(local,0,1)*2-1
 z+=PchipInterpolator(m.KNOT,pose['left'])(tt)*np.maximum(-local,0)**1.5
 z+=PchipInterpolator(m.KNOT,pose['right'])(tt)*np.maximum(local,0)**1.5
 Z.append(z)
z=Z[0]*(1-w)+Z[1]*w
fold=(theta-theta_seam)*rr
z-=.18*np.exp(-(fold/.68)**2)*np.sin(np.pi*tt)**2
if VERSION!='v3':
 # Spread the distal shoulder and round its crest into a shallow return.
 u=np.clip((tt-.62)/.38,0,1);outer=np.clip((tt-.79)/.15,0,1);outer=outer*outer*(3-2*outer)
 tip=np.clip((tt-.94)/.06,0,1);tip=tip*tip*(3-2*tip)
 z+=.60*np.sin(np.pi*u)**1.5-(.35*(1-w)+.20*w)*outer+(.38*(1-w)+.36*w)*tip
# Individual curved compressions in the upper and lateral blade die into the
# gathering and shoulder; they are not cuts that run to the centre or perimeter.
for a,depth,width,bend in [(-1.62,.12,.43,.11),(-1.23,.09,.32,-.08),(-.19,.13,.42,.14),(.29,.07,.36,-.09)]:
 curve=a+bend*np.sin(np.pi*tt)+.03*np.sin(2*np.pi*tt)
 z-=depth*np.exp(-(((theta-curve)*rr)/width)**2)*np.sin(np.pi*tt)**1.8
points=np.stack([center[0]+rr*np.cos(theta),center[1]-rr*np.sin(theta),z],axis=2)
skin=.98-.40*np.sin(np.pi*tt/2)**1.3+.07*np.sin(theta+1.2)**2*tt
if VERSION!='v3':
 taper=np.clip((tt-.72)/.28,0,1);taper=taper*taper*(3-2*taper);skin=skin*(1-taper)+(.39+.11*np.sin(theta+.5)**2)*taper
pair=m.rounded_sheet(points,skin);pair.export(OUT/'flower-1-p01-p02-joined-master.stl')

def swept_root():
 # An explicitly inferred swept root follows the existing rising botanical
 # path. Its narrowing elliptical cross-section replaces the capsule/peg.
 pixel=np.array([[173,380],[183,350],[209,323],[201,299]],float)
 xy=np.c_[(pixel[:,0]-m.cx)*m.factor,(m.cy-pixel[:,1])*m.factor]
 C=np.c_[xy,[2.70,3.45,4.05,4.65]];t=np.linspace(0,1,96);u=1-t
 path=u[:,None]**3*C[0]+3*(u*u*t)[:,None]*C[1]+3*(u*t*t)[:,None]*C[2]+t[:,None]**3*C[3]
 tangent=np.gradient(path,axis=0);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
 side=np.cross(tangent,[0,0,1]);side/=np.linalg.norm(side,axis=1,keepdims=True);up=np.cross(side,tangent)
 a=np.linspace(0,2*np.pi,80,endpoint=False);width=1.05+1.65*np.sin(t*np.pi/2)**1.7;height=.65+.50*t
 ring=path[:,None,:]+side[:,None,:]*(width[:,None,None]*np.cos(a)[None,:,None])+up[:,None,:]*(height[:,None,None]*np.sin(a)[None,:,None])
 V=ring.reshape(-1,3);faces=[];n=len(a)
 for j in range(len(t)-1):
  k=np.arange(n);l=(k+1)%n;faces.extend([np.c_[j*n+k,j*n+l,(j+1)*n+l],np.c_[j*n+k,(j+1)*n+l,(j+1)*n+k]])
 V=np.vstack([V,path[0],path[-1]]);k=np.arange(n);l=(k+1)%n;faces.extend([np.c_[np.full(n,len(V)-2),l,k],np.c_[np.full(n,len(V)-1),(len(t)-1)*n+k,(len(t)-1)*n+l]])
 mesh=tm.Trimesh(V,np.vstack(faces),process=False);mesh.fix_normals();assert mesh.is_volume;return mesh
root=swept_root();root.export(OUT/'flower-1-swept-root.stl')
if VERSION!='v3':
 shutil.copy2(ROOT/'build/volumetric-botanical-v3-2026-11-22/flower-1-swept-root.stl',OUT/'flower-1-swept-root.stl');root=tm.load(OUT/'flower-1-swept-root.stl')
# A modest continuous seed head with irregular scales replaces the flat circular
# slice. It does not carry the flower or hide a failed shoulder.
seedparts=[m.ellipsoid([*center,5.65],[2.55,2.08,.65],4)]
rng=np.random.default_rng(280201)
for y in np.arange(-1.55,1.56,.68):
 for x in np.arange(-2.03,2.04,.70):
  x+=rng.uniform(-.12,.12);y1=y+rng.uniform(-.10,.10);rho=(x/2.55)**2+(y1/2.08)**2
  if rho>.78:continue
  zz=5.65+.65*np.sqrt(1-rho);r=rng.uniform(.28,.39);seedparts.append(m.ellipsoid([center[0]+x,center[1]+y1,zz-.08],[r,r*.80,.20],2))
seed=native(md.Manifold.batch_boolean([manifold(p) for p in seedparts],md.OpType.Add));seed.export(OUT/'flower-1-seedhead.stl')
if VERSION!='v3':
 shutil.copy2(ROOT/'build/volumetric-botanical-v3-2026-11-22/flower-1-seedhead.stl',OUT/'flower-1-seedhead.stl');seed=tm.load(OUT/'flower-1-seedhead.stl')
parts=[pair,root,seed]
frozen={}
for k in [3,4,5]:
 name=f'flower-1-petal-{k}.stl';shutil.copy2(V2/name,OUT/name);parts.append(tm.load(OUT/name));frozen[name]=hashlib.sha256((OUT/name).read_bytes()).hexdigest();assert frozen[name]==hashlib.sha256((V2/name).read_bytes()).hexdigest()
ful=native(md.Manifold.batch_boolean([manifold(p) for p in parts],md.OpType.Add));ful.export(OUT/'flower-1-master.stl')
for p in V2.glob('flower-2-*.stl'):shutil.copy2(p,OUT/p.name);frozen[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
flr=tm.load(OUT/'flower-2-master.stl')
mat,old,back=[b.read_project_mesh(m.SOURCE,i) for i in (1,2,4)];body=manifold(old);rim=tm.load(m.PREV/'reference-rim.stl')
for i,flower in enumerate([ful,flr]):
 p,_=outline(FLOWERS[i],m.cx,m.cy,m.factor);region=manifold(b.extrude(p.buffer(.08),.679,16));body=(body-region)+(manifold(rim)^region)+manifold(flower)
body=body-manifold(b.union([b.socket(tuple(p)) for p in m.BASE['socket_positions_mm']]))
new=native(body);new.export(OUT/'front-ornament.stl');mat.export(OUT/'mat.stl');back.export(OUT/'back.stl')
target=OUT/f'Botanical-Garland-Volumetric-{VERSION}.3mf'
with ZipFile(m.SOURCE) as archive:files={n:archive.read(n) for n in archive.namelist() if not n.endswith('.gcode') and 'slice_info' not in n}
files['3D/Objects/object_2.model']=b.write_mesh(new,2);cfg=E.fromstring(files['Metadata/model_settings.config']);cfg.find("object[@id='3']/part[@id='2']/mesh_stat").set('face_count',str(len(new.faces)));cfg.find("plate/metadata[@key='plater_name']").set('value','Botanical Garland · P01/P02 gathering experiment');files['Metadata/model_settings.config']=E.tostring(cfg,xml_declaration=True,encoding='UTF-8')
with ZipFile(target,'w',ZIP_DEFLATED) as archive:
 for n,value in files.items():archive.writestr(n,value)
rec=dict(prior);rec.update(project=str(target),project_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),status='Unapproved limited P01/P02/root experiment',frozen_v2_master_sha256=frozen,previous_candidate=prior['project'],changed_scope=['FUL P01/P02 joined gathering','FUL inferred swept root','FUL seed head'],features=[dict(prior['features'][0],skin_mm={'root':.98,'edge':.58},construction='Continuous two-petal saddle, selective returned lip and curved folds'),prior['features'][1]])
rec.pop('components',None);rec['topology_status']='Current geometry requires independent recomputation; no inherited component measurements'
if VERSION!='v3':
 rec.update(previous_candidate=str(ROOT/'build/volumetric-botanical-v3-2026-11-22/Botanical-Garland-Volumetric-v3.3mf'),changed_scope=['Distal FUL P01/P02 blade turn and edge thickness only'],frozen_v3_master_sha256={name:hashlib.sha256((OUT/name).read_bytes()).hexdigest() for name in ['flower-1-swept-root.stl','flower-1-seedhead.stl']});rec['features'][0]['skin_mm']={'root':.98,'distal_edge_range':[.39,.50],'calibrated':False}
(OUT/'candidate.json').write_text(json.dumps(rec,indent=2)+'\n');print('V3 CANDIDATE',target,flush=True)
