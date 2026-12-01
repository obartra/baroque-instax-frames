"""Complete native inventory with explicitly selected positive Q12 group slabs.

All command groups remain inventoried. Only declared selected group footprints
and projections are generated. Frozen capsule/slab/WHITE math is reused.
"""
from pathlib import Path
import argparse,gc,hashlib,json,time,resource,zipfile
import numpy as np
import shapely
from shapely.geometry import Polygon
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_full_slab_film_mask_cached_v2 as cached
import frame_native_full_slab_conservative_subset_v1 as subset
import frame_native_full_slab_subset_validation_v1 as validation
import frame_native_paired_subject_adapter_v1 as adapter
from frame_native_oblique_film_mask import project_plane

SCHEMA='SELECTED_ACTUAL_NATIVE_POSITIVE_GROUP_SUBSET_V1'
def read_contract(path):
    c=m.read(m.binding(path));m.require(c['schema']==SCHEMA,'Wrong selected-subset contract')
    for ref in c['dependencies']:m.checked(ref)
    if c.get('subject_contract'):
        adapter.install_config_guard(m.read(c['subject_contract']))
    k,inputs=cached.contract(m.checked(c['config']))
    m.require(c['selected_TOPs_mm']==sorted(set(c['selected_TOPs_mm']))and len(c['selected_TOPs_mm'])>0,'Bad selected TOP inventory')
    views=[r['view_index']for r in c.get('cached_projection_prefixes',[])]
    m.require(len(views)==len(set(views))and all(type(v)is int and 0<=v<len(k['views'])for v in views),'Duplicate/invalid cached view indices')
    return c,k,inputs

def source_header(path,key):
    with zipfile.ZipFile(path)as z,z.open(key+'.npy')as f:
        version=np.lib.format.read_magic(f)
        shape,order,dtype=(np.lib.format.read_array_header_1_0(f)if version==(1,0)else np.lib.format.read_array_header_2_0(f))
    return dict(shape=list(shape),fortran_order=order,dtype=str(dtype))

def verify_source_readback(c,k):
    m.checked(c['source']);readback=m.read(c['source_readback']);rbsource=readback.get('inputs',{}).get('source',readback.get('source'))
    m.require(rbsource==c['source'],'Source/ordered readback binding mismatch')
    m.require(readback['inputs']['paths']==k['actual_paths']and readback['inputs']['parse_audit']==k['parse_audit'],'Ordered source readback belongs to different actual native paths/audit')
    return readback

