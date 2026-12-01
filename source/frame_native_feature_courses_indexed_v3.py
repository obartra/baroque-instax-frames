#!/usr/bin/env python3
"""Reporting-only indexed sink for immutable v3 complete native measurements.

The numerical measure_batch and all geometry/query helpers are imported without
change from frame_native_feature_courses_v3. Run validation/setup/measurement and
complete raw snapshot are copied literally from its run prefix; only the final
shared/per-feature duplication writer is replaced by JSON-pointer indexing.
No fit, print, publication or physical approval is produced.
"""
from frame_native_feature_courses_v3 import *
import frame_native_feature_courses_v3 as numerical_kernel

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
    snapshot_binding=binding(snapshot)
    features=[]
    for i,(feature,measurement) in enumerate(zip(k['features'],measurements)):
        if feature['kind']!=measurement['kind']:raise MeasurementError('Feature order/kind mismatch')
        features.append(dict(id=feature['id'],kind=feature['kind'],whole_query=feature['whole_query'],query_to_source_4x4=feature['query_to_source_4x4'],measurement=dict(snapshot=snapshot_binding,json_pointer='/measurements/'+str(i)),functional_fault_or_hold_signals=measurement['functional_fault_or_hold_signals'],continuous_minimum_stock_opening_and_throat=measurement['continuous_minimum_stock_opening_and_throat']))
    report=dict(schema='frame-native-feature-courses-indexed/v1',purpose=k['purpose'],config=binding(config),producer=binding(__file__),immutable_numerical_kernel=binding(numerical_kernel.__file__),runtime={n:importlib.metadata.version(n)for n in ['numpy','shapely','trimesh','manifold3d','mapbox-earcut']},complete_features=features,complete_raw_measurements=snapshot_binding,slab_kernel_state_lineage=binding(lineage),shared_complete_course_inputs=dict(snapshot=snapshot_binding,json_pointer='/shared_complete_course_inputs'),source_and_serialization_evidence=k['single_normal_readback'],source_to_native_4x4=pose.tolist(),limitations=['Identical immutable v3 numerical kernel and literal validation/setup/measurement prefix; reporting-only indexed sink avoids duplication.','Full raw positive residues retained in one complete snapshot, no area/volume deletion or automatic profile waiver.','Kernel/GEOS floating arithmetic, source representation, sliced serialization, centerline approximation and physical filament uncertainty are distinct.','Continuous minimum solver not implemented: IE remains explicit; not automatically required to dispose specific finite issues.','Functional signals are diagnostics, not automatic approval; no CAD repair/export, reslice, print, publication or physical acceptance.'],seconds=time.monotonic()-start,approval=False,print_authorized=False,publication_authorized=False)
    p=output/'FEATURE-COURSE-MEASUREMENTS-INDEX.json';write_diagnostic_json(p,report);return binding(p)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(run(a.config.resolve(),a.output.resolve()),indent=2))
