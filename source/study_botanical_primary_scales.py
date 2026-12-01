"""Three source-sized centre forms, not nearest-cell rounding or approval."""
import sys,json,hashlib
import numpy as np,trimesh as tm,shapely,manifold3d as md
from scipy.interpolate import CubicSpline
from scipy.spatial import Delaunay
from paths import ROOT
from model_clustered_seedhead import clustered_seedhead
from volumetric_carving_primitives import rounded_height_lamina
from remove_false_bottom_rails import manifold,native
from critic_mesh_renderer import render
from render_utils import plt
VERSION=sys.argv[1] if len(sys.argv)>1 else 'v1'
OUT=ROOT/f'build/botanical-primary-scale-study-{VERSION}-2026-11-22';OUT.mkdir(exist_ok=True)
RECON=OUT/'reconstructed-v11';RECON.mkdir(exist_ok=True)
SOURCE=ROOT/'quality/sculptural-target-botanical-2026-11-22/candidate-v5/centre-fold-target.json'
raw=SOURCE.read_bytes();(OUT/'source-centre-envelope.json').write_bytes(raw);source=json.loads(raw)
TRACES=[[
 [[191,294],[197,291],[202,294],[204,299],[201,302],[195,305],[191,302],[188,297]],
 [[207,282],[211,284],[215,289],[216,294],[213,299],[208,301],[204,297],[203,291]],
 [[200,300],[207,298],[213,302],[212,307],[206,312],[200,308],[197,304]]
 ],[
 [[1096,855],[1101,851],[1108,853],[1114,858],[1113,863],[1108,868],[1101,866],[1097,861]],
 [[1118,854],[1123,850],[1128,853],[1131,858],[1128,864],[1123,867],[1119,863],[1117,858]],
 [[1135,857],[1140,854],[1145,858],[1146,863],[1142,868],[1137,870],[1133,866],[1132,862]]
 ]]
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
for i in range(2):
 clustered_seedhead(i,RECON,'local-rounded')
 trace=source['centres'][i];envelope=shapely.Polygon(trace['world_polygon_xy_mm']);center=np.array(envelope.centroid.coords[0]);outline=np.array(envelope.exterior.coords[:-1]);theta=np.arctan2(*(outline-center)[:,::-1].T);r=np.linalg.norm(outline-center,axis=1);order=np.argsort(theta);theta=theta[order];r=r[order]
 z0,height=(5.16,3.) if i==0 else (4.85,2.56)
 def dome(xy):
  delta=xy-center;a=np.arctan2(delta[:,1],delta[:,0]);R=np.interp(a,np.r_[theta[-1]-2*np.pi,theta,theta[0]+2*np.pi],np.r_[r[-1],r,r[0]]);rho=np.clip(np.linalg.norm(delta,axis=1)/R,0,1)
  return z0+height*np.maximum(1-rho*rho,0)**.66+.08*np.sin(a*3+.4)*rho*(1-rho)
 new_scales=[];records=[];polys=[]
 for j,outline_px in enumerate(TRACES[i]):
  xy=world(outline_px+[outline_px[0]]);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))];edge=CubicSpline(d,xy,bc_type='periodic')(np.linspace(0,d[-1],180,endpoint=False));poly=shapely.Polygon(edge);polys.append(poly)
  xx,yy=np.meshgrid(np.arange(poly.bounds[0],poly.bounds[2],.035),np.arange(poly.bounds[1],poly.bounds[3],.035));grid=np.c_[xx.ravel(),yy.ravel()];grid=grid[shapely.contains_xy(poly,*grid.T)];points=np.vstack([edge,grid]);ff=Delaunay(points).simplices;cc=points[ff].mean(axis=1);ff=ff[shapely.contains_xy(poly.buffer(1e-8),*cc.T)]
  distance=shapely.distance(shapely.points(points),poly.boundary);fraction=np.clip(distance/max(distance.max(),1e-6),0,1)
  local=(points-np.array(poly.centroid.coords[0]))/np.maximum(np.array(poly.bounds[2:])-poly.bounds[:2],.01)
  # Different primary bodies and poses; two named forms overlap deliberately.
  rise=[.39,.47,.32][j] if i==0 else [.34,.41,.29][j]
  lift=[.09,.02,-.04][j];tilt=[.15,-.11,.08][j]*local[:,1]+[.04,.09,-.06][j]*local[:,0]
  z=dome(points)+lift+rise*np.sin(fraction*np.pi/2)**1.2+tilt
  if VERSION=='v2':
   # These are substantial scale bodies, not thin petals atop the old cap.
   # Front edges turn over the next scale; rear edges gather into the cap.
   edge_lift=.10-.22*np.tanh(local[:,1]*3.)
   z=dome(points)+edge_lift*np.exp(-distance/.20)+.035*np.sin(fraction*np.pi/2)
  mesh=rounded_height_lamina(np.c_[points,z],ff,.75 if VERSION=='v2' else .30);path=OUT/f'flower-{i+1}-primary-scale-{j+1}.stl';mesh.export(path);new_scales.append(mesh)
  records.append({'id':f'flower-{i+1}-primary-{j+1}','source_proposed_outline_px':outline_px,'mesh_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bbox_mm':mesh.bounds.tolist(),'authored_rise_mm':rise,'authored_lift_mm':lift,'source_hidden_z_uncertain':True,'physical_skin_uncalibrated':True})
 # Replace complete old territories touched by the source-sized new group.
 # Untouched old component triangles remain identical; the ownership patch
 # is the union of removed old territories and the new primary footprints.
 group=shapely.union_all(polys)
 def load64(path):
  data=np.load(path);return tm.Trimesh(data['vertices'],data['faces'],process=False)
 core=load64(RECON/f'flower-{i+1}-original-core.npz');parts=[core];removed=[];frozen={};owned=[];all_originals=[core]
 for path in sorted(RECON.glob(f'flower-{i+1}-original-scale-*.stl')):
  mesh=load64(path.with_suffix('.npz'));all_originals.append(mesh);projection=shapely.union_all(shapely.polygons(mesh.triangles[:,:,:2]));projection=shapely.make_valid(projection)
  if projection.intersection(group).area>.0001:removed.append(path.name);owned.append(projection)
  else:parts.append(mesh);frozen[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
 ownership=shapely.union_all(owned+polys);outside_difference=None
 if VERSION=='v2':
  from build_catalog import extrude
  original=md.Manifold.batch_boolean([manifold(p) for p in all_originals],md.OpType.Add)
  ownership=group;patch=manifold(extrude(group,-1,14))
  changed=(original-patch)+md.Manifold.batch_boolean([manifold(p) for p in [core]+new_scales],md.OpType.Add)
  outside_difference={'added_mm3':float(((changed-original)-patch).volume()),'removed_mm3':float(((original-changed)-patch).volume())}
  assert max(abs(v) for v in outside_difference.values())<1e-8,outside_difference
  combined=native(changed)
 else:combined=native(md.Manifold.batch_boolean([manifold(p) for p in parts+new_scales],md.OpType.Add))
 combined_path=OUT/f'flower-{i+1}-centre-patch.stl';combined.export(combined_path)
 fig,axs=plt.subplots(2,3,figsize=(15,9),dpi=170)
 controls=tm.load(RECON/f'flower-{i+1}-v11-reconstructed-control.stl')
 for row,mesh,label in zip(axs,[controls,combined],['Frozen V11 control','Source-sized primary scale patch']):
  for ax,(e,a,light) in zip(row,[(90,-90,None),(25,-120,None),(90,-90,[.94,0,.342])]):render(ax,[(mesh,np.array([.6]*3))],e,a,width=1100,light_direction=light,relief_shadows=False);ax.set_title(label)
 fig.suptitle(f'Flower {i+1} · actual primary scale study · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/f'flower-{i+1}-comparison.png');plt.close(fig)
 rec={'status':'UNAPPROVED local anatomy study; not an installed frame or physical proof','source_envelope_sha256':hashlib.sha256(raw).hexdigest(),'primary_scales':records,'overlap_proposal':'Primary1 passes in front of Primary3 at their shared boundary; Primary2 turns independently; all hidden cap anatomy proposed','removed_complete_v11_territories':removed if VERSION=='v1' else [],'frozen_v11_components':frozen if VERSION=='v1' else {},'ownership_wkt':ownership.wkt,'whole_cluster_sha256':hashlib.sha256(combined_path.read_bytes()).hexdigest(),'unchanged_outside_owned_primitive_set':VERSION=='v1','outside_source_sized_patch_solid_difference':outside_difference,'core_unchanged':True,'printed':False,'published':False}
 (OUT/f'flower-{i+1}-study.json').write_text(json.dumps(rec,indent=2)+'\n');print('PRIMARY SCALE STUDY',i+1,flush=True)
