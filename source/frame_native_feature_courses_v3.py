#!/usr/bin/env python3
"""Read-only full-slab native functional measurements; never grants approval.

Source, serialized source, complete declared queries and positive command arrays
are inputs. Internal nominal-bead solids and raw diagnostic residues are not
replacement CAD, manufacturing exports, calibrated filament or fit proof.
"""
from pathlib import Path
from decimal import Decimal
import argparse,hashlib,json,math,importlib.metadata,time
import numpy as np
import manifold3d as mf
import shapely
from shapely.geometry import LineString
import trimesh
from frame_diagnostic_json import write_diagnostic_json


class MeasurementError(ValueError):pass


def binding(path):
    p=Path(path).resolve();h=hashlib.sha256()
    with p.open('rb')as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return dict(path=str(p),sha256=h.hexdigest())


def checked(rec):
    if binding(rec['path'])!=rec:raise MeasurementError('Changed bound input: '+rec['path'])
    return Path(rec['path'])


def arrays(path):
    with np.load(path,allow_pickle=False)as a:v,f=a['vertices'].copy(),a['faces'].copy()
    if v.ndim!=2 or v.shape[1]!=3 or not np.isfinite(v).all()or f.ndim!=2 or f.shape[1]!=3 or f.dtype.kind not in 'iu':raise MeasurementError('Finite complete indexed triangle arrays required')
    if f.size and(f.min()<0 or f.max()>=len(v)):raise MeasurementError('Invalid whole input face index')
    return v,f


def rigid(t):
    t=np.asarray(t,float)
    if t.shape!=(4,4)or not np.isfinite(t).all()or not np.array_equal(t[3],[0,0,0,1]):raise MeasurementError('Finite affine transform required')
    # Numerical pose validation only; this is never a stock/clearance allowance.
    q=t[:3,:3]
    if not np.allclose(q.T@q,np.eye(3),rtol=0,atol=1e-12)or np.linalg.det(q)<=0:raise MeasurementError('Unscaled positive rigid transform required')
    return t


def transformed(v,t):
    return np.column_stack([v[:,0]*t[j,0]+v[:,1]*t[j,1]+v[:,2]*t[j,2]+t[j,3]for j in range(3)])


def solid(v,f):
    m=mf.Manifold(mf.Mesh64(np.array(v,dtype=np.float64,copy=True,order='C'),np.array(f,dtype=np.uint64,copy=True,order='C')))
    if m.status()!=mf.Error.NoError:raise MeasurementError('Complete mesh import failed: '+str(m.status()))
    if not math.isfinite(m.volume()):raise MeasurementError('Nonfinite imported whole-solid volume')
    return m


def united(items):
    return mf.Manifold.batch_boolean(items,mf.OpType.Add)if items else mf.Manifold()


SLAB_KERNEL_STATE_LINEAGE=[]


def slab_kernel_state(m):
    return dict(status=str(m.status()),is_empty=bool(m.is_empty()),num_tri=int(m.num_tri()),volume_mm3=float(m.volume()),bounds_mm=list(m.bounding_box()))


def slab(m,lo,hi):
    if not math.isfinite(lo)or not math.isfinite(hi)or hi<=lo:raise MeasurementError('Strictly positive finite full slab required')
    row=dict(call_index=len(SLAB_KERNEL_STATE_LINEAGE),bottom=lo,top=hi,states=[])
    def state(stage,obj):
        value=dict(stage=stage,**slab_kernel_state(obj));row['states'].append(value)
        if obj.status()!=mf.Error.NoError:
            row['outcome']='HELD_NON_NOERROR_KERNEL_STATE';SLAB_KERNEL_STATE_LINEAGE.append(row)
            raise MeasurementError('Slab kernel status hold; no invalid-empty shortcut: '+repr(row))
        return value
    before=state('INPUT',m)
    if before['is_empty']:
        out=mf.Manifold();state('VALID_EMPTY_OUTPUT_WITHOUT_TRIM',out);row['outcome']='VALID_EMPTY_INPUT_NO_TRIM';SLAB_KERNEL_STATE_LINEAGE.append(row);return out
    lower=m.trim_by_plane([0,0,1],lo);first=state('AFTER_LOWER_TRIM',lower)
    if first['is_empty']:
        out=mf.Manifold();state('VALID_EMPTY_OUTPUT_WITHOUT_UPPER_TRIM',out);row['outcome']='VALID_EMPTY_AFTER_LOWER_NO_UPPER_TRIM';SLAB_KERNEL_STATE_LINEAGE.append(row);return out
    out=lower.trim_by_plane([0,0,-1],-hi);state('AFTER_UPPER_TRIM',out);row['outcome']='VALID_TRIMMED_RESULT';SLAB_KERNEL_STATE_LINEAGE.append(row);return out


