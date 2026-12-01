#!/usr/bin/env python3
"""Read one bound binary STL without facet deletion; exact-coordinate weld + explicit proper uniform pose.
No source Boolean, mesh cleanup, smoothing, remeshing, normal repair or adoption.
Raw triangle order is the authoritative facet index. Config and output must be fresh.
"""
import argparse,hashlib,json,sys,resource,platform
from pathlib import Path
import numpy as np
from frame_raw_same_pose_intake import pose_matrix,transform_points_exact,binding,bound_input

def run(config,output):
 config=Path(config).resolve();output=Path(output).resolve()
 if output.exists():raise ValueError('Preserve existing output '+str(output))
 cfg=json.loads(config.read_text());matrix=pose_matrix(cfg['raw_to_posed_4x4']);bound,data=bound_input(cfg['raw_stl'],config.parent)
 if len(data)<84:raise ValueError('Truncated binary STL')
 count=int.from_bytes(data[80:84],'little');assert len(data)==84+50*count
 if count!=cfg['expected_facets']:raise ValueError('Facet count differs')
 dtype=np.dtype([('normal','<f4',(3,)),('vertices','<f4',(3,3)),('attribute','<u2')]);records=np.frombuffer(data,dtype=dtype,count=count,offset=84);corners=np.asarray(records['vertices']).reshape(-1,3)
 if not np.isfinite(corners).all():raise ValueError('Nonfinite raw coordinates')
 # Exact binary-coordinate equivalence only; all STL facets keep their index/order, including degenerate triangles.
 vertices,inverse=np.unique(corners,axis=0,return_inverse=True);faces=inverse.reshape(-1,3).astype(np.int64);vertices=vertices.astype(np.float64);posed=transform_points_exact(vertices,matrix)
 rawzero=[];posedzero=[]
 for first in range(0,count,100000):
  f=faces[first:first+100000];a=vertices[f];b=posed[f];assert np.array_equal(a,np.asarray(records['vertices'][first:first+100000],dtype=np.float64))
  rawzero.extend((first+np.flatnonzero(np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)==0)).tolist());posedzero.extend((first+np.flatnonzero(np.linalg.norm(np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]),axis=1)==0)).tolist())
 output.mkdir(parents=True,exist_ok=False);p=output/'POSED-SOURCE-ALL-RAW-FACETS.npz';np.savez_compressed(p,vertices=posed,faces=faces,raw_facet_ids=np.arange(count,dtype=np.int64));maps=output/'ALL-RAW-FACET-MAPPING-AND-ZERO-FACETS.npz';np.savez_compressed(maps,raw_facet_ids=np.arange(count,dtype=np.int64),raw_corner_to_welded_vertex_ids=faces,raw_zero_cross_face_ids=np.asarray(rawzero,np.int64),posed_zero_cross_face_ids=np.asarray(posedzero,np.int64))
 rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;rss=rss if platform.system()=='Darwin'else rss*1024
 out=dict(status='READONLY_BINARY_STL_FIXED_POSE_INTAKE_NOT_ADOPTED_NOT_APPROVED',raw_stl=bound,config=binding(config),raw_to_posed_4x4=matrix.tolist(),raw_header_hex=data[:80].hex(),binary_STL_facets=count,raw_corner_count=count*3,exact_coordinate_welded_vertices=len(vertices),all_raw_facets_retained=True,facet_order_identity=True,all_raw_corner_coordinates_verified=True,raw_zero_cross_facets=len(rawzero),posed_zero_cross_facets=len(posedzero),raw_bounds_mm=[vertices.min(0).tolist(),vertices.max(0).tolist()],posed_bounds_mm=[posed.min(0).tolist(),posed.max(0).tolist()],posed_source=binding(p),all_facet_mapping=binding(maps),peak_RSS_bytes=int(rss),pose_policy='Proper Rx−90 then positive uniform scale and explicit translation; no approximation-to-identity shortcut. Rawcoordinates are binary STL float32 promoted exactly to float64; vertex equivalence is literal coordinate equality only.',no_face_deletion_cleanup_boolean_or_adoption=True,producer=binding(__file__),python=sys.executable,numpy=np.__version__)
 (output/'RAW-POSE-INVENTORY.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'inventory':binding(output/'RAW-POSE-INVENTORY.json'),'source':out['posed_source'],'facets':count,'zeros':len(rawzero),'RSS':int(rss)},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('config');p.add_argument('output');a=p.parse_args();run(a.config,a.output)
