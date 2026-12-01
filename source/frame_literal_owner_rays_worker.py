"""Persistent literal-source ROI ray worker for the existing rtree runtime.

Same unprocessed triangle/ray operation exercised in R34/R35. Source arrays are
loaded once per worker; saved face IDs recover every literal ROI triangle.
"""
from pathlib import Path
import argparse,gc,hashlib,json,sys
import numpy as np
import trimesh

def serve(source,expected):
    source=Path(source)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=expected:
        raise ValueError('Stale literal source')
    with np.load(source,allow_pickle=False)as a:
        V=a['vertices'];F=a['faces']
    queries=0
    print(json.dumps(dict(status='READY',source_vertices=len(V),source_faces=len(F),
                          numpy=np.__version__,trimesh=trimesh.__version__,source_loads=1)),flush=True)
    for raw in sys.stdin:
        k=json.loads(raw)
        if k.get('action')=='stop':
            print(json.dumps(dict(status='STOPPED',queries=queries,source_loads=1)),flush=True);return
        with np.load(k['input'],allow_pickle=False)as a:
            ids=a['source_face_ids'];xy=a['XY']
        if ids.ndim!=1 or ids.dtype.kind not in 'iu' or np.any(ids<0)or np.any(ids>=len(F)):
            raise ValueError('Invalid complete source-face inventory')
        if xy.ndim!=2 or xy.shape[1]!=2 or not np.isfinite(xy).all():
            raise ValueError('Invalid literal ray XY')
        tri=V[F[ids]]
        if not np.isfinite(tri).all():raise ValueError('Nonfinite source ROI')
        if len(xy)and len(ids):
            mesh=trimesh.Trimesh(tri.reshape(-1,3),np.arange(len(tri)*3).reshape(-1,3),process=False)
            orig=np.column_stack([xy,np.full(len(xy),32.)]);direction=np.tile([0.,0.,-1.],(len(xy),1))
            loc,ri,fi=mesh.ray.intersects_location(orig,direction,multiple_hits=True)
        else:
            loc=np.empty((0,3),float);ri=np.empty(0,np.int64);fi=np.empty(0,np.int64)
        if not np.isfinite(loc).all():raise ValueError('Nonfinite raw ray hits')
        np.savez_compressed(k['output'],locations=loc,ray_ids=ri,local_face_ids=fi,
                            source_face_ids=ids,XY=xy)
        queries+=1
        print(json.dumps(dict(status='QUERY_COMPLETE',query=queries,source_loads=1,
                              complete_ROI_faces=len(ids),rays=len(xy),raw_hits=len(loc),
                              degenerate_ROI_triangles=int((np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)==0).sum()))),flush=True)
        if len(xy)and len(ids):del mesh
        del tri;gc.collect()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--sha256',required=True)
    a=p.parse_args();serve(a.source,a.sha256)
