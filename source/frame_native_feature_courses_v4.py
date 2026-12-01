#!/usr/bin/env python3
"""Versioned resumable whole-query course diagnostics, not approval.

V3 geometry/command/query formulas are retained. Every course boundary exports
and reimports NI/NO even without interruption. This makes resume deterministic
within the pinned runtime, not a proof of bit-exact Boolean equivalence to v3.
Immutable course JSON and content-addressed residues are retained; only current
and pending accumulator generations exist. No historical accumulator archive.
"""
from frame_native_feature_courses_v3 import *
import frame_native_feature_courses_v3 as v3
import fcntl,gzip,os,platform,shutil,sys,uuid
from frame_diagnostic_json import diagnostic_payload

class CheckpointStop(RuntimeError): pass


def atomic_gzip(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    data=json.dumps(diagnostic_payload(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    packed=gzip.compress(data,mtime=0)
    if path.exists():
        if path.read_bytes()!=packed: raise MeasurementError('Immutable gzip artifact changed: '+str(path))
        return binding(path)
    tmp=path.with_name(path.name+'.tmp')
    with tmp.open('wb')as f:f.write(packed);f.flush();os.fsync(f.fileno())
    tmp.replace(path);return binding(path)


def load_gzip(path):
    value=json.loads(gzip.decompress(Path(path).read_bytes()))
    value.pop('_diagnostic_representation',None);value.pop('_nonfinite_diagnostic_scalars',None)
    return value


def array_digest(a):
    a=np.ascontiguousarray(a);h=hashlib.sha256()
    h.update(str(a.dtype).encode());h.update(repr(a.shape).encode())
    if a.size:h.update(memoryview(a).cast('B'))
    return h.hexdigest()


def atomic_manifest(path,value):
    tmp=path.with_name(path.name+'.tmp')
    with tmp.open('w')as f:json.dump(value,f,sort_keys=True);f.flush();os.fsync(f.fileno())
    tmp.replace(path)
    fd=os.open(path.parent,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)


def raw_artifact(directory,label,v,f):
    """One array artifact per complete content, with semantic label in each row."""
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    key=hashlib.sha256((array_digest(v)+array_digest(f)).encode()).hexdigest();p=directory/(key+'.npz')
    if not p.exists():
        tmp=p.with_name(p.name+'.tmp')
        with tmp.open('wb')as s:np.savez_compressed(s,vertices=v,faces=f);s.flush();os.fsync(s.fileno())
        tmp.replace(p)
    else:
        rv,rf=arrays(p)
        if not np.array_equal(v,rv)or not np.array_equal(f,rf):raise MeasurementError('Raw content collision')
    return dict(**binding(p),semantic_label=label)


class CourseStore:
    def __init__(self,output,source,serialized,queries,paths,options,identity,budget,storage_root=None):
        self.root=Path(output).resolve();self.root.mkdir(parents=True,exist_ok=True)
        if type(budget)is not int or budget<=0:raise MeasurementError('Explicit positive storage budget required')
        self.budget=budget;self.storage_root=Path(storage_root or self.root).resolve();self.manifest=self.root/'CURRENT.json';self.lock=None
        def mesh_digest(vf):return [array_digest(a)for a in vf]
        self.identity=dict(schema='frame-native-feature-courses-checkpoint/v1',source=mesh_digest(source),serialized=mesh_digest(serialized),queries=[dict(id=q.get('id',str(i)),vf=mesh_digest(q['vf']),kind=q['kind'],require_connected_stock=q.get('require_connected_stock',False))for i,q in enumerate(queries)],paths={k:array_digest(v)for k,v in sorted(paths.items())},options=options,external_identity=identity,compact_shared=True,helpers=[binding(Path(__file__)),binding(Path(v3.__file__)),binding(Path(__file__).with_name('frame_diagnostic_json.py'))],runtime=dict(python=sys.version,platform=platform.platform(),packages={n:importlib.metadata.version(n)for n in ['numpy','shapely','trimesh','manifold3d','mapbox-earcut']}))
        ids=[q['id']for q in self.identity['queries']]
        if len(ids)!=len(set(ids)):raise MeasurementError('Unique complete query IDs required')
        self.identity_hash=hashlib.sha256(json.dumps(self.identity,sort_keys=True).encode()).hexdigest()
        self.completed=-1;self.accumulator=None
    def acquire(self):
        self.lock=(self.root/'WRITER.lock').open('a');fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        ip=self.root/'IDENTITY.json.gz'
        if ip.exists():
            if load_gzip(ip)!=self.identity:raise MeasurementError('Changed input/options/helper/runtime identity; no resume')
        else:atomic_gzip(ip,self.identity)
    def ref(self,path):
        return dict(path=str(Path(path).resolve().relative_to(self.root)),sha256=binding(path)['sha256'])
    def checked_ref(self,row):
        p=(self.root/row['path']).resolve()
        if not p.is_relative_to(self.root)or not p.is_file()or binding(p)['sha256']!=row['sha256']:raise MeasurementError('Missing/changed checkpoint artifact')
        return p
    def reimport(self,states,acc):
        if acc['identity_sha256']!=self.identity_hash or len(acc['queries'])!=len(states):raise MeasurementError('Accumulator identity/inventory differs')
        for i,(t,row) in enumerate(zip(states,acc['queries'])):
            if row['id']!=t['q'].get('id',str(i)):raise MeasurementError('Accumulator query order changed')
            p=self.checked_ref(row['arrays'])
            with np.load(p,allow_pickle=False)as a:
                for name in ['NI','NO']:
                    v,f=a[name+'_v'].copy(),a[name+'_f'].copy();t[name]=solid(v,f)
    def validate_raw_refs(self,value):
        if isinstance(value,dict):
            if 'path'in value and 'sha256'in value:
                p=Path(value['path']).resolve()
                if not p.is_relative_to(self.storage_root)or not p.is_file()or binding(p)['sha256']!=value['sha256']:raise MeasurementError('Missing/changed complete raw residue')
            for item in value.values():self.validate_raw_refs(item)
        elif isinstance(value,list):
            for item in value:self.validate_raw_refs(item)
    def restore(self,states,shared):
        self.states=states
        if not self.manifest.exists():return 0
        m=json.loads(self.manifest.read_text())
        if m['identity_sha256']!=self.identity_hash:raise MeasurementError('Checkpoint subject differs')
        self.completed=m['completed_course'];self.accumulator=m['accumulator']
        if type(self.completed)is not int or self.completed<0 or len(m['courses'])!=self.completed+1:raise MeasurementError('Invalid committed course prefix')
        for n in range(self.completed+1):
            r=load_gzip(self.checked_ref(m['courses'][n]));common=r['common']
            if r['course_id']!=n or [q['id']for q in r['queries']]!=[q['id']for q in self.identity['queries']]:raise MeasurementError('Wrong course/query prefix')
            self.validate_raw_refs(r)
            if common is not None:shared.append(common)
            for t,row in zip(states,r['queries']):
                if row['row']is not None:t['rows'].append(row['row'])
                t['signals']=row['signals']
        acc=load_gzip(self.checked_ref(m['accumulator']))
        if acc['course_id']!=self.completed:raise MeasurementError('Accumulator course differs')
        self.reimport(states,acc)
        self.courses=m['courses'];return self.completed+1
    def commit(self,n,states,shared,common):
        # Save full current state BEFORE publication/size assertion. Pending state
        # may coexist with previous current state; older committed states removed.
        gen=self.root/('accumulator-'+str(n));gen.mkdir(exist_ok=True);acc=[]
        for i,t in enumerate(states):
            values={};lineage={}
            for name in ['NI','NO']:
                mesh=t[name].to_mesh64();v=np.asarray(mesh.vert_properties)[:,:3];f=np.asarray(mesh.tri_verts);values[name+'_v']=v;values[name+'_f']=f
                lineage[name]=dict(before=describe(t[name]),all_exported_vertices=len(v),all_exported_faces=len(f))
            p=gen/(str(i)+'.npz');tmp=p.with_name(p.name+'.tmp')
            with tmp.open('wb')as s:np.savez_compressed(s,**values);s.flush();os.fsync(s.fileno())
            tmp.replace(p);acc.append(dict(id=t['q'].get('id',str(i)),arrays=self.ref(p),lineage=lineage))
        ap=gen/'ACCUMULATORS.json.gz';atomic_gzip(ap,dict(identity_sha256=self.identity_hash,course_id=n,queries=acc,scope='Complete current NI/NO arrays; reimport is numerical kernel operation, no equivalence tolerance/waiver.'))
        self.reimport(states,load_gzip(ap))
        reimport_lineage=[dict(id=t['q'].get('id',str(i)),after={name:describe(t[name])for name in ['NI','NO']})for i,t in enumerate(states)]
        record=dict(accumulator_reimport_lineage=reimport_lineage,course_id=n,common=common,queries=[dict(id=t['q'].get('id',str(i)),row=next((r for r in reversed(t['rows'])if r['shared_course_id']==n),None),signals=t['signals'])for i,t in enumerate(states)],kernel_lineage=v3.SLAB_KERNEL_STATE_LINEAGE.copy())
        # Lineage only for this course, so immutable history grows linearly.
        v3.SLAB_KERNEL_STATE_LINEAGE.clear()
        cp=self.root/'courses'/('%05d.json.gz'%n);atomic_gzip(cp,record)
        courses=getattr(self,'courses',[])+[self.ref(cp)]
        prev=self.accumulator
        atomic_manifest(self.manifest,dict(schema='frame-native-feature-course-current/v1',identity_sha256=self.identity_hash,completed_course=n,courses=courses,accumulator=self.ref(ap),approval=False))
        self.completed=n;self.courses=courses;self.accumulator=self.ref(ap)
        if prev is not None:
            old=(self.root/prev['path']).parent
            if old!=gen:shutil.rmtree(old)
        # Abandoned uncommitted accumulator generations carry no complete-course
        # claim and can be removed only after a valid new atomic commit.
        for old in self.root.glob('accumulator-*'):
            if old.is_dir()and old!=gen:shutil.rmtree(old)
        used=sum(p.stat().st_size for p in self.storage_root.rglob('*')if p.is_file())
        atomic_manifest(self.root/'STORAGE.json',dict(output_bytes=used,budget_bytes=self.budget,checked_after_complete_commit=n,temporary_current_and_pending_generations_possible=True))
        if used>self.budget:raise MeasurementError('Storage budget exceeded after complete saved checkpoint: '+str(used))
    def finish(self):
        if self.lock is not None:self.lock.close();self.lock=None

def measure_batch_checkpointed(source_vf,serialized_vf,queries,paths,options,*,output,input_identity=None,stop_after_courses=None,max_storage_bytes=1024**3,compact_shared=True,progress_callback=None,storage_root=None):
    """Course-major shared construction; no cache of all98 full native solids."""
    if compact_shared is not True:raise MeasurementError("V4 requires compact shared course records")
    v3.SLAB_KERNEL_STATE_LINEAGE.clear()
    validate_paths(paths);o=options_checked(options);sv,sf=source_vf;av,af=serialized_vf
    S=solid(sv,sf);A=solid(av,af);windows=course_windows(paths,sv,o);states=[];shared=[]
    for q in queries:
        kind=q['kind'];connected=q.get('require_connected_stock',False)
        if kind not in ['positive','negative']or type(connected)is not bool:raise MeasurementError('Declared query kind/connectivity required')
        qv,qf=q['vf'];Q=solid(qv,qf)
        states.append(dict(q=q,Q=Q,qv=qv,qf=qf,rows=[],signals=[],NI=mf.Manifold(),NO=mf.Manifold()))
    store=CourseStore(output, source_vf, serialized_vf, queries, paths, o, input_identity, max_storage_bytes, storage_root)
    try:
        store.acquire()
        start_course=store.restore(states,shared)
        def raw(state,name,m):
            row=describe(m);sink=state['q'].get('residual_sink')
            if not m.is_empty()and sink is not None:
                mesh=m.to_mesh64();row['diagnostic_arrays']=sink(name,np.asarray(mesh.vert_properties)[:,:3],np.asarray(mesh.tri_verts))
            return row
        for n,w in enumerate(windows):
            if n < start_course: continue
            lo,hi=w['bottom'],w['top']
            if progress_callback:progress_callback(dict(stage='COURSE_STARTED',course_id=n,bottom=lo,top=hi,total_windows=len(windows)))
            active=[(t,slab(t['Q'],lo,hi))for t in states];active=[(t,q)for t,q in active if not q.is_empty()]
            if not active:
                if progress_callback:progress_callback(dict(stage='COURSE_COMPLETE_NO_QUERY_INTERSECTION',course_id=n,bottom=lo,top=hi,total_windows=len(windows)))
                store.commit(n,states,shared,None)
                if stop_after_courses is not None and n+1>=stop_after_courses: raise CheckpointStop('Committed diagnostic interruption')
                continue
            # One complete source slab, serialized slab and native construction per
            # course shared by ALL whole queries, then discarded. No feature cache.
            source_slab=slab(S,lo,hi);serialized_slab=slab(A,lo,hi)
            inner,outer,budget=native_course(paths,w['ids'],o);inner=slab(inner,lo,hi);outer=slab(outer,lo,hi)
            common=dict(course_id=n,bottom=lo,top=hi,source_events=source_events(sv,lo,hi),serialized_source_events=source_events(av,lo,hi),intersecting_complete_command_indices=w['ids'].tolist(),actual_source_lines=paths['line'][w['ids']].tolist(),emitted_at_top_command_indices=w['emitted_ids'].tolist(),expected_grid_course=w['expected_grid'],terminal_source_remainder=w['terminal_remainder'],per_command_radial_bounds=budget)
            shared.append(common)
            for t,qs in active:
                ss=source_slab^qs;aa=serialized_slab^qs;ni=inner^qs;no=outer^qs;t['NI']=t['NI']+ni;t['NO']=t['NO']+no
                r=dict(bottom=lo,top=hi,shared_course_id=n,query_events=source_events(t['qv'],lo,hi),all_input_rows_submitted_to_closed_3D_clipping=True,query=describe(qs),original_stock=describe(ss),serialized_stock=describe(aa),native_inner_stock=describe(ni),native_outer_stock=describe(no),raw={})
                if not compact_shared:r.update({k:v for k,v in common.items()if k!='per_command_radial_bounds'})
                prefix='course-'+str(n);r['raw']['original_minus_serialized']=raw(t,prefix+'-original-minus-serialized',ss-aa);r['raw']['serialized_minus_original']=raw(t,prefix+'-serialized-minus-original',aa-ss)
                if t['q']['kind']=='positive':
                    r['raw']['query_missing_from_original']=raw(t,prefix+'-query-minus-original',qs-S)
                    r['raw']['original_stock_outside_native_outer']=raw(t,prefix+'-source-minus-native-outer',ss-no)
                    r['raw']['original_stock_outside_native_inner']=raw(t,prefix+'-source-minus-native-inner',ss-ni)
                    lost=[j for j,p in enumerate(ss.decompose())if(p^no).is_empty()]
                    if lost:t['signals'].append(dict(course=n,signal='WHOLE_SOURCE_STOCK_COMPONENT_WITHOUT_NATIVE_OUTER',source_component_indices=lost))
                    if not ss.is_empty()and no.is_empty()and w['expected_grid']:t['signals'].append(dict(course=n,signal='WHOLE_EXPECTED_COURSE_STOCK_ABSENT'))
                    if len(no.decompose())>len(ss.decompose())and not ss.is_empty():t['signals'].append(dict(course=n,signal='NOMINAL_STOCK_COMPONENT_TOPOLOGY_SPLIT_REQUIRES_ROOT_DISPOSITION'))
                else:
                    r['raw']['original_stock_in_declared_void']=raw(t,prefix+'-original-in-void',ss)
                    r['raw']['native_inner_stock_in_declared_void']=raw(t,prefix+'-native-inner-in-void',ni)
                    r['raw']['native_outer_stock_in_declared_void']=raw(t,prefix+'-native-outer-in-void',no)
                    r['free_void_inner_envelope']=describe(qs-no);r['free_void_outer_envelope']=describe(qs-ni)
                    if(qs-ni).is_empty():t['signals'].append(dict(course=n,signal='COMPLETE_DECLARED_VOID_SLAB_FILLED_BY_NATIVE_INNER'))
                t['rows'].append(r)
            store.commit(n,states,shared,common)
            if stop_after_courses is not None and n+1>=stop_after_courses: raise CheckpointStop('Committed diagnostic interruption')
            if progress_callback:progress_callback(dict(stage='COURSE_COMPLETE',course_id=n,bottom=lo,top=hi,total_windows=len(windows),active_whole_queries=len(active)))
        height_deltas=[]
        for first in [True,False]:
            selected=paths['z']==float(o['first_layer_mm'])if first else paths['z']!=float(o['first_layer_mm']);nominal=float(o['first_layer_mm']if first else o['detail_layer_mm'])
            for height in np.unique(paths['height'][selected]):
                ids=np.flatnonzero(selected&(paths['height']==height));height_deltas.append(dict(first_TOP=first,nominal_height_mm=nominal,actual_height_mm=float(height),exact_numeric_delta_mm=float(height)-nominal,command_count=len(ids),complete_command_indices=ids.tolist()if float(height)!=nominal else []))
        results=[]
        for t in states:
            Q=t['Q'];NI=t['NI'];NO=t['NO'];expected=S^Q;kind=t['q']['kind'];free_inner=free_outer=mf.Manifold()
            if kind=='negative':
                free_outer=Q-NI;free_inner=Q-NO
                if len(free_outer.decompose())>len(Q.decompose()):t['signals'].append(dict(signal='COMPLETE_VOID_TOPOLOGY_SPLIT_BY_NATIVE_INNER'))
            elif t['q'].get('require_connected_stock',False):
                if len(expected.decompose())!=1:t['signals'].append(dict(signal='INSUFFICIENT_EVIDENCE_DECLARED_CONNECTED_SOURCE_QUERY_NOT_SINGLE_COMPONENT'))
                elif len(NO.decompose())>1:t['signals'].append(dict(signal='SEVERED_DECLARED_CONNECTED_STOCK_IN_NOMINAL_OUTER'))
            minimum=dict(status='INSUFFICIENT_EVIDENCE',reason='No continuous3D minimum-dimension solver implemented; not inferred from events/samples and not an automatic design rejection.')
            for row in t['rows']:row['continuous_minimum_throat_mm']=minimum
            approx=dict(target='Circular XY sweep of complete parsed polyline with vertically rectangular commanded layer height; not measured physical filament.',quadrant_segments=o['quadrant_segments'],centerline_deviation_bound_mm=o['centerline_deviation_bound_mm'],round_buffer_mathematics='Inscribed chord radial shortfall r*(1-cos(pi/(4q))); outer radius(r+centerlineError)/cos(pi/(4q)).',GEOS_and_3D_kernel_floating_error_certified=False,physical_accuracy_or_strength_bound=False)
            if not compact_shared:approx['per_command_radial_bounds']=[b for c in shared for b in c['per_command_radial_bounds']]
            results.append(dict(scope='FULL_COURSE_MEASUREMENTS_ONLY_NOT_APPROVAL',kind=kind,input_import_lineage=dict(original=import_lineage(sv,sf,S),serialized=import_lineage(av,af,A),whole_query=import_lineage(t['qv'],t['qf'],Q)),all_course_rows=t['rows'],full_feature=dict(query=describe(Q),source_stock=describe(expected),native_inner_stock=describe(NI),native_outer_stock=describe(NO),free_void_inner_envelope=describe(free_inner),free_void_outer_envelope=describe(free_outer)),functional_fault_or_hold_signals=t['signals'],nominal_approximation=approx,continuous_minimum_stock_opening_and_throat=minimum,approval=False))
        store.finish()
        return results,dict(whole_course_inputs=shared,actual_vs_declared_height_deltas=height_deltas,construction_schedule='Course-major: original/serialized import once, each whole query import once; one full native inner/outer construction per active slab, then release; feature unions accumulated without retaining98 whole native solids.')
    finally:
        store.finish()


def run(config,output,*,stop_after_courses=None):
    """Same v3 input schema, versioned compact output/checkpoint schema."""
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=True);lock=(output/'RUNNER.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    start=time.monotonic()
    try:
        config=Path(config).resolve();k=json.loads(config.read_text())
        if k.get('schema')!='frame-native-feature-courses/v1'or k.get('purpose')!='read_only_diagnostic':raise MeasurementError('Explicit read-only diagnostic contract required')
        for b in k['bindings']:checked(b)
        inventory=json.loads(checked(k['whole_query_inventory']).read_text())['queries'];supplied={x['id']:x for x in k['features']}
        if len(supplied)!=len(k['features']):raise MeasurementError('Duplicate whole feature ID')
        for q in inventory:
            if q['id']not in supplied or any(supplied[q['id']][key]!=q[key]for key in ['whole_query','kind']):raise MeasurementError('Complete frozen whole-query inventory required')
        for q in k['features']:
            if q['id']not in{x['id']for x in inventory}:
                if not q.get('owner_provenance'):raise MeasurementError('Additional complete owner requires bound construction provenance')
                for b in q['owner_provenance']:checked(b)
        master=json.loads(checked(k['original_profile_manifest']).read_text());pv,pf=arrays(checked(master['peg']))
        if float(np.ptp(pv[:,2]))!=8.:raise MeasurementError('Full original8mm canonical source profile required')
        paths={key:value.copy()for key,value in np.load(checked(k['paths']),allow_pickle=False).items()};validate_paths(paths);o=options_checked(k['options']);audit=json.loads(checked(k['parse_audit']).read_text())
        if audit['parser_contract']['arc_commands']!=0 and(o['centerline_deviation_bound_mm']==0 or not k.get('centerline_deviation_evidence')):raise MeasurementError('Actual arcs require bound centerline evidence')
        for b in k.get('centerline_deviation_evidence',[]):checked(b)
        original,serialized,pose,readback=read_sources(k)
        if binding(k['paths']['path'])not in k['bindings']or readback['inputs']['parse_audit']!=k['parse_audit']:raise MeasurementError('Parser/source/readback bindings differ')
        if not np.array_equal(pose[2],[0,0,1,0])or not np.array_equal(pose[:2,2],[0,0]):raise MeasurementError('Bed-preserving rigid source/native pose required')
        inverse=pose[:2,:2].T;xy=paths['points']-pose[:2,3];paths['points']=np.column_stack([xy[:,0]*inverse[j,0]+xy[:,1]*inverse[j,1]for j in range(2)])
        queries=[]
        for f in k['features']:
            name=f['id']
            if not isinstance(name,str)or not name or Path(name).name!=name:raise MeasurementError('Safe feature ID required')
            v,faces=arrays(checked(f['whole_query']));v=transformed(v,rigid(f['query_to_source_4x4']))
            def sink(label,rv,rf,name=name):return raw_artifact(output/'raw',name+'-'+label,rv,rf)
            queries.append(dict(id=name,vf=(v,faces),kind=f['kind'],residual_sink=sink,require_connected_stock=f.get('require_connected_stock',False)))
        def progress(row):atomic_manifest(output/'PROGRESS.json',dict(**row,elapsed_seconds=time.monotonic()-start,approval=False))
        v3.SLAB_KERNEL_STATE_LINEAGE.clear()
        results,shared=measure_batch_checkpointed(original,serialized,queries,paths,o,output=output/'checkpoint',input_identity=dict(config=binding(config),bindings=k['bindings'],complete_config=k),stop_after_courses=stop_after_courses,max_storage_bytes=k.get('max_storage_bytes',1024**3),progress_callback=progress,storage_root=output)
        result=atomic_gzip(output/'COMPLETE-MEASUREMENTS.json.gz',dict(schema='frame-native-feature-courses-resumable/v1',scope='COMPLETE_COURSE_MEASUREMENTS_NOT_APPROVAL',config=binding(config),producer=binding(Path(__file__)),source_to_native_4x4=pose.tolist(),complete_features=[dict(id=f['id'],measurements=r)for f,r in zip(k['features'],results)],shared_complete_course_inputs=shared,checkpoint=binding(output/'checkpoint/CURRENT.json'),numerical_scope='Accumulator arrays exported/reimported at every course boundary, including uninterrupted runs; pinned numerical kernel operation, not exact v3 Boolean identity or physical proof.',approval=False))
        used=sum(p.stat().st_size for p in output.rglob('*')if p.is_file())
        if used>k.get('max_storage_bytes',1024**3):raise MeasurementError('Final output storage budget exceeded; saved complete artifacts retained')
        atomic_manifest(output/'TERMINAL.json',dict(output_bytes=used,status='COMPLETE_DIAGNOSTIC_NOT_APPROVAL',result=result,seconds=time.monotonic()-start,approval=False));return result
    except BaseException as e:
        d=output/'failures';d.mkdir(exist_ok=True)
        atomic_gzip(d/(uuid.uuid4().hex+'.json.gz'),dict(status='INTERRUPTED_AFTER_COMMIT'if isinstance(e,CheckpointStop)else'FAILURE_COMPLETE_STATE_OR_PARTIAL_RAW_RETAINED',error=repr(e),seconds=time.monotonic()-start,checkpoint=binding(output/'checkpoint/CURRENT.json')if(output/'checkpoint/CURRENT.json').exists()else None,approval=False))
        raise
    finally:lock.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();print(json.dumps(run(a.config,a.output),indent=2))