def components(m):
    return [dict(kernel_status=str(p.status()),empty=bool(p.is_empty()),volume_mm3=float(p.volume()),bounds_mm=list(p.bounding_box()),triangles=int(p.num_tri()))for p in m.decompose()]


def describe(m):
    return dict(kernel_status=str(m.status()),empty=bool(m.is_empty()),volume_mm3=float(m.volume()),triangles=int(m.num_tri()),components=components(m))


def import_lineage(v,f,m):
    t=v[f];cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    return dict(input_vertices=len(v),input_faces=len(f),input_zero_area_face_indices=np.flatnonzero(np.all(cross==0,axis=1)).tolist(),kernel_triangles=int(m.num_tri()),kernel_status=str(m.status()),all_input_rows_submitted=True,canonical_array_identity_not_claimed=True)


def source_events(v,lo,hi):
    # Every raw vertex event; direct full3D clipping also retains all incident
    # triangular surfaces through the entire interval, rather than sampling it.
    z=v[:,2];return np.unique(z[(z>=lo)&(z<=hi)]).tolist()


def validate_paths(a):
    keys=['points','offset','line','z','width','height','tool','role','stroke','volume']
    if set(a)!=set(keys):raise MeasurementError('Explicit complete typed parser inventory required')
    n=len(a['z']);p=a['points'];o=a['offset']
    if not n or p.ndim!=2 or p.shape[1]!=2 or o.shape!=(n+1,)or o.dtype.kind not in 'iu' or o[0]!=0 or o[-1]!=len(p)or np.any(np.diff(o)<2):raise MeasurementError('Invalid complete polyline inventory')
    if any(a[k].shape!=(n,)for k in keys if k not in ['points','offset']):raise MeasurementError('Mismatched command fields')
    if any(not np.isfinite(a[k]).all()for k in ['points','z','width','height','volume']):raise MeasurementError('Nonfinite parser command')
    if any(a[k].dtype.kind not in 'iu'for k in ['line','stroke','tool']):raise MeasurementError('Integer parser provenance required')
    if np.any(a['line']<=0)or np.any(a['stroke']<=0)or np.any(a['tool']<0)or a['role'].dtype.kind not in 'US'or np.any(a['role']==''):raise MeasurementError('Explicit positive-command provenance required')
    if np.any(a['width']<=0)or np.any(a['height']<=0)or np.any(a['z']<=0)or np.any(a['volume']<=0)or np.any(np.diff(a['z'])<0)or np.any(np.diff(a['line'])<=0):raise MeasurementError('Positive widths/heights/volume and original ordered commands required')
    if np.any(a['height']>a['z']):raise MeasurementError('Command slab extends below declared bed')


def options_checked(o):
    q=o['quadrant_segments']
    if type(q)is not int or not 2<=q<=128:raise MeasurementError('Explicit bounded round-buffer resolution required')
    for k in ['centerline_deviation_bound_mm','first_layer_mm','detail_layer_mm']:
        v=o[k]
        if type(v)not in(int,float)or not math.isfinite(v)or(v<0 if k=='centerline_deviation_bound_mm'else v<=0):raise MeasurementError('Invalid frozen numerical/process parameter: '+k)
    if o.get('minimum_throat_method')!='NOT_IMPLEMENTED_EMIT_IE':raise MeasurementError('No continuous minimum-throat solver is qualified')
    return o


def polygon_prisms(geometry,bottom,height):
    parts=list(geometry.geoms)if hasattr(geometry,'geoms')else[geometry];meshes=[]
    for p in parts:
        if p.is_empty:continue
        if p.geom_type!='Polygon'or not p.is_valid or p.area<=0:raise MeasurementError('Invalid positive nominal bead component; never discard by area')
        m=trimesh.creation.extrude_polygon(p,height,engine='earcut');meshes.append(solid(np.asarray(m.vertices)+[0,0,bottom],m.faces))
    return united(meshes)


