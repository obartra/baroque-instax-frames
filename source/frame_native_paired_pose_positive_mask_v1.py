#!/usr/bin/env python3
"""Saved FRONT slabs + correctly moved BACK positive subsets, finite poses only.

The front never moves. BACK and stock share pZ; only stock shares pX/pY.
No source/native/capsule regeneration, projection repair, or area waiver.
"""
from pathlib import Path
import argparse,collections,gc,gzip,hashlib,itertools,json,resource,time
import numpy as np
import shapely
from shapely.geometry import Polygon
from shapely.affinity import translate
from frame_native_oblique_film_mask import camera,stock_white
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_common_height_back_positive_prism_v1 as common
import frame_native_left35_local_face_positive_mid_v1 as local
import frame_native_full_slab_subset_validation_v1 as validation

SCHEMA='PAIRED_POSE_NATIVE_POSITIVE_SUBSET_MASK_V1'
POSE_SEMANTICS='FRONT_FIXED_BACK_DZ_EQUALS_STOCK_DZ_STOCK_ONLY_XY'
AXES={0:[],1:[(1,-1)],2:[(1,1)],3:[(0,-1)],4:[(0,1)],
      5:[(0,-1),(1,-1)],6:[(1,-1)],7:[(0,1)],8:[(0,-1)],9:[(1,1)]}
VIEWS=[['Front',90,-90],['Bottom20',20,-90],['Top20',20,90],
       ['Left20',20,180],['Right20',20,0],['Left35',35,-125],
       ['Bottom15',15,-90],['Right15',15,0],['Left15',15,180],['Top15',15,90]]

def declared_axes(k,vi,eye):
    m.require(k['views']==VIEWS and vi in AXES,'Unexpected view declaration')
    axes=AXES[vi]
    m.require(all(abs(eye[a])>.25 and np.sign(eye[a])==s for a,s in axes),'Declared axis/camera sign mismatch')
    return axes

def move_back_projection(g,dz,u,v):
    m.require(g.is_valid and np.isfinite(dz),'Invalid saved BACK projection/pose')
    q=g if dz==0 else translate(g,xoff=float(dz*u[2]),yoff=float(dz*v[2]))
    m.require(q.is_valid,'Numerically invalid translated BACK union: abort, no repair/omission')
    return q

def forward_coordinate(k,p,axis,sign):
    return float(k['sheet_center_xy'][axis]+p[axis]+sign*k['sheet_xy_mm'][axis]/2)

def union_chunked(items):
    # Callers supply at most16 geometries; larger retained state is forbidden.
    m.require(len(items)<=16,'Chunk exceeds16')
    q=shapely.union_all(items) if items else Polygon()
    m.require(q.is_valid,'Invalid positive union: abort, no repair')
    return q

def validate_inventory(rows,expected,axes,invoked):
    wanted=[(a,i) for a,s in axes for i in range(79)] if invoked else []
    m.require([(r['axis'],r['group_id']) for r in rows]==wanted,'Unknown/missing/duplicate local face/course')
    for r in rows:
        a=r['axis'];m.require(r['paired_MID_mm']==expected[r['group_id']]['MID_installed_mm']+r['back_dz_mm'],'MID did not move with BACK')
        source=expected[r['group_id']]
        m.require(all(r[x]==source[x] for x in ['positive_commands','command_id_range','command_IDs_sha256']) and r['source_ink']['descriptor']==source['geometry_descriptor'],'Local actual command/source binding')
        m.require(r['positive_depth_margin_mm']==1e-6,'Local fixed margin changed')
        m.require(r['disposition'] in ['EMPTY_LOCAL_POSITIVE_SUBSET','CONTRIBUTED_VALID_LOCAL_POSITIVE_PLANE','OMITTED_ENTIRE_NUMERICALLY_INVALID_FACE_COURSE'],'Unknown local disposition')
    return True

