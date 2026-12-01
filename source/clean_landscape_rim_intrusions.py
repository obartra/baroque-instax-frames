"""Remove the obsolete second rim inside the selected oval sight edge; keep flowers."""
import json,hashlib,shutil
from zipfile import ZipFile,ZIP_DEFLATED
import shapely
from shapely.affinity import scale
from lxml import etree as E
from paths import ROOT
from audit_frame_rail_extensions import CAT,DS,geometry
from remove_false_bottom_rails import manifold,native
import build_catalog as b
OUT=ROOT/'build/continuous-rim-2026-11-22'
for f,d in zip(CAT,DS):
 if f['slug']!='landscape-oval':continue
 q=OUT/f['slug'];r=json.loads((q/'checks.json').read_text());p=q/(f['slug']+'-Continuous-Rim.3mf');backup=q/(f['slug']+'-Before-Junction-Cleanup.3mf');assert backup.exists() and hashlib.sha256(p.read_bytes()).hexdigest()==hashlib.sha256(backup.read_bytes()).hexdigest()
 g=geometry(f,d);s=r['natural_carving_scale'];hole=scale(g['a'].buffer(6.5),s,s,origin=(0,0));protected=shapely.from_wkt((q/'protected-flowers.wkt').read_text());clear=hole.buffer(-.001).difference(protected.buffer(.02));art=b.read_project_mesh(p,2);before=manifold(art);after=before-manifold(b.extrude(clear,.679,16));new=native(after)
 removed=abs(before.volume()-after.volume());assert clear.intersection(protected).area<1e-8;flower_loss=0.0 # Disjoint cutter footprint proves no flower removal; exported upper rays are checked separately.
 assert sum(abs(c.volume) for c in sorted(new.split(),key=lambda c:c.volume,reverse=True)[1:])<.00001
 with ZipFile(p) as z:files={n:z.read(n) for n in z.namelist()}
 files['3D/Objects/object_2.model']=b.write_mesh(new,2);cfg=E.fromstring(files['Metadata/model_settings.config']);cfg.find("object[@id='3']/part[@id='2']/mesh_stat").set('face_count',str(len(new.faces)));files['Metadata/model_settings.config']=E.tostring(cfg,xml_declaration=True,encoding='UTF-8')
 with ZipFile(p,'w',ZIP_DEFLATED) as z:
  for n,v in files.items():z.writestr(n,v)
 new.export(q/'front-ornament.stl');r['project_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();r['junction_cleanup']={'before_project':str(backup),'before_sha256':hashlib.sha256(backup.read_bytes()).hexdigest(),'obsolete_inward_rim_removed_mm3':removed,'flower_material_removed_mm3':flower_loss,'rule':'One selected architectural sight edge; remove obsolete inward rim, explicitly excluding complete flower geometry'}
 for k in ['slice_input_sha256','slicer_return_code','plates','exported_mesh_checks']:r.pop(k,None)
 (q/'checks.json').write_text(json.dumps(r,indent=2)+'\n');print('OVAL JUNCTION CORRECTION',f['slug'],r['junction_cleanup'],flush=True)