def native_course(a,ids,o):
    """Inner/outer polygons of a nominal circular sweep, not physical beads."""
    inner=[];outer=[];q=o['quadrant_segments'];e=o['centerline_deviation_bound_mm'];c=math.cos(math.pi/(4*q));budgets=[]
    # Full original commands are used; only true identical bottom/height groups
    # share one extrusion. No centerline/parent is cropped or simplified.
    groups={}
    for i in ids:
        key=(float(a['z'][i]-a['height'][i]),float(a['height'][i]));groups.setdefault(key,[]).append(i)
    for (bottom,height),indices in groups.items():
        lines=[];ri=[];ro=[]
        for i in indices:
            radius=float(a['width'][i])/2
            if radius<=e:raise MeasurementError('Centerline error exhausts complete nominal inner radius; IE required')
            lines.append(LineString(a['points'][a['offset'][i]:a['offset'][i+1]]));ri.append(radius-e);ro.append((radius+e)/c)
            budgets.append(dict(command_index=int(i),source_line=int(a['line'][i]),nominal_radius_mm=radius,inner_max_radial_shortfall_mm=radius-(radius-e)*c,outer_max_radial_inflation_mm=(radius+e)/c-radius))
        inside=shapely.union_all(shapely.buffer(np.asarray(lines,dtype=object),np.asarray(ri),quad_segs=q));outside=shapely.union_all(shapely.buffer(np.asarray(lines,dtype=object),np.asarray(ro),quad_segs=q))
        inner.append(polygon_prisms(inside,bottom,height));outer.append(polygon_prisms(outside,bottom,height))
    return united(inner),united(outer),budgets


def course_windows(a,source_v,o):
    maximum=float(source_v[:,2].max());first=Decimal(str(o['first_layer_mm']));step=Decimal(str(o['detail_layer_mm']));maxd=Decimal(str(maximum));grid=[];top=first
    while top<=maxd:
        grid.append(float(top));top+=step
        if len(grid)>10000:raise MeasurementError('Finite course cap exceeded')
    emitted=list(dict.fromkeys(a['z'].tolist()));tops=sorted(set(grid+emitted));rows=[];last=0.
    for top in tops:
        # Expected empty courses are explicit, so a whole omitted middle/terminal
        # course cannot disappear merely because only emitted TOPs were visited.
        # A complete commanded volume may straddle another logical course
        # (including serialized HEIGHT variation). Clip it into every slab it
        # actually intersects; never select volume merely by its emitted TOP.
        lo=last;ids=np.flatnonzero((a['z']>lo)&(a['z']-a['height']<top))
        if top>lo:rows.append(dict(bottom=lo,top=top,ids=ids,emitted_ids=np.flatnonzero(a['z']==top),expected_grid=top in grid,terminal_remainder=False))
        last=top
    if maximum>last:rows.append(dict(bottom=last,top=maximum,ids=np.array([],dtype=int),emitted_ids=np.array([],dtype=int),expected_grid=False,terminal_remainder=True))
    return rows


def measure_batch(source_vf,serialized_vf,queries,paths,options,*,compact_shared=False,progress_callback=None):
    """Course-major shared construction; no cache of all98 full native solids."""
    validate_paths(paths);o=options_checked(options);sv,sf=source_vf;av,af=serialized_vf
    S=solid(sv,sf);A=solid(av,af);windows=course_windows(paths,sv,o);states=[];shared=[]
    for q in queries:
        kind=q['kind'];connected=q.get('require_connected_stock',False)
        if kind not in ['positive','negative']or type(connected)is not bool:raise MeasurementError('Declared query kind/connectivity required')
        qv,qf=q['vf'];Q=solid(qv,qf)
        states.append(dict(q=q,Q=Q,qv=qv,qf=qf,rows=[],signals=[],NI=mf.Manifold(),NO=mf.Manifold()))
    def raw(state,name,m):
        row=describe(m);sink=state['q'].get('residual_sink')
        if not m.is_empty()and sink is not None:
            mesh=m.to_mesh64();row['diagnostic_arrays']=sink(name,np.asarray(mesh.vert_properties)[:,:3],np.asarray(mesh.tri_verts))
        return row
    for n,w in enumerate(windows):
        lo,hi=w['bottom'],w['top']
        if progress_callback:progress_callback(dict(stage='COURSE_STARTED',course_id=n,bottom=lo,top=hi,total_windows=len(windows)))
        active=[(t,slab(t['Q'],lo,hi))for t in states];active=[(t,q)for t,q in active if not q.is_empty()]
        if not active:
            if progress_callback:progress_callback(dict(stage='COURSE_COMPLETE_NO_QUERY_INTERSECTION',course_id=n,bottom=lo,top=hi,total_windows=len(windows)))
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
    return results,dict(whole_course_inputs=shared,actual_vs_declared_height_deltas=height_deltas,construction_schedule='Course-major: original/serialized import once, each whole query import once; one full native inner/outer construction per active slab, then release; feature unions accumulated without retaining98 whole native solids.')


