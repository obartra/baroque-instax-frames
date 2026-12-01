"""Read exported geometry and independently ray-probe restored upper relief."""
import sys,json,hashlib
from pathlib import Path
from zipfile import ZipFile
import numpy as np,shapely
from shapely.affinity import scale as pscale
from scipy.interpolate import RegularGridInterpolator

from paths import ROOT
import build_catalog as b
from remove_false_bottom_rails import manifold
from audit_frame_rail_extensions import CAT,DS,geometry
from source_rim_geometry import architectural_hole
from build_floral_rococo import drawing,aperture_for,choose_geometry
from sculpt_botanical_petals import FLOWERS,flower_surface
from sculpt_organic_frame_revision import TRACES,LEAVES,outline
from repair_sloped_petal_overhangs import natural_petals,polygons
OUT=ROOT/'build/restored-carving-2026-11-22'
for f,d in zip(CAT,DS):
 if len(sys.argv)>1 and f['slug'] not in sys.argv[1:]:continue
 q=OUT/f['slug'];r=json.loads((q/'checks.json').read_text());p=Path(r['project']);sha=hashlib.sha256(p.read_bytes()).hexdigest();assert sha==r['project_sha256']
 mat,art,back=[b.read_project_mesh(p,i) for i in (1,2,4)];assert all(m.is_watertight and m.is_volume for m in (mat,art,back));assert len(art.split())==1
 with ZipFile(r['template']) as old,ZipFile(p) as new:assert all(old.read(f'3D/Objects/object_{i}.model')==new.read(f'3D/Objects/object_{i}.model') for i in (1,4))
 a=aperture_for(d);assert abs(b.inter(art,mat).volume)<.003;assert abs(b.inter(art,b.extrude(a.buffer(.62),-.1,16)).volume)<.003
 mounted=art.copy();mounted.apply_translation([0,0,b.MATE]);assert abs(b.inter(mounted,back).volume)<.015
 r['exported_mesh_checks']={'sha256':sha,'all_meshes_watertight':True,'single_connected_ornament':True,'matching_mat_and_back_bytes_preserved':True,'mat_interference_mm3':float(abs(b.inter(art,mat).volume)),'photo_aperture_preserved':True,'matching_back_interference_mm3':float(abs(b.inter(mounted,back).volume))}
 if r['changed']:
  g=geometry(f,d);rgb,gold,solid,pix,cx,cy,f0=drawing(d);_,_,_,_,_,factor,_,join=choose_geometry(d,pix,f0,a);inner=a.buffer(6.5,join_style=join);key=d['id'][:2];s=r['natural_carving_scale'];shift=.680000007*(1-s)
  field=np.load(ROOT/d['surface_file']).astype(float);oldh=np.load(ROOT/d['final_surface_file']).astype(float);raw=RegularGridInterpolator((np.arange(field.shape[0]),np.arange(field.shape[1])),field,bounds_error=False,fill_value=1.301);oldfn=RegularGridInterpolator((np.arange(oldh.shape[0]),np.arange(oldh.shape[1])),oldh,bounds_error=False,fill_value=1.301)
  specs=[]
  if key=='16':
   yy,xx=np.indices(field.shape)
   for ff in FLOWERS:
    pp,_=outline(ff,cx,cy,factor);hh,_,_=flower_surface(dict(ff,disable_legacy_rim_cleanup=True),xx,yy,field,factor);specs.append((ff['name'],pp,RegularGridInterpolator((np.arange(hh.shape[0]),np.arange(hh.shape[1])),hh,bounds_error=False,fill_value=1.301)))
  elif key in TRACES:
   for ff in TRACES[key]+(LEAVES if key=='14' else []):specs.append((ff['name'],outline(ff,cx,cy,factor)[0],raw))
  else:
   for i,pp in enumerate(polygons(natural_petals(d,inner,a,gold,cx,cy,factor))):specs.append((f'crossing {i+1}',pp.union(pp.buffer(4).difference(inner).intersection(g['raw'])),raw))
  probes=[]
  for name,poly,fn in specs:
   x0,y0,x1,y1=poly.bounds;xx,yy=np.meshgrid(np.arange(x0,x1,.65),np.arange(y0,y1,.65));xy=np.c_[xx.ravel(),yy.ravel()];xy=xy[shapely.contains_xy(poly.buffer(-.20),xy[:,0],xy[:,1])];pixel=np.c_[cy-xy[:,1]/factor,cx+xy[:,0]/factor];expected=fn(pixel)
   if key!='16':expected=np.maximum(expected,oldfn(pixel))
   expected=expected*s+shift;origins=np.c_[xy*s,np.full(len(xy),16.)];directions=np.tile([0,0,-1.],(len(xy),1));loc,idx,tri=art.ray.intersects_location(origins,directions,multiple_hits=False);actual=np.full(len(xy),np.nan);actual[idx]=loc[:,2]
   missing=int(np.isnan(actual).sum());assert missing==0,(f['slug'],name,'missing upper surface',missing)
   residual=actual-expected;maxerr=float(np.abs(residual).max())
   # A few original mechanical roof samples may be higher; record these
   # explicitly instead of describing them as exact source preservation.
   outliers=np.abs(residual)>.10
   probes.append({'feature':name,'rays':len(xy),'missing':missing,'upper_height_p05_p95_mm':np.percentile(actual,[5,95]).tolist(),'max_absolute_source_difference_mm':maxerr,'samples_over_0_10mm':int(outliers.sum()),'outlier_coordinates_mm':(xy[outliers]*s).tolist()[:20]})
   assert np.mean(outliers)<.03,(f['slug'],name,'upper sculpture changed',maxerr,float(np.mean(outliers)))
  protected=pscale(shapely.union_all([pp for _,pp,_ in specs]),s,s,origin=(0,0));clear=pscale(architectural_hole(g,d),s,s,origin=(0,0)).buffer(-.25).difference(protected.buffer(.02));allowed=pscale(g['raw'],s,s,origin=(0,0)).buffer(.20).union(protected)
  inward=float(abs((manifold(art)^manifold(b.extrude(clear,.679,16))).volume()));outward=float(abs((manifold(art)-manifold(b.extrude(allowed,-.1,16))).volume()));assert inward<.1 and outward<.1,(f['slug'],'extra border material',inward,outward)
  r['exported_mesh_checks'].update(upper_surface_ray_probes=probes,material_in_empty_inner_border_mm3=inward,material_outside_natural_outline_mm3=outward)
 (q/'checks.json').write_text(json.dumps(r,indent=2)+'\n');print('VERIFIED',f['name'],json.dumps(r['exported_mesh_checks'].get('upper_surface_ray_probes',[])),flush=True)
