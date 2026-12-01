# SPDX-License-Identifier: MIT
"""Resolve the historian's three sculpture blockers in isolated native files.

The visible petal surfaces are authored independently of their printable
undersides. No publishing or printer operation is performed.
"""
import sys,json,hashlib,shutil
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np
import shapely
import trimesh as tm
from scipy.interpolate import splprep,splev
from scipy.spatial import cKDTree
from lxml import etree as E
from paths import ROOT
import build_catalog as b
from build_floral_rococo import drawing,aperture_for,choose_geometry
from sculpt_botanical_petals import FLOWERS

OUT=ROOT/'build/organic-petals-v2';OUT.mkdir(parents=True,exist_ok=True)
PREVIOUS=Path('/Users/os/Downloads/Frame-Sloped-Petal-Review')
CAT=json.loads((ROOT/'catalog/current.json').read_text())['frames']
DS=json.loads((ROOT/'source/designs-current.json').read_text())

TRACES={
 '11':[
 dict(name='left open flower',center=[484,478],base=4.9,root=2.4,seams=[-2.7,-1.8,-.85,.05,.95,1.85,2.7],outline=[[416,439],[438,434],[436,415],[447,395],[462,390],[480,393],[490,385],[507,390],[520,400],[536,399],[548,411],[553,421],[564,423],[571,437],[577,444],[571,456],[579,466],[575,479],[566,487],[572,498],[565,512],[550,522],[540,531],[523,535],[513,532],[500,540],[482,540],[466,534],[455,525],[439,525],[428,515],[423,505],[410,500],[405,485],[404,470],[408,456]]),
 dict(name='right open flower',center=[1073,501],base=5.0,root=2.6,seams=[-2.6,-1.65,-.6,.4,1.4,2.45],outline=[[1000,425],[1000,409],[1009,397],[1021,393],[1027,381],[1040,379],[1054,365],[1070,369],[1084,367],[1094,375],[1096,395],[1106,403],[1120,406],[1125,414],[1138,415],[1148,428],[1155,438],[1150,448],[1158,461],[1164,474],[1158,485],[1141,488],[1134,500],[1140,519],[1132,532],[1113,536],[1102,549],[1089,545],[1075,553],[1066,566],[1051,573],[1036,571],[1028,581],[1015,577],[1004,568],[1008,551],[991,549],[979,536],[977,522],[968,510],[970,491],[962,484],[964,471],[971,452],[986,438]])],
 '14':[
 dict(name='lower-left open flower',center=[169,865],base=4.9,root=2.5,seams=[-2.8,-1.7,-.5,.65,1.85],outline=[[97,797],[104,781],[99,766],[110,748],[111,735],[125,724],[135,721],[145,725],[156,729],[171,729],[190,735],[199,747],[200,764],[216,771],[232,782],[234,795],[247,805],[249,820],[241,832],[255,843],[267,853],[282,855],[284,867],[275,879],[282,894],[270,907],[253,913],[249,928],[233,933],[212,939],[199,934],[188,935],[177,950],[164,955],[147,954],[135,947],[122,950],[108,944],[100,930],[104,911],[91,907],[78,906],[66,895],[60,878],[45,867],[42,851],[44,837],[40,827],[49,813],[62,807],[70,801],[84,799]]),
 dict(name='upper-right open flower',center=[1087,395],base=4.85,root=2.5,seams=[-2.8,-1.7,-.6,.55,1.75],outline=[[969,319],[981,307],[989,289],[1003,278],[1018,274],[1030,279],[1044,279],[1053,267],[1066,266],[1077,270],[1089,264],[1104,268],[1116,264],[1129,270],[1142,281],[1144,299],[1162,310],[1170,323],[1185,330],[1193,347],[1201,365],[1210,376],[1204,390],[1210,402],[1201,421],[1200,440],[1188,454],[1178,461],[1160,456],[1150,470],[1139,472],[1124,482],[1105,486],[1087,476],[1072,478],[1059,470],[1055,454],[1034,451],[1020,444],[1013,431],[1017,414],[1000,403],[983,398],[971,384],[967,368],[961,353],[965,336]])]
}
LEAVES=[
 dict(name='lower central acanthus leaf',root=[686,1052],tip=[625,899],outline=[[685,1060],[665,1040],[655,1012],[641,988],[627,971],[605,959],[600,950],[618,945],[598,947],[582,945],[580,938],[594,932],[586,927],[594,914],[594,904],[606,899],[616,895],[630,896],[641,906],[650,899],[663,900],[676,905],[680,918],[683,927],[680,934],[693,928],[700,934],[701,948],[705,940],[710,945],[714,963],[711,985],[714,1010],[706,1035],[698,1057]]),
 dict(name='upper central folded leaf',root=[636,281],tip=[637,329],outline=[[626,286],[635,282],[649,290],[659,300],[651,314],[648,326],[637,331],[624,327],[616,316],[615,306],[622,298],[620,290]])]

