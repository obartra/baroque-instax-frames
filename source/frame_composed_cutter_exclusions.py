#!/usr/bin/env python3
"""Final exclusions for an assembled frame cutter; caller supplies placed solids.

No sites, rotations, profile dimensions, anatomy or source stock are inferred.
This operation never creates a front/back, approves geometry, slices or prints.
"""
from pathlib import Path
import hashlib,json,math
import numpy as np
import manifold3d as md

REQUIRED_KINDS={'required_mat','required_mechanical_stock','required_room','empty_socket_cavity'}

def binding(path):
 p=Path(path).resolve();return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}

def load_bound_guards(records):
 if not isinstance(records,list)or not records:raise ValueError('Explicit placed guard records are required.')
 kinds={x.get('kind')for x in records};missing=REQUIRED_KINDS-kinds
 if missing:raise ValueError('Missing complete guard categories: '+', '.join(sorted(missing)))
 result=[];ids=set()
 for record in records:
  name=record.get('id')
  if not isinstance(name,str)or not name or name in ids:raise ValueError('Unique named guard IDs are required.')
  ids.add(name);path=Path(record['path']).resolve()
  if binding(path)['sha256']!=record['sha256']:raise ValueError('Stale actual placed guard: '+name)
  with np.load(path,allow_pickle=False) as a:
   v=np.asarray(a['vertices'],np.float64);raw_faces=np.asarray(a['faces'])
  if v.ndim!=2 or v.shape[1]!=3 or not len(v) or not np.isfinite(v).all():
   raise ValueError('Invalid/nonfinite guard vertices: '+name)
  # Validate the saved indices before casting: a float-to-uint conversion can
  # silently change the very guard whose file hash was just verified.
  if (raw_faces.ndim!=2 or raw_faces.shape[1]!=3 or not len(raw_faces)
      or raw_faces.dtype.kind not in 'iu' or np.any(raw_faces<0)
      or np.any(raw_faces>=len(v))):
   raise ValueError('Guard faces must be in-range integer indices: '+name)
  f=np.asarray(raw_faces,np.uint64)
  solid=md.Manifold(md.Mesh64(np.array(v,order='C'),np.array(f,order='C')))
  if str(solid.status())!='Error.NoError'or solid.is_empty()or not math.isfinite(solid.volume())or solid.volume()<=0:raise ValueError('Nonempty positive placed guard required: '+name)
  result.append((record,solid))
 return result

def finalize_composed_cutter(composed_cutter, bound_guards, *, serialization_guard_mm=1e-5):
 """Apply all guards LAST; optional per-component envelopes retain stock only.

 Envelope flags are explicit caller choices on required mechanical stock. They
 cannot infer a single bounding rectangle around separated connector sites.
 The caller must bind a current working-pair baseline and audit its source and
 prospective body with the same guard solids before emitting a new body.
 """
 if type(serialization_guard_mm)not in(int,float)or not math.isfinite(serialization_guard_mm)or serialization_guard_mm<=0:raise ValueError('Positive fixed serialization guard required.')
 if str(composed_cutter.status())!='Error.NoError':raise ValueError('Invalid composed cutter.')
 keep=[];envelopes=[]
 for record,solid in bound_guards:
  keep.append(solid)
  if record.get('envelope_each_component',False):
   if record['kind']!='required_mechanical_stock':raise ValueError('Only explicit placed mechanical stock may request component envelopes.')
   for component in solid.decompose():
    mesh=component.to_mesh64();v=np.asarray(mesh.vert_properties)[:,:3];lo=v.min(0)-serialization_guard_mm;hi=v.max(0)+serialization_guard_mm
    envelope=md.Manifold.cube(tuple((hi-lo).tolist())).translate(tuple(lo.tolist()));keep.append(envelope);envelopes.append({'guard_id':record['id'],'bounds_mm':[lo.tolist(),hi.tolist()]})
 combined=md.Manifold.batch_boolean(keep,md.OpType.Add);out=composed_cutter-combined
 if str(out.status())!='Error.NoError':raise ValueError('Final exclusion Boolean failed.')
 rows=[]
 for record,solid in bound_guards:
  residual=out^solid;rows.append({'id':record['id'],'kind':record['kind'],'raw_intersection_signed_mm3':float(residual.volume()),'raw_intersection_is_empty':bool(residual.is_empty()),'all_raw_component_signed_mm3':[float(p.volume())for p in residual.decompose()]})
 return out,{'operation':'Final common cutter = fully assembled cutter minus all complete bound placed exclusions, after every local cutter is combined.','guard_bindings':[r for r,s in bound_guards],'mechanical_keep_envelopes':envelopes,'serialization_guard_mm':serialization_guard_mm,'raw_post_exclusion_queries':rows,'scope':'No numerical residue is filtered/waived or translated to approval. Caller must audit baseline/current complete required stock, source cavities/room and connectedness before emitting a body.','print_authorized':False}
