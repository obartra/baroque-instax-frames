"""Own-form stepped underside stock under exact retained source triangle ceilings.

Version6 preserves point-touch boundary fans as separate coincident indices.
Earlier versions remain immutable.
This new adapter never edits a source mesh. Its caller supplies complete frozen
whole-form contours, exact original lower/upper facets and protected negatives.
All components and holes of every supplied positive contour are extruded.
"""
from pathlib import Path
import hashlib
from fractions import Fraction
import numpy as np
import shapely
import manifold3d as m

def binding(path):
    path=Path(path).resolve();h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return dict(path=str(path),sha256=h.hexdigest())

def read_polygon(ref):
    if binding(ref['path'])['sha256']!=ref['sha256']:raise ValueError('Stale contour')
    p=shapely.from_wkb(Path(ref['path']).read_bytes())
    if not p.is_valid:raise ValueError('Invalid contour; no automatic repair')
    return p

def read_mesh(ref):
    if binding(ref['path'])['sha256']!=ref['sha256']:raise ValueError('Stale mesh')
    with np.load(ref['path'],allow_pickle=False) as z:
        return m.Manifold(m.Mesh64(np.asarray(z['vertices'],np.float64),np.asarray(z['faces'],np.uint64)))

def add(solids):
    return m.Manifold.batch_boolean(solids,m.OpType.Add) if solids else m.Manifold()

def _exact_segment_covered(edge,cover_edges,xy):
    a,b=[tuple(Fraction(float(v))for v in xy[i])for i in edge];d=(b[0]-a[0],b[1]-a[1]);axis=0 if d[0]!=0 else 1
    if d[axis]==0:return True,[]
    intervals=[]
    for e in cover_edges:
        c,f=[tuple(Fraction(float(v))for v in xy[i])for i in e]
        if any(d[0]*(p[1]-a[1])-d[1]*(p[0]-a[0])!=0 for p in[c,f]):continue
        u,v=sorted(((c[axis]-a[axis])/d[axis],(f[axis]-a[axis])/d[axis]));u=max(Fraction(0),u);v=min(Fraction(1),v)
        if u<v:intervals.append((u,v,e))
    end=Fraction(0);proof=[]
    for u,v,e in sorted(intervals):
        if u>end:return False,proof
        end=max(end,v);proof.append(dict(edge=list(map(int,e)),from_t=str(u),to_t=str(v)))
    return end==1,proof

def complete_cap(q):
    """Exact point-identity map; preserves all nonzero exterior/hole edges."""
    rings=[np.asarray(q.exterior.coords,np.float64)[:-1],*[np.asarray(r.coords,np.float64)[:-1]for r in q.interiors]]
    if any(len(r)<3 for r in rings):raise ValueError('Every complete ring needs three vertices')
    xy=[];indices={};maps=[];zeroedges=[];expected=set();occurrences={}
    for ri,ring in enumerate(rings):
        mapping=[]
        for i,p in enumerate(ring):
            key=tuple(p)
            if key not in indices:indices[key]=len(xy);xy.append(p)
            mapping.append(indices[key]);occurrences.setdefault(indices[key],[]).append([ri,i])
        maps.append(mapping)
        for i,u in enumerate(mapping):
            v=mapping[(i+1)%len(mapping)]
            if u==v:zeroedges.append(dict(ring=ri,edge=[i,(i+1)%len(mapping)],identical_coordinate_index=u))
            else:expected.add(tuple(sorted((u,v))))
    point_touches=sum(len(v)-1 for v in occurrences.values())>len(zeroedges)
    xy=np.asarray(xy,np.float64);triangles=shapely.constrained_delaunay_triangles(q);cap=[]
    for triangle in shapely.get_parts(triangles):
        if triangle.geom_type!='Polygon':raise ValueError('Constrained triangle not areal')
        coords=list(triangle.exterior.coords)[:-1]
        if len(coords)!=3 or any(tuple(p)not in indices for p in coords):raise ValueError('Constrained cap introduced a new point or nontriangle')
        face=[indices[tuple(p)]for p in coords]
        if not shapely.is_ccw(triangle.exterior):face=face[::-1]
        cap.append(face)
    f=np.asarray(cap,np.uint64).reshape(-1,3)
    if not len(f):raise ValueError('Complete positive contour triangulation empty')
    edges=np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]));unique,first,counts=np.unique(np.sort(edges,axis=1),axis=0,return_index=True,return_counts=True)
    if np.any(counts>2):raise ValueError('Cap edge incidence exceeds two')
    actual=set(map(tuple,unique[counts==1]))
    subdivisions=[]
    if actual!=expected:
        for direction,edgeset,other in [('original_to_cap',expected-actual,actual),('cap_to_original',actual-expected,expected)]:
            for edge in edgeset:
                covered,cover=_exact_segment_covered(edge,other,xy)
                if not covered:raise ValueError('Complete nonzero exterior/hole boundary support changed')
                subdivisions.append(dict(direction=direction,edge=list(map(int,edge)),exact_rational_cover=cover))
    proof=dict(original_ring_to_exact_coordinate_index_maps=maps,exact_zero_length_edges=zeroedges,repeated_nonconsecutive_input_point_identity=point_touches,identical_point_set=True,identical_nonzero_boundary_segments=True,nonzero_boundary_edge_count=len(expected),cap_triangle_count=len(f),new_coordinates=0,exact_boundary_subdivision_proofs=subdivisions)
    return xy,f,edges[first[counts==1]],proof