def smooth(x):
 x=np.clip(x,0,1);return x*x*(3-2*x)

def outline(f,cx,cy,factor):
 pts=np.asarray(f['outline'],float);sp,_=splprep(pts.T,s=.12,per=True)
 xy=np.array(splev(np.linspace(0,1,1500,endpoint=False),sp)).T
 return shapely.Polygon(np.c_[(xy[:,0]-cx)*factor,(cy-xy[:,1])*factor]).buffer(0),xy

def solid(poly,top_function,bottom_function=None):
 x0,y0,x1,y1=poly.bounds;xx,yy=np.meshgrid(np.arange(x0-.2,x1+.4,.14),np.arange(y0-.2,y1+.4,.14))
 xy=np.c_[xx.ravel(),yy.ravel()];z=top_function(xy)
 assert np.isfinite(z).all()
 interior=shapely.contains_xy(poly,xy[:,0],xy[:,1]);assert z[interior].max()<14,('authored height',float(z[interior].max()))
 ids=np.arange(len(xy)).reshape(xx.shape);a,bb,c,dd=[q.ravel() for q in [ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]]]
 ff=np.vstack([np.c_[a,bb,c],np.c_[a,c,dd]]);n=len(xy)
 rim=list(ids[0])+list(ids[1:,-1])+list(ids[-1,-2::-1])+list(ids[-2:0:-1,0]);walls=np.vstack([[[a,bb,bb+n],[a,bb+n,a+n]] for a,bb in zip(rim,rim[1:]+rim[:1])])
 lower=np.full(n,1.30) if bottom_function is None else bottom_function(xy)
 assert (z[interior]>lower[interior]+.25).all(),'authored skin too thin'
 m=tm.Trimesh(np.vstack([np.c_[xy,z],np.c_[xy,lower]]),np.vstack([ff,ff[:,::-1]+n,walls]));m.fix_normals();assert m.is_volume
 return b.inter(m,b.extrude(poly,1.29,14))

def mat_wedges(poly,inner):
 x0,y0,x1,y1=poly.bounds;corners=np.array([[x0,y0],[x0,y1],[x1,y0],[x1,y1]])
 center=np.asarray(inner.centroid.coords[0]);coords=np.asarray(inner.simplify(.015,preserve_topology=True).exterior.coords);wedges=[]
 tan=np.tan(np.radians(60))
 for a,bb in zip(coords[:-1],coords[1:]):
  e=bb-a;n=np.array([-e[1],e[0]])/np.linalg.norm(e)
  if (center-a)@n<0:n=-n
  if ((corners-a)@n).min()>(14-1.3)*tan-.8:continue
  block=b.box(x1-x0+.5,y1-y0+.5,12.7,1.3,((x0+x1)/2,(y0+y1)/2))
  m=tm.intersections.slice_mesh_plane(block,plane_normal=[-n[0]/tan,-n[1]/tan,1],plane_origin=[*a,1.3+.8/tan],cap=True)
  if len(m.faces) and m.is_volume:wedges.append(m)
 return b.union(wedges)

