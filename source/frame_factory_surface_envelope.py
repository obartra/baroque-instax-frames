"""Exact rational reciprocal closed-triangle distance-envelope certificate.

This proves a sufficient uniform surface-position bound, not topology, sheet
multiplicity, solid membership, fit, printability, style or native equivalence.
No mesh geometry is altered. Nonempty uncovered regions are retained.
"""
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import argparse,hashlib,json,math
import numpy as np
import frame_factory_configured_assembly as a
import frame_factory_exact_planar_surface as exact


def area2(poly):return sum(p[0]*q[1]-p[1]*q[0]for p,q in zip(poly,poly[1:]+poly[:1]))if len(poly)>=3 else F(0)
def dimension(poly):
    if not poly:return -1
    if len(set(poly))==1:return 0
    return 2 if area2(poly)!=0 else 1

def clean(poly):
    out=[]
    for p in poly:
        if not out or p!=out[-1]:out.append(p)
    if len(out)>1 and out[0]==out[-1]:out.pop()
    return out

def value(line,p):return line[0]*p[0]+line[1]*p[1]+line[2]
def clip(poly,line):
    if not poly:return []
    out=[];previous=poly[-1];vp=value(line,previous)
    for current in poly:
        vc=value(line,current)
        if (vp>=0)!=(vc>=0):
            t=vp/(vp-vc);out.append((previous[0]+t*(current[0]-previous[0]),previous[1]+t*(current[1]-previous[1])))
        if vc>=0:out.append(current)
        previous=current;vp=vc
    return clean(out)

def edges(poly):
    return [(p[1]-q[1],q[0]-p[0],p[0]*q[1]-q[0]*p[1])for p,q in zip(poly,poly[1:]+poly[:1])]
def ccw(poly):
    return list(reversed(poly))if area2(poly)<0 else list(poly)

def subtract_convex(poly,covered):
    """Closures of all positive-dimensional uncovered-interior cells.

    Lower-dimensional clipping fragments are counted explicitly. Full original
    edges are checked separately against the finite union of CLOSED patches.
    A positive-area query's interior cannot be covered while a lone internal
    line/point remains uncovered by a finite closed union (closure theorem).
    """
    inside=poly;out=[];fragments=0
    for line in edges(covered):
        outside=clip(inside,tuple(-x for x in line));d=dimension(outside)
        if d==2:out.append(outside)
        elif d>=0:fragments+=1
        inside=clip(inside,line)
        if dimension(inside)<2:break
    return out,fragments

def segment_interval(p,q,poly):
    lo,hi=F(0),F(1)
    for line in edges(poly):
        v0=value(line,p);slope=value(line,q)-v0
        if not slope:
            if v0<0:return None
        elif slope>0:lo=max(lo,-v0/slope)
        else:hi=min(hi,-v0/slope)
        if lo>hi:return None
    return max(F(0),lo),min(F(1),hi)

def segment_gaps(p,q,polys):
    intervals=[]
    for poly in polys:
        r=segment_interval(p,q,poly)
        if r is not None and r[0]<=r[1]:intervals.append(r)
    intervals.sort();end=F(0);covered_zero=False;gaps=[]
    for lo,hi in intervals:
        if lo<=0<=hi:covered_zero=True
        if lo>end:gaps.append((end,lo))
        end=max(end,hi)
    if end<1:gaps.append((end,F(1)))
    if not covered_zero:gaps.append((F(0),F(0)))
    return gaps

def rational(value):return [str(value.numerator),str(value.denominator)]
def polygon_json(poly):return [[rational(x),rational(y)]for x,y in poly]

def height_line(plane,drop):
    keep=[i for i in range(3)if i!=drop]
    return F(-plane[keep[0]],plane[drop]),F(-plane[keep[1]],plane[drop]),F(-plane[3],plane[drop])

