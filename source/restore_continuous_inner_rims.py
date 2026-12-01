"""Restore the existing narrow source-aligned moulding independently of ornament masks.
Local review only. Retain prior sculpture, mat, back, and print settings.
"""
import sys,json,hashlib
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np,shapely,trimesh as tm
from lxml import etree as E
from paths import ROOT
import build_catalog as b
from remove_false_bottom_rails import manifold,native
import manifold3d as md
from audit_frame_rail_extensions import CAT,DS,geometry
from source_rim_geometry import architectural_hole
from shapely.affinity import scale as pscale
from build_floral_rococo import drawing,choose_geometry
from sculpt_botanical_petals import FLOWERS
from sculpt_organic_frame_revision import TRACES,LEAVES,outline
from repair_sloped_petal_overhangs import natural_petals,polygons

PREV=ROOT/'build/restored-carving-2026-11-22'
OUT=ROOT/'build/continuous-rim-2026-11-22';OUT.mkdir(parents=True,exist_ok=True)

def continuous_rim(hole,profile):
 # Sweep the existing 1.8 mm bead/cove profile around the architecture.
 # Flower and source-image segmentation masks never clip this component.
 n=2048;t=np.linspace(0,2*np.pi,n,endpoint=False)
 rays=shapely.linestrings(np.stack([np.zeros((n,2)),250*np.c_[np.cos(t),np.sin(t)]],axis=1))
 vv=[]
 for off,z in profile:
  hits=shapely.intersection(hole.buffer(off,join_style=1).boundary,rays)
  xy=shapely.get_coordinates(hits)
  assert len(xy)==n
  vv.append(np.c_[xy,np.full(n,z)])
 vv.extend([np.c_[vv[0][:,:2],np.full(n,.680000007)],np.c_[vv[-1][:,:2],np.full(n,.680000007)]])
 ff=[]
 def strip(i,j):
  a=np.arange(n);c=(a+1)%n
  ff.extend(np.c_[i*n+a,i*n+c,j*n+c]);ff.extend(np.c_[i*n+a,j*n+c,j*n+a])
 for i in range(len(profile)-1):strip(i,i+1)
 strip(len(profile),0);strip(len(profile)-1,len(profile)+1);strip(len(profile)+1,len(profile))
 mesh=tm.Trimesh(np.vstack(vv),np.asarray(ff));mesh.fix_normals();assert mesh.is_volume
 return mesh

