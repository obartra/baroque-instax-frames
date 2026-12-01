"""Complete fixed-edge cap triangulation with one atomic resumable checkpoint.

No triangle is dropped, no source geometry is altered. Limit is computational;
all completed triangles and the complete pending stack are saved BEFORE raising.
Caller must authorize any resume; there is no loop or restart here.
"""
from pathlib import Path
import hashlib,json,os
import numpy as np
import shapely
import trimesh as tm

class CapTriangleLimit(RuntimeError):pass

def triangulate_complete(poly,maximum_edge,limit,directory,*,resume=False,checkpoint_every=50000,_after_checkpoint=None):
    directory=Path(directory);directory.mkdir(exist_ok=True,parents=True)
    identity=dict(input_WKB_sha256=hashlib.sha256(shapely.to_wkb(poly)).hexdigest(),maximum_edge=float(maximum_edge),limit=int(limit),method='earcut then deterministic longest-edge midpoint bisection; all triangles retained')
    if maximum_edge<=0 or limit<=0:raise ValueError('Positive edge and limit required')
    target=directory/'COMPLETE-AND-PENDING.npz'
    if resume:
        with np.load(target) as q:
            meta=json.loads(q['metadata_UTF8'].tobytes());assert meta['identity']==identity,'Checkpoint input/method/limit mismatch'
            out=list(q['complete_triangles']);depths=list(q['complete_midpoint_depths']);stack=list(zip(q['pending_triangles'],q['pending_midpoint_depths']));steps=int(meta['steps'])
    else:
        if target.exists():raise ValueError('Existing checkpoint: explicit resume only')
        out=[];depths=[];stack=[];steps=0
        for p in reversed(list(shapely.get_parts(poly))):
            v,f=tm.creation.triangulate_polygon(p,engine='earcut');stack.extend((t,0) for t in np.asarray(v)[np.asarray(f)])
    def save(status):
        meta=dict(identity=identity,status=status,steps=steps,complete_count=len(out),pending_count=len(stack),maximum_midpoint_depth=int(max([*depths,*[int(d)for _,d in stack]],default=0)))
        tmp=target.with_suffix('.npz.pending')
        with tmp.open('wb')as h:np.savez_compressed(h,complete_triangles=np.asarray(out,np.float64).reshape(-1,3,2),complete_midpoint_depths=np.asarray(depths,np.int32),pending_triangles=np.asarray([t for t,_ in stack],np.float64).reshape(-1,3,2),pending_midpoint_depths=np.asarray([d for _,d in stack],np.int32),metadata_UTF8=np.frombuffer(json.dumps(meta,sort_keys=True).encode(),np.uint8))
        os.replace(tmp,target)
        if _after_checkpoint:_after_checkpoint(meta)
    save('INITIAL_OR_EXPLICIT_RESUMED_STATE')
    since=0
    while stack:
        if len(out)+len(stack)>limit:
            save('COMPUTATIONAL_LIMIT_COMPLETE_PREFIX_AND_PENDING_RETAINED');raise CapTriangleLimit(f'cap count lower bound {len(out)+len(stack)} exceeds fixed limit {limit}; full pending stack retained')
        t,depth=stack.pop();lengths=np.linalg.norm(t-np.roll(t,-1,axis=0),axis=1);i=int(np.argmax(lengths))
        if lengths[i]<=maximum_edge:out.append(t);depths.append(depth)
        else:
            j=(i+1)%3;k=(i+2)%3;m=(t[i]+t[j])/2;stack.extend([(np.array([t[i],m,t[k]]),depth+1),(np.array([m,t[j],t[k]]),depth+1)])
        steps+=1;since+=1
        if since>=checkpoint_every:save('COMPLETE_PREFIX_AND_ALL_PENDING');since=0
    save('COMPLETE_ALL_TRIANGLES_NO_PENDING')
    return np.asarray(out,np.float64).reshape(-1,3,2),np.asarray(depths,np.int32)
