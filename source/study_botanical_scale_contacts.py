"""Bounded source-neighbour contact study, retaining exact V2 primary bodies."""
import json,hashlib,shutil
import numpy as np,trimesh as tm,shapely,manifold3d as md
from scipy.interpolate import CubicSpline
from scipy.spatial import Delaunay
from paths import ROOT
from volumetric_carving_primitives import rounded_height_lamina
from remove_false_bottom_rails import manifold,native
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-primary-scale-study-v3-2026-11-22';OUT.mkdir(exist_ok=True)
BASE=ROOT/'build/botanical-primary-scale-study-v2-2026-11-22'
P=ROOT/'quality/primary-scale-neighbor-contract-2026-11-22/frozen-neighbor-contract.json';raw=P.read_bytes();contract=json.loads(raw);(OUT/'source-neighbor-contract.json').write_bytes(raw)
envelopes=json.loads((BASE/'source-centre-envelope.json').read_text())
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
def load64(path):
 data=np.load(path);return tm.Trimesh(data['vertices'],data['faces'],process=False)
# Each neighbour's front-edge direction, lift relative to dome, convex rise,
# and skin are explicit proposed depth interpretations, not source measurements.
POSES=[[(.0,-1.,-.18,.16,.62),(-.8,-.3,-.12,.13,.58),(-.7,-.5,-.20,.18,.62),(-.2,-1.,-.17,.14,.60),(.2,-1.,-.22,.12,.55),(.8,-.3,-.16,.16,.62),(.7,.1,-.18,.18,.65),(.2,1.,-.19,.14,.60)],[(0.,-1.,-.19,.15,.62),(-.6,-.3,-.15,.13,.58),(.0,-1.,-.18,.16,.61),(.2,-1.,-.21,.16,.62),(.8,-.2,-.17,.14,.61),(.1,-1.,-.22,.12,.58),(-.1,-1.,-.20,.14,.62),(-.7,-.3,-.17,.13,.56)]]
for i,entry in enumerate(contract['centres']):
 envelope=shapely.Polygon(envelopes['centres'][i]['world_polygon_xy_mm']);center=np.array(envelope.centroid.coords[0]);outline=np.array(envelope.exterior.coords[:-1]);theta=np.arctan2(*(outline-center)[:,::-1].T);r=np.linalg.norm(outline-center,axis=1);order=np.argsort(theta);theta=theta[order];r=r[order];z0,height=(5.16,3.) if i==0 else (4.85,2.56)
 def dome(xy):
  delta=xy-center;a=np.arctan2(delta[:,1],delta[:,0]);R=np.interp(a,np.r_[theta[-1]-2*np.pi,theta,theta[0]+2*np.pi],np.r_[r[-1],r,r[0]]);rho=np.clip(np.linalg.norm(delta,axis=1)/R,0,1);return z0+height*np.maximum(1-rho*rho,0)**.66+.08*np.sin(a*3+.4)*rho*(1-rho)
 primaries=[];poly_primary=[]
 for j in range(3):
  path=BASE/f'flower-{i+1}-primary-scale-{j+1}.stl';target=OUT/path.name;shutil.copyfile(path,target);assert path.read_bytes()==target.read_bytes();primaries.append(tm.load(target,process=True))
  v=primaries[-1].triangles[:,:,:2];poly_primary.append(shapely.union_all(shapely.polygons(v)))
 group=shapely.union_all(poly_primary);neighbours=[];records=[]
 for j,unit in enumerate(entry['neighbors']):
  xy=world(unit['visible_face_outline_px']+[unit['visible_face_outline_px'][0]]);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))];edge=CubicSpline(d,xy,bc_type='periodic')(np.linspace(0,d[-1],180,endpoint=False));poly=shapely.Polygon(edge);assert poly.is_valid
  xx,yy=np.meshgrid(np.arange(poly.bounds[0],poly.bounds[2],.035),np.arange(poly.bounds[1],poly.bounds[3],.035));grid=np.c_[xx.ravel(),yy.ravel()];grid=grid[shapely.contains_xy(poly,*grid.T)];points=np.vstack([edge,grid]);ff=Delaunay(points).simplices;cc=points[ff].mean(axis=1);ff=ff[shapely.contains_xy(poly.buffer(1e-8),*cc.T)]
  distance=shapely.distance(shapely.points(points),poly.boundary);frac=np.clip(distance/max(distance.max(),1e-5),0,1);direction=np.array(POSES[i][j][:2]);direction/=np.linalg.norm(direction);local=(points-np.array(poly.centroid.coords[0]));width=max(np.ptp(local@direction),.1);edge_front=np.tanh((local@direction)/width*4)
  lift,rise,skin=POSES[i][j][2:];z=dome(points)+lift+.10*edge_front*np.exp(-distance/.17)+rise*np.sin(frac*np.pi/2)**1.4
  mesh=rounded_height_lamina(np.c_[points,z],ff,skin);path=OUT/f'{unit["id"]}.stl';mesh.export(path);neighbours.append(mesh);records.append({'source_unit':unit,'pose':POSES[i][j],'hidden_contact_depth_inferred':True,'top_face_projection_is_source_proposal_not_free_edge':True,'mesh_sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
 # Remove only complete legacy scale primitives crossing the frozen primary
 # footprints. No vertical mask is cut through a scale: its old curved body
 # is replaced by a small source-led group and the contact ring.
 R=BASE/'reconstructed-v11';core=load64(R/f'flower-{i+1}-original-core.npz');parts=[core];removed=[]
 for path in sorted(R.glob(f'flower-{i+1}-original-scale-*.npz')):
  mesh=load64(path);projection=shapely.make_valid(shapely.union_all(shapely.polygons(mesh.triangles[:,:,:2])))
  if projection.intersection(group).area>.0001:removed.append(path.name)
  else:parts.append(mesh)
 combined=native(md.Manifold.batch_boolean([manifold(p) for p in parts+neighbours+primaries],md.OpType.Add));combined.export(OUT/f'flower-{i+1}-centre-patch.stl')
 fig,axs=plt.subplots(2,3,figsize=(15,9),dpi=170)
 for row,mesh,label in zip(axs,[tm.load(BASE/f'flower-{i+1}-centre-patch.stl'),combined],['V2 control','V3 whole-scale replacement + neighbour contacts']):
  for ax,(e,a,light) in zip(row,[(90,-90,None),(25,-120,None),(90,-90,[.94,0,.342])]):render(ax,[(mesh,np.array([.6]*3))],e,a,width=1100,light_direction=light,relief_shadows=False);ax.set_title(label)
 fig.suptitle(entry['id']+' local anatomy study · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/f'flower-{i+1}-comparison.png');plt.close(fig)
 (OUT/f'flower-{i+1}-study.json').write_text(json.dumps({'status':'UNAPPROVED contact iteration','source_neighbor_sha256':hashlib.sha256(raw).hexdigest(),'source_cautions_preserved':entry.get('internal_primary_cautions',[]),'primary_stl_bytes_unchanged':True,'primary_1_3_relation':entry['primary_1_3_relation'],'neighbor_records':records,'removed_whole_legacy_primitives':removed,'no_vertical_ownership_prism_cuts':True,'old_core_retained':True,'outside_primary_footprints_can_change_with_explicit_removed_whole_primitives':True,'whole_frame_ready':False,'printed':False},indent=2)+'\n');print('CONTACT STUDY',entry['id'],flush=True)
