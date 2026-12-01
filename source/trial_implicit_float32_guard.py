"""New numerical construction trials, never self-certified mesh repair.

Keep field signs and Marching Cubes case ownership; move near-zero scalar
samples away from zero to avoid sub-ULP edge intersections in absolute STL.
Every scalar perturbation and exact artifact is archived. No old file changed.
"""
import sys,json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from skimage.measure import marching_cubes

fieldpath=Path(sys.argv[1]).resolve();originalmesh=Path(sys.argv[2]).resolve();out=Path(sys.argv[3]).resolve();out.mkdir(exist_ok=True)
d=np.load(fieldpath);field=d['field'];origin=d['origin'];pitch=float(d['pitch']);old=np.load(originalmesh)
records=[]
for epsilon in [1e-6,5e-6,1e-5,2e-5,5e-5]:
    name=f'guard-{epsilon:.0e}';folder=out/name;folder.mkdir(exist_ok=True)
    guarded=field.copy();selected=np.abs(guarded)<epsilon;guarded[selected]=np.where(guarded[selected]<0,-epsilon,epsilon)
    verts,faces,_,_=marching_cubes(guarded,0,spacing=(pitch,)*3,allow_degenerate=False);verts=verts.astype(float)+origin
    native=tm.Trimesh(verts,faces,process=False);native.invert()if native.volume<0 else None
    np.savez_compressed(folder/'centre-exact-solid.npz',vertices=native.vertices,faces=native.faces)
    native.export(folder/'centre.stl')
    # Exact serialization reindex, no rounding/weld tolerance or face deletion.
    serialized=native.vertices.astype(np.float32).astype(float);unique,inverse=np.unique(serialized,axis=0,return_inverse=True);exported=tm.Trimesh(unique,inverse[native.faces],process=False)
    np.savez_compressed(folder/'exact-serialized-indexed.npz',vertices=exported.vertices,faces=exported.faces)
    unchanged_topology=np.array_equal(native.faces,old['faces'])and native.vertices.shape==old['vertices'].shape
    report={'scalar_guard_mm':epsilon,'selected_scalar_samples':int(selected.sum()),'old_exact_zero_samples':int((field==0).sum()),'sign_changes_excluding_zero':int(np.count_nonzero(np.sign(guarded[field!=0])!=np.sign(field[field!=0]))),'maximum_scalar_delta_mm':float(np.abs(guarded.astype(float)-field).max()),'native_vertices':len(native.vertices),'native_faces':len(native.faces),'native_euler':int(native.euler_number),'native_closed':bool(native.is_watertight),'native_zero_area':int((native.area_faces==0).sum()),'serialized_vertices':len(exported.vertices),'serialized_euler':int(exported.euler_number),'serialized_closed':bool(exported.is_watertight),'serialized_winding':bool(exported.is_winding_consistent),'serialized_zero_area':int((exported.area_faces==0).sum()),'faces_and_vertex_count_identical_to_old':bool(unchanged_topology),'max_corresponding_vertex_distance_mm':float(np.linalg.norm(native.vertices-old['vertices'],axis=1).max())if unchanged_topology else None,'status':'UNAPPROVED numerical construction, embedding and actual serialization topology require independent review; no anatomical or print pass'}
    np.savez_compressed(folder/'modified-scalar-samples.npz',indices=np.argwhere(selected),original=field[selected],new=guarded[selected])
    (folder/'study.json').write_text(json.dumps(report,indent=2)+'\n');records.append(report);print(name,report['serialized_closed'],report['serialized_zero_area'],report['max_corresponding_vertex_distance_mm'],flush=True)
(out/'trials.json').write_text(json.dumps({'status':'NEW NUMERICAL TRIALS, no manufacturing/art/print acceptance','input_field':str(fieldpath),'field_sha256':hashlib.sha256(fieldpath.read_bytes()).hexdigest(),'input_mesh':str(originalmesh),'mesh_sha256':hashlib.sha256(originalmesh.read_bytes()).hexdigest(),'method':'Keep nonzero signs, lift nearzero scalar magnitudes to epsilon before MC; exact new sampled surfaces and every modified scalar value archived. No component/triangle deletion, no silhouette/scale flattening. Numericguardselection is a new construction, not source-derived tolerance or post-failure visual criterion relaxation.','trials':records},indent=2)+'\n');(out/'generator.py').write_bytes(Path(__file__).read_bytes())