def split_boundary_fans(xy,f,boundary):
    n=len(xy);xy=xy.copy();f=f.copy()
    # A pinch can be implicit in the middle of an exterior edge, not just
    # repeated in input rings. Detect it from COMPLETE cap boundary degree.
    degree=np.bincount(boundary.reshape(-1).astype(np.int64),minlength=n)
    fan_copies=[]
    for vertex in np.flatnonzero(degree>2):
        incident=np.flatnonzero(np.any(f==vertex,axis=1));neighbors={int(i):set()for i in incident};radial={}
        for faceid in incident:
            for other in f[faceid]:
                if other!=vertex:radial.setdefault(int(other),[]).append(int(faceid))
        for ids in radial.values():
            if len(ids)>2:raise ValueError('Nonmanifold radial cap edge')
            if len(ids)==2:neighbors[ids[0]].add(ids[1]);neighbors[ids[1]].add(ids[0])
        remaining=set(neighbors);fans=[]
        while remaining:
            stack=[min(remaining)];fan=set()
            while stack:
                item=stack.pop()
                if item in fan:continue
                fan.add(item);stack.extend(neighbors[item]-fan)
            remaining-=fan;fans.append(sorted(fan))
        for fan in fans[1:]:
            clone=len(xy);xy=np.concatenate((xy,xy[vertex][None,:]));ids=np.asarray(fan);ff=f[ids].copy();ff[ff==vertex]=clone;f[ids]=ff
            fan_copies.append(dict(original_coordinate_index=int(vertex),coincident_fan_vertex_index=clone,cap_face_indices=fan))
    if fan_copies:
        edges=np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]));unique,first,counts=np.unique(np.sort(edges,axis=1),axis=0,return_index=True,return_counts=True)
        if np.any(counts>2):raise ValueError('Split fan cap edge incidence exceeds two')
        boundary=edges[first[counts==1]]
    return xy,f,boundary,fan_copies

def extrude_polygon(p,z,h):
    """Whole-contour extrusion with exact boundary identity and no rounding.

    Consecutive duplicate vertices are zero-length identity edges, explicitly
    mapped. Point-touch boundary vertices are split by exact cap incident-face fans,
    with separate coincident 3D indices; no geometry or coordinate is changed.
    """
    if h<=0:raise ValueError('Positive extrusion height required')
    if not p.is_valid:raise ValueError('Invalid positive contour; no automatic repair')
    solids=[]
    for q in shapely.get_parts(p):
        if q.is_empty:continue
        if q.geom_type!='Polygon':raise ValueError('Positive contours must be areal; no component filter')
        xy,f,boundary,proof=complete_cap(q);n=len(xy)
        xy,f,boundary,fan_copies=split_boundary_fans(xy,f,boundary)
        n=len(xy);v=np.concatenate((np.c_[xy,np.full(n,z)],np.c_[xy,np.full(n,z+h)]))
        side=np.concatenate((np.c_[boundary[:,0],boundary[:,1],boundary[:,1]+n],np.c_[boundary[:,0],boundary[:,1]+n,boundary[:,0]+n])).astype(np.uint64)
        faces=np.concatenate((f[:,::-1],f+n,side));solids.append(m.Manifold(m.Mesh64(v,faces)))
    return add(solids)

