"""Read-only exact finite oriented planar-surface comparison.

Coordinates are exact binary rationals. No epsilon, fitting, registration,
rounding, welding, area cutoff or geometric construction is performed.
"""
from collections import Counter,defaultdict
from functools import reduce
from math import gcd
import argparse,json,hashlib
from pathlib import Path
import numpy as np
import frame_factory_configured_assembly as a

def grid_vertices(v,exponent):
    out=[]
    for row in v:
        p=[]
        for x in row:
            n,d=float(x).as_integer_ratio();p.append(n*((1<<exponent)//d))
        out.append(tuple(p))
    return out

def triangle_key(v,f):
    p,q,r=(v[int(i)]for i in f)
    return min((p,q,r),(q,r,p),(r,p,q))

def sub(p,q):return tuple(x-y for x,y in zip(p,q))
def cross(p,q):return(p[1]*q[2]-p[2]*q[1],p[2]*q[0]-p[0]*q[2],p[0]*q[1]-p[1]*q[0])
def dot(p,q):return sum(x*y for x,y in zip(p,q))
def primitive(coeff):
    d=reduce(gcd,(abs(x)for x in coeff),0)
    if not d:return None
    q=tuple(x//d for x in coeff)
    return tuple(-x for x in q)if next(x for x in q if x)!=abs(next(x for x in q if x))else q

def plane_and_winding(t):
    n=cross(sub(t[1],t[0]),sub(t[2],t[0]))
    if not any(n):return None
    coeff=primitive((*n,-dot(n,t[0])))
    i=next(i for i,x in enumerate(n)if x)
    return coeff,1 if n[i]*coeff[i]>0 else -1

def add_boundary(events,t,weight,drop):
    projected=[tuple(x for j,x in enumerate(p)if j!=drop)for p in t]
    for p,q in zip(projected,projected[1:]+projected[:1]):
        A=p[1]-q[1];B=q[0]-p[0];C=-A*p[0]-B*p[1];line=primitive((A,B,C))
        if line is None:raise ValueError('nondegenerate triangle had zero projected edge')
        axis=0 if B else 1
        x,y=p[axis],q[axis];direction=1 if y>x else -1
        lo,hi=sorted((x,y));events[line][lo]+=weight*direction;events[line][hi]-=weight*direction

def compare(av,af,ev,ef):
    if not np.isfinite(av).all()or not np.isfinite(ev).all():raise ValueError('finite coordinates required')
    exponent=max(float(x).as_integer_ratio()[1].bit_length()-1 for v in [av,ev]for x in v.flat)
    ai=grid_vertices(av,exponent);ei=grid_vertices(ev,exponent)
    ak=[triangle_key(ai,f)for f in af];ek=[triangle_key(ei,f)for f in ef]
    ac=Counter(ak);ec=Counter(ek);ad=ac-ec;ed=ec-ac
    groups=defaultdict(lambda:{'actual':Counter(),'expected':Counter()});degenerate={'actual':Counter(),'expected':Counter()}
    for name,difference in [('actual',ad),('expected',ed)]:
        for t,count in difference.items():
            p=plane_and_winding(t)
            if p is None:degenerate[name][t]+=count
            else:groups[p][name][t]+=count
    rows=[];failed_keys=set()
    for number,(key,values)in enumerate(sorted(groups.items())):
        plane,winding=key;drop=max(range(3),key=lambda i:abs(plane[i]));events=defaultdict(Counter)
        for name,weight in [('actual',1),('expected',-1)]:
            for t,count in values[name].items():add_boundary(events,t,weight*count,drop)
        nonzero=[]
        for line,evs in sorted(events.items()):
            ts=sorted(evs);current=0
            for j,x in enumerate(ts):
                current+=evs[x]
                if j+1<len(ts)and current:
                    nonzero.append({'line_integer_coefficients':[str(z)for z in line],'parameter_axis':0 if line[1]else 1,'interval_grid_integer':[str(x),str(ts[j+1])],'oriented_multiplicity_difference':current})
            if current:raise AssertionError('finite segment boundary did not close at infinity')
        equal=not nonzero
        if not equal:failed_keys.add(key)
        rows.append({'id':number,'plane_grid_integer_coefficients':[str(x)for x in plane],'winding':winding,'project_drop_axis':drop,'actual_unmatched_triangle_occurrences':sum(values['actual'].values()),'expected_unmatched_triangle_occurrences':sum(values['expected'].values()),'exact_oriented_coverage_equal':equal,'nonzero_complete_boundary_intervals':nonzero})
    degenerate_equal=degenerate['actual']==degenerate['expected']
    result={'method':'exact-binary-rational-plane-oriented-boundary-chain/v1','binary_grid_denominator_power2':exponent,'actual_all_faces':len(af),'expected_all_faces':len(ef),'common_exact_oriented_triangle_occurrences':sum((ac&ec).values()),'actual_excess_oriented_triangle_occurrences':sum(ad.values()),'expected_excess_oriented_triangle_occurrences':sum(ed.values()),'exact_plane_winding_groups':len(groups),'failed_plane_winding_groups':len(failed_keys),'degenerate_unmatched_actual_occurrences':sum(degenerate['actual'].values()),'degenerate_unmatched_expected_occurrences':sum(degenerate['expected'].values()),'degenerate_exact_multiset_equal':degenerate_equal,'groups':rows,'exact_oriented_planar_coverage_equal':not failed_keys and degenerate_equal,'proof_scope':'For each exact plane and winding, equality of finite oriented boundary chains implies equality of oriented triangle-interior coverage and multiplicity: the difference is a compactly supported planar integer 2-chain with zero boundary, hence zero outside and in every arrangement cell. Opposite windings are compared separately. Degenerate triangles require separate exact multiset equality. This is surface coverage, not mesh adjacency or solid/fit/native/style approval.','no_rounding_registration_weld_or_area_filter':True}
    # All source faces on a failing exact triangle key are retained as diagnostics.
    ids={}
    for name,keys,difference in [('actual',ak,ad),('expected',ek,ed)]:
        ids[name]=np.array([i for i,t in enumerate(keys)if t in difference and (plane_and_winding(t)in failed_keys or plane_and_winding(t)is None)],dtype=np.int64)
    return result,ids

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('config');p.add_argument('--out',required=True);args=p.parse_args();cfg=json.loads(Path(args.config).read_text());out=Path(args.out);out.mkdir(parents=True,exist_ok=False)
    for dependency in cfg['dependencies']:a.binding(dependency)
    av,af=a.arrays(a.binding(cfg['actual']));ev,ef=a.arrays(a.binding(cfg['expected']));r,ids=compare(av,af,ev,ef)
    r.update(status='EXACT_ORIENTED_PLANAR_COVERAGE_MATCH'if r['exact_oriented_planar_coverage_equal']else'EXACT_PLANE_OR_COVERAGE_DIFFERENCE',actual=cfg['actual'],expected=cfg['expected'],producer={'path':str(Path(__file__).resolve()),'sha256':a.sha(__file__)},config={'path':str(Path(args.config).resolve()),'sha256':a.sha(args.config)},print_authorized=False,publication_authorized=False)
    for name,v,f in [('actual',av,af),('expected',ev,ef)]:
        t=v[f[ids[name]]];file=out/(name+'-ALL-FAILING-PLANE-FACES.npz');np.savez_compressed(file,source_face_ids=ids[name],triangles=t)
        r[name+'_failing_faces']={'path':str(file.resolve()),'sha256':a.sha(file),'faces':len(t),'bounds_mm':[t.reshape(-1,3).min(0).tolist(),t.reshape(-1,3).max(0).tolist()]if len(t)else None}
    (out/'EXACT-PLANAR-SURFACE-REPORT.json').write_text(json.dumps(r,indent=2)+chr(10));print(json.dumps({k:r[k]for k in ['status','actual_excess_oriented_triangle_occurrences','expected_excess_oriented_triangle_occurrences','exact_plane_winding_groups','failed_plane_winding_groups']}))
if __name__=='__main__':main()
