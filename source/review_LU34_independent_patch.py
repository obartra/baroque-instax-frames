"""Independent root review of another author's fixed-boundary side proposal.

New exact Fraction predicates against ALL PL AABB partners, native and actual
STL coordinates. No geometry writes or reuse of author intersection results.
"""
from pathlib import Path
from fractions import Fraction as Q
import json,hashlib,itertools
import numpy as np,trimesh as tm
from meshlib import mrmeshpy as mm,mrmeshnumpy as mn
from paths import ROOT
O=ROOT/'quality/independent-LU34-side-review-2026-11-23';O.mkdir(exist_ok=True)
A=ROOT/'quality/author-LU-side-embedding-v34-2026-11-23/frozen-build'
P=A/'body-exact-solid.npz';S=A/'LU-local-side-v34.stl'
OLD=ROOT/'build/botanical-LU-C-return-v33-2026-11-23/body-exact-solid.npz'
d=np.load(P);old=np.load(OLD);v=d['vertices'];ff=d['faces'];ov=old['vertices'];of=old['faces']
changed=np.flatnonzero(np.any(ff!=of,axis=1));assert np.array_equal(v,ov)
assert changed.tolist()==[796226,796238]
raw=tm.load(S,process=False);assert np.array_equal(raw.triangles,v[ff].astype(np.float32))

def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,t):return tuple(x*t for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def inside(p,t,n):
    # Orientations along each edge in the triangle's own plane.
    return all(dot(cross(sub(t[(k+1)%3],t[k]),sub(p,t[k])),n)>=0 for k in range(3))
def on_segment(p,a,b):
    ab=sub(b,a);ap=sub(p,a)
    if cross(ab,ap)!=(0,0,0):return False
    return 0<=dot(ap,ab)<=dot(ab,ab)
def edge_hits(a,b,t,n):
    da=dot(n,sub(a,t[0]));db=dot(n,sub(b,t[0]));hits=[]
    if da==0 and inside(a,t,n):hits.append(a)
    if db==0 and inside(b,t,n):hits.append(b)
    if da*db<0:
        p=add(a,mul(sub(b,a),da/(da-db)))
        if inside(p,t,n):hits.append(p)
    return hits
def segment_cross2(a,b,c,d):
    # Used only for coplanar edges, returns exact parameters if not parallel.
    r=sub(b,a);s=sub(d,c);den=r[0]*s[1]-r[1]*s[0]
    if den==0:return None
    ca=sub(c,a);t=(ca[0]*s[1]-ca[1]*s[0])/den;u=(ca[0]*r[1]-ca[1]*r[0])/den
    return t if 0<=t<=1 and 0<=u<=1 else None
def intersection_points(a,b):
    n=cross(sub(a[1],a[0]),sub(a[2],a[0]));m=cross(sub(b[1],b[0]),sub(b[2],b[0]))
    assert n!=(0,0,0)and m!=(0,0,0)
    points=[]
    if cross(n,m)==(0,0,0):
        if dot(n,sub(b[0],a[0]))!=0:return set()
        points.extend(p for p in a if inside(p,b,m));points.extend(p for p in b if inside(p,a,n))
        drop=max(range(3),key=lambda k:abs(n[k]));inds=[k for k in range(3)if k!=drop]
        for i,j in itertools.product(range(3),repeat=2):
            p,q=a[i],a[(i+1)%3];r,s=b[j],b[(j+1)%3]
            t=segment_cross2(tuple(p[k]for k in inds),tuple(q[k]for k in inds),tuple(r[k]for k in inds),tuple(s[k]for k in inds))
            if t is not None:points.append(add(p,mul(sub(q,p),t)))
    else:
        for k in range(3):points.extend(edge_hits(a[k],a[(k+1)%3],b,m));points.extend(edge_hits(b[k],b[(k+1)%3],a,n))
    return set(points)

def exact_patch(coords,label):
    tri=coords[ff];lower=tri.min(1);upper=tri.max(1);results=[];cache={}
    def exact(i):
        if i not in cache:cache[i]=tuple(tuple(Q(float(c))for c in p)for p in tri[i])
        return cache[i]
    seen=set();bad=[]
    for i in changed:
        partners=np.flatnonzero(np.all((upper>=lower[i])&(lower<=upper[i]),axis=1))
        for j in partners:
            if i==j:continue
            pair=tuple(sorted((int(i),int(j))))
            if pair in seen:continue
            seen.add(pair);points=intersection_points(exact(i),exact(j));shared=np.intersect1d(ff[i],ff[j])
            if not points:continue
            allowed=[tuple(Q(float(c))for c in coords[k])for k in shared]
            if len(allowed)==0:invalid=points
            elif len(allowed)==1:invalid={p for p in points if p!=allowed[0]}
            elif len(allowed)==2:invalid={p for p in points if not on_segment(p,*allowed)}
            else:raise AssertionError('duplicate triangle')
            row={'faces':pair,'shared_ids':shared.tolist(),'intersection_points':[[str(x)for x in p]for p in sorted(points)],'outside_shared_simplex':[[str(x)for x in p]for p in sorted(invalid)]}
            results.append(row)
            if invalid:bad.append(row)
    (O/(label+'-exact-pairs.json')).write_text(json.dumps(results,indent=2)+'\n')
    return {'all_3D_AABB_pair_count':len(seen),'exact_intersecting_pairs':len(results),'invalid_pairs':bad}

def topology(coords):
    edges=np.vstack([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]]);canonical=np.sort(edges,1)
    unique,inverse,count=np.unique(canonical,axis=0,return_inverse=True,return_counts=True)
    orient=np.where(edges[:,0]==canonical[:,0],1,-1);net=np.bincount(inverse,weights=orient,minlength=len(unique))
    # Every vertex link must be one connected cycle: independent local link
    # DSU, preserving corners so a pinched closed edge graph cannot pass.
    corners=ff.ravel();idx=np.argsort(corners);ordered=corners[idx];starts=np.r_[0,np.flatnonzero(np.diff(ordered))+1,len(ordered)]
    invalid_fans=[]
    for start,end in zip(starts[:-1],starts[1:]):
        cornerids=idx[start:end];vertex=int(ordered[start]);faces=ff[cornerids//3]
        links=[tuple(int(k)for k in face if k!=vertex)for face in faces]
        nbr={}
        for a,b in links:nbr.setdefault(a,set()).add(b);nbr.setdefault(b,set()).add(a)
        stack=[next(iter(nbr))];seen=set()
        while stack:
            q=stack.pop()
            if q not in seen:seen.add(q);stack.extend(nbr[q]-seen)
        if len(seen)!=len(nbr)or any(len(x)!=2 for x in nbr.values()):invalid_fans.append(vertex)
    tri=coords[ff];norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);area=np.linalg.norm(norm,axis=1)/2
    return {'vertices':len(coords),'faces':len(ff),'Euler':len(coords)-len(unique)+len(ff),'edge_incidence_not2':int((count!=2).sum()),'winding_imbalance_edges':int((net!=0).sum()),'zero_area_faces':np.flatnonzero(area==0).tolist(),'invalid_vertex_fans':invalid_fans,'unique_coordinate_count':len(np.unique(coords,axis=0))}