def flower(f,cx,cy,factor,positions,portrait,inner,foundation=None):
 poly,trace=outline(f,cx,cy,factor);center=np.array([(f['center'][0]-cx)*factor,(cy-f['center'][1])*factor]);root=f.get('root',2.4);base=f.get('base',5.0)
 theta=np.arctan2(trace[:,1]-f['center'][1],trace[:,0]-f['center'][0]);radius=np.linalg.norm(trace-f['center'],axis=1)*factor
 order=np.argsort(theta);theta=theta[order];radius=radius[order];theta=np.r_[theta[-1]-2*np.pi,theta,theta[0]+2*np.pi];radius=np.r_[radius[-1],radius,radius[0]]
 seams=np.array(f['seams']);extended=np.r_[seams,seams[0]+2*np.pi]
 def surface(xy):
  delta=xy-center;r=np.linalg.norm(delta,axis=1);angle=np.arctan2(-delta[:,1],delta[:,0]);R=np.interp(angle,theta,radius);u=r/np.maximum(R,.01)
  ap=(angle-seams[0])%(2*np.pi)+seams[0];sector=np.clip(np.searchsorted(extended,ap,side='right')-1,0,len(seams)-1)
  local=np.clip((ap-extended[sector])/(extended[sector+1]-extended[sector])+.065*np.sin(np.pi*np.clip(u,0,1))*(-1)**sector,0,1)
  dist=shapely.distance(shapely.points(xy),inner.boundary);inside=shapely.contains_xy(inner,xy[:,0],xy[:,1]);signed=np.where(inside,dist,-dist)
  bottom=1.3+np.maximum(signed+.8,0)/np.tan(np.radians(60))
  # A shallow, irregular flower: neighboring petals rise and turn differently.
  # Thickness tapers locally where the free tips project over the open mat.
  rise=(.75+.20*(sector%3))*np.sin(np.pi*local)**1.15*np.exp(-((u-.64)/.30)**2)
  twist=.32*np.sin(2*np.pi*local+.4*sector)*smooth(u/.65)
  z=base-.60+.48*smooth(u)+rise+twist+.16*(-1)**sector*smooth(u/.8)
  # Short curved overlap channels stop before both the center and free edge.
  for k,seam in enumerate(seams):
   curve=seam+(.09 if k%2 else -.08)*np.sin(np.pi*np.clip((u-.28)/.72,0,1))
   da=np.arctan2(np.sin(angle-curve),np.cos(angle-curve));dist=r*np.abs(da)
   channel=(.16 if k%3==0 else .08)*np.exp(-(dist/.30)**2)*smooth((u-.40)/.16)*smooth((.88-u)/.18)
   z-=channel
  z+=.085*np.sin(5*np.pi*local+.6*u)*np.sin(np.pi*np.clip(u,0,1))**2
  # Integrated irregular center texture, with no disk boundary or raised button.
  z+=.045*np.sin(delta[:,0]*5.1+.6)*np.sin(delta[:,1]*4.7)*np.exp(-(r/1.6)**4)
  taper=smooth((u-.62)/.38)*smooth(np.maximum(signed,0)/1.1)
  z=z*(1-taper)+(bottom+.8)*taper
  z=np.maximum(z,bottom+.74)
  # Preserve the mechanical roof beneath a smoothly lifted local petal root.
  for px,py in positions:
   hx,hy=(1.25,2.15) if portrait else (2.15,1.25)
   coremask=(np.abs(xy[:,0]-px)<hx)&(np.abs(xy[:,1]-py)<hy)&shapely.contains_xy(poly,xy[:,0],xy[:,1])
   if coremask.any():
    weight=np.exp(-(((xy[:,0]-px)/4.5)**2+((xy[:,1]-py)/4.5)**2)**2)
    lift=max(0,5.16-z[coremask].min())/max(weight[coremask].min(),.01);z+=lift*weight
  return z
 lower=None if foundation is None else lambda xy:1.3+.66*shapely.distance(shapely.points(xy),foundation)
 m=solid(poly,surface,lower)
 return poly,m

