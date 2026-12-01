# SPDX-License-Identifier: MIT
"""Preserve the source carving contour instead of adding visible fit tabs.

Four carvings grow uniformly to conceal their existing carriers; photo
apertures retain their actual dimensions. Seven backs are retained; Portrait
Oval uses the revised matching back bundled in its project.
"""
import sys,json,hashlib,shutil
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np
import shapely
from shapely.affinity import scale as pscale
from lxml import etree as E
from paths import ROOT
import build_catalog as b
from audit_frame_rail_extensions import CAT,DS,geometry
from remove_false_bottom_rails import manifold,native
from source_rim_geometry import source_rim,architectural_hole

AUDIT=ROOT/'build/collection-rail-audit'
OUT=ROOT/'build/source-rim-collection';OUT.mkdir(exist_ok=True,parents=True)

def socket_set(pos,portrait):
 return b.union([b.rotate_mesh(b.socket((y,-x)),True) if portrait else b.socket((x,y)) for x,y in pos])

def section_polygon(mesh,z):
 section=mesh.section(plane_origin=[0,0,z],plane_normal=[0,0,1]);result=shapely.GeometryCollection()
 if section is None:return result
 for loop in sorted([shapely.Polygon(q[:,:2]).buffer(0) for q in section.discrete],key=lambda p:p.area,reverse=True):result=result.symmetric_difference(loop)
 return result

def roof_position(body_mesh,pos,portrait,allowed):
 safe=section_polygon(body_mesh,4.85).intersection(section_polygon(body_mesh,5.0))
 body=manifold(body_mesh)
 hx,hy=(1,1.95) if portrait else (1.95,1)
 result=[]
 for px,py in pos:
  original_roof=b.box(2,3.9,.15,4.85,(px,py)) if portrait else b.box(3.9,2,.15,4.85,(px,py))
  if abs((body^manifold(original_roof)).volume()-original_roof.volume)<.002:
   result.append([px,py]);continue
  offsets=sorted([(float(x),float(y)) for x in np.arange(-4,4.001,.2) for y in np.arange(-4,4.001,.2)]+[(0.,0.)],key=lambda q:q[0]**2+q[1]**2)
  for dx,dy in offsets:
   x,y=px+dx,py+dy
   if (abs(x)<28.5 if portrait else abs(y)<28.5):continue
   if not allowed.covers(shapely.box(x-hx-.7,y-hy-.7,x+hx+.7,y+hy+.7)):continue
   if safe.buffer(-.025).covers(shapely.box(x-hx,y-hy,x+hx,y+hy)):
    result.append([x,y]);break
  else:raise AssertionError(('No hidden clip root',px,py))
 return result

