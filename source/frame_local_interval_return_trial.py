"""Bounded Canted leaf trial: constrain NEW stock to saved lowest intervals.

Diagnostic, not an automatic master-repair or manufacturing approval. Existing
source triangles are never changed. The caller binds the complete saved local
interval witness bank, source shadow, anatomical route and native target.
"""
from pathlib import Path
import argparse, gzip, hashlib, heapq, json, math, sys, time
import numpy as np
import shapely
from manifold3d import Manifold, Mesh64, CrossSection, FillRule
from shapely.geometry.polygon import orient

def bind(p):
    p=Path(p).resolve()
    return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())

def run(config):
    start=time.monotonic(); c=json.loads(Path(config).read_text()); out=Path(c['output']); out.mkdir(exist_ok=False)
    for b in c['bindings']:
        assert bind(b['path'])==b, ('stale',b['path'])
    sys.path.insert(0,c['source_directory'])
    import frame_bank_grown_underbelly as H
    from frame_geometry_report import planar_geometry_facts as facts
    sys.path.insert(0,c['section_directory'])
    from section_linework_r02 import partition
    def J(n,x): (out/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
    raw=(out/'ALL-GEOMETRY.wkb.gz').open('wb'); desc=[]
    def emit(g,role):
        z=gzip.compress(shapely.to_wkb(g),mtime=0); i=len(desc)
        desc.append(dict(offset=raw.tell(),length=len(z),role=role,facts=facts(g)));raw.write(z);return i
    pr=json.loads(Path(c['prospect']).read_text()); f=Path(c['prospect_geometry']).open('rb')
    def get(name):
        q=pr['descriptors'][pr['geometry_refs'][name]];f.seek(q['offset']);return shapely.from_wkb(gzip.decompress(f.read(q['length'])))
    oldD=get('minimal_domain'); cap=get('complete_reserved_cap'); bank=get('actual_initial_bank');curve=get('full_actual_curve');foot=get('full_actual_Q32');f.close()
    old=json.loads(Path(c['interval_report']).read_text());f=Path(c['interval_geometry']).open('rb')
    q=old['descriptors'][old['geometry_refs']['all_source_shadow']];f.seek(q['offset']);shadow=shapely.from_wkb(gzip.decompress(f.read(q['length'])));f.close()
    domain=oldD.intersection(shadow); cap=cap.intersection(domain);bank=bank.intersection(domain)
    refs={n:emit(g,n)for n,g in dict(old_domain=oldD,domain=domain,cap=cap,bank=bank,curve=curve,full_Q32=foot,removed_outside_source=oldD.difference(domain)).items()}
    rows=json.loads(gzip.decompress(Path(c['interval_rows']).read_bytes()));saved={tuple(r['XY']):r for r in rows}
    caps=[dict(poly=cap,floor_z=.8,top_z=.88)]; step=c['XY_step_mm']; slope=math.tan(math.radians(30))
    graph=H.arrival_graph(domain,bank,caps,base_z=0,step=step,bounds=np.array(oldD.bounds)+[-.16,-.16,.16,.16],angle_degrees=30)
    pts=graph['node_XY']; U=graph['upper_envelope'].copy(); intervals=[]; rejected=[]
    # Exact grid coordinates come from the unchanged old bounds, not nearest
    # point association. Ambiguous or absent intervals never authorize stock.
    for i,xy in enumerate(pts):
        row=saved[tuple(xy)]; ii=row['all_union_intervals']
        if row['any_ambiguous'] or not ii:
            U[i]=-step; rejected.append(dict(node=i,XY=xy.tolist(),query_id=row['query_id'],reason='ambiguous_or_absent_interval'))
            intervals.append(dict(node=i,query_id=row['query_id'],selected_interval=None)); continue
        lo,hi=ii[0]; roof=hi-min(c['internal_join_clearance_mm'],(hi-lo)/4)
        U[i]=min(U[i],roof)
        intervals.append(dict(node=i,query_id=row['query_id'],all_intervals=ii,selected_interval=[lo,hi],roof_inside_lowest_interval=roof,upper=float(U[i])))
    # Recompute reachability with the reduced roof. Reusing old arrivals would
    # falsely keep paths through a cell now closed by the first interval.
    n=len(pts); byflat={int(f):i for i,f in enumerate(graph['node_flat_indices'])};nx=len(graph['x']);adj=[[]for _ in range(n)];edges=[]
    for i,flat in enumerate(graph['node_flat_indices']):
        row,col=divmod(int(flat),nx)
        for dy,dx in [(0,1),(1,0),(1,1),(1,-1)]:
            r2,c2=row+dy,col+dx
            if r2<0 or r2>=len(graph['y']) or c2<0 or c2>=nx:continue
            j=byflat.get(r2*nx+c2)
            if j is None:continue
            segment=shapely.LineString([pts[i],pts[j]])
            if not domain.covers(segment):continue
            cost=slope*np.linalg.norm(pts[i]-pts[j]);adj[i].append((j,cost));adj[j].append((i,cost));edges.append([i,j,float(cost)])
    A=np.full(n,np.inf);pred=np.full(n,-1,dtype=np.int64);root=np.full((n,2),np.nan);heap=[]
    seeds=shapely.shortest_line(shapely.points(pts),bank);seedxy=shapely.get_coordinates(shapely.get_point(seeds,1)).reshape(n,2)
    initial=np.linalg.norm(pts-seedxy,axis=1)*slope
    good=np.asarray(shapely.covers(domain,seeds))&(initial<=U)
    for i in np.flatnonzero(good):A[i]=initial[i];pred[i]=-2;root[i]=seedxy[i];heapq.heappush(heap,(A[i],int(i)))
    while heap:
        value,i=heapq.heappop(heap)
        if value!=A[i]:continue
        for j,cost in adj[i]:
            new=value+cost
            if new<A[j] and new<=U[j]:A[j]=new;pred[j]=i;root[j]=root[i];heapq.heappush(heap,(new,j))
    graph.update(arrival=A,upper_envelope=U,predecessor_node=pred,root_XY=root,valid_direct_seed=good,initial_seed_arrival=initial,whole_segment_upper_slack_lowerbound=U-A)
    np.savez_compressed(out/'ALL-CONSTRAINED-GRAPH.npz',**graph,all_edges=np.asarray(edges))
    J('ALL-SELECTED-INTERVALS.json',dict(nodes=intervals,rejected_nodes=rejected))
    xy=graph['all_grid_XY'];shape=(len(graph['y']),len(graph['x']));ids=graph['node_flat_indices'];sd=H.signed_distance(domain,xy)
    zs=np.arange(-c['Z_step_mm']/2,.88+2*c['Z_step_mm'],c['Z_step_mm'])
    # Finite local inactive values, not the old -100 sentinel. Every raw sample
    # is retained, including the negative outer boundary and excluded nodes.
    field=np.broadcast_to(np.minimum(sd,-step),(len(zs),len(xy))).copy()
    valid=np.isfinite(A)&(A<U)
    for iz,z in enumerate(zs):
        field[iz,ids[valid]]=np.minimum.reduce([z-A[valid],U[valid]-z,sd[ids[valid]],np.full(valid.sum(),z),np.full(valid.sum(),.88-z)])
    field=field.reshape((len(zs),*shape)).astype(np.float32)
    np.savez_compressed(out/'ALL-RAW-BOUNDED-FIELD.npz',field=field,z=zs,x=graph['x'],y=graph['y'])
    bc=[int((a>=0).sum())for a in [field[0],field[-1],field[:,0],field[:,-1],field[:,:,0],field[:,:,-1]]];assert not any(bc),bc
    v,ff=H.raw_marching_mesh(field,graph['x'],graph['y'],zs,XY_step_mm=step,Z_step_mm=c['Z_step_mm']);np.savez_compressed(out/'ALL-RAW-MC.npz',vertices=v,faces=ff)
    stock=Manifold(Mesh64(np.ascontiguousarray(v,np.float64),np.ascontiguousarray(ff,np.uint64)));assert str(stock.status())=='Error.NoError'
    loops=[]
    for p in shapely.get_parts(domain):
        if p.is_empty:continue
        p=orient(p,sign=1);loops.extend([np.array(p.exterior.coords)[:-1],*[np.array(r.coords)[:-1]for r in p.interiors]])
    prism=CrossSection(loops,FillRule.NonZero).extrude(.88);outside=stock-prism
    def save(n,m):
        mesh=m.to_mesh64();v=np.asarray(mesh.vert_properties)[:,:3];ff=np.asarray(mesh.tri_verts);p=out/n;np.savez_compressed(p,vertices=v,faces=ff)
        return dict(**bind(p),faces=len(ff),is_empty=m.is_empty(),volume_diagnostic_mm3=m.volume(),components=[dict(volume_diagnostic_mm3=q.volume(),bounds=list(q.bounding_box()))for q in m.decompose()])
    rawstock=save('RAW-INTERVAL-LIMITED-LEAF.npz',stock);exterior=save('RAW-OUTSIDE-SHADOW-DOMAIN.npz',outside);stock=stock^prism;actual=save('LEAF-INTERVAL-LIMITED-RETURN.npz',stock)
    coverage=[]
    for z in [.8,.88]:
        loops=[np.array(q)for q in stock.slice(z).to_polygons()]
        for i,p in enumerate(loops):emit(shapely.Polygon(p),'raw_loop_'+str(z)+'_'+str(i))
        sec,info=partition(loops,lambda g,role:emit(g,str(z)+'_'+role))
        coverage.append(dict(MID=z,section=emit(sec,'stock_section_'+str(z)),partition=info,curve_missing=emit(curve.difference(sec),'whole_curve_missing_'+str(z)),Q32_missing=emit(foot.difference(sec),'whole_Q32_missing_'+str(z)),curve_missing_facts=facts(curve.difference(sec)),Q32_missing_facts=facts(foot.difference(sec))))
    raw.close()
    report=dict(status='LOCAL_INTERVAL_LIMITED_STOCK_TRIAL_NOT_WHOLE_BODY_OR_APPROVAL',config=bind(config),producer=bind(__file__),refs=refs,descriptors=desc,geometry=bind(out/'ALL-GEOMETRY.wkb.gz'),nodes=n,reachable_nodes=int(np.isfinite(A).sum()),rejected_interval_nodes=rejected,field_boundary_nonnegative=bc,raw_stock=rawstock,stock=actual,raw_stock_outside_actual_domain=exterior,coverage=coverage,seconds=time.monotonic()-start,limits=['Finite grid-node lowest-interval ceiling is not a continuous surface or source-ownership proof. All old lower structures remain, and upper actual-mesh appearance still requires review.','Graph checks complete XY seed/edge containment and endpoint ceiling; it does not certify all continuous-edge ceiling intervals. Native support ancestry and physical behavior remain unproven.','Reserved cap clipped only to actual projected source. Full original Q32/curve residuals retained; no cap reduction is called full-width approval.','No whole source import/union/native/print. All stock components and raw outside-domain residue retained.'])
    J('REPORT.json',report);print(json.dumps({k:report[k]for k in ['status','nodes','reachable_nodes','stock','coverage','seconds']}),flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--config',required=True);run(a.parse_args().config)
