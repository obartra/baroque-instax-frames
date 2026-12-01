"""Compare exact local triangle coordinate multisets; no geometry or approval.

Conservative triangle-AABB selection keeps full crossing facets. Cyclic vertex rotation
within a triangle and face ordering are ignored; winding and coordinates are exact.
All unmatched selected triangles are retained, without an area threshold.
"""
from pathlib import Path
import hashlib,json,sys,time
import numpy as np

def bind(p):
    p=Path(p);h=hashlib.sha256()
    with p.open('rb') as f:
        for x in iter(lambda:f.read(1048576),b''):h.update(x)
    return dict(path=str(p.resolve()),sha256=h.hexdigest())

def canonical(t):
    # Lexicographic vertex order; preserve every finite float64 coordinate.
    first=np.lexsort((t[:,:,2],t[:,:,1],t[:,:,0]),axis=1)[:,0]
    order=(first[:,None]+np.arange(3))%3
    return np.take_along_axis(t,order[:,:,None],axis=1).reshape(-1,9)

def main(cfg):
    start=time.monotonic();k=json.loads(Path(cfg).read_text())
    out=Path(k['output']);out.mkdir(exist_ok=False)
    report=dict(status='LOCAL_EXACT_TRIANGLE_INVENTORY_IN_PROGRESS',config=bind(cfg),producer=bind(__file__),sources={},regions=[],scope='AABB-selected oriented cyclic triangle coordinate multisets, not material-equivalence, native-ancestry or appearance approval')
    saved={}
    for side in ['old','current']:
        assert bind(k[side]['path'])==k[side]
        with np.load(k[side]['path'],allow_pickle=False) as a:
            v=a['vertices'];f=a['faces']
        local=[[] for _ in k['regions']]
        boxes=[np.array(r['bounds'],float) for r in k['regions']]
        for lo in range(0,len(f),20000):
            t=v[f[lo:lo+20000]];mn=t.min(1);mx=t.max(1)
            for i,b in enumerate(boxes):
                keep=(mn<=b[1]).all(1)&(mx>=b[0]).all(1)
                if keep.any():local[i].append(canonical(t[keep]))
        report['sources'][side]=dict(input=k[side],vertices=len(v),faces=len(f))
        del v,f,t,mn,mx
        for i,chunks in enumerate(local):
            a=np.concatenate(chunks) if chunks else np.empty((0,9),float)
            # np.unique returns counts, preserving multiplicities independently.
            u,c=np.unique(a,axis=0,return_counts=True)
            p=out/(side+'-'+str(k['regions'][i]['id'])+'.npz')
            np.savez_compressed(p,triangles=u.reshape(-1,3,3),multiplicities=c)
            saved[side,i]=(u,c,bind(p))
        del local
    for i,r in enumerate(k['regions']):
        a,ac,ap=saved['old',i];b,bc,bp=saved['current',i]
        # Byte keys retain exact coordinates (including signed-zero distinctions).
        ad={x.tobytes():int(c) for x,c in zip(a,ac)}
        bd={x.tobytes():int(c) for x,c in zip(b,bc)}
        keys=ad.keys()|bd.keys();old=[];new=[]
        for key in keys:
            delta=bd.get(key,0)-ad.get(key,0)
            if delta<0:old.extend([np.frombuffer(key,dtype=np.float64)]*(-delta))
            elif delta>0:new.extend([np.frombuffer(key,dtype=np.float64)]*delta)
        raw=out/('unmatched-'+str(r['id'])+'.npz')
        np.savez_compressed(raw,old=np.asarray(old,float).reshape(-1,3,3),current=np.asarray(new,float).reshape(-1,3,3))
        report['regions'].append(dict(**r,old_selected=int(ac.sum()),current_selected=int(bc.sum()),old_only=len(old),current_only=len(new),exact_multiset_equal=not old and not new,old_inventory=ap,current_inventory=bp,unmatched=bind(raw)))
        (out/'SAVED-PREFIX.json').write_text(json.dumps(report,indent=2)+'\n')
    report.update(status='COMPLETE_LOCAL_EXACT_TRIANGLE_INVENTORY_NOT_APPROVAL',seconds=time.monotonic()-start,source_modified=False,native_run=False)
    (out/'REPORT.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],seconds=report['seconds'],regions=[{z:r[z] for z in ['id','old_only','current_only','exact_multiset_equal']}for r in report['regions']])))

if __name__=='__main__':main(sys.argv[1])