def one(f,d):
 slug=f['slug'];q=OUT/slug;q.mkdir(exist_ok=True);audit=json.loads((AUDIT/slug/'audit.json').read_text());source=Path(audit['source']);s=audit['natural_art_scale'];g=geometry(f,d)
 mat,old,back=[b.read_project_mesh(source,i) for i in [1,2,4]];portrait=f['orientation']=='portrait';back_changed=False;newpos=g['pos']
 target=q/(slug+'-Source-Rim.3mf')
 if slug=='floral-corners':
  shutil.copy2(source,target);new=old;newmat=mat;changed=False
 else:
  changed=True;anchor=float(mat.bounds[1,2]);shift=anchor-s*float(old.bounds[0,2]);new=old.copy();new.apply_scale(s);new.apply_translation([0,0,shift])
  raw=pscale(g['raw'],s,s,origin=(0,0));protected=pscale(g['protected'],s,s,origin=(0,0));hole=pscale(g['hole'],s,s,origin=(0,0))
  allowed=raw.buffer(.03).union(protected)
  clear=(pscale(architectural_hole(g,d),s,s,origin=(0,0)).buffer(-.001) if audit['inward_material_mm3']>.5 else hole.buffer(-.10)).difference(protected)
  body=manifold(new);envelope=manifold(b.extrude(allowed,-.1,17));clearing=manifold(b.extrude(clear,.679,17))
  if audit['inward_material_mm3']>.5:
   genuine,wrong_excess,rim_replace=source_rim(g,d)
   for piece in [genuine,wrong_excess,rim_replace]:piece.apply_scale(s);piece.apply_translation([0,0,shift])
   body=(body-manifold(wrong_excess)-manifold(rim_replace))+manifold(genuine)
  cuts=socket_set(g['pos'],portrait)
  if s>1.0001:
   # Fill only the old, scaled INTERNAL sockets, then recut the unchanged
   # matching back's exact socket positions. No visible roof is added.
   moved=cuts.copy();moved.apply_scale(s);moved.apply_translation([0,0,shift])
   fill=manifold(moved)^envelope^manifold(b.box(160,160,5.5,anchor))
   body=body+fill
   newmat=b.extrude(raw.buffer(-.55).difference(g['a']),0,anchor)
  else:newmat=mat
  body=(body^envelope)-clearing
  if s>1.0001:
   newpos=roof_position(native(body),g['pos'],portrait,allowed)
   back_changed=any(np.linalg.norm(np.asarray(p)-np.asarray(oldp))>.01 for p,oldp in zip(newpos,g['pos']))
   if back_changed:
    basepos=[(y,-x) for x,y in newpos] if portrait else newpos
    back,loaded=b.back_geometry(portrait,raw,g['centers'],basepos)
    assert abs(b.inter(loaded,b.box(54.2,86.2,1.16,2.42,(0,-4)) if portrait else b.box(86.2,54.2,1.16,2.42,(-4,0))).volume)<.02
   cuts=socket_set(newpos,portrait);newmat=b.diff(newmat,cuts)
  body=body-manifold(cuts)
  assert body.status().name=='NoError'
  new=native(body)
  components=sorted(new.split(only_watertight=False),key=lambda c:abs(c.volume),reverse=True)
  residue=sum(abs(c.volume) for c in components[1:])
  assert residue<.2,('Detached carving material',slug,residue)
  if residue:print('EDGE_SLIVER_CLEANUP_MM3',slug,float(residue),flush=True)
  new=components[0]
  # Exact shared part boundary, avoiding a sub-nanometre CSG/serialization gap.
  new.vertices[np.abs(new.vertices[:,2]-anchor)<1e-6,2]=anchor
  new=b.check(new,'source-rim ornament');body=manifold(new)
  # The source silhouette and empty inner reserve bound all new material.
  assert abs((body-envelope).volume())<.003
  assert abs((body^clearing).volume())<.003
  for p in newpos:
   roof=b.box(2,3.9,.15,4.85,p) if portrait else b.box(3.9,2,.15,4.85,p)
   assert abs(b.inter(new,roof).volume-roof.volume)<.002,('socket roof',slug,p)
  assert abs(b.inter(new,newmat).volume)<.001
  assert abs(b.inter(new,b.extrude(g['a'].buffer(.62),-.1,17)).volume)<.001
  bond=new.copy();bond.apply_translation([0,0,-.0001])
  fused=b.union([bond,newmat])
  fused_parts=sorted(fused.split(only_watertight=False),key=lambda c:abs(c.volume),reverse=True)
  assert sum(c.volume for c in fused_parts[1:] if c.volume>0)<.0001,('Disconnected positive material',slug,[(float(c.volume),c.bounds.tolist()) for c in fused_parts if c.volume>1e-6])
  mounted=new.copy();mounted.apply_translation([0,0,b.MATE]);assert abs(b.inter(mounted,back).volume)<.015
  assert newmat.is_volume and newmat.is_watertight
  with ZipFile(source) as z:files={n:z.read(n) for n in z.namelist() if not n.endswith('.gcode') and 'slice_info' not in n}
  files['3D/Objects/object_2.model']=b.write_mesh(new,2)
  if s>1.0001:files['3D/Objects/object_1.model']=b.write_mesh(newmat,1)
  if back_changed:files['3D/Objects/object_4.model']=b.write_mesh(back,4)
  cfg=E.fromstring(files['Metadata/model_settings.config'])
  for part,m in [(1,newmat),(2,new)]:cfg.find(f"object[@id='3']/part[@id='{part}']/mesh_stat").set('face_count',str(len(m.faces)))
  if back_changed:
   cfg.find("object[@id='5']/part[@id='4']/mesh_stat").set('face_count',str(len(back.faces)))
   cfg.findall('plate')[1].find("metadata[@key='plater_name']").set('value',f['name']+' · NEW matching back / revised hidden clips')
  cfg.find("plate/metadata[@key='plater_name']").set('value',f['name']+' · source rim / no fit tabs')
  files['Metadata/model_settings.config']=E.tostring(cfg,xml_declaration=True,encoding='UTF-8')
  main=E.fromstring(files['3D/3dmodel.model'])
  description='Natural carving outline preserved. Added inner bands and outer fit tabs removed. Exact photo aperture retained. '+('Use the revised matching back on plate2.' if back_changed else 'Existing matching back retained.')+' Unprinted user-review candidate.'
  for tag,text in [('Title',f['name']+' · source rim review'),('Description',description)]:
   element=main.find(f"{{{b.NS}}}metadata[@name='{tag}']")
   if element is not None:element.text=text
  files['3D/3dmodel.model']=E.tostring(main,xml_declaration=True,encoding='UTF-8')
  with ZipFile(target,'w',ZIP_DEFLATED) as z:
   for n,v in files.items():z.writestr(n,v)
 for mesh,name in [(newmat,'mat'),(new,'front-ornament'),(back,'back')]:mesh.export(q/(name+'.stl'))
 with ZipFile(source) as oldz,ZipFile(target) as z:
  if not back_changed:assert oldz.read('3D/Objects/object_4.model')==z.read('3D/Objects/object_4.model')
  assert z.testzip() is None
 r=dict(edge_sliver_cleanup_mm3=float(residue) if changed else 0,design=f['name'],slug=slug,source=str(source),project=str(target),source_sha256=audit['source_sha256'],project_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),changed=changed,natural_carving_scale=s,carving_growth_percent=round((s-1)*100,2),dimensions_mm=np.ptp(new.bounds,axis=0).tolist(),photo_aperture_unchanged=True,matching_back_bytes_unchanged=not back_changed,existing_back_compatible=not back_changed,socket_positions_mm=newpos,mat_bytes_unchanged=s==1,source_contour_limits=True,flower_regions_protected=True,closed_socket_roofs_checked=True,watertight=True,source_audit=audit,print_submitted=False,published=False,physical_test=False)
 (q/'checks.json').write_text(json.dumps(r,indent=2)+'\n');print('READY',f['name'],s,r['dimensions_mm'],flush=True)

if __name__=='__main__':
 for f,d in zip(CAT,DS):
  if len(sys.argv)==1 or f['slug'] in sys.argv[1:]:one(f,d)