def prepare(path,out):
    T=time.monotonic();c,k,inputs=read_contract(path);m.require(not out.exists(),'Preserve prepared selected bank');out.mkdir(parents=True)
    verify_source_readback(c,k)
    headers={key:source_header(c['source']['path'],key)for key in ['vertices','faces']}
    m.require(headers['vertices']['shape']==[c['source_vertices'],3]and headers['faces']['shape']==[c['source_faces'],3],'Wrong source counts')
    with np.load(m.checked(k['actual_paths']),allow_pickle=False)as z:
        a={key:z[key]for key in ['points','offset','line','z','width','stroke','role','height','volume','tool']}
    cached.validate_paths(a);n=len(a['line']);m.require(n==c['expected_commands'],'Wrong full actual command count')
    for key in ['height','volume']:m.require(a[key].shape==(n,)and np.isfinite(a[key]).all()and np.all(a[key]>0),'Nonpositive actual '+key)
    unique=np.unique(np.column_stack([a['z'],a['height']]),axis=0);m.require(len(unique)==c['expected_groups'],'Wrong complete TOP/HEIGHT group count')
    mx=max([k['floor_z_mm']+p[2]+t for p in k['poses']for t in k['thickness_probes_mm']]+[k['floor_z_mm']+e+.0001 for e in k['epsilon_floor_controls_mm']]);tr=np.asarray(k['native_to_installed_translation_mm'],float)
    original=m.read(c['cached_full_bank'])if c.get('cached_full_bank')else None
    if original is not None:m.require(original['config']==c['config']and original['inputs']==inputs and original['actual_positive_commands']==n and len(original['groups'])==len(unique),'Cached full bank mismatch')
    seen=np.zeros(n,bool);groups=[];selected=[];alltools={};pointcounts=np.unique(np.diff(a['offset'])).tolist()
    for gi,(top,height)in enumerate(unique):
        ids=np.flatnonzero((a['z']==top)&(a['height']==height));m.require(not seen[ids].any(),'Duplicate command ownership');seen[ids]=True
        row=dict(group_id=gi,TOP_native_mm=float(top),HEIGHT_actual_mm=float(height),bottom_installed_mm=float(top-height+tr[2]),top_installed_mm=float(top+tr[2]),eligible_whole_slab=bool(top-height+tr[2]>mx),positive_commands=len(ids),command_ids=ids.tolist(),command_IDs_sha256=hashlib.sha256(ids.tobytes()).hexdigest(),first_line=int(a['line'][ids[0]]),last_line=int(a['line'][ids[-1]]),selected=bool(top in c['selected_TOPs_mm']),tool_counts={str(t):int(np.count_nonzero(a['tool'][ids]==t))for t in np.unique(a['tool'][ids])})
        if original is not None:
            prior=original['groups'][gi]
            m.require(all(prior[key]==row[key]for key in ['group_id','TOP_native_mm','HEIGHT_actual_mm','bottom_installed_mm','top_installed_mm','eligible_whole_slab','positive_commands','command_ids','first_line','last_line']),'Cached complete group differs')
            if row['selected']:row['full_footprint']=prior['full_footprint']
        if row['selected']:selected.append(gi)
        groups.append(row)
    m.require(seen.all()and sum(g['positive_commands']for g in groups)==n,'Incomplete actual command partition');m.require(set(g['TOP_native_mm']for g in groups if g['selected'])==set(c['selected_TOPs_mm']),'Missing selected actual TOP')
    m.require(sum(g['positive_commands']for g in groups if g['selected'])==c['expected_selected_commands'],'Wrong selected command count')
    # Original path validator has checked every actual role/stroke/point; release
    # unused arrays before constructing only the selected Q12 footprint groups.
    points,offset,width=a['points'],a['offset'],a['width'];del a,seen,unique,ids;gc.collect()
    for gi in selected:
        row=groups[gi]
        if original is None:
            ids=np.asarray(row['command_ids'],np.int64)
            lines=[shapely.LineString(points[offset[i]:offset[i+1]]+tr[:2])for i in ids]
            ink=shapely.union_all(shapely.buffer(lines,width[ids]/2,quad_segs=12));m.require(ink.is_valid,'Invalid selected actual Q12 footprint; no repair')
            row['full_footprint']=cached.savegeom(out,'SELECTED-GROUP-'+str(gi),ink);del lines,ink,ids
        else:validation.geometry(row['full_footprint'])
        gc.collect()
    result=dict(schema=SCHEMA,status='COMPLETE_ALL_COMMAND_PARTITION_SELECTED_FOOTPRINT_BANK_NOT_ALL_GROUP_GEOMETRY',producer=m.binding(__file__),contract=m.binding(path),config=c['config'],inputs=inputs,source=c['source'],source_readback=c['source_readback'],source_array_headers=headers,groups=groups,all_group_ids=list(range(len(groups))),selected_group_ids=selected,unselected_group_ids=[g['group_id']for g in groups if not g['selected']],all_positive_commands=n,all_groups=len(groups),selected_positive_commands=c['expected_selected_commands'],all_actual_pointcounts_per_command=pointcounts,maximum_tested_stock_Z_mm=mx,cached_full_bank=c.get('cached_full_bank'),full153_or138_projection_claim=False,resource=dict(seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),print_authorized=False)
    m.atom(out/'SELECTED-GROUP-BANK.json',result);print(json.dumps(dict(bank=m.binding(out/'SELECTED-GROUP-BANK.json'),resource=result['resource'])))

