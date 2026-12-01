"""Exact predicates and conservative cells for finite binary source geometry.

No area epsilon, assumed input lattice, vertex reordering or mesh operations.
"""
import math
from fractions import Fraction


def binary_contour_orientation(contour):
    points=[tuple(float(x)for x in p)for p in contour]
    if len(points)<3 or any(len(p)!=2 or not all(map(math.isfinite,p))for p in points):
        raise ValueError('Finite exported Nx2 contour with at least three vertices required')
    ratios=[tuple(x.as_integer_ratio()for x in p)for p in points]
    D=max(d for p in ratios for _,d in p)
    if D&(D-1):raise ValueError('Non-binary exported coordinate denominator')
    xy=[tuple(n*(D//d)for n,d in p)for p in ratios]
    a=sum(p[0]*q[1]-p[1]*q[0]for p,q in zip(xy,xy[1:]+xy[:1]))
    return dict(sign=1 if a>0 else(-1 if a<0 else 0),exact_integer_twice_area=str(a),common_denominator_power2=D.bit_length()-1,coordinate_interpretation='Exact exported finite binary float values, without a native grid assumption')


def rational_triangle_clip_below(triangle,ceiling):
    if len(triangle)!=3 or any(len(p)!=3 for p in triangle):raise ValueError('One triangle required')
    if not math.isfinite(float(ceiling))or any(not math.isfinite(float(x))for p in triangle for x in p):raise ValueError('Finite triangle and ceiling required')
    t=[tuple(Fraction(float(x))for x in p)for p in triangle];cap=Fraction(float(ceiling));out=[]
    for a,b in zip(t,t[1:]+t[:1]):
        ia,ib=a[2]<=cap,b[2]<=cap
        if ia:out.append(a)
        if ia!=ib:
            u=(cap-a[2])/(b[2]-a[2]);out.append(tuple(a[j]+u*(b[j]-a[j])for j in range(3)))
    unique=[]
    for p in out:
        if not unique or p!=unique[-1]:unique.append(p)
    if len(unique)>1 and unique[0]==unique[-1]:unique.pop()
    return unique


def rational_twice_area(points):
    return sum((p[0]*q[1]-p[1]*q[0]for p,q in zip(points,points[1:]+points[:1])),Fraction(0))


def integer_hull(points):
    p=sorted(set(tuple(map(int,q))for q in points))
    if len(p)<=1:return p
    def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    lo=[];hi=[]
    for q in p:
        while len(lo)>=2 and cross(lo[-2],lo[-1],q)<=0:lo.pop()
        lo.append(q)
    for q in reversed(p):
        while len(hi)>=2 and cross(hi[-2],hi[-1],q)<=0:hi.pop()
        hi.append(q)
    return lo[:-1]+hi[:-1]


def exact_halfspace_certificate(points,hull,grid):
    """Whole convex polygon containment: exact all-vertex/all-edge halfspaces."""
    Q=Fraction(grid);scaled=[(Fraction(p[0])/Q,Fraction(p[1])/Q)for p in points];rows=[]
    for x,y in scaled:
        D=math.lcm(x.denominator,y.denominator);X=x.numerator*(D//x.denominator);Y=y.numerator*(D//y.denominator)
        numerators=[(b[0]-a[0])*(Y-a[1]*D)-(b[1]-a[1])*(X-a[0]*D)for a,b in zip(hull,hull[1:]+hull[:1])]
        rows.append(dict(positive_denominator=str(D),all_edge_cross_numerators=[str(n)for n in numerators],inside_all_halfspaces=all(n>=0 for n in numerators)))
    return dict(all_vertices_inside_all_CCW_halfspaces=all(r['inside_all_halfspaces']for r in rows),all_rows=rows,whole_polygon_reason='Each ideal clipped source triangle is convex; its vertices satisfy every halfspace of this convex hull, hence the entire polygon is enclosed. This is not a sampled nonconvex-region test.')


def ideal_cell_enclosures(points,grid=2.0**-27):
    if not math.isfinite(grid)or grid<=0 or math.frexp(grid)[0]!=.5:raise ValueError('Fixed positive binary grid required')
    Q=Fraction(grid);unpadded=[];padded=[]
    for p in points:
        x,y=Fraction(p[0])/Q,Fraction(p[1])/Q
        xl,xh=x.numerator//x.denominator,-((-x.numerator)//x.denominator);yl,yh=y.numerator//y.denominator,-((-y.numerator)//y.denominator)
        if any(abs(n)>=2**51 for n in [xl,xh,yl,yh]):raise ValueError('Exact binary serialization domain exceeded')
        unpadded.extend([(xl,yl),(xl,yh),(xh,yl),(xh,yh)])
        padded.extend([(xl-1,yl-1),(xl-1,yh+1),(xh+1,yl-1),(xh+1,yh+1)])
    H0,H1=integer_hull(unpadded),integer_hull(padded)
    if len(H0)<3 or len(H1)<3:raise ValueError('Positive ideal polygon needs finite cell enclosures')
    c0=exact_halfspace_certificate(points,H0,grid);c1=exact_halfspace_certificate([(Fraction(x)*Q,Fraction(y)*Q)for x,y in H0],H1,grid)
    if not c0['all_vertices_inside_all_CCW_halfspaces']or not c1['all_vertices_inside_all_CCW_halfspaces']:raise ValueError('Exact full ideal/cell enclosure certificate failed')
    return H0,H1,dict(ideal_polygon_inside_H0=c0,H0_inside_H1=c1)
