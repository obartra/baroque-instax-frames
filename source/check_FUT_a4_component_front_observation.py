"""AUTHOR reference-front overlap inventory only; not solid-union or art approval."""
from pathlib import Path
import numpy as np,trimesh as tm,json
from matplotlib.tri import Triangulation
from scipy.spatial import cKDTree
R=Path(__file__).resolve().parents[1];O=R/'build/botanical-FUT-source-grains-a4-2026-11-23';D=R/'build/botanical-FUT-hidden-continuation-v4-2026-11-23'
a=np.load(D/'FUT-authored-middle.npz');v=a['vertices'];f=a['faces'];finder=Triangulation(v[:,0],v[:,1],f).get_trifinder();b=np.load(O/'FUT-body-centre-root-exact.npz');old=np.load(D/'body-exact-solid.npz');dv=b['vertices'][:,2]-old['vertices'][:,2];dist,vi=cKDTree(old['vertices'][:,:2]).query(v[:,:2]);assert np.all(dist[dv[vi]!=0]==0);newv=v.copy();newv[:,2]+=dv[vi]
def zfront(q):
 ids=finder(q[:,0],q[:,1]);assert (ids>=0).all();t=newv[f[ids]];a=t[:,0,:2];e=t[:,1,:2]-a;g=t[:,2,:2]-a;qq=q-a;det=e[:,0]*g[:,1]-e[:,1]*g[:,0];u=(qq[:,0]*g[:,1]-qq[:,1]*g[:,0])/det;w=(e[:,0]*qq[:,1]-e[:,1]*qq[:,0])/det;return t[:,0,2]+u*(t[:,1,2]-t[:,0,2])+w*(t[:,2,2]-t[:,0,2])
c=np.load(O/'FUT-centre-exact.npz');m=tm.Trimesh(c['vertices'],c['faces'],process=False);res=[]
for i,cm in enumerate(m.split(only_watertight=False)):
 gap=cm.vertices[:,2]-zfront(cm.vertices[:,:2]);res.append({'component':i,'vertices':len(cm.vertices),'minimum_reference_front_gap_mm':float(gap.min()),'maximum_reference_front_gap_mm':float(gap.max()),'vertices_below_reference_front':int((gap<0).sum())})
meta={'role':'AUTHOR observation, no review verdict','method':'Actual component vertices compared with prior authored-middle PL front displaced by the same centre operation at coincident native nodes. Every changed node maps at exact XY (asserted); noncoincident unchanged boundary nodes retain old reference Z. This is front-overlap evidence, not closed-body containment, solid union, crossings, normal wall or installation certification.','changed_node_max_XY_mapping_error_mm':float(dist[dv[vi]!=0].max()),'unchanged_reference_boundary_max_XY_mapping_distance_mm':float(dist.max()),'components':res}
(O/'native-component-front-overlap-observation.json').write_text(json.dumps(meta,indent=2)+'\n');(O/'component-front-observation-producer.py').write_bytes(Path(__file__).read_bytes());print(json.dumps(meta,indent=2))