def bank_context(c,k):
    b=m.read(c['selected_bank']);m.require(b['schema']==SCHEMA and b['config']==c['config']and b['all_positive_commands']==c['expected_commands']and b['all_groups']==c['expected_groups'],'Wrong selected bank')
    m.require(b['producer']==m.binding(__file__)and b['contract']==c['prepare_contract'],'Wrong bank producer/prepare lineage')
    prior=m.read(b['contract'])
    for key in ['schema','config','source','source_readback','source_vertices','source_faces','expected_commands','expected_groups','expected_selected_commands','selected_TOPs_mm','cached_full_bank','subject_contract','dependencies']:
        m.require(prior.get(key)==c.get(key),'Changed prepared selection/source field '+key)
    _,inputs=cached.contract(m.checked(c['config']))
    m.require(b['inputs']==inputs and b['source']==c['source']and b['source_readback']==c['source_readback']and b['cached_full_bank']==c.get('cached_full_bank'),'Bank actual input/source mismatch')
    m.require(b['selected_positive_commands']==c['expected_selected_commands'],'Wrong selected command inventory')
    m.require(b['all_group_ids']==list(range(c['expected_groups']))and len(b['groups'])==c['expected_groups'],'Incomplete full group inventory')
    with np.load(m.checked(k['actual_paths']),allow_pickle=False)as z:tops=z['z'];height=z['height'];lines=z['line']
    pairs=np.unique(np.column_stack([tops,height]),axis=0);m.require(len(pairs)==c['expected_groups']and len(tops)==c['expected_commands'],'Changed actual native partition')
    mx=max([k['floor_z_mm']+p[2]+t for p in k['poses']for t in k['thickness_probes_mm']]+[k['floor_z_mm']+e+.0001 for e in k['epsilon_floor_controls_mm']]);tr=k['native_to_installed_translation_mm'];seen=np.zeros(len(tops),bool);selected=[]
    for gi,((top,h),g)in enumerate(zip(pairs,b['groups'])):
        ids=np.flatnonzero((tops==top)&(height==h));want=bool(top in c['selected_TOPs_mm'])
        m.require(g['group_id']==gi and g['TOP_native_mm']==float(top)and g['HEIGHT_actual_mm']==float(h)and g['command_ids']==ids.tolist()and g['command_IDs_sha256']==hashlib.sha256(ids.tobytes()).hexdigest()and g['positive_commands']==len(ids)and not seen[ids].any(),'Wrong complete actual group ownership')
        m.require(g['first_line']==int(lines[ids[0]])and g['last_line']==int(lines[ids[-1]])and g['bottom_installed_mm']==float(top-h+tr[2])and g['top_installed_mm']==float(top+tr[2]),'Wrong actual group line/HEIGHT metadata')
        m.require(g['selected']is want and g['eligible_whole_slab']==bool(top-h+tr[2]>mx),'Wrong selected group/depth eligibility');seen[ids]=True
        if want:selected.append(gi);m.require('full_footprint'in g,'Selected group missing real footprint')
    m.require(seen.all()and b['selected_group_ids']==selected and b['unselected_group_ids']==[i for i in range(len(pairs))if i not in selected]and sum(b['groups'][i]['positive_commands']for i in selected)==c['expected_selected_commands']and b['maximum_tested_stock_Z_mm']==mx,'Wrong complete/selected inventory')
    return b