def measure(source_vf,serialized_vf,query_vf,paths,kind,options,*,residual_sink=None,require_connected_stock=False):
    rows,shared=measure_batch(source_vf,serialized_vf,[dict(vf=query_vf,kind=kind,residual_sink=residual_sink,require_connected_stock=require_connected_stock)],paths,options)
    rows[0]['actual_vs_declared_height_deltas']=shared['actual_vs_declared_height_deltas'];return rows[0]


def read_sources(k):
    from frame_native_single_part_readback import decode,mesh_arrays
    readback=json.loads(checked(k['single_normal_readback']).read_text())
    for name in ['producer','shared_reader']:checked(readback[name])
    for b in readback['inputs'].values():checked(b)
    rc=json.loads(checked(readback['config']).read_text())
    if len(rc['parts'])!=1:raise MeasurementError('Exactly one normal source/readback part required')
    spec=rc['parts'][0]
    source=checked(readback['inputs']['source']);sv,sf=arrays(source);sliced=checked(readback['inputs']['sliced'])
    row,_,_,_=decode(sliced,spec,(sv,sf),'sliced',rc['sliced_coordinate_serialization_abs_limit_mm'])
    import zipfile
    with zipfile.ZipFile(sliced)as z:v,f=mesh_arrays(z.read(row['resource_member']),row['resource_object_id'])
    desired=rigid(row['declared_source_to_native_4x4']);actual=rigid(row['actual_total_4x4']);inv=np.eye(4);inv[:3,:3]=desired[:3,:3].T;inv[:3,3]=-desired[:3,:3].T@desired[:3,3];av=transformed(v,inv@actual)
    return (sv,sf),(av,f),desired,readback


