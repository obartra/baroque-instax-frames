"""Read-only minimum-maximum source-surface paths to explicit solid-root witnesses.

Caller must establish anatomical ownership and actual root contact. This graph
calculation is not a volumetric, native-path or physical-printability proof.
"""
import heapq
import numpy as np
from scipy.sparse import coo_matrix


def rooted_spill(vertices, faces, root_ids, targets):
    vertices=np.asarray(vertices); faces=np.asarray(faces,dtype=np.int64)
    if vertices.ndim!=2 or vertices.shape[1]!=3 or not np.isfinite(vertices).all():
        raise ValueError('Finite literal vertices required')
    if faces.ndim!=2 or faces.shape[1]!=3 or (faces<0).any() or (faces>=len(vertices)).any():
        raise ValueError('Literal triangle indices required')
    roots=np.unique(np.asarray(root_ids,dtype=np.int64)); targets=np.unique(np.asarray(targets,dtype=np.int64))
    if not len(roots) or (roots<0).any() or (roots>=len(vertices)).any() or (targets<0).any() or (targets>=len(vertices)).any():
        raise ValueError('Explicit existing root/target IDs required')
    e=np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]);e=np.unique(np.sort(e,axis=1),axis=0)
    a=np.concatenate([e[:,0],e[:,1]]);b=np.concatenate([e[:,1],e[:,0]])
    graph=coo_matrix((np.ones(len(a),dtype=np.uint8),(a,b)),shape=(len(vertices),len(vertices))).tocsr()
    distance=np.full(len(vertices),np.inf); predecessor=np.full(len(vertices),-1,dtype=np.int64)
    distance[roots]=vertices[roots,2]; heap=[(float(distance[i]),int(i)) for i in roots];heapq.heapify(heap)
    unresolved=set(map(int,targets));result={}
    while heap and unresolved:
        height,i=heapq.heappop(heap)
        if height!=distance[i]: continue
        if i in unresolved:
            path=[];j=i
            while j>=0:
                path.append(j);j=int(predecessor[j])
            result[i]={'rooted_spill_z_mm':height,'target_to_root_vertex_ids':np.asarray(path,dtype=np.int64)}
            unresolved.remove(i)
        for j in graph.indices[graph.indptr[i]:graph.indptr[i+1]]:
            candidate=max(height,float(vertices[j,2]))
            if candidate<distance[j]:
                distance[j]=candidate;predecessor[j]=i;heapq.heappush(heap,(candidate,int(j)))
    return result,sorted(unresolved)