def leaf(f,cx,cy,factor,inner,old,foundation):
 poly,_=outline(f,cx,cy,factor);start=np.array([(f['root'][0]-cx)*factor,(cy-f['root'][1])*factor]);end=np.array([(f['tip'][0]-cx)*factor,(cy-f['tip'][1])*factor]);v=end-start;length=np.linalg.norm(v);v/=length;normal=np.array([-v[1],v[0]])
 upper=old.triangles_center[old.face_normals[:,2]>.2];tree=cKDTree(upper[:,:2])
 def surface(xy):
  delta=xy-start;t=np.clip((delta@v)/length,0,1);cross=delta@normal
  turning=np.sin(np.pi*t)
  bending=3.95+.95*turning+.50*t*t+(.90*np.tanh(cross/1.15)+.23*np.cos(cross*1.6))*turning
  ridge=.27*np.exp(-(cross/.7)**2)*smooth(t/.2)
  vein=np.zeros(len(xy))
  for j,a in enumerate([.34,.60,.80]):
   line=t-a-.045*np.abs(cross)-.016*cross*cross
   vein+=.065*np.exp(-(line/.030)**2)*(1-np.exp(-(cross/.8)**2))*np.exp(-((cross-(-1)**j*1.4)/1.15)**4)
  z=bending+ridge-vein
  nearest,idx=tree.query(xy,k=3);weights=1/np.maximum(nearest,.05)**3;prior=np.sum(upper[idx,2]*weights,axis=1)/weights.sum(axis=1)
  blend=smooth(t/.40);z=prior*(1-blend)+z*blend
  # Blend only the true free edge, not an offset outline around a patch.
  edge=shapely.distance(shapely.points(xy),poly.boundary);w=smooth(edge/.65)
  dist=shapely.distance(shapely.points(xy),inner.boundary);inside=shapely.contains_xy(inner,xy[:,0],xy[:,1]);signed=np.where(inside,dist,-dist)
  bottom=1.3+np.maximum(signed+.8,0)/np.tan(np.radians(60))
  taper=w*smooth(t/.38)+(1-smooth(t/.38))
  return np.maximum(bottom+.8,bottom+.8+(z-bottom-.8)*taper)
 lower=lambda xy:1.3+.66*shapely.distance(shapely.points(xy),foundation)
 return poly,b.inter(solid(poly,surface,lower),mat_wedges(poly,inner))

def write(frame,source,new,features):
 q=OUT/frame['slug'];q.mkdir(exist_ok=True);target=q/(frame['slug']+'-Updated-Petals.3mf')
 with ZipFile(source) as z:files={n:z.read(n) for n in z.namelist() if not n.endswith('.gcode') and 'slice_info' not in n}
 files['3D/Objects/object_2.model']=b.write_mesh(new,2)
 config=E.fromstring(files['Metadata/model_settings.config']);config.find("object[@id='3']/part[@id='2']/mesh_stat").set('face_count',str(len(new.faces)))
 config.find("plate/metadata[@key='plater_name']").set('value',frame['name']+' · revised organic petals')
 files['Metadata/model_settings.config']=E.tostring(config,xml_declaration=True,encoding='UTF-8')
 with ZipFile(target,'w',ZIP_DEFLATED) as z:
  for n,data in files.items():z.writestr(n,data)
 with ZipFile(source) as old,ZipFile(target) as z:
  assert all(old.read(f'3D/Objects/object_{i}.model')==z.read(f'3D/Objects/object_{i}.model') for i in (1,4))
  assert z.testzip() is None
 for i,name in [(1,'mat'),(2,'front-ornament'),(4,'back')]:b.read_project_mesh(target,i).export(q/(name+'.stl'))
 return target

