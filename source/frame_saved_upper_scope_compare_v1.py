"""One saved-array original/current upper-facet comparison, not CSG identity retry.

The new positive stock ends at .36. Retain both exact multisets for strict upper
and touch-.36-with-upper scopes. Nonmatching originals/current facets are saved
in full; this comparison does not label them removed material automatically.
"""
from pathlib import Path
import argparse, gc, hashlib, json, time, resource
import numpy as np
parser=argparse.ArgumentParser();parser.add_argument('--config',required=True);args=parser.parse_args();config=Path(args.config).resolve();T=time.monotonic()
def bind(p):
 p=Path(p).resolve();h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return dict(path=str(p),sha256=h.hexdigest())
C=json.loads(config.read_text());O=Path(C['output']);O.mkdir(exist_ok=False)
if C['scope']!='MINZ_GE_0P36_MAXZ_GT_0P36':raise ValueError('Unsupported declared scope')
refs=[C['original'],C['current']];banks=[]
for ref in refs:
 if bind(ref['path'])!={k:ref[k]for k in ['path','sha256']}:raise ValueError('Changed source/current array binding')
 with np.load(ref['path'],allow_pickle=False)as z:v=z['vertices'];f=z['faces']
 chunks=[];ids=[]
 for first in range(0,len(f),16384):
  tri=v[f[first:first+16384]];lo=tri[:,:,2].min(1);hi=tri[:,:,2].max(1);take=(lo>=.36)&(hi>.36)
  chunks.append(tri[take]);ids.append(np.arange(first,min(first+16384,len(f)))[take])
 tris=np.concatenate(chunks);fi=np.concatenate(ids);del chunks,ids,v,f;gc.collect()
 # Cyclic rotation preserves actual winding; no coordinate change, sorting of
 # geometric points, snapping, epsilon, rounding or new face triangulation.
 start=np.lexsort((tris[:,:,2],tris[:,:,1],tris[:,:,0]),axis=1)[:,0]
 canon=tris[np.arange(len(tris))[:,None],(start[:,None]+np.arange(3))%3]
 keys=np.ascontiguousarray(canon).reshape(len(canon),9).view('V72').reshape(-1)
 order=np.argsort(keys,kind='stable');banks.append((tris,fi,keys[order],order));del canon,start,keys;gc.collect()
left,right=banks;lk,rk=left[2],right[2]
# Compare complete multiset counts, retaining duplicate triangles explicitly.
lu,li,lc=np.unique(lk,return_index=True,return_counts=True);ru,ri,rc=np.unique(rk,return_index=True,return_counts=True)
u=np.union1d(lu,ru);lp=np.searchsorted(lu,u);rp=np.searchsorted(ru,u)
lcount=np.zeros(len(u),np.int64);rcount=lcount.copy();ok=lp<len(lu);lcount[ok]=np.where(lu[lp[ok]]==u[ok],lc[lp[ok]],0);ok=rp<len(ru);rcount[ok]=np.where(ru[rp[ok]]==u[ok],rc[rp[ok]],0)
bad=u[lcount!=rcount];allrows=[]
for label,bank in zip(['ORIGINAL','CURRENT'],banks):
 tris,fi,keys,order=bank;pos=np.searchsorted(bad,keys);mask=pos<len(bad)
 if len(bad):mask[mask]=bad[pos[mask]]==keys[mask]
 else:mask[:]=False
 idx=order[mask];q=O/(label+'-ALL-UNMATCHED-UPPER-FACETS.npz');np.savez_compressed(q,face_ids=fi[idx],triangles_XYZ=tris[idx]);allrows.append(dict(label=label,all_original_upper_touch_faces=len(tris),strict_all_vertices_above_point36_faces=int(np.all(tris[:,:,2]>.36,axis=1).sum()),unmatched_rows=len(idx),all_unmatched=bind(q)))
report=dict(status='COMPLETE_SAVED_ARRAY_UPPER_SCOPE_EXACT_MULTISET_COMPARISON_NOT_UNIVERSAL_MATERIAL_IDENTITY',config=bind(config),producer=bind(__file__),source_front=refs[0],current_front=refs[1],scope='ALL_FACES_MIN_VERTEX_Z_GE_0P36_AND_MAX_VERTEX_Z_GT_0P36; CYCLIC_ORIENTED_TRIANGLES_COMPLETE_MULTISET_EXACT_FLOAT64_BYTES',changed_coordinate_oriented_triangle_keys=len(bad),identical_complete_upper_touch_multiset=len(bad)==0,rows=allrows,limits=['No Boolean, kernel query, surface ownership classifier, source edits, native or rendering.','Exact upper-facet identity does not itself certify low mat, lower mixed faces or visual/profile approval.','Earlier source-minus-body signed residual remains retained and is not relabelled empty.'],seconds=time.monotonic()-T,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
(O/'REPORT.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
