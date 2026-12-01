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
OUT=ROOT/'build/continuous-rim-2026-11-22'
for f,d in zip(CAT,DS):
 if len(sys.argv)>1 and f['slug'] not in sys.argv[1:]:continue
 q=OUT/f['slug'];r=json.loads((q/'checks.json').read_text());p=Path(r['project']);sha=hashlib.sha256(p.read_bytes()).hexdigest();assert sha==r['project_sha256']
 mat,art,back=[b.read_project_mesh(p,i) for i in (1,2,4)];assert all(m.is_watertight and m.is_volume for m in (mat,art,back));assert sum(abs(c.volume) for c in sorted(art.split(),key=lambda c:c.volume,reverse=True)[1:])<.00001
 with ZipFile(r['template']) as old,ZipFile(p) as new:assert all(old.read(f'3D/Objects/object_{i}.model')==new.read(f'3D/Objects/object_{i}.model') for i in (1,4))
 a=aperture_for(d);assert abs(b.inter(art,mat).volume)<.003;assert abs(b.inter(art,b.extrude(a.buffer(.62),-.1,16)).volume)<.003
 mounted=art.copy();mounted.apply_translation([0,0,b.MATE]);assert abs(b.inter(mounted,back).volume)<.015
 r['exported_mesh_checks']={'sha256':sha,'all_meshes_watertight':True,'single_connected_ornament':True,'matching_mat_and_back_bytes_preserved':True,'mat_interference_mm3':float(abs(b.inter(art,mat).volume)),'photo_aperture_preserved':True,'matching_back_interference_mm3':float(abs(b.inter(mounted,back).volume))}
 if d.get('petal_overlap_regions_mm'):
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
  r['exported_mesh_checks'].update(upper_surface_ray_probes=probes)
 # Independently probe the exposed bead, rather than merely checking that
 # some black solid exists under a taller relief or inside the mat.
 import trimesh as tm
 from restore_continuous_inner_rims import continuous_rim
 gg=geometry(f,d);hole=architectural_hole(gg,d)
 if f['slug'] not in ('botanical-garland','segmental-arch','acanthus-gallery'):
  hole=gg['a'].buffer(6.5,join_style=2 if d['shape'] in ['rectangle','octagon'] else 1)
 scale=r['natural_carving_scale'];line=hole.buffer(.8).boundary
 xy=shapely.get_coordinates(shapely.line_interpolate_point(line,np.arange(0,line.length,.4)))*scale
 protected=shapely.from_wkt((q/'protected-flowers.wkt').read_text()) if (q/'protected-flowers.wkt').exists() else shapely.GeometryCollection()
 if not protected.is_empty:xy=xy[~shapely.contains_xy(protected.buffer(.16),xy[:,0],xy[:,1])]
 for rr in r['rim_checks'].get('original_stem_roots_preserved',[]):
  mask=shapely.box(*rr['original_root_region']).buffer(.1);xy=xy[~shapely.contains_xy(mask,xy[:,0],xy[:,1])]
 for x,y in r['socket_positions_mm']:
  mask=shapely.box(x-3,y-4,x+3,y+4);xy=xy[~shapely.contains_xy(mask,xy[:,0],xy[:,1])]
 def tops(mesh):
  origins=np.c_[xy,np.full(len(xy),16.)];loc,idx,_=mesh.ray.intersects_location(origins,np.tile([0,0,-1.],(len(xy),1)),multiple_hits=False);v=np.full(len(xy),np.nan);v[idx]=loc[:,2];return v
 ref=tm.load(q/'reference-rim.stl');expected=tops(ref);actual=tops(art);valid=np.isfinite(expected)
 assert np.isfinite(actual[valid]).all(),(f['slug'],'missing exposed rim')
 errors=actual[valid]-expected[valid]
 assert (errors>-.035).all(),(f['slug'],'clipped bead',float(errors.min()))
 if f['slug'] not in ('segmental-arch','acanthus-gallery'):
  assert (errors<.06).all(),(f['slug'],'buried bead',float(errors.max()),xy[valid][errors>=.06].tolist()[:20])
 allowed=pscale(gg['raw'],scale,scale,origin=(0,0)).buffer(.20).union(protected)
 outside=float(abs((manifold(art)-manifold(b.extrude(allowed,-.1,16))).volume()))
 assert outside<.1,(f['slug'],'outer extension',outside)
 r['exported_mesh_checks'].update(exposed_rim_rays=int(valid.sum()),exposed_rim_min_delta_mm=float(errors.min()),exposed_rim_max_delta_mm=float(errors.max()),unoccluded_profile_visible=f['slug'] not in ('segmental-arch','acanthus-gallery'),outside_natural_outer_contour_mm3=outside,reference_rim_sha256=hashlib.sha256((q/'reference-rim.stl').read_bytes()).hexdigest())
 (q/'checks.json').write_text(json.dumps(r,indent=2)+'\n');print('VERIFIED',f['name'],json.dumps(r['exported_mesh_checks'].get('upper_surface_ray_probes',[])),flush=True)