def good_patch(query,target,query_plane,target_plane,drop,limit_grid):
    keep=[i for i in range(3)if i!=drop]
    qa=ccw([(F(p[keep[0]]),F(p[keep[1]]))for p in query]);qb=ccw([(F(p[keep[0]]),F(p[keep[1]]))for p in target])
    if dimension(qb)!=2:return [],None
    poly=qb
    for line in edges(qa):poly=clip(poly,line)
    if dimension(poly)<2:return [],None
    ha=height_line(query_plane,drop);hb=height_line(target_plane,drop);difference=tuple(x-y for x,y in zip(ha,hb))
    poly=clip(poly,(-difference[0],-difference[1],limit_grid-difference[2]))
    poly=clip(poly,(difference[0],difference[1],limit_grid+difference[2]))
    if dimension(poly)<2:return [],None
    worst=max(abs(value(difference,p))for p in poly)
    return ccw(poly),worst

def tube_patch(query,target,query_plane,drop,limit_grid):
    """Exact H-representation of target triangle + half-bound axis cube.

    Minkowski facet normals are triangle normal, cube face normals, and all
    triangle-edge/cube-edge cross products. Include both signs and every valid
    support plane; duplicate normals are removed exactly. The cube's Euclidean
    radius is sqrt(3)/2 times the stated bound, strictly below that bound.
    Clipping is in the query triangle's exact dominant-axis coordinates.
    """
    if limit_grid<=0:return []
    def cross(u,v):return(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
    axes=[(1,0,0),(0,1,0),(0,0,1)];normals=set()
    e=[tuple(b-a for a,b in zip(p,q))for p,q in zip(target,target[1:]+target[:1])]
    candidates=axes+[cross(e[0],e[1])]+[cross(edge,axis)for edge in e for axis in axes]
    for n in candidates:
        g=math.gcd(*n)
        if not g:continue
        n=tuple(x//g for x in n);normals.add(n);normals.add(tuple(-x for x in n))
    keep=[i for i in range(3)if i!=drop];ha=height_line(query_plane,drop)
    poly=ccw([(F(p[keep[0]]),F(p[keep[1]]))for p in query])
    for n in sorted(normals):
        support=max(sum(a*b for a,b in zip(n,p))for p in target)+limit_grid*sum(abs(x)for x in n)/2
        line=(-n[keep[0]]-n[drop]*ha[0],-n[keep[1]]-n[drop]*ha[1],support-n[drop]*ha[2])
        poly=clip(poly,line)
        if dimension(poly)<2:return []
    return ccw(poly)


def raw_mesh_inventory(v,f,keys):
    """No component/area/sign filtering; descriptive topology checks only."""
    import trimesh
    mesh=trimesh.Trimesh(v,f,process=False);c=Counter(keys)
    duplicates=[{'oriented_key_sha256':hashlib.sha256(repr(k).encode()).hexdigest(),'occurrences':n}for k,n in c.items()if n>1]
    opposite=0;seen=set()
    for k,n in c.items():
        reverse=min((k[0],k[2],k[1]),(k[2],k[1],k[0]),(k[1],k[0],k[2]))
        if reverse in c and reverse!=k and k not in seen:
            opposite+=min(n,c[reverse]);seen.add(k);seen.add(reverse)
    components=trimesh.graph.connected_components(mesh.face_adjacency,nodes=np.arange(len(f)),engine='scipy');rows=[]
    for ids in components:
        t=v[f[ids]];rows.append({'faces':len(ids),'bounds_mm':[t.reshape(-1,3).min(0).tolist(),t.reshape(-1,3).max(0).tolist()],'signed_volume_mm3':float(np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6)})
    return {'exact_oriented_duplicate_keys':duplicates,'opposite_winding_coincident_triangle_pairs':opposite,'indexed_face_components_all':rows,'is_watertight':bool(mesh.is_watertight),'is_winding_consistent':bool(mesh.is_winding_consistent),'scope':'Descriptive raw inventory; repeated or overlapping sheets with different tessellation are not fully detected by this inventory. Distance coverage does not prove multiplicity/topology.'}


def directional(source_v,source_f,source_i,source_keys,excess,target_v,target_f,target_i,limit,exponent):
    query_ids=[j for j,k in enumerate(source_keys)if k in excess];target_lo=target_v[target_f].min(1);target_hi=target_v[target_f].max(1)
    cache={};rows=[];failures=[];degenerate=[];max_bound=F(0);limit_grid=limit*(1<<exponent)
    for index in query_ids:
        query=tuple(source_i[int(j)]for j in source_f[index]);pw=exact.plane_and_winding(query)
        if pw is None:degenerate.append(index);continue
        plane,winding=pw;drop=max(range(3),key=lambda j:abs(plane[j]));keep=[j for j in range(3)if j!=drop]
        polygon=ccw([(F(p[keep[0]]),F(p[keep[1]]))for p in query]);uncovered=[polygon];patches=[];used=[];witnesses=[];fragments=0;certificate=hashlib.sha256();query_bounds=source_v[source_f[index]]
        # Outward-one-ULP bounds are conservative for exact input floats±limit.
        lo=np.nextafter(query_bounds.min(0)-float(limit),-np.inf);hi=np.nextafter(query_bounds.max(0)+float(limit),np.inf)
        candidates=np.flatnonzero(np.all(target_hi>=lo,1)&np.all(target_lo<=hi,1));prepared=[]
        for j in candidates:
            j=int(j)
            if j not in cache:
                tri=tuple(target_i[int(x)]for x in target_f[j]);cache[j]=(tri,exact.plane_and_winding(tri))
            tri,tp=cache[j]
            if tp is None or not tp[0][drop]:continue
            if winding*tp[1]*sum(x*y for x,y in zip(plane[:3],tp[0][:3]))<=0:continue
            prepared.append((tp[0]!=plane,j,tri,tp[0]))
        prepared.sort(key=lambda x:(x[0],x[1]))
        for _,j,tri,target_plane in prepared:
            patch,worst=good_patch(query,tri,plane,target_plane,drop,limit_grid)
            options=[]
            if patch:options.append(('axial',patch,worst/(1<<exponent)))
            tube=tube_patch(query,tri,plane,drop,limit_grid)
            if tube:options.append(('triangle_plus_half_bound_axis_cube',tube,limit))
            for method,patch,certified_bound in options:
                patches.append(patch);used.append({'face':j,'method':method});witnesses.append({'target_face':j,'method':method,'projected_grid_polygon':polygon_json(patch),'certified_separation_bound_mm_exact':rational(certified_bound)});max_bound=max(max_bound,certified_bound);certificate.update(repr((j,method,patch)).encode())
                remaining=[]
                for piece in uncovered:
                    pieces,n=subtract_convex(piece,patch);remaining.extend(pieces);fragments+=n
                uncovered=remaining
                if not uncovered and all(not segment_gaps(p,q,patches)for p,q in zip(polygon,polygon[1:]+polygon[:1])):break
            if not uncovered and all(not segment_gaps(p,q,patches)for p,q in zip(polygon,polygon[1:]+polygon[:1])):break
        boundaries=[{'edge':j,'gaps_closed_parameter_bounds':[list(map(rational,r))for r in segment_gaps(p,q,patches)]}for j,(p,q)in enumerate(zip(polygon,polygon[1:]+polygon[:1]))]
        failed=bool(uncovered or any(e['gaps_closed_parameter_bounds']for e in boundaries))
        row={'source_face_id':index,'target_candidate_faces':len(candidates),'used_target_faces':used,'coverage_digest':certificate.hexdigest(),'projection_drop_axis':drop,'exact_patch_witnesses':witnesses,'exact_lower_dimensional_clipping_fragments_classified_by_closed_coverage':fragments,'whole_closed_triangle_covered':not failed}
        if failed:
            row.update(uncovered_positive_area_closures_grid=[polygon_json(p)for p in uncovered],uncovered_original_boundary=boundaries,projection_drop_axis=drop);failures.append(index)
        rows.append(row)
    return {'all_excess_source_face_ids':query_ids,'nondegenerate_closed_triangle_results':rows,'unmatched_degenerate_face_ids_insufficient_evidence':degenerate,'failed_complete_triangle_ids':failures,'maximum_certified_used_patch_separation_mm_exact':rational(max_bound),'maximum_certified_used_patch_separation_mm':float(max_bound),'complete_distance_envelope_pass':not failures and not degenerate}


def bound_meshes(av,af,ev,ef,limit):
    if not isinstance(limit,F)or limit<0:raise ValueError('nonnegative exact rational bound required')
    exponent=max((float(x).as_integer_ratio()[1].bit_length()-1 for v in [av,ev]for x in v.flat),default=0)
    ai=exact.grid_vertices(av,exponent);ei=exact.grid_vertices(ev,exponent);ak=[exact.triangle_key(ai,f)for f in af];ek=[exact.triangle_key(ei,f)for f in ef];ac=Counter(ak);ec=Counter(ek)
    actual=directional(av,af,ai,ak,ac-ec,ev,ef,ei,limit,exponent);expected=directional(ev,ef,ei,ek,ec-ac,av,af,ai,limit,exponent)
    return {'method':'reciprocal-exact-rational-axial-and-half-bound-cube-envelope/v2','tube_certificate':'Exact target-triangle Minkowski sum with axis-aligned cube of half-side bound/2. Every covered point has squared Euclidean displacement <=3*bound^2/4; axial patches independently bound Euclidean displacement by bound.', 'bound_mm_exact':rational(limit),'bound_mm':float(limit),'binary_grid_denominator_power2':exponent,'common_exact_oriented_triangle_occurrences':sum((ac&ec).values()),'actual_to_expected':actual,'expected_to_actual':expected,'complete_reciprocal_distance_envelope_pass':actual['complete_distance_envelope_pass']and expected['complete_distance_envelope_pass'],'actual_raw_inventory':raw_mesh_inventory(av,af,ak),'expected_raw_inventory':raw_mesh_inventory(ev,ef,ek),'multiplicity_and_topology_status':'NOT_PROVEN_BY_DISTANCE_ENVELOPE. Raw exact duplicate/opposite-winding/component/watertightness inventories preserved; arbitrary overlapping sheets with different tessellation remain separate.','scope':'Whole closed nondegenerate triangle coverage and reciprocal uniform POSITION envelope only. Original exact-array and exact-planar failures remain. No source layout, geometry, fit, native, mechanical or style approval.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('config');p.add_argument('--out',required=True);args=p.parse_args();cfg=json.loads(Path(args.config).read_text());out=Path(args.out);out.mkdir(parents=True,exist_ok=False)
    for dep in cfg['dependencies']:a.binding(dep)
    av,af=a.arrays(a.binding(cfg['actual']));ev,ef=a.arrays(a.binding(cfg['expected']));r=bound_meshes(av,af,ev,ef,F(*cfg['bound_mm_num_den']))
    r.update(status='WHOLE_RECIPROCAL_POSITION_ENVELOPE_PASS'if r['complete_reciprocal_distance_envelope_pass']else'WHOLE_RECIPROCAL_POSITION_ENVELOPE_INCOMPLETE_OR_FAILED',producer={'path':str(Path(__file__).resolve()),'sha256':a.sha(__file__)},config={'path':str(Path(args.config).resolve()),'sha256':a.sha(args.config)},actual=cfg['actual'],expected=cfg['expected'],print_authorized=False,publication_authorized=False)
    for name,v,f in [('actual',av,af),('expected',ev,ef)]:
        ids=list(r[name+'_to_'+('expected'if name=='actual'else'actual')]['failed_complete_triangle_ids'])+list(r[name+'_to_'+('expected'if name=='actual'else'actual')]['unmatched_degenerate_face_ids_insufficient_evidence']);file=out/(name+'-ALL-UNCERTIFIED-SOURCE-FACES.npz');np.savez_compressed(file,source_face_ids=np.array(ids,int),triangles=v[f[ids]]);r[name+'_uncertified_raw']={'path':str(file.resolve()),'sha256':a.sha(file),'faces':len(ids)}
    (out/'WHOLE-SURFACE-ENVELOPE-REPORT.json').write_text(json.dumps(r,indent=2)+chr(10));print(json.dumps({k:r[k]for k in ['status','bound_mm','complete_reciprocal_distance_envelope_pass']}))
if __name__=='__main__':main()
