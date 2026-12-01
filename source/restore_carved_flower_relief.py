"""Restore source sculpture in isolated review projects; never print/publish."""
import sys,json,hashlib,shutil
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np,shapely,trimesh as tm
from shapely.affinity import scale as pscale
from scipy.interpolate import RegularGridInterpolator
from lxml import etree as E

from paths import ROOT
import build_catalog as b
from remove_false_bottom_rails import manifold,native,height_cap
from audit_frame_rail_extensions import CAT,DS,geometry
from source_rim_geometry import architectural_hole,source_rim
from build_floral_rococo import drawing,aperture_for,choose_geometry
from sculpt_botanical_petals import FLOWERS,flower_surface
from sculpt_organic_frame_revision import TRACES,LEAVES,outline
from repair_sloped_petal_overhangs import natural_petals,polygons

OUT=ROOT/'build/restored-carving-2026-11-22';OUT.mkdir(parents=True,exist_ok=True)
PREV=ROOT/'build/source-rim-collection'

def height_solid(poly,fn,step=.14,thin_shell=False,carved_underside=False,inner=None):
 x0,y0,x1,y1=poly.bounds;xx,yy=np.meshgrid(np.arange(x0-.2,x1+.35,step),np.arange(y0-.2,y1+.35,step));xy=np.c_[xx.ravel(),yy.ravel()];z=fn(xy)
 ids=np.arange(len(xy)).reshape(xx.shape);a,c,e,f=[q.ravel() for q in [ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]]];ff=np.vstack([np.c_[a,c,e],np.c_[a,e,f]]);n=len(xy)
 rim=list(ids[0])+list(ids[1:,-1])+list(ids[-1,-2::-1])+list(ids[-2:0:-1,0]);walls=np.vstack([[[a,c,c+n],[a,c+n,a+n]] for a,c in zip(rim,rim[1:]+rim[:1])])
 lower=(np.maximum(.680000007,z-.75-2.0*shapely.distance(shapely.points(xy),poly.boundary)) if carved_underside else np.maximum(.85,z-.75) if thin_shell else np.full(n,.680000007))
 if carved_underside and inner is not None:
  inside=shapely.contains_xy(inner,xy[:,0],xy[:,1]);dist=shapely.distance(shapely.points(xy),inner.boundary)
  lower=np.where(inside,np.maximum(lower,np.minimum(1.3+dist*np.tan(np.radians(30)),z-.75)),lower)
 m=tm.Trimesh(np.vstack([np.c_[xy,z],np.c_[xy,lower]]),np.vstack([ff,ff[:,::-1]+n,walls]));m.fix_normals();assert m.is_volume
 return b.inter(m,b.extrude(poly,.679,16))

def ramp_volume(poly,inner,root_height=1.30):
 # Exact 30-degree planes. This only removes lower material; it never
 # modifies the upper carved surface or raises its tips to meet the ramp.
 coords=np.asarray(inner.simplify(.01,preserve_topology=True).exterior.coords);center=np.asarray(inner.centroid.coords[0]);x0,y0,x1,y1=poly.bounds;corners=np.array([[x0,y0],[x0,y1],[x1,y0],[x1,y1]]);wedges=[]
 for a,c in zip(coords[:-1],coords[1:]):
  e=c-a;n=np.array([-e[1],e[0]])/np.linalg.norm(e)
  if (center-a)@n<0:n=-n
  if ((corners-a)@n).min()>(16-1.3)/np.tan(np.radians(30)):continue
  block=b.box(x1-x0+.5,y1-y0+.5,15.32,.68,((x0+x1)/2,(y0+y1)/2))
  m=tm.intersections.slice_mesh_plane(block,plane_normal=[-n[0]*np.tan(np.radians(30)),-n[1]*np.tan(np.radians(30)),1],plane_origin=[*a,root_height],cap=True)
  if len(m.faces) and m.is_volume:wedges.append(m)
 return b.union(wedges)