def view(path,vi,out):
    T=time.monotonic();c,k,_=read_contract(path);m.require(type(vi)is int and 0<=vi<len(k['views']),'Invalid fixed view index');b=bank_context(c,k);m.require(not out.exists(),'Preserve selected view');out.mkdir(parents=True)
    name,e,a=k['views'][vi];eye,u,v=cached.camera(e,a);records=[];projected=[];reused=[]
    existing=next((r for r in c.get('cached_projection_prefixes',[])if r['view_index']==vi),None)
    old=m.read(existing['prefix'])if existing else None
    if old is not None:m.require(old['config']==c['config']and old['bank']==c['cached_full_bank']and old['view_index']==vi and old['producer']==m.binding(subset.__file__)and old['validation_producer']==m.binding(validation.__file__),'Cached selected projection subject/view/method mismatch')
    for gi in b['selected_group_ids']:
        g=b['groups'][gi];row=dict(group_id=gi,command_IDs_sha256=g['command_IDs_sha256'],positive_commands=g['positive_commands'],source_footprint=g['full_footprint'],bottom_installed_mm=g['bottom_installed_mm'],top_installed_mm=g['top_installed_mm'])
        if not g['eligible_whole_slab']:row['status']='OMITTED_SELECTED_NOT_ABOVE_ALL_DECLARED_WHITE'
        elif old is not None:
            prior=next(r for r in old['projection_records']if r['group_id']==gi);m.require(prior['source_footprint']==g['full_footprint']and prior['command_ids']==g['command_ids'],'Cached selected group command/source mismatch')
            if prior['status']=='PROJECTED_UNCHANGED_SLAB':row.update(status='REUSED_QUALIFIED_SELECTED_PROJECTION',projection=prior['projection']);projected.append(validation.geometry(prior['projection']));reused.append(gi)
            elif prior['status']=='OMITTED_WHOLE_INVALID_AFFINE':
                ink=validation.geometry(g['full_footprint']);affine=project_plane(ink,g['bottom_installed_mm'],u,v);raw=cached.loadgeom(prior['raw_invalid_affine']);m.require(not affine.is_valid and affine.wkb==raw.wkb,'Cached invalid affine does not reproduce actual selected source witness');row.update(status='OMITTED_SELECTED_WHOLE_INVALID_AFFINE',raw_invalid_affine=prior['raw_invalid_affine']);del ink,affine,raw
            else:m.require(False,'Unexpected cached selected projection disposition')
        else:
            ink=validation.geometry(g['full_footprint']);affine=project_plane(ink,g['bottom_installed_mm'],u,v)
            if not affine.is_valid:row.update(status='OMITTED_SELECTED_WHOLE_INVALID_AFFINE',raw_original=cached.savegeom(out,'GROUP-%d-INVALID-ORIGINAL'%gi,ink),raw_invalid_affine=cached.savegeom(out,'GROUP-%d-INVALID-AFFINE'%gi,affine),reason=str(shapely.is_valid_reason(affine)))
            else:
                q=cached.project_slab(ink,g['bottom_installed_mm'],g['top_installed_mm'],u,v,b['maximum_tested_stock_Z_mm']);row['raw_sweep']=cached.savegeom(out,'GROUP-%d-RAW-SWEEP'%gi,q)
                if not q.is_valid:
                    m.atom(out/'FAILURE.json',dict(stage='SELECTED_SWEEP',group_id=gi,raw_sweep=row['raw_sweep'],raw_original=g['full_footprint'],reason=str(shapely.is_valid_reason(q)),scope='Stop unchanged frozen sweep failure; no new omission or repair'))
                    m.require(False,'Invalid selected sweep; stop with raw witness, no extra omission')
                else:row.update(status='PROJECTED_QUALIFIED_SELECTED_SLAB',projection=row['raw_sweep']);projected.append(q)
            del ink,affine
        records.append(row);m.atom(out/'PREFIX.json',dict(schema=SCHEMA,contract=m.binding(path),view_index=vi,selected_projection_records=records));gc.collect()
    occ=shapely.union_all(projected)if projected else Polygon();m.require(occ.is_valid,'Invalid selected occluder union; no repair')
    camera,cases,controls=subset.evaluate_cases(k,vi,out,occ)
    reconciliation=dict(scope='COMPLETE_COMMAND_INVENTORY_WITH_EXPLICIT_SELECTED_GEOMETRY',all_group_ids=b['all_group_ids'],selected_group_ids=b['selected_group_ids'],projected_group_ids=[r['group_id']for r in records if 'projection'in r],intentionally_unselected_group_ids=b['unselected_group_ids'],selected_omitted_group_ids=[r['group_id']for r in records if 'projection'not in r],full_allgroup_projection_claim=False)
    report=dict(schema=SCHEMA,status='SELECTED_POSITIVE_NATIVE_SLAB_SUBSET_NOT_FULL_FRAME_PROJECTION',producer=m.binding(__file__),contract=m.binding(path),config=c['config'],bank=c['selected_bank'],affine_map=c.get('affine_manifest',m.binding(path)),view_index=vi,view=camera,selected_projection_records=records,group_reconciliation=reconciliation,scope='Legacy full_eligible_slab_projection field aliases ONLY explicitly selected positive occluder; unselected groups are not claimed projected. Every fullWHITE/thickness/pose/control remains unchanged.',cases=cases,controls=controls,all_actual_commands_inventoried=c['expected_commands'],selected_commands=c['expected_selected_commands'],selected_cached_projections_reused=reused,resource=dict(seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),print_authorized=False)
    m.atom(out/'REPORT.json',report);validation.validate_case_reports(k,c['config'],c['selected_bank'],[report],m.binding(__file__));print(json.dumps(dict(report=m.binding(out/'REPORT.json'),resource=report['resource'])))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['prepare','view']);p.add_argument('--contract',type=Path,required=True);p.add_argument('--view-index',type=int);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.phase=='prepare':prepare(a.contract.resolve(),a.output.resolve())
    else:view(a.contract.resolve(),a.view_index,a.output.resolve())