def validate_result(k,vi,r,producer,front,back,expected_rows):
    name,e,az=k['views'][vi];eye,u,v=camera(e,az);axes=declared_axes(k,vi,eye)
    m.require(r['schema']==SCHEMA and r['producer']==producer and r['pose_semantics']==POSE_SEMANTICS,'Wrong producer/pose semantics')
    m.require(r['view_index']==vi and r['view']==dict(name=name,eye=eye.tolist(),u=u.tolist(),v=v.tolist()),'Camera/view mismatch')
    m.require(len(r['cases'])==10 and len(r['controls'])==3,'Incomplete10nominal+3control Cartesian')
    tuples=[(1.16,p,0,None) for p in k['poses']]
    controls=[(.0001,[0,0,0],eps,'positive_floor_epsilon') for eps in k['epsilon_floor_controls_mm']]
    fixedfront=m.geom(front['view']['full_eligible_slab_projection'])
    for rows,wanted,old in [(r['cases'],tuples,front['cases'][:10]),(r['controls'][:-1],controls,front['controls'][:-1])]:
      for c,(th,p,eps,kind),baseline in zip(rows,wanted,old):
        m.require([c[x] for x in ['view','elevation','azimuth','thickness_mm','pose_dx_dy_dz_mm','epsilon_floor_mm','control']]==[name,e,az,th,p,eps,kind],'Wrong/duplicate finite tuple')
        m.require(c['back_dz_mm']==p[2] and c['front_dz_mm']==0,'BACK/FRONT movement mismatch')
        w,image,_=stock_white(np.asarray(k['sheet_center_xy'])+p[:2],k['sheet_xy_mm'],np.asarray(k['image_center_xy'])+p[:2],k['image_xy_mm'],k['floor_z_mm']+p[2]+eps,th,u,v)
        white=m.geom(c['white']);m.require(w.wkb==white.wkb==m.geom(baseline['white']).wkb,'Unchanged full WHITE identity failed')
        moved=move_back_projection(back,p[2],u,v);m.require(moved.wkb==m.geom(c['moved_pure_BACK_projection']).wkb,'Wrong pure BACK move')
        base=shapely.union_all([fixedfront,moved]);m.require(base.symmetric_difference(m.geom(c['paired_base_occluder'])).is_empty,'Mixed/stale FRONT/BACK base')
        invoked=bool(not white.difference(base).is_empty and axes)
        m.require(c['local_corrector_invoked']==invoked,'Wrong fixed correction eligibility')
        validate_inventory(c['local_course_rows'],expected_rows,axes,invoked)
        for row in c['local_course_rows']:
            a=row['axis'];s=next(sign for axis,sign in axes if axis==a)
            m.require(row['stock_box_forward_coordinate_mm']==forward_coordinate(k,p,a,s) and row['back_dz_mm']==p[2],'Wrong stock face/paired row pose')
        localocc=m.geom(c['local_forward_box_positive_projection']);parts=[];chunks=[]
        for row in c['local_course_rows']:
            if row['disposition']=='CONTRIBUTED_VALID_LOCAL_POSITIVE_PLANE':
                projection=m.geom(row['raw_projection']);m.require(projection.is_valid,'Invalid contributed local projection');parts.append(projection)
            elif row['disposition']=='OMITTED_ENTIRE_NUMERICALLY_INVALID_FACE_COURSE':
                original=m.geom(row['raw_original']);m.require(hashlib.sha256(original.wkb).hexdigest()==row['source_ink']['descriptor']['raw_sha256'],'Wrong raw omitted source');local.validate_omission(row,original,eye,u,v)
            if len(parts)==16:chunks.append(union_chunked(parts));parts.clear()
        if parts:chunks.append(union_chunked(parts));parts.clear()
        expected_local=shapely.union_all(chunks) if chunks else Polygon();m.require(expected_local.symmetric_difference(localocc).is_empty,'Wrong local course projection union');del expected_local,chunks
        occ=m.geom(c['paired_positive_occluder'])
        m.require(occ.symmetric_difference(shapely.union_all([base,localocc])).is_empty,'Wrong loaded positive union')
        missing=m.geom(c['uncovered']);m.require(missing.wkb==white.difference(occ).wkb,'Forged missing WHITE')
        m.require(type(c['nominal_white_coverage_complete'])is bool and c['nominal_white_coverage_complete']==bool(missing.is_empty),'Wrong coverage boolean')
        m.require(c['image_projected_mm2']==image.area and c['image_occluded_mm2']==image.intersection(occ).area and c['image_unoccluded_mm2']==image.difference(occ).area,'Wrong image areas')
    removed=r['controls'][-1];baseline=front['controls'][-1]
    m.require(removed==baseline and removed['control']=='enclosure_removed_expected_exposure' and removed['exposure_detected']==(not m.geom(removed['white']).is_empty),'Removed enclosure control changed')
    return True

