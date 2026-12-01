"""Explicit exact-contour self-boolean trial, not an approved mesh repair.

No largest-component filter, automatic general smoothing, voxelization or new
artistic seed pattern. All outputs and face-source mapping retained for audit.
"""
from pathlib import Path
import json,hashlib
import numpy as np,trimesh as tm
from meshlib import mrmeshpy as mm,mrmeshnumpy as mn
from paths import ROOT
OUT=ROOT/'build/botanical-seedhead-self-boolean-trial-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-seedhead-basal-seat-trial-2026-11-23/cap-basal-seat-trial.stl'
m=mm.loadMesh(str(p));pairs=mm.findSelfCollidingTriangles(mm.MeshPart(m));print('reported input pairs',len(pairs),flush=True)
mapping=mm.FaceMap();new=mm.selfBoolean(m,mapping)
mm.saveMesh(new,str(OUT/'cap-self-boolean-trial.stl'))
v=mn.getNumpyVerts(new);ff=mn.getNumpyFaces(new.topology);np.savez_compressed(OUT/'cap-exact-solid.npz',vertices=v,faces=ff)
try:np.save(OUT/'new2old-face-map.npy',mn.toNumpyArray(mapping))
except Exception as e:(OUT/'face-map-export-note.txt').write_text(str(e)+'\n')
mesh=tm.Trimesh(v,ff,process=False);parts=mesh.split(only_watertight=False);after=mm.findSelfCollidingTriangles(mm.MeshPart(new))
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED numerical arrangement trial, independent actual triangle audit and art-delta review required','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'method':'MeshLib3.2.0.29 direct selfBoolean cutting contours/flipping connectivity. Every returned component retained, no largest component filtering, no relaxation/decimation/voxel remesh. Input/output float32 through MeshLib; surface deviation not yet measured. Kernel pair count not independent certificate.','reported_input_pairs':len(pairs),'reported_output_pairs':len(after),'faces':len(ff),'vertices':len(v),'watertight':bool(mesh.is_watertight),'components':[{'faces':len(q.faces),'volume_mm3':float(q.volume),'bounds':q.bounds.tolist()} for q in parts],'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes());print('output',len(ff),len(after),[(len(q.faces),q.volume) for q in parts],flush=True)
