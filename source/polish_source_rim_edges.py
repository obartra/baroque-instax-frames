# SPDX-License-Identifier: MIT
"""Remove only old border slivers inside the corrected architectural opening."""
import json,hashlib,sys
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np
from lxml import etree as E
from shapely.affinity import scale
from paths import ROOT
import build_catalog as b
from audit_frame_rail_extensions import CAT,DS,geometry
from source_rim_geometry import architectural_hole
from remove_false_bottom_rails import manifold,native

for f,d in zip(CAT,DS):
 q=ROOT/'build/source-rim-collection'/f['slug'];r=json.loads((q/'checks.json').read_text())
 if r['source_audit']['inward_material_mm3']<=.5:continue
 if r.get('architectural_inner_edge_polished'):continue
 g=geometry(f,d);s=r['natural_carving_scale'];clear=scale(architectural_hole(g,d),s,s,origin=(0,0)).buffer(-.001).difference(scale(g['protected'],s,s,origin=(0,0)))
 p=q/(f['slug']+'-Source-Rim.3mf');mat,old,back=[b.read_project_mesh(p,i) for i in [1,2,4]]
 cutter=manifold(b.extrude(clear,.679,17));body=manifold(old)-cutter;new=native(body)
 parts=sorted(new.split(only_watertight=False),key=lambda c:abs(c.volume),reverse=True);residue=sum(abs(c.volume) for c in parts[1:]);assert residue<.01,(f['name'],residue)
 new=b.check(parts[0],'polished ornament');new.vertices[np.abs(new.vertices[:,2]-mat.bounds[1,2])<1e-6,2]=mat.bounds[1,2]
 assert new.volume<=old.volume+.001 and abs(b.inter(new,mat).volume)<.001
 assert abs(b.inter(new,b.extrude(g['a'].buffer(.62),-.1,17)).volume)<.001
 for pos in r['socket_positions_mm']:
  roof=b.box(2,3.9,.15,4.85,pos) if f['orientation']=='portrait' else b.box(3.9,2,.15,4.85,pos)
  assert abs(b.inter(new,roof).volume-roof.volume)<.002
 with ZipFile(p) as z:files={n:z.read(n) for n in z.namelist()}
 files['3D/Objects/object_2.model']=b.write_mesh(new,2)
 cfg=E.fromstring(files['Metadata/model_settings.config']);cfg.find("object[@id='3']/part[@id='2']/mesh_stat").set('face_count',str(len(new.faces)));files['Metadata/model_settings.config']=E.tostring(cfg,xml_declaration=True,encoding='UTF-8')
 temporary=p.with_suffix('.tmp')
 with ZipFile(temporary,'w',ZIP_DEFLATED) as z:
  for n,v in files.items():z.writestr(n,v)
 temporary.replace(p);new.export(q/'front-ornament.stl')
 for key in ['slice_input_sha256','plates','exported_contour_audit','revised_back_fit_tests']:r.pop(key,None)
 r.update(project_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),architectural_inner_edge_polished=True,polish_removed_mm3=float(old.volume-new.volume))
 (q/'checks.json').write_text(json.dumps(r,indent=2)+'\n');print('POLISHED',f['name'],r['polish_removed_mm3'],flush=True)
