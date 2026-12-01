"""Continuous whole-scale packing proposal with source-sized lower primary group."""
import json,hashlib,shutil
import numpy as np,trimesh as tm,shapely,manifold3d as md
from paths import ROOT
from remove_false_bottom_rails import manifold,native
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-carved-centres-v4-2026-11-23';OUT.mkdir(exist_ok=True)
BASE=ROOT/'build/botanical-carved-centres-v2-2026-11-22';PRIMARY=ROOT/'build/botanical-primary-scale-study-v2-2026-11-22'
def load64(path):
 d=np.load(path);return tm.Trimesh(d['vertices'],d['faces'],process=False)
for i in [1,2]:
 primaries=[];polys=[];frozen={}
 for j in [1,2,3]:
  path=PRIMARY/f'flower-{i}-primary-scale-{j}.stl';shutil.copyfile(path,OUT/path.name);assert path.read_bytes()==(OUT/path.name).read_bytes();frozen[path.name]=hashlib.sha256(path.read_bytes()).hexdigest();mesh=tm.load(path);primaries.append(mesh);polys.append(shapely.union_all(shapely.polygons(mesh.triangles[:,:,:2])))
 domain=shapely.union_all(polys);core=load64(BASE/f'flower-{i}-original-core.npz');parts=[core];removed=[]
 for path in sorted(BASE.glob(f'flower-{i}-scale-*.npz')):
  mesh=load64(path);projection=shapely.union_all(shapely.polygons(mesh.triangles[:,:,:2]));overlap=projection.intersection(domain).area
  parts.append(mesh)
 mesh=native(md.Manifold.batch_boolean([manifold(m) for m in parts+primaries],md.OpType.Add));mesh.export(OUT/f'flower-{i}-seedhead.stl');fig,axs=plt.subplots(2,3,figsize=(15,9),dpi=170)
 for row,m,label in zip(axs,[tm.load(BASE/f'flower-{i}-seedhead.stl'),mesh],['Graded V2 control','V4 whole-scale continuous packing']):
  for ax,(e,a,l) in zip(row,[(90,-90,None),(25,-120,None),(90,-90,[.94,0,.342])]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(label)
 fig.suptitle(f'Flower {i} · whole-centre proposal · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/f'flower-{i}-comparison.png');plt.close(fig)
 (OUT/f'flower-{i}-study.json').write_text(json.dumps({'status':'UNAPPROVED whole-centre proposal, new anatomy not inherited approval','graded_base_sha256':hashlib.sha256((BASE/f'flower-{i}-seedhead.stl').read_bytes()).hexdigest(),'frozen_primary_files':frozen,'removed_whole_scale_primitives':removed,'packing_change':'Retain all graded scale solids and union with source-sized primaries. Natural actual 3D overlap determines visible margins; no XY deletion of neighboring graded cells.','no_vertical_cut_masks':True,'ful_1_3_overlap_only':i==1,'flr_1_3_disjoint':i==2,'source_p1_internal_fold_uncertain_not_yet_resolved':i==2,'mesh_sha256':hashlib.sha256((OUT/f'flower-{i}-seedhead.stl').read_bytes()).hexdigest(),'printed':False},indent=2)+'\n');print('GRADED SOURCE GROUP',i,flush=True)
