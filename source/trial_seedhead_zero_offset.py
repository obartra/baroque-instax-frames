"""Quantified zero-offset boundary reconstruction trial, not certified repair.

Targets the known intersecting old cap. No new scale pattern or cap anatomy.
All output components retained; actual geometry/toolpaths must be reviewed.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from meshlib import mrmeshpy as mm,mrmeshnumpy as mn
from paths import ROOT
OUT=ROOT/'build/botanical-seedhead-zero-offset-trial-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-FUL-field-composition-v48-2026-11-23/cap-artist-control.stl';m=mm.loadMesh(str(p));params=mm.GeneralOffsetParameters();params.voxelSize=.02;params.mode=mm.GeneralOffsetParameters.Mode.Standard;params.signDetectionMode=mm.SignDetectionMode.WindingRule;params.maxDeletedComponentFaces=0;params.closeHolesInHoleWindingNumber=False
n=mm.generalOffsetMesh(mm.MeshPart(m),0.,params);n.pack();v=mn.getNumpyVerts(n);ff=mn.getNumpyFaces(n.topology);np.savez_compressed(OUT/'cap-exact-solid.npz',vertices=v,faces=ff);mm.saveMesh(n,str(OUT/'cap-zero-offset-trial.stl'));mesh=tm.Trimesh(v,ff,process=False);pairs=mm.findSelfCollidingTriangles(mm.MeshPart(n));parts=mesh.split(only_watertight=False)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED surface reconstruction trial, not a valid-boundary or art certificate','input':str(p.relative_to(ROOT)),'input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'method':'MeshLib3.2.0.29 generalOffsetMesh offset0, Standard mode, winding rule, voxel.02mm. maxDeletedComponentFaces0; closeHolesInHoleWindingNumberFalse. No component suppression, no alternative scale sculpture. Sampling can alter tiny gaps/surfaces; measured source-vs-output actual triangle-distance and matched allaround images required.','faces':len(ff),'vertices':len(v),'reported_output_pairs':len(pairs),'watertight':bool(mesh.is_watertight),'euler':int(mesh.euler_number),'zero_area':int((mesh.area_faces==0).sum()),'components':[{'faces':len(q.faces),'volume_mm3':float(q.volume),'bounds':q.bounds.tolist()} for q in parts],'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes());print('output',len(ff),len(pairs),len(parts),mesh.is_watertight,flush=True)