def facet_prism(triangle,constant_z,above=False):
    """Closed exact triangular prism, one sloped and one horizontal end.

    Every original source XYZ is copied exactly. Reordering a triangle here
    changes only the new prism's winding, never the frozen source geometry.
    """
    t=np.array(triangle,np.float64,copy=True)
    if t.shape!=(3,3) or not np.isfinite(t).all():raise ValueError('Finite3x3 facet required')
    nz=np.cross(t[1]-t[0],t[2]-t[0])[2]
    if nz==0:raise ValueError('Nonvertical original facet required')
    if nz<0:t=t[[0,2,1]]
    flat=t.copy();flat[:,2]=constant_z
    if above:
        if np.any(t[:,2]>=constant_z):raise ValueError('Upper keepout top must exceed every source vertex')
        v=np.concatenate((t,flat))
    else:
        if np.any(t[:,2]<=constant_z):raise ValueError('Lower ceiling must exceed bed')
        v=np.concatenate((flat,t))
    f=np.array([[0,2,1],[3,4,5],[0,1,4],[0,4,3],[1,2,5],[1,5,4],[2,0,3],[2,3,5]],np.uint64)
    return m.Manifold(m.Mesh64(v,f))

def facet_union(triangles,constant_z,above=False,chunk_size=128):
    pieces=[]
    for first in range(0,len(triangles),chunk_size):
        batch=[]
        for i,t in enumerate(triangles[first:first+chunk_size]):
            q=facet_prism(t,constant_z,above)
            if str(q.status())!='Error.NoError':raise ValueError('Original facet prism rejected at index '+str(first+i)+': '+str(q.status()))
            batch.append(q)
        pieces.append(add(batch))
    return add(pieces)

def build_wholeform(row,upper_guard_top_z,save):
    sections=row['sections'];slabs=[]
    for a,b in zip(sections[:-1],sections[1:]):
        q=read_polygon(a['actual_positive_section']);slabs.append(extrude_polygon(q,a['z_mm'],b['z_mm']-a['z_mm']))
    fan=add(slabs);save('UNCLIPPED-ROOT-CONNECTED-WHOLEFORM-FAN',fan);del slabs
    ref=row['complete_source_original_ceiling_faces']
    if binding(ref['path'])['sha256']!=ref['sha256']:raise ValueError('Stale original ceiling facets')
    with np.load(ref['path'],allow_pickle=False) as z:tri=np.asarray(z['triangles_xyz'])
    ceiling=facet_union(tri,0.0);save('EXACT-ORIGINAL-SOURCE-FACET-DOWNWARD-CEILINGS',ceiling)
    under=fan^ceiling;save('WHOLEFORM-UNDER-ORIGINAL-SOURCE-CEILINGS',under);del ceiling,fan,tri
    ref=row['complete_source_upper_protector_faces']
    if binding(ref['path'])['sha256']!=ref['sha256']:raise ValueError('Stale original upper protectors')
    with np.load(ref['path'],allow_pickle=False) as z:upper=np.asarray(z['triangles_xyz'])
    # Complete frozen inventory; no area, volume, component or face threshold.
    guard=facet_union(upper,upper_guard_top_z,above=True)
    save('ALL-EXACT-ORIGINAL-UPPER-FACE-KEEP-OUTS',guard)
    held=under^guard;save('WHOLE-UPPER-PROTECTOR-STOCK-HELD',held)
    result=under-guard;save('ACTUAL-WHOLEFORM-POSITIVE-OPERATOR',result)
    save('ACTUAL-OPERATOR-UPPER-KEEP-OUT-INTERSECTION',result^guard)
    root=extrude_polygon(read_polygon(sections[0]['actual_positive_section']),0,.2)
    save('COMPLETE-NOMINAL-BEDROOT-MISSING-AFTER-CEILING-AND-UPPER-GUARDS',root-result)
    return result,guard