def one(d):
 frame=next(f for f in CAT if f['id']==d['id']);slug=frame['slug'];q=OUT/slug;q.mkdir(exist_ok=True);key=d['id'][:2]
 prior=PREVIOUS/slug/(slug+'-Sloped-Petals-Review.3mf')
 source=prior if prior.exists() else Path('/Users/os/Downloads/Floral-Instax-v0.3.0-Profiles')/slug/(slug+'-P2S-2-Color.3mf')
 if key not in ('11','14','16'):
  target=q/(slug+'-Updated-Petals.3mf');shutil.copy2(source,target)
  for i,name in [(1,'mat'),(2,'front-ornament'),(4,'back')]:b.read_project_mesh(target,i).export(q/(name+'.stl'))
  r=dict(design=frame['name'],slug=slug,changed_this_pass=False,project=str(target),source=str(source),reason='Retained design accepted on visual grounds for this issue; no unnecessary geometry changes.',print_submitted=False,physical_test=False)
 else:
  rgb,gold,solidmask,pix,cx,cy,f0=drawing(d);a=aperture_for(d);outer,pos,_,_,_,factor,_,join=choose_geometry(d,pix,f0,a);inner=a.buffer(6.5,join_style=join)
  old=b.read_project_mesh(source,2);mat=b.read_project_mesh(source,1);back=b.read_project_mesh(source,4);portrait=d['orientation']=='portrait'
  foundation=None
  if key=='14':
   section=old.section(plane_origin=[0,0,1.29],plane_normal=[0,0,1]);foundation=shapely.GeometryCollection()
   loops=sorted([shapely.Polygon(q[:,:2]).buffer(0) for q in section.discrete],key=lambda q:q.area,reverse=True)
   for loop in loops:foundation=shapely.symmetric_difference(foundation,loop)
  fs=TRACES.get(key)
  if key=='16':fs=[dict(f,base=4.95 if i==0 else 4.8,root=2.5) for i,f in enumerate(FLOWERS)]
  pieces=[];polys=[];names=[]
  for f in fs:
   p,m=flower(f,cx,cy,factor,pos,portrait,inner,foundation);pieces.append(b.inter(m,mat_wedges(p,inner)));polys.append(p);names.append(f['name'])
  if key=='14':
   for f in LEAVES:
    p,m=leaf(f,cx,cy,factor,inner,old,foundation);pieces.append(m);polys.append(p);names.append(f['name'])
  region=shapely.union_all(polys).buffer(.45)
  base=b.diff(old,b.extrude(region,1.32,14));base=b.diff(base,b.extrude(region.intersection(inner),.679,14))
  guards=b.inter(old,b.union([b.box(6.2 if portrait else 7.2,7.2 if portrait else 6.2,5.05,0,p) for p in pos]))
  if key=='14':
   # At 1.44 mm a sub-nozzle neck in the retained upper-right rail vanishes
   # when Bambu generates perimeters. Restore its ORIGINAL concealed root,
   # below 1.62 mm only; no new visible top or over-mat post is introduced.
   root=b.inter(old,b.box(1.8,1.8,1.62,0,(36.6,19.0)))
   guards=b.union([guards,root])
  new=b.union([base,guards]+pieces)
  cuts=b.union([b.rotate_mesh(b.socket((y,-x)),True) if portrait else b.socket((x,y)) for x,y in pos]);new=b.diff(new,cuts)
  # Clearing the old relief around an authored outline can leave minute old
  # lip/guard fragments. Remove only isolated debris inside the repair region;
  # functional socket roofs and the complete fused front are asserted below.
  components=sorted(new.split(),key=lambda m:m.volume,reverse=True);debris=[]
  if len(components)>1:
   for part in components[1:]:
    assert part.volume<2 and abs(b.inter(part,old).volume-part.volume)<.002,('unexpected disconnected feature',part.volume,part.bounds)
    debris.append(float(part.volume))
   new=components[0]
  new=b.check(new,'organic ornament')
  for p in pos:
   roof=b.box(2,3.9,.15,4.85,p) if portrait else b.box(3.9,2,.15,4.85,p)
   assert abs(b.inter(new,roof).volume-roof.volume)<.002,('roof',p)
  mounted=new.copy();mounted.apply_translation([0,0,b.MATE]);interference=abs(b.inter(mounted,back).volume);assert interference<.015
  assert abs(b.inter(new,mat).volume)<.001
  assert abs(b.inter(new,b.extrude(a.buffer(.62),-.1,15)).volume)<.001,'photo aperture'
  b.check(b.union([mat,new]),'fused front')
  # Whole over-mat underside, independently measured in actual geometry.
  centers=new.triangles_center;normals=new.face_normals;sel=shapely.contains_xy(inner.buffer(-.05),centers[:,0],centers[:,1])&(normals[:,2]<-.001)
  angles=np.degrees(np.arcsin(np.clip(-normals[sel,2],0,1)));bad=new.area_faces[sel][angles>60.2].sum();assert bad<.005,('underside slope',bad,float(angles.max()))
  target=write(frame,source,new,names)
  r=dict(design=frame['name'],slug=slug,changed_this_pass=True,project=str(target),source=str(source),features=names,removed_isolated_old_relief_fragments_mm3=debris,underside_angle_above_bed_deg=30,underside_method='Local rail-sourced ramps, no central cone or mat posts',nominal_free_petal_edge_mm=.8,mat_back_bytes_unchanged=True,closed_socket_roofs_checked=True,back_interference_mm3=interference,excess_underside_area_mm2=float(bad),max_z_mm=float(new.bounds[1,2]),watertight=True,single_ornament_volume=True,print_submitted=False,physical_test=False)
  (q/'modified-regions.wkt').write_text(shapely.union_all(polys).wkt)
 r['project_sha256']=hashlib.sha256(target.read_bytes()).hexdigest();(q/'checks.json').write_text(json.dumps(r,indent=2)+'\n');print('READY',frame['name'],flush=True);return r

if __name__=='__main__':
 records=[]
 for d in DS:
  if len(sys.argv)==1 or any(x in d['id'] for x in sys.argv[1:]):records.append(one(d))
 (OUT/'checks.json').write_text(json.dumps(records,indent=2)+'\n')