def run(config,output):
    start=time.monotonic();k=json.loads(config.read_text())
    if k.get('schema')!='frame-native-feature-courses/v1'or k.get('purpose')!='read_only_diagnostic':raise MeasurementError('Explicit read-only diagnostic contract required')
    if output.exists():raise MeasurementError('Preserve existing measurements')
    for b in k['bindings']:checked(b)
    inventory=json.loads(checked(k['whole_query_inventory']).read_text())['queries']
    supplied={x['id']:x for x in k['features']}
    if len(supplied)!=len(k['features']):raise MeasurementError('Duplicate whole feature ID')
    for q in inventory:
        if q['id']not in supplied or any(supplied[q['id']][key]!=q[key]for key in ['whole_query','kind']):raise MeasurementError('Complete frozen whole-query inventory required, not selected coupons')
    for q in k['features']:
        if q['id']not in{x['id']for x in inventory}:
            if not q.get('owner_provenance'):raise MeasurementError('Additional complete owner requires bound construction provenance')
            for b in q['owner_provenance']:checked(b)
    master=json.loads(checked(k['original_profile_manifest']).read_text());pv,pf=arrays(checked(master['peg']))
    if float(np.ptp(pv[:,2]))!=8.:raise MeasurementError('Full original8mm canonical source profile required')
    paths={key:value.copy()for key,value in np.load(checked(k['paths']),allow_pickle=False).items()};validate_paths(paths);o=options_checked(k['options'])
    audit=json.loads(checked(k['parse_audit']).read_text())
    if audit['parser_contract']['arc_commands']!=0 and(o['centerline_deviation_bound_mm']==0 or not k.get('centerline_deviation_evidence')):raise MeasurementError('Nonzero actual arc approximation needs separately bound centerline evidence')
    for b in k.get('centerline_deviation_evidence',[]):checked(b)
    original,serialized,pose,readback=read_sources(k)
    if binding(k['paths']['path'])not in k['bindings']or readback['inputs']['parse_audit']!=k['parse_audit']:raise MeasurementError('Parser/source/readback bindings differ')
    if not np.array_equal(pose[2],[0,0,1,0])or not np.array_equal(pose[:2,2],[0,0]):raise MeasurementError('Only bed-preserving rigid source/native pose qualified')
    inverse=pose[:2,:2].T;xy=paths['points']-pose[:2,3];paths['points']=np.column_stack([xy[:,0]*inverse[j,0]+xy[:,1]*inverse[j,1]for j in range(2)])
    output.mkdir(parents=True);rawdir=output/'RAW-DIAGNOSTIC-RESIDUES';rawdir.mkdir();features=[];names=set();queries=[]
    for feature in k['features']:
        name=feature['id']
        if not isinstance(name,str)or not name or Path(name).name!=name or name in names:raise MeasurementError('Unique safe feature ID required')
        names.add(name);v,f=arrays(checked(feature['whole_query']));v=transformed(v,rigid(feature['query_to_source_4x4']))
        def sink(label,rv,rf,name=name):
            p=rawdir/(name+'-'+label+'.npz');np.savez_compressed(p,vertices=rv,faces=rf);return binding(p)
        queries.append(dict(vf=(v,f),kind=feature['kind'],residual_sink=sink,require_connected_stock=feature.get('require_connected_stock',False)))
    def progress(row):
        row.update(elapsed_seconds=time.monotonic()-start,config=binding(config),approval=False)
        p=output/'COURSE-PROGRESS.json';tmp=output/'COURSE-PROGRESS.tmp';tmp.write_text(json.dumps(row,indent=2,allow_nan=False)+'\n');tmp.replace(p)
    SLAB_KERNEL_STATE_LINEAGE.clear()
    measurements,shared=measure_batch(original,serialized,queries,paths,o,compact_shared=True,progress_callback=progress)
    lineage=output/'SLAB-KERNEL-STATE-LINEAGE.json'
    write_diagnostic_json(lineage,dict(config=binding(config),producer=binding(__file__),all_slab_calls=SLAB_KERNEL_STATE_LINEAGE,scope='All before/after slab kernel statuses; no invalid state treated as valid empty.'))
    # Persist the COMPLETE measured object before any per-feature/final writer.
    # Explicit nonfinite tags preserve transient component bounds and exact paths.
    snapshot=output/'RAW-COMPLETE-MEASUREMENTS-DIAGNOSTIC.json'
    write_diagnostic_json(snapshot,dict(config=binding(config),producer=binding(__file__),measurements=measurements,shared_complete_course_inputs=shared,slab_kernel_state_lineage=binding(lineage),approval=False))
    shared_path=output/'SHARED-COMPLETE-COURSE-INPUTS.json';write_diagnostic_json(shared_path,shared);shared_binding=binding(shared_path)
    for feature,r in zip(k['features'],measurements):
        name=feature['id'];r['id']=name;r['whole_query']=feature['whole_query'];r['query_to_source_4x4']=feature['query_to_source_4x4'];r['shared_complete_course_inputs']=shared_binding
        path=output/(name+'-MEASUREMENTS.json');write_diagnostic_json(path,r);features.append(dict(id=name,measurements=binding(path),functional_fault_or_hold_signals=r['functional_fault_or_hold_signals']))
    report=dict(schema=k['schema'],purpose=k['purpose'],config=binding(config),producer=binding(__file__),runtime={n:importlib.metadata.version(n)for n in ['numpy','shapely','trimesh','manifold3d','mapbox-earcut']},complete_features=features,complete_raw_measurements=binding(snapshot),slab_kernel_state_lineage=binding(lineage),shared_complete_course_inputs=shared_binding,source_and_serialization_evidence=k['single_normal_readback'],source_to_native_4x4=pose.tolist(),limitations=['Full raw positive residues retained, no area/volume deletion or automatic profile waiver.','Kernel/GEOS floating arithmetic, original source representation, sliced serialization, centerline approximation and physical filament uncertainty are distinct.','Continuous minimum-dimension solver not implemented: IE remains mandatory.','Functional signals are finite diagnostics, not automatic approval; no CAD repair/export, reslice, print, publication or physical acceptance.'],seconds=time.monotonic()-start,approval=False,print_authorized=False)
    p=output/'FEATURE-COURSE-MEASUREMENTS.json';write_diagnostic_json(p,report);return binding(p)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(run(a.config.resolve(),a.output.resolve()),indent=2))