def one(f,d):
 slug=f['slug'];q=OUT/slug;q.mkdir(exist_ok=True);oldrec=json.loads((PREV/slug/'checks.json').read_text());oldp=Path(oldrec['project']);s=oldrec['natural_carving_scale'];g=geometry(f,d);hole=architectural_hole(g,d)
 # The earlier CAD reserve also removed the rail at the mat perimeter.
 # A rim placed inside either cleared reserve would float over exposed mat.
 # Follow their union, so the bead rejoins the actual carved rail instead.
 reserve=g['a'].buffer(6.5,join_style=2 if d['shape'] in ['rectangle','octagon'] else 1)
 if f['slug'] not in ('botanical-garland','segmental-arch','acanthus-gallery'):
  hole=reserve
 profile=d['moulding_profile'];assert max(x[0] for x in profile)==1.8
 rim=continuous_rim(hole,profile);rim.apply_scale(s);rim.apply_translation([0,0,.680000007*(1-s)])
 mat,old,back=[b.read_project_mesh(oldp,i) for i in (1,2,4)]
 cuts=b.union([b.rotate_mesh(b.socket((y,-x)),True) if f['orientation']=='portrait' else b.socket((x,y)) for x,y in oldrec['socket_positions_mm']])
 rim=b.diff(rim,cuts)
 protected=shapely.GeometryCollection()
 if d.get('petal_overlap_regions_mm'):
  rgb,gold,solid,pix,cx,cy,f0=drawing(d);factor=choose_geometry(d,pix,f0,g['a'])[5];key=d['id'][:2]
  if key=='16':protected=shapely.union_all([outline(ff,cx,cy,factor)[0] for ff in FLOWERS])
  elif key in TRACES:protected=shapely.union_all([outline(ff,cx,cy,factor)[0] for ff in TRACES[key]+(LEAVES if key=='14' else [])])
  else:
   tips=natural_petals(d,reserve,g['a'],gold,cx,cy,factor)
   protected=shapely.union_all([pp.union(pp.buffer(4).difference(reserve).intersection(g['raw'])) for pp in polygons(tips)])
 # Reveal the bead/cove at the original narrow rail, without height-capping
 # any full flower or its restored root. Keeping an old relief height field
 # over this band buries the moulding, even when the solid exists underneath.
 cleanband=hole.buffer(1.8,join_style=1).difference(hole).difference(protected.buffer(.10))
 if f['slug'] in ('segmental-arch','acanthus-gallery'):cleanband=shapely.GeometryCollection()
 cleanband=pscale(cleanband,s,s,origin=(0,0));protected=pscale(protected,s,s,origin=(0,0))
 (q/'protected-flowers.wkt').write_text(protected.wkt)
 before=manifold(old);R=manifold(rim)
 if not protected.is_empty:R=R-(manifold(b.extrude(protected,.679,16))-before)
 rim=native(R)
 cleaner=manifold(b.extrude(cleanband,.679,16)) if not cleanband.is_empty else md.Manifold()
 patch=shapely.GeometryCollection()
 if f['slug'] not in ('botanical-garland','segmental-arch','acanthus-gallery'):
  # Recover only the original authored inner architecture deleted by the
  # over-broad empty-space cleanup; never synthesize a rectangular apron.
  local=architectural_hole(g,d).buffer(2.0).difference(reserve).difference(pscale(protected,1/s,1/s,origin=(0,0)).buffer(.1)).intersection(g['raw'])
  patch=pscale(local,s,s,origin=(0,0))
  source=b.read_project_mesh(ROOT/f['model'],2);source.apply_scale(s);source.apply_translation([0,0,.680000007*(1-s)])
  recovered=(manifold(source)^manifold(b.extrude(patch,.679,16)))-manifold(cuts)
 else:recovered=None
 combined=before+(recovered if recovered is not None else md.Manifold())
 combined=(combined-cleaner)+R;new=native(combined);assert new.is_volume and new.is_watertight
 components=sorted(new.split(),key=lambda c:c.volume,reverse=True);roots=[]
 # Preserve small original carved stems crossing the bead. Restore their
 # existing attachment from the previous mesh rather than drop the fragment
 # or grow a new ledge under it.
 for fragment in components[1:]:
  if fragment.volume>.00001:
   assert fragment.volume<1.,(slug,'substantial ornament detached',fragment.volume)
   low,high=fragment.bounds[:,:2];rootpoly=shapely.box(*(np.r_[low-2.,high+2.]))
   combined=combined+(before^manifold(b.extrude(rootpoly,.679,16)));roots.append({'fragment_mm3':float(fragment.volume),'original_root_region':list(rootpoly.bounds)})
 new=native(combined);components=sorted(new.split(),key=lambda c:c.volume,reverse=True)
 assert sum(abs(c.volume) for c in components[1:])<.00001,(slug,'rim not joined to frame',[(c.volume,c.bounds.tolist()) for c in components if abs(c.volume)>.00001])
 art=combined;removed=abs((before-art).volume());missing=abs((R-art).volume());added=abs((art-before).volume());assert missing<.001,(slug,removed,missing,added)
 flower_change=abs(((before-art)^manifold(b.extrude(protected,.679,16))).volume()) if not protected.is_empty else 0.;assert flower_change<.001,(slug,'flower removed',flower_change)
 mat_overlap=abs(b.inter(new,mat).volume);assert mat_overlap<.003,(slug,'mat overlap',mat_overlap)
 assert abs(b.inter(new,b.extrude(g['a'].buffer(.62),-.1,16)).volume)<.003
 mounted=new.copy();mounted.apply_translation([0,0,b.MATE]);interference=abs(b.inter(mounted,back).volume);assert interference<.015,(slug,'back interference',interference)
 target=q/(slug+'-Continuous-Rim.3mf')
 with ZipFile(oldp) as z:files={n:z.read(n) for n in z.namelist() if not n.endswith('.gcode') and 'slice_info' not in n}
 files['3D/Objects/object_2.model']=b.write_mesh(new,2)
 cfg=E.fromstring(files['Metadata/model_settings.config']);cfg.find("object[@id='3']/part[@id='2']/mesh_stat").set('face_count',str(len(new.faces)));cfg.find("plate/metadata[@key='plater_name']").set('value',f['name']+' · continuous inner rim REVIEW');files['Metadata/model_settings.config']=E.tostring(cfg,xml_declaration=True,encoding='UTF-8')
 with ZipFile(target,'w',ZIP_DEFLATED) as z:
  for n,v in files.items():z.writestr(n,v)
 with ZipFile(oldp) as z,ZipFile(target) as zz:assert all(z.read(f'3D/Objects/object_{i}.model')==zz.read(f'3D/Objects/object_{i}.model') for i in (1,4))
 for name,m in [('mat',mat),('front-ornament',new),('back',back)]:m.export(q/(name+'.stl'))
 rim.export(q/'reference-rim.stl')
 r=dict(oldrec);[r.pop(k,None) for k in ['slice_input_sha256','slicer_return_code','plates','exported_mesh_checks','profile_only_changes']]
 r.update(project=str(target),project_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),previous_project=str(oldp),previous_project_sha256=hashlib.sha256(oldp.read_bytes()).hexdigest(),template=str(oldp),template_sha256=hashlib.sha256(oldp.read_bytes()).hexdigest(),changed=True,rim_correction=True,dimensions_mm=np.ptp(new.bounds,axis=0).tolist(),rim_checks=dict(profile_mm=profile,source_contour='Existing source architecture and actual CAD mat reserve; no flower or raster-footprint mask',rail_material_replaced_mm3=removed,flower_material_removed_mm3=flower_change,missing_reference_rim_mm3=missing,restored_rim_mm3=added,mat_interference_mm3=mat_overlap,back_interference_mm3=interference,single_connected_ornament=True,original_stem_roots_preserved=roots),print_submitted=False,published=False,user_visual_review_pending=True,physical_validation_passed=False)
 (q/'checks.json').write_text(json.dumps(r,indent=2)+'\n');print('RIM RESTORED',slug,json.dumps(r['rim_checks']),flush=True)
if __name__=='__main__':
 for f,d in zip(CAT,DS):
  if len(sys.argv)==1 or f['slug'] in sys.argv[1:]:one(f,d)