def pure_back(c,job,k,vi,rows,front,bank,out):
    # Eligibility is measured on the pure FRONT, never inferred from a hybrid PASS.
    if all(m.geom(q['uncovered']).is_empty for q in front['cases'][:10]+front['controls'][:-1]):
        return Polygon(),dict(kind='NONE_FRONT_ONLY_SUFFICIENCY',eligibility='All10nominal+2epsilon pure FRONT differences EMPTY')
    src=m.read(job['pure_BACK']);eye,u,v=camera(*k['views'][vi][1:])
    if job['pure_BACK_kind']=='PARTITIONED_SAVED_MID':
        cohort=m.read(c['saved_MID_cohort']);m.checked(cohort['producer']);m.checked(cohort['run_contract']);m.checked(cohort['method_contract']);m.require(cohort['all2170_plane_rows_reconciled'] and cohort['case_rows']==300 and cohort['control_rows']==30 and cohort['view_reports'][vi]==job['pure_BACK'],'Saved MID cohort binding/inventory')
    else:m.checked(src['producer'])
    # These are previously qualified PURE BACK projections, never mixed unions.
    if job['pure_BACK_kind']=='COMMON_HEIGHT':
        m.require(src['schema']==common.SCHEMA and src['view_index']==vi and src['config']==c['config'] and src['bank']==c['front_bank'],'Wrong common HEIGHT source')
        m.require(src['view']==dict(name=k['views'][vi][0],eye=eye.tolist(),u=u.tolist(),v=v.tolist()),'Pure BACK camera mismatch')
        common.validate_course_inventory(src['courses'],range(79));m.require(src['strict_positive_margin_mm']==1e-6,'Different positivity margin')
        for a,b in zip(src['courses'],rows):
            m.require(all(a[x]==b[x] for x in ['group_id','MID_installed_mm','geometry_descriptor','command_id_range','command_IDs_sha256','common_bottom_installed_mm','common_top_installed_mm']),'Pure BACK actual partition/HEIGHT binding')
        g=m.geom(src['back_positive_common_HEIGHT_projection']);D=src['global_max_all_stock_camera_depth_mm']
        expected=shapely.union_all([m.geom(b) for b in src['chunks']]);m.require(expected.symmetric_difference(g).is_empty,'Pure BACK chunk union mismatch')
    elif job['pure_BACK_kind']=='BOTTOM20_MID':
        m.require(vi==1 and src['all79_courses_reconciled'] and src['all64916_commands_partitioned'],'Wrong pure MID scope')
        m.require([x['course'] for x in src['back_courses']]==list(range(79)),'Incomplete pure MID79')
        for a,b in zip(src['back_courses'],rows):
            m.require(a['installed_MID_mm']==b['MID_installed_mm'] and a['actual_command_ids']==b['command_id_range'] and a['source_raw_WKB_sha256']==b['geometry_descriptor']['raw_sha256'],'Pure MID actual binding')
        g=m.geom(src['back_projection']);D=src['global_max_tested_stock_camera_depth_mm']
    else:
        m.require(job['pure_BACK_kind']=='PARTITIONED_SAVED_MID' and src['view_index']==vi,'Wrong partitioned MID source')
        m.require(src['view']==dict(name=k['views'][vi][0],eye=eye.tolist(),u=u.tolist(),v=v.tolist()),'Saved MID camera mismatch')
        m.require(len(src['planes'])==217 and len({(x['part'],x['group_id']) for x in src['planes']})==217,'Incomplete217plane source')
        old=[x for x in src['planes'] if x['part']=='back_Q32'];m.require([x['group_id'] for x in old]==list(range(79)),'Incomplete BACK partition')
        D=src['global_max_stock_camera_depth_mm'];m.require(src['strict_positive_depth_margin_mm']==1e-6,'Saved MID margin changed');chunk=[];chunks=[];inventory=[]
        with open(bank['path'],'rb') as stream:
          for previous,row in zip(old,rows):
            m.require(all(previous[x]==row[x] for x in ['group_id','MID_installed_mm','positive_commands','command_id_range','command_IDs_sha256']),'Saved MID actual partition binding')
            d=row['geometry_descriptor'];m.require(previous['source_ink']==dict(bank=bank,descriptor=d),'Saved MID bank source changed');stream.seek(d['offset']);raw=gzip.decompress(stream.read(d['length']));m.require(hashlib.sha256(raw).hexdigest()==d['raw_sha256'],'Saved pure MID raw hash');ink=shapely.from_wkb(raw);del raw;m.require(ink.is_valid,'Invalid original saved MID ink');selected,minimum=m.select(ink,eye,row['MID_installed_mm'],D,1e-6)
            m.require(hashlib.sha256(selected.wkb).hexdigest()==previous['selected_raw_WKB_sha256'],'Selected saved MID bytes changed');record=dict(group_id=row['group_id'],prior_plane=previous,disposition=previous['disposition'])
            if selected.is_empty:m.require(previous['disposition']=='EMPTY_POSITIVE_DEPTH_SUBSET','Saved empty disposition changed')
            else:
                projected=local.project_plane(selected,row['MID_installed_mm'],u,v);m.require(hashlib.sha256(projected.wkb).hexdigest()==previous['projected_raw_WKB_sha256'],'Qualified saved affine bytes changed')
                if not selected.is_valid or not projected.is_valid:
                    m.require(previous['disposition']=='OMITTED_ENTIRE_NUMERICALLY_INVALID_PLANE','Unrecorded invalid saved MID');record.update(raw_original=m.save(out,'BACK-%02d-INVALID-ORIGINAL'%row['group_id'],ink),raw_selected=m.save(out,'BACK-%02d-INVALID-SELECTED'%row['group_id'],selected),raw_projected=m.save(out,'BACK-%02d-INVALID-PROJECTED'%row['group_id'],projected));m.require(m.geom(previous['invalid_original']).wkb==ink.wkb and m.geom(previous['invalid_selected']).wkb==selected.wkb and m.geom(previous['invalid_projected']).wkb==projected.wkb,'Saved invalid witness mismatch')
                else:
                    m.require(previous['disposition']=='CONTRIBUTED_VALID_POSITIVE_DEPTH_PLANE','Valid saved plane omission forbidden');record['positive_projection']=m.save(out,'BACK-%02d-PARTITIONED-SAVED-MID'%row['group_id'],projected);chunk.append(projected)
                del projected
            inventory.append(record)
            if len(chunk)==16:chunks.append(m.save(out,'BACK-MID-CHUNK-%02d'%len(chunks),union_chunked(chunk)));chunk.clear()
            m.atom(out/'PURE-BACK-PARTITION-PREFIX.json',dict(source=job['pure_BACK'],rows=inventory,chunks=chunks));del ink,selected
        if chunk:chunks.append(m.save(out,'BACK-MID-CHUNK-%02d'%len(chunks),union_chunked(chunk)));chunk.clear()
        g=shapely.union_all([m.geom(b) for b in chunks]);m.require(g.is_valid,'Invalid pure BACK MID union');m.save(out,'ALL79-PARTITIONED-SAVED-BACK-MIDS',g)
    points=[]
    for p in k['poses']:points.extend(m.stock_vertices(k,[p[0],p[1],0],1.16))
    for eps in k['epsilon_floor_controls_mm']:points.extend(m.stock_vertices(k,[0,0,0],.0001,eps))
    m.require(D>=max(float(np.dot(q,eye)) for q in points),'Original pure BACK proof lacks a pZ0 XY/control stock case')
    m.require(g.is_valid,'Invalid pure BACK source')
    return g,dict(kind=job['pure_BACK_kind'],source=job['pure_BACK'],original_global_D_mm=D,translation_proof='BACK and corresponding stock both translated pZ; depth order and ray correspondence invariant. FRONT remains fixed.')

