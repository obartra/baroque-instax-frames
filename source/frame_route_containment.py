"""Roundoff-qualified planar route containment; no geometry repair or area waiver.

Fast GEOS covers is retained. Its false-boundary case uses exact rational
vertical cells of the binary64 inputs, including holes and concavities. Every
outside cell AND every raw GEOS difference fragment must fit one convex
capsule of an actual domain boundary segment. This proves whole cells, not
sampled points. A real excursion beyond the coordinate envelope fails.
"""
from fractions import Fraction as F
import math
import numpy as np
import shapely


def coordinate_envelope(geometries, midpoint_depth):
    """Declared float64 rounding model, not printer calibration or source tolerance.

    Each serialized endpoint contributes <=0.5 ULP/axis. Each midpoint
    (a+b)/2 contributes <=1 ULP/axis (rounded sum at scale2M, then exact
    binary halving). Depth d contributes <=d ULP. Relative domain-versus-cap
    uncertainty is <=(d+1) ULP/axis. L1 bound2*(d+1)*ULP contains the 2D
    Euclidean error. Certificate arithmetic is exact on supplied dyadic floats.
    Caller must declare actual construction depth; upstream model error is
    NOT bounded here. Non-subnormal, no-overflow arithmetic is required.
    """
    if type(midpoint_depth) is not int or midpoint_depth < 0:
        raise ValueError('Explicit nonnegative midpoint depth required')
    c=np.concatenate([shapely.get_coordinates(g) for g in geometries])
    if not np.isfinite(c).all():raise ValueError('Finite binary64 coordinates required')
    scale=max(1.,float(np.max(np.abs(c))))
    ulp=math.ulp(scale);tol=F.from_float(ulp)*(2*(midpoint_depth+1))
    return tol,dict(input_dtype='IEEE754 binary64; exact supplied coordinates',maximum_absolute_coordinate_mm=scale,input_ULP_mm=ulp,midpoint_depth=midpoint_depth,roundoff_envelope_mm=float(tol),roundoff_model='2*(depth+1)*maxcoordinateULP L1 bound; arithmetic uncertainty only, no physical/source-shape allowance')


def _parts(g):
    if g.is_empty:return
    if g.geom_type in ('Polygon','LineString','Point'):yield g
    else:
        for p in g.geoms:yield from _parts(p)


def _edges(g):
    out=[]
    for p in _parts(g):
        rings=[p.exterior,*p.interiors] if p.geom_type=='Polygon' else [p] if p.geom_type=='LineString' else []
        for r in rings:
            c=[tuple(F.from_float(float(x)) for x in q[:2]) for q in r.coords]
            out.extend((a,b) for a,b in zip(c,c[1:]) if a!=b)
    return out


def _cross(a,b):return a[0]*b[1]-a[1]*b[0]
def _sub(a,b):return a[0]-b[0],a[1]-b[1]
def _intersect(a,b,c,d):
    r,s=_sub(b,a),_sub(d,c);den=_cross(r,s)
    if not den:return None
    q=_sub(c,a);t,u=_cross(q,s)/den,_cross(q,r)/den
    return (a[0]+t*r[0],a[1]+t*r[1]) if 0<=t<=1 and 0<=u<=1 else None

def _point_segment_squared(p,a,b):
    v=_sub(b,a);w=_sub(p,a);vv=v[0]**2+v[1]**2
    dot=w[0]*v[0]+w[1]*v[1]
    if dot<=0:return w[0]**2+w[1]**2
    if dot>=vv:return (p[0]-b[0])**2+(p[1]-b[1])**2
    return _cross(v,w)**2/vv


def _capsule(points,domain_edges,tol):
    """Capsules are convex: all vertices inside proves their whole convex cell."""
    lo=tuple(min(p[i] for p in points) for i in (0,1));hi=tuple(max(p[i] for p in points) for i in (0,1))
    for j,(a,b) in enumerate(domain_edges):
        if any(lo[i]<min(a[i],b[i])-tol or hi[i]>max(a[i],b[i])+tol for i in (0,1)):continue
        if all(_point_segment_squared(p,a,b)<=tol*tol for p in points):return j
    return None


def _y(edge,x):
    a,b=edge
    return a[1]+(x-a[0])*(b[1]-a[1])/(b[0]-a[0])