def one(f,d):
 slug=f['slug'];q=OUT/slug;q.mkdir(exist_ok=True);r0=json.loads((PREV/slug/'checks.json').read_text());template=Path(r0['project']);s=r0['natural_carving_scale'];anchor=.680000007;shift=anchor-s*anchor
 target=q/(slug+'-Restored-Carving.3mf');mat,bad,back=[b.read_project_mesh(template,i) for i in (1,2,4)]
 if not d.get('petal_overlap_regions_mm'):
  shutil.copy2(template,target);new=bad;records=[];changed=False
 else:
  changed=True;g=geometry(f,d);rgb,gold,solid,pix,cx,cy,f0=drawing(d);aperture=aperture_for(d);outer,pos,_,_,_,factor,_,join=choose_geometry(d,pix,f0,aperture);inner=aperture.buffer(6.5,join_style=join);key=d['id'][:2]
  field=np.load(ROOT/d['surface_file']).astype(float);original_field=np.load(ROOT/d['final_surface_file']).astype(float)
  raw=RegularGridInterpolator((np.arange(field.shape[0]),np.arange(field.shape[1])),field,bounds_error=False,fill_value=1.301)
  original=RegularGridInterpolator((np.arange(field.shape[0]),np.arange(field.shape[1])),original_field,bounds_error=False,fill_value=1.301)
  specs=[]
  if key=='16':
   yy,xx=np.indices(field.shape)
   for flower in FLOWERS:
    poly,_=outline(flower,cx,cy,factor)
    h,_,_=flower_surface(dict(flower,disable_legacy_rim_cleanup=True),xx,yy,field,factor)
    specs.append((flower['name'],poly,RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),h,bounds_error=False,fill_value=1.301)))
  elif key in TRACES:
   for flower in TRACES[key]:specs.append((flower['name'],outline(flower,cx,cy,factor)[0],raw))
   if key=='14':
    for leaf in LEAVES:specs.append((leaf['name'],outline(leaf,cx,cy,factor)[0],raw))
  else:
   tips=natural_petals(d,inner,aperture,gold,cx,cy,factor)
   for i,p in enumerate(polygons(tips)):
    full=p.union(p.buffer(4.0).difference(inner).intersection(g['raw']))
    specs.append((f'source ornament crossing {i+1}',full,raw))
  allpoly=shapely.union_all([p for _,p,_ in specs]);restore=allpoly.buffer(.60)
  # Restore the original surrounding carving erased by the failed .45 mm
  # blanket subtraction, not a blank replacement band or a contour offset.
  orig=b.read_project_mesh(ROOT/f['model'],2);orig.apply_scale(s);orig.apply_translation([0,0,shift])
  restore_s=pscale(restore,s,s,origin=(0,0));inner_s=pscale(inner,s,s,origin=(0,0));full_s=pscale(allpoly,s,s,origin=(0,0))
  clear=pscale(architectural_hole(g,d),s,s,origin=(0,0)).buffer(-.001).difference(full_s)
  allowed=pscale(g['raw'],s,s,origin=(0,0)).buffer(.03).union(full_s)
  cutter=b.extrude(restore_s,.679,16);body=manifold(bad)-manifold(cutter)
  restored=(manifold(orig)^manifold(cutter))-manifold(b.extrude(inner_s,.679,16))
  restored=(restored^manifold(b.extrude(allowed,.679,16)))-manifold(b.extrude(clear,.679,16));body=body+restored
  records=[]
  if key in ('16','11','14'):
   genuine_profile,_,_=source_rim(dict(g,protected=shapely.GeometryCollection()),d)
   genuine_profile.apply_scale(s);genuine_profile.apply_translation([0,0,shift])
  for name,p,interp in specs:
   # Continuous original upper relief. No radial replacement, maximum with
   # a support plane, edge flattening, or subtraction margin is applied.
   def upper(xy):
    z=interp(np.c_[cy-xy[:,1]/factor,cx+xy[:,0]/factor])
    # Only the exterior seam reconnects to the unchanged neighboring carving.
    # Free over-mat petals retain the full source height all the way to tips.
    # Retain the original local socket-root relief as well as its folds.
    if key!='16':
     z=np.maximum(z,original(np.c_[cy-xy[:,1]/factor,cx+xy[:,0]/factor]))
    return np.maximum(z,1.301)
   # Lift only the underside as high as the original upper sculpture
   # permits, leaving a real 0.8 mm skin rather than a thick vertical skirt.
   x0,y0,x1,y1=p.bounds;gx,gy=np.meshgrid(np.arange(x0,x1,.10),np.arange(y0,y1,.10));gxy=np.c_[gx.ravel(),gy.ravel()]
   ins=shapely.contains_xy(p,gxy[:,0],gxy[:,1])&shapely.contains_xy(inner,gxy[:,0],gxy[:,1]);dist0=shapely.distance(shapely.points(gxy),inner.boundary)
   root_height=float(np.min(upper(gxy)[ins]-.85-dist0[ins]*np.tan(np.radians(30)))) if ins.any() else 1.30
   needs_support=root_height<.85
   root_height=max(.85,root_height)
   piece=height_solid(p,upper);piece=b.inter(piece,ramp_volume(p,inner,root_height))
   if key in ('16','11','14'):
    # Keep the full upper carving; remove its solid column-like edge walls.
    # Thickness grows inward from each irregular petal edge into the actual
    # carved body, not toward an added disk, post, cone or apron.
    piece=height_solid(p,upper,carved_underside=True,inner=inner)
    ps0=pscale(p,s,s,origin=(0,0));kernel=pscale(p.buffer(-2.5),s,s,origin=(0,0))
    body=body-manifold(b.extrude(ps0,.679,16))
    if not kernel.is_empty:body=body+((manifold(orig)^manifold(b.extrude(kernel,.679,16)))-manifold(b.extrude(inner_s,.679,16)))
    # Restore the genuine profile of the existing architectural moulding
    # behind the flower. It stays inside the source's carved footprint.
    body=body+(manifold(genuine_profile)^manifold(b.extrude(ps0,.679,16)))
    needs_support=True  # refine after auditing the actual exposed underside
   elif needs_support:
    # A thin source-shaped shell retains low tips that cannot meet the
    # requested slope without changing their upper sculpture. Such regions
    # require removable slicer supports; never quietly erase them.
    piece=b.union([piece,height_solid(p,upper,thin_shell=True)])
   # Bound only the original rail part to the original upper sculpture so
   # an old CAD moulding cannot pass through the restored flower bowl.
   cap=height_solid(p,upper);cap.apply_scale(s);cap.apply_translation([0,0,shift])
   ps=pscale(p,s,s,origin=(0,0));region=manifold(b.extrude(ps,.679,16));body=body-(region-manifold(cap))
   piece.apply_scale(s);piece.apply_translation([0,0,shift]);body=body+manifold(piece)
   sample=np.array(piece.triangles_center);n=piece.face_normals;over=shapely.contains_xy(inner_s.buffer(-.03),sample[:,0],sample[:,1]);angles=np.degrees(np.arcsin(np.clip(-n[:,2],0,1)));bad_area=float(piece.area_faces[(sample[:,2]>.70)&(n[:,2]<-.001)&(angles>60.2)].sum()) if key in ('16','11','14') else float(piece.area_faces[over&(n[:,2]<-.001)&(angles>60.2)].sum())
   if key in ('16','11','14'):needs_support=bad_area>.01
   # Upper source relief must clear the independently constructed underside.
   x0,y0,x1,y1=p.bounds;xx,yy=np.meshgrid(np.arange(x0,x1,.16),np.arange(y0,y1,.16));xy=np.c_[xx.ravel(),yy.ravel()];inside=shapely.contains_xy(p,xy[:,0],xy[:,1])&shapely.contains_xy(inner,xy[:,0],xy[:,1]);dist=shapely.distance(shapely.points(xy),inner.boundary);skin=upper(xy)-(root_height+dist*np.tan(np.radians(30)))
   vals=skin[inside]
   records.append(dict(name=name,petal_edge_thickness_mm=.75*s if key in ('16','11','14') else None,outline_area_mm2=p.area*s*s,overlap_area_mm2=p.intersection(inner).area*s*s,source_upper_height_range_mm=[float(upper(xy)[inside].min()*s+shift),float(upper(xy)[inside].max()*s+shift)] if inside.any() else [],source_clearance_above_reference_30deg_ramp_mm=float(vals.min()*s) if len(vals) else None,too_shallow_underside_area_mm2=bad_area,underside_root_height_mm=root_height,removable_support_required=needs_support,upper_surface_method='Original source sculpture; no support-driven top taper'))
  # Preserve the exact current hidden mechanical interfaces, including the
  # two relocated Portrait Oval sockets. No visible fitting tab is added.
  # The template contains the already fitted hidden socket roofs. Keep
  # those original small buried pieces, rather than build a visible cap.
  pos_final=r0['socket_positions_mm'];portrait=f['orientation']=='portrait';guards=b.inter(bad,b.union([b.box(5.0 if portrait else 7.2,7.2 if portrait else 5.0,5.02,0,p) for p in pos_final]));body=body+manifold(guards);body=body-manifold(b.extrude(clear,.679,16));cuts=b.union([b.rotate_mesh(b.socket((y,-x)),True) if portrait else b.socket((x,y)) for x,y in pos_final]);body=body-manifold(cuts)
  new=native(body);parts=sorted(new.split(only_watertight=False),key=lambda c:abs(c.volume),reverse=True)
  restored_roots=[]
  for fragment in parts[1:]:
   if fragment.volume>.001:
    assert fragment.volume<1.0,(slug,'unexpected detached ornament',fragment.volume)
    lo,hi=fragment.bounds[:,:2];local=shapely.box(*(np.r_[lo-2.8,hi+2.8]))
    root=(manifold(orig)^manifold(b.extrude(local,.679,1.31)))-manifold(b.extrude(inner_s,.679,16))
    body=body+root;restored_roots.append({'fragment_mm3':float(fragment.volume),'source_root_bbox':list(local.bounds)})
  if restored_roots:
   new=native(body);parts=sorted(new.split(only_watertight=False),key=lambda c:abs(c.volume),reverse=True)
  assert sum(c.volume for c in parts[1:] if c.volume>0)<.001,(slug,'detached positive carving remains')
  residue=sum(abs(c.volume) for c in parts[1:]);print('PARTS',slug,[(float(c.volume),c.bounds.tolist()) for c in parts[1:] if abs(c.volume)>.001],flush=True);(q/'feature-diagnostics.json').write_text(json.dumps(records,indent=2));assert residue<.75,(slug,'disconnected',residue);new=b.check(parts[0],'restored original carving')
  assert abs(b.inter(new,mat).volume)<.003
  mounted=new.copy();mounted.apply_translation([0,0,b.MATE]);assert abs(b.inter(mounted,back).volume)<.015,(slug,'back interference')
  for pos in pos_final:
   roof=b.box(2,3.9,.15,4.85,pos) if portrait else b.box(3.9,2,.15,4.85,pos)
   assert abs(b.inter(new,roof).volume-roof.volume)<.003,(slug,'socket roof',pos)
  assert abs(b.inter(new,b.extrude(aperture.buffer(.62),-.1,16)).volume)<.003
  with ZipFile(template) as z:files={n:z.read(n) for n in z.namelist() if not n.endswith('.gcode') and 'slice_info' not in n}
  files['3D/Objects/object_2.model']=b.write_mesh(new,2)
  settings=json.loads(files['Metadata/project_settings.config'])
  supports_required=any(x['removable_support_required'] for x in records)
  settings.update(enable_support='0',support_type='tree(auto)',support_threshold_angle='30',support_on_build_plate_only='0',support_filament='2',support_interface_filament='2',support_top_z_distance='0.08' if slug=='landscape-oval' else '0.16',support_bottom_z_distance='0.08' if slug=='landscape-oval' else '0.16',bridge_no_support='0' if slug=='landscape-oval' else '1',brim_type='no_brim')
  files['Metadata/project_settings.config']=json.dumps(settings,indent=2).encode()
  cfg=E.fromstring(files['Metadata/model_settings.config'])
  obj=cfg.find("object[@id='3']")
  support_meta=obj.find("metadata[@key='enable_support']")
  if support_meta is None:support_meta=E.SubElement(obj,'metadata',key='enable_support')
  support_meta.set('value','1' if supports_required else '0')
  cfg.find("object[@id='3']/part[@id='2']/mesh_stat").set('face_count',str(len(new.faces)));cfg.find("plate/metadata[@key='plater_name']").set('value',f['name']+' · restored carving REVIEW');files['Metadata/model_settings.config']=E.tostring(cfg,xml_declaration=True,encoding='UTF-8')
  with ZipFile(target,'w',ZIP_DEFLATED) as z:
   for n,v in files.items():z.writestr(n,v)
  with ZipFile(template) as z,ZipFile(target) as zz:assert all(z.read(f'3D/Objects/object_{i}.model')==zz.read(f'3D/Objects/object_{i}.model') for i in (1,4))
 for mesh,name in [(new,'front-ornament'),(mat,'mat'),(back,'back')]:mesh.export(q/(name+'.stl'))
 rec=dict(design=f['name'],slug=slug,project=str(target),project_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),template=str(template),template_sha256=hashlib.sha256(template.read_bytes()).hexdigest(),original_sculpture_source=str(ROOT/f['model']),changed=changed,natural_carving_scale=r0['natural_carving_scale'],existing_back_compatible=r0['existing_back_compatible'],mat_and_back_bytes_unchanged=True,photo_aperture_unchanged=True,dimensions_mm=np.ptp(new.bounds,axis=0).tolist(),socket_positions_mm=r0['socket_positions_mm'],features=records,restored_original_low_roots=restored_roots if changed else [],removable_support_required=any(x.get('removable_support_required') for x in records),physical_validation_passed=False,user_visual_review_pending=True,print_submitted=False,published=False)
 (q/'checks.json').write_text(json.dumps(rec,indent=2)+'\n');print('BUILT',f['name'],json.dumps(records),flush=True)

if __name__=='__main__':
 for f,d in zip(CAT,DS):
  if len(sys.argv)==1 or f['slug'] in sys.argv[1:]:one(f,d)