def run(contract_path,vi):
    start=time.monotonic();c=json.loads(contract_path.read_text());m.require(m.binding(__file__)==c['producer'],'Producer changed');[m.checked(x) for x in c['dependencies']];method=m.read(c['method_contract']);m.require(method['pose_semantics']==POSE_SEMANTICS,'Method movement changed');m.require(all(c[x]==method['bindings'][x] for x in ['config','front_bank','front_affine_map','back_packet','back_assay','back_package','saved_MID_cohort']),'Method/run input binding mismatch');m.require([{q:v for q,v in job.items() if q!='output'} for job in c['views']]==method['views'],'Method/run fixed view inputs changed');k=m.read(c['config']);m.require(k['views']==VIEWS and k['thickness_probes_mm'][0]==1.16 and len(k['poses'])==10,'Frozen finite config changed')
    m.checked(c['front_bank']);m.checked(c['front_affine_map']);job=c['views'][vi];m.require(job['view_index']==vi,'Wrong job index');front=m.read(job['FRONT_only']);m.require(front['config']==c['config'] and front['bank']==c['front_bank'] and front['affine_map']==c['front_affine_map'],'FRONT saved source bindings');m.checked(front['producer']);validation.validate_case_reports(k,c['config'],c['front_bank'],[front],front['producer']);m.require(front['group_reconciliation']==job['FRONT_group_reconciliation'],'FRONT whole138 reconciliation changed')
    packet=m.read(c['back_packet']);assay=m.read(c['back_assay']);rows,bank,back_validation=common.back_courses(packet,assay,c['back_package']);del packet,assay;gc.collect();out=Path(job['output']);m.require(not out.exists(),'Preserve previous complete/partial output');out.mkdir();back,back_proof=pure_back(c,job,k,vi,rows,front,bank,out);fixedfront=m.geom(front['view']['full_eligible_slab_projection']);name,e,az=k['views'][vi];eye,u,v=camera(e,az);axes=declared_axes(k,vi,eye);moved_cache={}
    for dz in sorted(set(p[2] for p in k['poses'])):moved_cache[dz]=m.save(out,'PURE-BACK-MOVED-%s'%str(dz),move_back_projection(back,dz,u,v))
    r=dict(schema=SCHEMA,producer=m.binding(__file__),contract=m.binding(contract_path),method_contract=c['method_contract'],config=c['config'],view_index=vi,view=dict(name=name,eye=eye.tolist(),u=u.tolist(),v=v.tolist()),pose_semantics=POSE_SEMANTICS,FRONT_only_source=job['FRONT_only'],FRONT_group_reconciliation=job['FRONT_group_reconciliation'],pure_BACK_proof=back_proof,actual_BACK_inventory=back_validation,actual79_BACK_courses=rows,declared_forward_axes=axes,cases=[],controls=[],print_authorized=False,publication_authorized=False);m.atom(out/'PREFIX.json',r)
    with open(bank['path'],'rb') as stream:
      def case(th,p,eps,kind,i,baseline):
        caseout=out/(('control' if kind else 'case')+'-%02d'%i);caseout.mkdir();white=m.geom(baseline['white']);expected,image,_=stock_white(np.asarray(k['sheet_center_xy'])+p[:2],k['sheet_xy_mm'],np.asarray(k['image_center_xy'])+p[:2],k['image_xy_mm'],k['floor_z_mm']+p[2]+eps,th,u,v);m.require(expected.wkb==white.wkb,'Baseline WHITE changed');moved=m.geom(moved_cache[p[2]]);base=shapely.union_all([fixedfront,moved]);m.require(base.is_valid,'Invalid paired base');before=white.difference(base);invoked=bool(not before.is_empty and axes);q=dict(view=name,elevation=e,azimuth=az,thickness_mm=th,pose_dx_dy_dz_mm=p,epsilon_floor_mm=eps,control=kind,front_dz_mm=0,back_dz_mm=p[2],white=baseline['white'],moved_pure_BACK_projection=moved_cache[p[2]],paired_base_occluder=m.save(caseout,'PAIRED-BASE',base),paired_base_uncovered=m.save(caseout,'PAIRED-BASE-UNCOVERED',before),local_corrector_invoked=invoked,local_course_rows=[],chunks=[]);chunk=[];m.atom(caseout/'PREFIX.json',q)
        if invoked:
          for axis,sign in axes:
            coordinate=forward_coordinate(k,p,axis,sign)
            for row in rows:
                d=row['geometry_descriptor'];stream.seek(d['offset']);raw=gzip.decompress(stream.read(d['length']));m.require(hashlib.sha256(raw).hexdigest()==d['raw_sha256'],'Saved Q32 ink hash');ink=shapely.from_wkb(raw);del raw;z=row['MID_installed_mm']+p[2];pr=local.positive_face_projection(ink,z,axis,coordinate,eye,u,v);rec=dict(group_id=row['group_id'],axis=axis,stock_box_forward_coordinate_mm=coordinate,positive_depth_margin_mm=1e-6,back_dz_mm=p[2],paired_MID_mm=z,positive_commands=row['positive_commands'],command_id_range=row['command_id_range'],command_IDs_sha256=row['command_IDs_sha256'],source_ink=dict(bank=bank,descriptor=d),disposition=pr['disposition'],minimum_actual_local_depth_margin_mm=pr['minimum_actual_local_depth_margin_mm'])
                stem='AXIS-%d-COURSE-%02d-'%(axis,row['group_id'])
                if pr['disposition']=='CONTRIBUTED_VALID_LOCAL_POSITIVE_PLANE':rec['raw_projection']=m.save(caseout,stem+'POSITIVE',pr['projected']);chunk.append(pr['projected'])
                elif pr['disposition']=='OMITTED_ENTIRE_NUMERICALLY_INVALID_FACE_COURSE':
                    rec.update(MID_installed_mm=z,stock_face_coordinate_mm=coordinate,raw_original=m.save(caseout,stem+'INVALID-ORIGINAL',ink),raw_selected=m.save(caseout,stem+'INVALID-SELECTED',pr['selected']),raw_projected=m.save(caseout,stem+'INVALID-PROJECTED',pr['projected']),validity_reason=pr['validity_reason']);local.validate_omission(rec,ink,eye,u,v)
                q['local_course_rows'].append(rec)
                if len(chunk)==16:q['chunks'].append(m.save(caseout,'LOCAL-CHUNK-%02d'%len(q['chunks']),union_chunked(chunk)));chunk.clear()
                m.atom(caseout/'PREFIX.json',q);del ink,pr
        if chunk:q['chunks'].append(m.save(caseout,'LOCAL-CHUNK-%02d'%len(q['chunks']),union_chunked(chunk)));chunk.clear()
        validate_inventory(q['local_course_rows'],rows,axes,invoked);localocc=shapely.union_all([m.geom(b) for b in q['chunks']]) if q['chunks'] else Polygon();occ=shapely.union_all([base,localocc]);m.require(occ.is_valid,'Invalid paired positive union');missing=white.difference(occ);q.update(local_forward_box_positive_projection=m.save(caseout,'LOCAL-POSITIVE-PLANES',localocc),paired_positive_occluder=m.save(caseout,'PAIRED-POSITIVE-OCCLUDER',occ),uncovered=m.save(caseout,'FULL-WHITE-UNCOVERED',missing),nominal_white_coverage_complete=bool(missing.is_empty),image_projected_mm2=float(image.area),image_occluded_mm2=float(image.intersection(occ).area),image_unoccluded_mm2=float(image.difference(occ).area));m.atom(caseout/'REPORT.json',q);print(json.dumps(dict(view=vi,case=i,control=kind,base_empty=before.is_empty,local_invoked=invoked,empty=missing.is_empty,uncovered_mm2=missing.area,elapsed=time.monotonic()-start)),flush=True);return q
      for i,p in enumerate(k['poses']):r['cases'].append(case(1.16,p,0,None,i,front['cases'][i]));m.atom(out/'PREFIX.json',r);gc.collect()
      for i,eps in enumerate(k['epsilon_floor_controls_mm']):r['controls'].append(case(.0001,[0,0,0],eps,'positive_floor_epsilon',i,front['controls'][i]));m.atom(out/'PREFIX.json',r);gc.collect()
    r['controls'].append(front['controls'][-1]);r.update(nominal_empty=sum(x['nominal_white_coverage_complete'] for x in r['cases']),local_course_rows=sum(len(x['local_course_rows']) for x in r['cases']+r['controls'][:-1]),resource=dict(seconds=time.monotonic()-start,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss));r['decision']='FINITE_PAIRED_NOMINAL_POSITIVE_SUBSET_SUFFICIENT' if r['nominal_empty']==10 else 'INCOMPLETE_POSITIVE_SUBSET_NOT_PAIR_FAILURE';m.atom(out/'REPORT.json',r);validate_result(k,vi,json.loads((out/'REPORT.json').read_text()),c['producer'],front,back,rows);print(json.dumps(dict(report=m.binding(out/'REPORT.json'),decision=r['decision'],resource=r['resource'])),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract',type=Path,required=True);p.add_argument('--view-index',type=int,choices=range(10),required=True);a=p.parse_args();run(a.contract.resolve(),a.view_index)