results={'reviewer':'root CRITIC; LU34 authored by manufacturing_audit, no root geometry edits','scope':'Exact new side topology/export and changed-patch embedding; prior33 full unchanged-geometry sweep evidence retained. No art/normal-wall/physical/globalprintpass.','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in[P,S,OLD]],'changed_face_ids':changed.tolist(),'all_vertices_bitwise_equal33':bool(np.array_equal(v,ov)),'all_front_faces_bitwise_equal33':bool(np.array_equal(ff[d['front_face_mask']],of[d['front_face_mask']])),'prior33_external_embedding_evidence':'quality/manufacturing-LU-C-return-v33-2026-11-23/REPORT.md; prior3 strict pairs all involve changed face796226. All newly introduced pairs independently exact-tested here.'}
for name,coords in [('native',v),('actual-STL',v.astype(np.float32).astype(float))]:
    results[name]={'topology':topology(coords),'exact_new_patch_vs_all':exact_patch(coords,name)}
    (O/'findings.json').write_text(json.dumps(results,indent=2)+'\n');print(name,results[name]['topology'],results[name]['exact_new_patch_vs_all']['all_3D_AABB_pair_count'],flush=True)
lib=mn.meshFromFacesVerts(ff.astype(np.int32),v.astype(np.float32));pairs=mm.findSelfCollidingTriangles(mm.MeshPart(lib))
results['independent_full_actual_STL_MeshLib_pairs']=[(int(p.aFace),int(p.bFace))for p in pairs]
results['verdict']='PASS limited topology/export/embedding correction'if not pairs and all(not results[k]['exact_new_patch_vs_all']['invalid_pairs']and not results[k]['topology']['invalid_vertex_fans']and not results[k]['topology']['zero_area_faces']for k in ['native','actual-STL'])else'REVISE'
(O/'findings.json').write_text(json.dumps(results,indent=2)+'\n');(O/'reviewer.py').write_bytes(Path(__file__).read_bytes());print(results['verdict'],flush=True)
