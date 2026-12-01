"""Configured batch of the exercised R34/R35 ordered underleaf-return method.

Versioned opt-in saved-graph/prior-course correction and whole-component
retirement. The original producer remains byte-unchanged. Default geometry
equations/roof choices are unchanged. Source/ray inputs are cached;
all local stock precedes one source union. Full historical/source shell mass
inventory is deliberately absent. Caller owns anatomical declarations/review.
"""
from pathlib import Path
from decimal import Decimal
import argparse,gc,gzip,hashlib,importlib.util,json,math,subprocess,sys,time,traceback
import numpy as np
import shapely
import trimesh
from manifold3d import Manifold,Mesh64,OpType

def B(p):
    p=Path(p).resolve();return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def module(p,n):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def write(p,x):
    data=json.dumps(x,separators=(',',':'),allow_nan=False).encode();q=p.with_suffix(p.suffix+'.tmp')
    q.write_bytes(gzip.compress(data,mtime=0)if p.suffix=='.gz'else data);q.replace(p)
def disk_bytes(p):return sum(f.stat().st_size for f in p.rglob('*')if f.is_file())

def main(C):
    K=json.loads(C.read_text());O=C.parent/'outputs';O.mkdir(exist_ok=False);start=time.monotonic();groups=[];journal=[];worker=None
    state=dict(scope='ONE_FULL_REMAINING_COHORT_DIAGNOSTIC_NOT_APPROVAL',groups=groups)
    def emit(g,label,**kw):
        i=len(journal);journal.append(dict(index=i,label=label,WKB_hex=g.wkb_hex,**kw));return i
    def checkpoint(stage,**kw):
        state.update(stage=stage,seconds=time.monotonic()-start,config=B(C),producer=B(__file__),**kw)
        write(O/'ALL-COMPACT-RAW-PLAN-SECTIONS-RESIDUALS.json.gz',journal);write(O/'PROGRESS.json',state)
        print(stage,round(time.monotonic()-start,3),flush=True)
    def save(name,m,where=O):
        a=m.to_mesh64();v=np.asarray(a.vert_properties)[:,:3];f=np.asarray(a.tri_verts);p=where/(name+'.npz');np.savez_compressed(p,vertices=v,faces=f)
        return dict(artifact=B(p),status=str(m.status()),faces=len(f),vertices=len(v),empty=bool(m.is_empty()),volume_mm3=float(m.volume()),bounds=None if not len(v)else[v.min(0).tolist(),v.max(0).tolist()])
    def mesh_arrays(m):
        a=m.to_mesh64();return np.asarray(a.vert_properties)[:,:3],np.asarray(a.tri_verts)
    def pack_components(name,m,where):
        arrays={};rows=[]
        for i,p in enumerate(m.decompose()):
            v,f=mesh_arrays(p);bb=np.asarray(p.bounding_box());arrays['V'+str(i)]=v;arrays['F'+str(i)]=f;arrays['bbox'+str(i)]=bb
            rows.append(dict(component=i,status=str(p.status()),faces=len(f),vertices=len(v),volume_mm3=float(p.volume()),empty=bool(p.is_empty()),bounds=bb.tolist()if np.isfinite(bb).all()else None,bounds_finite=bool(np.isfinite(bb).all()),array_prefix=str(i)))
        p=where/(name+'.npz');np.savez_compressed(p,**arrays);return dict(artifact=B(p),components=rows)
    def load(b):
        with np.load(b['path'],allow_pickle=False)as a:v=np.array(a['vertices'],dtype=np.float64,copy=True,order='C');f=np.array(a['faces'],dtype=np.uint64,copy=True,order='C')
        m=Manifold(Mesh64(v,f));ex.require_valid_kernel(m);return m
    def query_worker(inp,out):
        worker.stdin.write(json.dumps(dict(input=str(inp),output=str(out)))+'\n');worker.stdin.flush();answer=worker.stdout.readline()
        if not answer:raise RuntimeError('Literal source worker exited unexpectedly')
        r=json.loads(answer)
        if r['status']!='QUERY_COMPLETE':raise RuntimeError(r)
        return r
    try:
        for n,b in K['inputs'].items():assert B(b['path'])==b,('STALE_INPUT',n)
        saved_mode=K.get('saved_prior_graph_correction')
        for b in K.get('extra_bindings',[]):assert B(b['path'])==b,('STALE_EXTRA',b['path'])
        sys.path.insert(0,K['source_directory']);core=module(K['inputs']['core']['path'],'core');ex=module(K['inputs']['extrusion']['path'],'ex');line=module(K['inputs']['section']['path'],'section')
        bankraw=np.load(K['inputs']['source_bed_plans']['path']);bed=shapely.from_wkb(bankraw['SOURCE_BED_INTERSECT_ACTUAL_FIRST_INK'].tobytes())
        raw=json.loads(gzip.decompress(Path(K['inputs']['plan_geometry']['path']).read_bytes()));P=lambda i:shapely.from_wkb(bytes.fromhex(raw[i]['WKB_hex']));plan=json.loads(Path(K['inputs']['plan_report']['path']).read_text());D=P(plan['refs']['route_permission'])
        capraw=json.loads(gzip.decompress(Path(K['inputs']['bank_geometry']['path']).read_bytes()));CP=lambda i:shapely.from_wkb(bytes.fromhex(capraw[i]['WKB_hex']));bankreport=json.loads(Path(K['inputs']['bank_report']['path']).read_text())
        brief=json.loads(Path(K['inputs']['brief']['path']).read_text());br={t['case']:t for t in brief['bankgrown_caps']};headers=json.loads(Path(K['inputs']['headers']['path']).read_text())['headers'];arrays=np.load(K['inputs']['target_arrays']['path']);targets={}
        for t in bankreport['all81']:
            if t['case']not in K['remaining_cases']:continue
            h=headers[str(Decimal(str(t['top_z'])).normalize())];previous=max((v for v in headers.values()if v['TOP_comment_line']<h['TOP_comment_line']),key=lambda v:v['TOP_comment_line']);mid=Decimal(h['TOP_string'])-Decimal(h['HEIGHT_string'])/2;prior=Decimal(previous['TOP_string'])-Decimal(previous['HEIGHT_string'])/2
            targets[t['case']]=dict(id=t['case'],poly=CP(t['actual_cap_ref']),floor_z=t['floor_z'],top_z=t['top_z'],MID=float(mid),MID_decimal=str(mid),prior_MID=float(prior),prior_MID_decimal=str(prior),first_header=h,previous_header=previous,curve=shapely.from_wkb(arrays[br[t['case']]['centerline_key']].tobytes()))
        assert set(targets)==set(K['remaining_cases'])
        retained_records=[]
        if saved_mode:
            assert K['angle_degrees']==30 and set(saved_mode['cases'])=={52,107,116,150,174,191}
            frozen=json.loads(Path(saved_mode['six_config']['path']).read_text());frozen_groups={g['group']:g for g in frozen['groups']}
            selection=json.loads(Path(saved_mode['selection']['path']).read_text());assert selection['source']==K['inputs']['source'];keep_arrays={};retired_arrays={};retired=[]
            assert len({s['node']for s in selection['selection']})==69
            for s in selection['selection']:
                assert s['action']in{'RETIRE_DISCONNECTED_NEW_ADDITION','KEEP_EXACT_SAVED_ROOTED_NEW_COMPONENT'}
                if s['action']=='RETIRE_DISCONNECTED_NEW_ADDITION':assert s['component_metadata']['volume_mm3']>0
                else:assert s['source_contact_row']['positive_source_overlap']is True
                with np.load(s['input']['path'],allow_pickle=False)as a:v=np.array(a[s['vertices_key']],copy=True);f=np.array(a[s['faces_key']],copy=True)
                dest=retired_arrays if s['action']=='RETIRE_DISCONNECTED_NEW_ADDITION'else keep_arrays;prefix=s['node'];dest['V'+prefix]=v;dest['F'+prefix]=f
                rec=dict(**s,vertices_sha256=hashlib.sha256(v.tobytes()).hexdigest(),faces_sha256=hashlib.sha256(f.tobytes()).hexdigest(),vertices_dtype=str(v.dtype),faces_dtype=str(f.dtype),vertices_shape=list(v.shape),faces_shape=list(f.shape))
                (retired if dest is retired_arrays else retained_records).append(rec)
            assert len(retained_records)==53 and len(retired)==16
            for name,a in [('EXACT-KEPT53-WHOLE-COMPONENT-ARRAYS',keep_arrays),('RETIRED-NEW16-WHOLE-COMPONENT-ARRAYS',retired_arrays)]:
                p=O/(name+'.npz');np.savez_compressed(p,**a)
                with np.load(p)as check:
                    assert set(check.files)==set(a)
                    for key,value in a.items():assert check[key].dtype==value.dtype and np.array_equal(check[key],value)
            write(O/'EXACT-TOPOLOGY-SELECTION-INPUT-READBACK.json',dict(source=K['inputs']['source'],kept=retained_records,retired=retired,rule='Exact topology IDs; no source removal or mass/area threshold.',kept_arrays=B(O/'EXACT-KEPT53-WHOLE-COMPONENT-ARRAYS.npz'),retired_arrays=B(O/'RETIRED-NEW16-WHOLE-COMPONENT-ARRAYS.npz')))
            del keep_arrays,retired_arrays,v,f;checkpoint('EXACT53_KEPT_16_NEW_RETIRED_ARRAYS_SAVED',complete_cases=K['remaining_cases'],source_array_loads_main=0,source_rays='NOT_REQUERIED')
        else:
            with np.load(K['inputs']['source']['path'],allow_pickle=False)as a:V=a['vertices'];F=a['faces']
            worker=subprocess.Popen([K['ray_python'],K['inputs']['ray_worker']['path'],'--source',K['inputs']['source']['path'],'--sha256',K['inputs']['source']['sha256']],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
            ready=json.loads(worker.stdout.readline());assert ready['status']=='READY';checkpoint('ALL70_INPUTS_SOURCE_AND_CACHED_WORKER_READY',ray_worker=ready,source_array_loads_main=1,complete_cases=K['remaining_cases'])
        for selected in K['groups']:
            gid=selected['group'];G=O/f'GROUP{gid:02d}';G.mkdir();ts=[targets[i]for i in selected['cases']];H=max(t['top_z']for t in ts);slope=math.tan(math.radians(K['angle_degrees']))
            # Zero-length query disks are not new soles. All target caps/curves
            # stay in the diagnostic, including those with no new bank strip.
            ribbons=[P(r['ribbon_ref'])for r in selected['routes']if r['length_mm']>0]
            strip=shapely.union_all(ribbons);bank=shapely.union_all([bed,strip]);halo=shapely.union_all([*[t['poly'].buffer(t['floor_z']/slope+2*K['XY_step_mm'],quad_segs=32)for t in ts],strip.buffer(2*K['XY_step_mm'],quad_segs=32)]);domain=D.intersection(halo);bounds=np.asarray(halo.bounds)+[-.16,-.16,.16,.16]
            caps=[dict(poly=t['poly'],floor_z=t['floor_z'],top_z=t['top_z'])for t in ts];routing=caps+([]if strip.is_empty else[dict(poly=strip,floor_z=H,top_z=H)])
            if saved_mode:
                fg=frozen_groups[gid];domain=shapely.from_wkb(bytes.fromhex(fg['domain_WKB']));strip=shapely.from_wkb(bytes.fromhex(fg['strip_WKB']));bank=shapely.union_all([bed,strip]);bounds=np.asarray(fg['bounds']);caps=[dict(poly=t['poly'],floor_z=t['prior_MID']if t['id']==fg['changed_case']else t['floor_z'],top_z=t['top_z'])for t in ts]
                if str(gid)in saved_mode['domain_overrides_WKB']:domain=shapely.from_wkb(bytes.fromhex(saved_mode['domain_overrides_WKB'][str(gid)]))
                routing=caps+([]if strip.is_empty else[dict(poly=strip,floor_z=H,top_z=H)])
            row=dict(group=gid,cases=selected['cases'],status='IN_PROGRESS',strip_ref=emit(strip,'COMPLETE_NONZERO_ROUTE_STRIP_NOT_QUERY_DISKS',group=gid),new_strip_outside_actual_bed_ref=emit(strip.difference(bed),'NEW_STRIP_OUTSIDE_ACTUAL_EXISTING_BANK',group=gid),excluded_zero_length_query_cases=[r['case']for r in selected['routes']if r['length_mm']==0],target_headers=[{k:t[k]for k in ['id','MID_decimal','prior_MID_decimal','first_header','previous_header']}for t in ts],own_branch_status='UNVERIFIED_DIAGNOSTIC_FROM_FROZEN_FULL81_PLAN_NOT_ANATOMICAL_APPROVAL')
            groups.append(row);checkpoint('GROUP_BEGIN')
            for t in ts:
                reach_floor=t['prior_MID']if saved_mode and t['id']==fg['changed_case']else t['floor_z'];reach=bank.buffer(reach_floor/slope,quad_segs=128)
                emit(t['poly'].difference(reach),'FULL_Q32_NECESSARY_REACH_AFTER_QUERY_DISK_FILTER',group=gid,case=t['id'])
                emit(t['curve'].difference(reach),'FULL_NATIVE_CURVE_NECESSARY_REACH_AFTER_QUERY_DISK_FILTER',group=gid,case=t['id'])
            if saved_mode and str(gid)not in saved_mode['domain_overrides_WKB']:
                with np.load(saved_mode['graphs'][str(gid)]['path'])as old:graph={key:old[key]for key in old.files}
            else:graph=core.arrival_graph(domain,bank,routing,base_z=0,step=K['XY_step_mm'],bounds=bounds,angle_degrees=K['angle_degrees'])
            np.savez_compressed(G/'COMPLETE-ARRIVAL-GRAPH.npz',**graph);xy=graph['all_grid_XY'];inside=np.flatnonzero(shapely.covers(strip,shapely.points(xy)));ids=[]
            if saved_mode:
                with np.load(fg['old_field']['path'])as old:
                    assert np.array_equal(graph['x'],old['x'])and np.array_equal(graph['y'],old['y']);join=np.array(old['source_join'],copy=True)
                q=None;locations=None;choices=[];row['ray_query']=dict(status='CACHED_LITERAL_OWNER_JOIN_REUSED_NO_NEW_RAYS',old_field=fg['old_field'],validity='Only literal old sampled-strip sourceowner hits; no inferred new191corridor sourcehits.')
            elif not strip.is_empty:
                bb=strip.bounds
                for lo in range(0,len(F),100000):
                    tr=V[F[lo:lo+100000]];mn=tr.min(1);mx=tr.max(1);ids.append(lo+np.flatnonzero((mx[:,0]>=bb[0])&(mn[:,0]<=bb[2])&(mx[:,1]>=bb[1])&(mn[:,1]<=bb[3])))
                ids=np.concatenate(ids)
            else:ids=np.empty(0,np.int64)
            if not saved_mode:
                inp=G/'COMPLETE-LITERAL-ROI-FACEIDS-AND-XY.npz';np.savez_compressed(inp,source_face_ids=ids,XY=xy[inside]);out=G/'ALL-RAW-SOURCE-OWNER-RAYS.npz';row['ray_query']=query_worker(inp,out);q=np.load(out);locations=q['locations'];ri=q['ray_ids'];join=np.full(len(xy),-np.inf);choices=[]
            for ray in range(0 if saved_mode else len(inside)):
                zs=np.unique(locations[ri==ray,2]);zs.sort();point=shapely.Point(xy[inside[ray]]);owner=min(ts,key=lambda t:point.distance(t['poly']));pairs=[(float(zs[i]),float(zs[i+1]))for i in range(0,len(zs)-1,2)];eligible=[i for i,(lo,hi)in enumerate(pairs)if lo<=H and hi>=owner['MID']];chosen=min(eligible,key=lambda i:pairs[i][0])if len(zs)%2==0 and eligible else None
                choice=dict(grid_id=int(inside[ray]),nearest_named_case=owner['id'],actual_MID_decimal=owner['MID_decimal'],all_hits_Z=zs.tolist(),all_solid_intervals=pairs,eligible_intervals=eligible,chosen_interval=chosen,odd_hit_count=bool(len(zs)%2))
                if chosen is not None:
                    low,high=pairs[chosen];roof=min(H,low+min(K['source_overlap_height_mm'],(high-low)/2));join[inside[ray]]=roof;choice['join_Z']=roof
                choices.append(choice)
            write(G/'ALL-NARROW-OWNER-INTERVAL-CHOICES.json.gz',choices)
            field=core.scalar_field(graph,domain,caps,base_z=0,top_z=H,XY_step_mm=K['XY_step_mm'],Z_step_mm=K['Z_step_mm'],angle_degrees=K['angle_degrees']);U=np.maximum(field['upper_grid'].ravel(),join).reshape(field['upper_grid'].shape);sd=core.signed_distance(domain,xy).reshape(U.shape);A=field['arrival_grid'];zs=field['z'];a=np.asarray([np.minimum.reduce([z-A,U-z,sd,np.full(U.shape,z),np.full(U.shape,H-z)])for z in zs],np.float32)
            np.savez_compressed(G/'COMPLETE-ACTUAL-FIELD.npz',x=graph['x'],y=graph['y'],z=zs,field=a,upper=U,arrival=A,source_join=join);counts=[int((b>=0).sum())for b in[a[0],a[-1],a[:,0],a[:,-1],a[:,:,0],a[:,:,-1]]];row.update(nonnegative_boundary_counts=counts,selected_owner_intervals=sum(c['chosen_interval']is not None for c in choices));checkpoint('GROUP_FIELD_SAVED_BEFORE_MC')
            if any(counts)or a.max()<=0:
                row['status']='HOLD_RAW_FIELD_OPEN_OR_NO_POSITIVE_STOCK';checkpoint('GROUP_PENDING_FIELD_RETAINED');continue
            v,f=core.raw_marching_mesh(a,graph['x'],graph['y'],zs,XY_step_mm=K['XY_step_mm'],Z_step_mm=K['Z_step_mm']);tm=trimesh.Trimesh(v,f,process=False);edges,inc=np.unique(np.sort(tm.edges,axis=1),axis=0,return_counts=True);np.savez_compressed(G/'COMPLETE-RAW-MC-INCIDENCE.npz',vertices=v,faces=f,edges=edges,edge_incidence=inc);m=Manifold(Mesh64(np.array(v,dtype=np.float64,copy=True,order='C'),np.array(f,dtype=np.uint64,copy=True,order='C')));row.update(raw_MC_status=str(m.status()),raw_non_two_edges=int((inc!=2).sum()),raw_volume_mm3=float(tm.volume))
            if str(m.status())!='Error.NoError'or np.any(inc!=2)or tm.volume<=0:
                row['status']='HOLD_INVALID_RAW_MC_RETAINED';checkpoint('GROUP_PENDING_MC_RETAINED');continue
            prism,_=ex.extrude(domain,0,H);row['raw_MC_outside_domain']=save('RAW-MC-OUTSIDE-D',m-prism,G);m=m^prism;sole,_=ex.extrude(strip,0,K['sole_height_mm']);stock=Manifold.batch_boolean([m,sole],OpType.Add);ex.require_valid_kernel(stock);row.update(raw_stock=save('RAW-COMPLETE-STOCK-BEFORE-WORKING-TRIM',stock,G),raw_components=pack_components('ALL-RAW-STOCK-COMPONENTS',stock,G),status='RAW_STOCK_SAVED_BEFORE_ANY_SOURCE_UNION');checkpoint('GROUP_RAW_STOCK_COMPLETE')
            del graph,field,a,m,stock,prism,sole,q,locations,tm,edges,inc;gc.collect()
            if disk_bytes(C.parent)>K['clean_prefix_stop_bytes']or time.monotonic()-start>K['clean_prefix_stop_seconds']:
                checkpoint('CLEAN_OUTPUT_RESERVE_STOP_PREFIX_NO_SOURCE_UNION',all_planned_groups_complete=False);write(O/'REPORT.json',state);return
        if worker is not None:
            worker.stdin.write('{"action":"stop"}\n');worker.stdin.flush();stopped=json.loads(worker.stdout.readline());worker.wait(timeout=10);worker=None
        else:stopped=dict(status='NOT_LAUNCHED_CACHED_SOURCE_JOIN_MODE')
        checkpoint('ALL_GROUP_FIELDS_AND_RAW_STOCKS_SAVED',all_planned_groups_complete=True,ray_worker_terminal=stopped)
        # Import the full source only once into the CSG kernel, after every
        # local field/stock is safely saved. Never subtract cutters from source.
        if saved_mode:
            with np.load(K['inputs']['source']['path'],allow_pickle=False)as a:V=a['vertices'];F=a['faces']
        M=Manifold(Mesh64(np.array(V,dtype=np.float64,copy=True,order='C'),np.array(F,dtype=np.uint64,copy=True,order='C')));ex.require_valid_kernel(M);del V,F;gc.collect()
        kept=Manifold()
        if saved_mode:
            kept_parts=[]
            with np.load(O/'EXACT-KEPT53-WHOLE-COMPONENT-ARRAYS.npz')as a:
                for s in retained_records:
                    p=s['node'];m=Manifold(Mesh64(np.array(a['V'+p],dtype=np.float64,copy=True,order='C'),np.array(a['F'+p],dtype=np.uint64,copy=True,order='C')));ex.require_valid_kernel(m);kept_parts.append(m)
            kept=Manifold.batch_boolean(kept_parts,OpType.Add);ex.require_valid_kernel(kept);checkpoint('EXACT53_ROOTED_COMPONENTS_IMPORTED',kept53=save('EXACT53-ROOTED-COMPONENTS-COMBINED',kept))
        cutters={n:load(b)for n,b in K['working_exclusions'].items()};room,_=ex.extrude(shapely.from_wkt(K['room_wkt']),-1.2,1.2);cutters['actual_room']=room
        matraw=json.loads(gzip.decompress(Path(K['inputs']['material_domain_geometry']['path']).read_bytes()));gray=next(shapely.from_wkb(bytes.fromhex(r['WKB_hex']))for r in matraw if r['label']=='ACTUAL_GRAY_ONLY_FLAT_MAT_KEEP_EXISTING_TOP');Hmax=max(t['top_z']for t in targets.values());mat,_=ex.extrude(gray,K['material_plane_mm'],Hmax-K['material_plane_mm']);cutters['above_flat_mat']=mat
        final=[];new_parts=[];new_part_direct_roots={}
        def coverage(stock,ts,label):
            cache={};rows=[]
            for t in ts:
                samples=[]
                for phase,z in[('first',t['MID']),('prior',t['prior_MID'])]:
                    if z not in cache:cache[z]=line.partition([np.asarray(p,float)for p in stock.slice(z).to_polygons()],lambda p,l:emit(p,l,Z=z))[0]
                    sec=cache[z];miss=t['poly'].difference(sec);cm=t['curve'].difference(sec);samples.append(dict(phase=phase,Z=z,Q32_empty=miss.is_empty,Q32_missing_ref=emit(miss,label+'_COMPLETE_Q32_MISSING',case=t['id']),curve_empty=cm.is_empty,curve_missing_ref=emit(cm,label+'_COMPLETE_NATIVE_CURVE_MISSING',case=t['id']),curve_missing_length_mm=float(cm.length)))
                rows.append(dict(case=t['id'],samples=samples))
            return rows
        for row in groups:
            if 'raw_stock'not in row:continue
            gid=row['group'];G=O/f'GROUP{gid:02d}';pre=load(row['raw_stock']['artifact']);post=pre;removed_by={}
            for name,cutter in cutters.items():
                removed_by[name]=save('RAW-PRE-INTERSECT-'+name,pre^cutter,G);post=post-cutter
            row['post_trim_status']=str(post.status());row['pre_trim_coverage']=coverage(pre,[targets[i]for i in row['cases']],'PRE_TRIM')
            if str(post.status())!='Error.NoError':
                row.update(status='HOLD_INVALID_WORKING_TRIM_RESULT',pre_cut_intersections=removed_by);checkpoint('GROUP_TRIM_KERNEL_HOLD_OTHER_GROUPS_CONTINUE');continue
            row.update(post_stock=save('POST-WORKING-TRIM-COMPLETE-STOCK',post,G),post_components=pack_components('ALL-POST-TRIM-STOCK-COMPONENTS',post,G),removed_stock=save('ALL-REMOVED-FROM-NEW-STOCK',pre-post,G),removed_components=pack_components('ALL-REMOVED-STOCK-COMPONENTS',pre-post,G),pre_cut_intersections=removed_by,post_trim_coverage=coverage(post,[targets[i]for i in row['cases']],'POST_TRIM'))
            joins=[];packed={}
            for i,part in enumerate(post.decompose()):
                contact=part^M;v,f=mesh_arrays(contact);packed['V'+str(i)]=v;packed['F'+str(i)]=f;joinrow=dict(component=i,component_volume_mm3=float(part.volume()),source_overlap_status=str(contact.status()),source_overlap_volume_mm3=float(contact.volume()),source_overlap_faces=len(f),positive_source_overlap=bool(str(contact.status())=='Error.NoError'and contact.volume()>0))
                if saved_mode:
                    kc=part^kept;kv,kf=mesh_arrays(kc);packed['KV'+str(i)]=kv;packed['KF'+str(i)]=kf;joinrow.update(kept53_overlap_status=str(kc.status()),kept53_overlap_volume_mm3=float(kc.volume()),kept53_overlap_faces=len(kf),positive_kept53_overlap=bool(str(kc.status())=='Error.NoError'and kc.volume()>0));node=f'G{gid:02d}C{i}';new_parts.append(dict(node=node,mesh=part,bounds=np.asarray(part.bounding_box()).reshape(2,3)));new_part_direct_roots[node]=joinrow['positive_source_overlap']or joinrow['positive_kept53_overlap']
                joins.append(joinrow)
            p=G/'ALL-POST-COMPONENT-SOURCE-JOIN-ARRAYS.npz';np.savez_compressed(p,**packed);row.update(actual_post_trim_source_joins=joins,source_join_arrays=B(p),status='POST_TRIM_STOCK_ALL_COMPONENTS_JOINS_AND_CURVES_SAVED');final.append(post);checkpoint('GROUP_FINAL_TRIM_JOINS_CURVES_COMPLETE')
            if disk_bytes(C.parent)>K['clean_prefix_stop_bytes']or time.monotonic()-start>K['clean_prefix_stop_seconds']:
                checkpoint('CLEAN_OUTPUT_RESERVE_STOP_AFTER_TRIM_NO_SOURCE_UNION');write(O/'REPORT.json',state);return
        if saved_mode:
            edges=[];pairarrays={};adj={p['node']:set()for p in new_parts};pruned=[]
            for i,p in enumerate(new_parts):
                for q in new_parts[i+1:]:
                    if np.any(np.maximum(p['bounds'][0],q['bounds'][0])>np.minimum(p['bounds'][1],q['bounds'][1])):pruned.append([p['node'],q['node']]);continue
                    c=p['mesh']^q['mesh'];v,f=mesh_arrays(c);prefix=str(len(edges));pairarrays['V'+prefix]=v;pairarrays['F'+prefix]=f;valid=str(c.status())=='Error.NoError';positive=bool(valid and c.volume()>0);edges.append(dict(nodes=[p['node'],q['node']],status=str(c.status()),faces=len(f),volume_mm3=float(c.volume()),positive_volume=positive,face_only_zero_volume=bool(valid and c.volume()==0 and len(f)>0),array_prefix=prefix))
                    if positive:adj[p['node']].add(q['node']);adj[q['node']].add(p['node'])
            rooted={n for n,ok in new_part_direct_roots.items()if ok};frontier=list(rooted)
            while frontier:
                for n in adj[frontier.pop()]:
                    if n not in rooted:rooted.add(n);frontier.append(n)
            np.savez_compressed(O/'ALL-NEW-CORRECTION-COMPONENT-CONTACT-ARRAYS.npz',**pairarrays);write(O/'ALL-NEW-CORRECTION-COMPONENT-ROOT-GRAPH.json',dict(direct_roots=new_part_direct_roots,actual_new_contact_edges=edges,AABB_pruned_pairs=pruned,without_positive_source_or_kept53_path=sorted(set(adj)-rooted),raw_contact_arrays=B(O/'ALL-NEW-CORRECTION-COMPONENT-CONTACT-ARRAYS.npz'),policy='Every component retained; zero-volume face contacts separate; no size waiver.'))
        combined=Manifold.batch_boolean([*final,kept]if saved_mode else final,OpType.Add)if final or saved_mode else Manifold();ex.require_valid_kernel(combined);combinedref=save('ALL-COMPLETED-POST-TRIM-STOCK',combined);checkpoint('ALL_COMPLETED_NEW_STOCK_COMBINED_ONCE',combined_new_stock=combinedref)
        body=M+combined;ex.require_valid_kernel(body);bodyref=save('ACTUAL-CURRENT-SOURCE-PLUS-REMAINING-COHORT-DIAGNOSTIC',body);checkpoint('ACTUAL_DIAGNOSTIC_BODY_SAVED_ONE_SOURCE_UNION',actual_body=bodyref,source_kernel_imports=1,source_unions=1,whole_source_boundary_inventory='NOT_RUN_OPTIONAL_DEFAULT_OFF')
        actual=coverage(combined,list(targets.values()),'ALL_COMPLETED_POST_TRIM_STOCK');guards={n:save('FINAL-RAW-WORKING-'+n,combined^cut)for n,cut in cutters.items()}
        for n,wkt in K.get('named_protected_bay_columns',{}).items():
            bay,_=ex.extrude(shapely.from_wkt(wkt),0,Hmax);guards['named_bay_'+n]=save('FINAL-RAW-NAMED-BAY-'+n,combined^bay)
        checkpoint('ALL70_CURVES_AND_FINAL_WORKING_GUARDS_SAVED',all70_actual_new_stock_coverage=actual,final_working_guards=guards,pending_group_ids=[g['group']for g in groups if g['status']!='POST_TRIM_STOCK_ALL_COMPONENTS_JOINS_AND_CURVES_SAVED'])
        if saved_mode:
            fullactual=coverage(body,list(targets.values()),'ACTUAL_COMBINED_BODY_ALL81');checkpoint('ALL81_ACTUAL_BODY_FIRST_PRIOR_CURVES_SAVED',all81_actual_body_coverage=fullactual,all81_target_ids=sorted(targets),topology_selection=B(O/'EXACT-TOPOLOGY-SELECTION-INPUT-READBACK.json'),new_root_graph=B(O/'ALL-NEW-CORRECTION-COMPONENT-ROOT-GRAPH.json'))
        checkpoint('TERMINAL_FULL_REMAINING_COHORT_DIAGNOSTIC_NO_APPROVAL_NO_NATIVE');write(O/'REPORT.json',state)
    except BaseException as e:
        checkpoint('FAILED_ALL_COMPLETED_PREFIX_RETAINED',error=repr(e));write(O/'FAILURE.json',dict(error=repr(e),traceback=traceback.format_exc()));raise
    finally:
        if worker is not None:
            worker.terminate()
            try:worker.wait(timeout=5)
            except subprocess.TimeoutExpired:worker.kill();worker.wait()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);main(p.parse_args().config)