def _cells(subject,domain_edges,tol,boundary_only):
    """Exact vertical arrangement. No domain/subject polygon buffering or healing."""
    se=_edges(subject);xs={p[0] for e in se for p in e};out=[];failed=[]
    if not xs:return out,failed
    low,high=min(xs),max(xs)
    for a,b in domain_edges:
        for p in (a,b):
            if low<p[0]<high:xs.add(p[0])
        for c,d in se:
            if max(min(a[0],b[0]),min(c[0],d[0]))>min(max(a[0],b[0]),max(c[0],d[0])):continue
            if max(min(a[1],b[1]),min(c[1],d[1]))>min(max(a[1],b[1]),max(c[1],d[1])):continue
            q=_intersect(a,b,c,d)
            if q is not None:xs.add(q[0])
    xx=sorted(xs)
    for l,r in zip(xx,xx[1:]) if subject.geom_type=='Polygon' else []:
        mid=(l+r)/2
        sc=sorted((_y(e,mid),i,e) for i,e in enumerate(se) if min(e[0][0],e[1][0])<mid<max(e[0][0],e[1][0]))
        dc=sorted((_y(e,mid),i,e) for i,e in enumerate(domain_edges) if min(e[0][0],e[1][0])<mid<max(e[0][0],e[1][0]))
        levels=sorted({y for y,_,_ in sc+dc})
        by_y={y:e for y,_,e in sc+dc}
        for a,b in zip(levels,levels[1:]):
            m=(a+b)/2
            if sum(y<m for y,_,_ in sc)%2==0:continue
            inside=sum(y<m for y,_,_ in dc)%2==1
            if inside and not boundary_only:continue
            e0,e1=by_y[a],by_y[b];points=[(l,_y(e0,l)),(r,_y(e0,r)),(r,_y(e1,r)),(l,_y(e1,l))]
            owner=_capsule(points,domain_edges,tol)
            row=dict(exact_vertices=[[str(x),str(y)]for x,y in points],inside_domain=inside,boundary_segment=owner)
            out.append(row)
            if owner is None:failed.append(row)
    # Include vertical edges/zero-area line remnants, split at every intersection.
    for a,b in se:
        if subject.geom_type=='Polygon' and a[0]!=b[0]:continue
        q=[a,b]
        for c,d in domain_edges:
            p=_intersect(a,b,c,d)
            if p is not None:q.append(p)
        axis=0 if a[0]!=b[0] else 1;q=sorted(set(q),key=lambda p:p[axis])
        for c,d in zip(q,q[1:]):
            m=((c[0]+d[0])/2,(c[1]+d[1])/2)
            # For polygon outside checks, its vertical edge is covered by closures
            # of the exact cells; raw boundary-only fragments must also qualify.
            if not boundary_only and subject.geom_type=='Polygon':continue
            owner=_capsule([c,d],domain_edges,tol);row=dict(exact_vertices=[[str(x),str(y)]for x,y in [c,d]],boundary_segment=owner)
            out.append(row)
            if owner is None:failed.append(row)
    return out,failed


def certify(hull,domain,*,midpoint_depth,mode='strict_roundoff',construction_resolution_mm=None):
    """Return certificate plus raw GEOS difference. Never changes either input."""
    if domain.geom_type not in ('Polygon','MultiPolygon') or hull.geom_type not in ('Polygon','LineString','Point'):raise ValueError('Polygonal domain and one complete route hull required')
    tol,meta=coordinate_envelope([hull,domain],midpoint_depth)
    if mode=='strict_roundoff':
        if construction_resolution_mm is not None:raise ValueError('Strict mode cannot take engineering resolution')
    elif mode=='engineering_resolution_bounded':
        if construction_resolution_mm is None or not math.isfinite(construction_resolution_mm) or construction_resolution_mm<=0:raise ValueError('Explicit positive construction resolution required')
        tol=F.from_float(float(construction_resolution_mm))
    else:raise ValueError('Unknown containment mode')
    meta.update(containment_mode=mode,applied_boundary_envelope_mm=float(tol),construction_resolution_mm=construction_resolution_mm,qualification='Engineering-resolution-bounded new additive containment; NOT exact subset/sourceidentity/roundoff proof' if mode=='engineering_resolution_bounded' else 'Strict declared input-coordinate roundoff model; upstream geometry accuracy unqualified')
    if not hull.is_valid or not domain.is_valid:raise ValueError('Valid input geometry required; no repair')
    raw=hull.difference(domain)
    if domain.covers(hull) and raw.is_empty:return dict(status='LIBRARY_COVERS_AND_EMPTY_DIFFERENCE',accepted=True,**meta,raw_difference_empty=True),raw
    de=_edges(domain);cells,bad=_cells(hull,de,tol,False);fragments=[];raw_bad=[]
    for i,p in enumerate(_parts(raw)):
        if p.geom_type=='Point':
            q=tuple(F.from_float(float(x))for x in p.coords[0]);owner=_capsule([q],de,tol);cc=[dict(boundary_segment=owner)];ff=[]if owner is not None else cc
        else:cc,ff=_cells(p,de,tol,True)
        fragments.append(dict(fragment=i,type=p.geom_type,all_exact_boundary_cells=cc,failed_cells=ff));raw_bad.extend(ff)
    accepted=not bad and not raw_bad
    return dict(status=('ENGINEERING_RESOLUTION_BOUNDARY_ONLY'if mode=='engineering_resolution_bounded' else'COORDINATE_ROUNDOFF_BOUNDARY_ONLY')if accepted else'REAL_OR_UNCERTIFIED_OUTSIDE_EXCURSION',accepted=accepted,**meta,raw_difference_empty=raw.is_empty,exact_outside_cells=cells,unqualified_outside_cells=bad,raw_difference_fragments=fragments,zero_excursions_beyond_coordinate_envelope=accepted),raw
