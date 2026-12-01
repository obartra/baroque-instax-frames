"""Keep the restored moulding below the existing complete flower geometry."""
import sys,json,hashlib
from zipfile import ZipFile,ZIP_DEFLATED
import shapely
from lxml import etree as E
from paths import ROOT
import build_catalog as b
from remove_false_bottom_rails import manifold,native
from restore_continuous_inner_rims import OUT,CAT
for f in CAT:
 if len(sys.argv)>1 and f['slug'] not in sys.argv[1:]:continue
 q=OUT/f['slug'];r=json.loads((q/'checks.json').read_text());p=q/(f['slug']+'-Continuous-Rim.3mf');protected=shapely.from_wkt((q/'protected-flowers.wkt').read_text()) if (q/'protected-flowers.wkt').exists() else shapely.GeometryCollection()
 from pathlib import Path
 r['template_sha256']=hashlib.sha256(Path(r['template']).read_bytes()).hexdigest()
 if not protected.is_empty:
  new=b.read_project_mesh(p,2);old=b.read_project_mesh(r['previous_project'],2);before=manifold(old);body=manifold(new);region=manifold(b.extrude(protected,.679,16));extra=(body-before)^region;volume=abs(extra.volume());body=body-extra;result=native(body)
  lost=abs(((before-body)^region).volume());raised=abs(((body-before)^region).volume());assert lost<.003 and raised<.003,(f['slug'],lost,raised)
  assert sum(abs(c.volume) for c in sorted(result.split(),key=lambda c:c.volume,reverse=True)[1:])<.00001
  with ZipFile(p) as z:files={n:z.read(n) for n in z.namelist()}
  files['3D/Objects/object_2.model']=b.write_mesh(result,2);cfg=E.fromstring(files['Metadata/model_settings.config']);cfg.find("object[@id='3']/part[@id='2']/mesh_stat").set('face_count',str(len(result.faces)));files['Metadata/model_settings.config']=E.tostring(cfg,xml_declaration=True,encoding='UTF-8')
  with ZipFile(p,'w',ZIP_DEFLATED) as z:
   for n,v in files.items():z.writestr(n,v)
  result.export(q/'front-ornament.stl');reference=b.read_project_mesh(p,2) # reference is separately limited below
  import trimesh as tm
  ref=tm.load(q/'reference-rim.stl');ref=native(manifold(ref)-extra);ref.export(q/'reference-rim.stl')
  r['rim_checks']['flower_material_added_mm3']=raised;r['rim_checks']['flower_material_removed_mm3']=lost;r['rim_checks']['bead_removed_where_above_original_flowers_mm3']=volume;r['rim_checks']['flower_preservation_rule']='Previous complete flower solid retained; rim cannot replace or raise any visible petal surface'
 else:r['rim_checks']['flower_preservation_rule']='No affected over-mat flower patches'
 r['project_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
 for k in ['slice_input_sha256','slicer_return_code','plates','exported_mesh_checks']:r.pop(k,None)
 (q/'checks.json').write_text(json.dumps(r,indent=2)+'\n');print('FLOWERS PRESERVED',f['slug'],r['rim_checks'].get('bead_removed_where_above_original_flowers_mm3',0),flush=True)
