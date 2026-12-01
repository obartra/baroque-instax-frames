#!/usr/bin/env python3
"""Qualified common-HEIGHT back positive prisms; no source/native regeneration.

Only true actual course HEIGHT intersections are swept. Direct qualified
project_plane + directed_sweep, never project_slab with a fabricated ceiling.
"""
from pathlib import Path
import argparse,collections,gc,gzip,hashlib,itertools,json,time,resource
import numpy as np
import shapely
import frame_native_combined_positive_mid_subset_v1 as mid
import frame_native_slab_mid_hybrid_mask_v1 as hybrid
import frame_native_full_slab_subset_validation_v1 as slab_validation
from frame_native_full_slab_film_mask import directed_sweep
from frame_native_oblique_film_mask import camera,project_plane,stock_white

SCHEMA='COMMON_HEIGHT_BACK_POSITIVE_PRISM_UNION_V1'

def common_interval(actual_tops,actual_heights,installed_z_translation,old_mid):
    native_tops=np.asarray(actual_tops,float);tops=native_tops+installed_z_translation;heights=np.asarray(actual_heights,float)
    mid.require(tops.ndim==heights.ndim==1 and tops.shape==heights.shape and len(tops)>0,'Complete actual command intervals required')
    mid.require(np.isfinite(tops).all() and np.isfinite(heights).all() and np.all(heights>0),'Invalid actual HEIGHT')
    bottom=float(np.max(native_tops-heights+installed_z_translation));top=float(np.min(tops));mid.require(bottom<old_mid<top,'Empty common interval or old MID outside actual profiles');return bottom,top

def stock_depth_bound(k,eye):
    mid.require(np.asarray(eye).shape==(3,) and np.isfinite(eye).all() and eye[2]>0,'Positive finite camera eyeZ required')
    vertices=[]
    for th,p in itertools.product(k['thickness_probes_mm'],k['poses']):vertices.extend(mid.stock_vertices(k,p,th))
    for eps in k['epsilon_floor_controls_mm']:vertices.extend(mid.stock_vertices(k,[0,0,0],.0001,eps))
    mid.require(len(k['poses'])==10 and k['thickness_probes_mm']==[1.16,.8,.0001] and k['epsilon_floor_controls_mm']==[.001,.01],'Changed stock case contract')
    return max(float(np.dot(p,eye)) for p in vertices),len(vertices)

def project_positive_prism(ink,bottom,top,eye,u,v,D,margin=1e-6):
    mid.require(ink.is_valid and bottom<top and np.isfinite([bottom,top,D,margin]).all() and margin>0,'Invalid original ink/interval/depth')
    mid.require(eye[2]>0,'Whole prism monotone eye-depth requires positive eyeZ')
    selected,minimum=mid.select(ink,eye,bottom,D,margin)
    result=dict(selected=selected,affine=None,swept=None,minimum_eye_depth_margin_mm=minimum,disposition='EMPTY_POSITIVE_DEPTH_SUBSET')
    if selected.is_empty:return result
    affine=project_plane(selected,bottom,u,v);result['affine']=affine
    if not selected.is_valid or not affine.is_valid:
        result.update(disposition='OMITTED_ENTIRE_NUMERICALLY_INVALID_COURSE',reason=str(shapely.is_valid_reason(affine)),sweep_not_attempted='Qualified directed_sweep rejects invalid affine input; no fabricated swept geometry');return result
    swept=directed_sweep(affine,[(top-bottom)*u[2],(top-bottom)*v[2]]);result['swept']=swept
    if not swept.is_valid:result.update(disposition='OMITTED_ENTIRE_NUMERICALLY_INVALID_COURSE',reason=str(shapely.is_valid_reason(swept)))
    else:result['disposition']='CONTRIBUTED_VALID_COMMON_HEIGHT_POSITIVE_PRISM'
    return result

def validate_course_inventory(rows,expected_ids):
    ids=[r['group_id'] for r in rows];mid.require(ids==list(expected_ids),'Unknown/missing/duplicate common-HEIGHT course');mid.require(all(r['disposition'] in ['EMPTY_POSITIVE_DEPTH_SUBSET','CONTRIBUTED_VALID_COMMON_HEIGHT_POSITIVE_PRISM','OMITTED_ENTIRE_NUMERICALLY_INVALID_COURSE'] for r in rows),'Unknown course disposition');return True

def validate_numerical_omission(record,original,eye,u,v,D):
    mid.require(record['disposition']=='OMITTED_ENTIRE_NUMERICALLY_INVALID_COURSE','Not a numerical omission')
    saved_original=mid.geom(record['raw_original']);saved_selected=mid.geom(record['raw_selected']);saved_affine=mid.geom(record['raw_affine']);mid.require(saved_original.wkb==original.wkb,'Omission original changed')
    expected,_=mid.select(original,eye,record['common_bottom_installed_mm'],D,1e-6);mid.require(expected.wkb==saved_selected.wkb and not expected.is_empty,'Omission selected ink changed/empty')
    actual_affine=project_plane(expected,record['common_bottom_installed_mm'],u,v);mid.require(actual_affine.wkb==saved_affine.wkb,'Omission affine witness differs from actual selected ink')
    if not actual_affine.is_valid:
        mid.require(record['raw_swept'] is None,'Invalid affine cannot claim qualified sweep output');return True
    actual_swept=directed_sweep(actual_affine,[(record['common_top_installed_mm']-record['common_bottom_installed_mm'])*u[2],(record['common_top_installed_mm']-record['common_bottom_installed_mm'])*v[2]])
    mid.require(record['raw_swept'] is not None and not actual_swept.is_valid and mid.geom(record['raw_swept']).wkb==actual_swept.wkb,'Valid/unknown course omission forbidden');return True

def validate_case_rows(k,config_binding,bank_binding,report,producer):
    view={**report['view'],'full_eligible_slab_projection':report['positive_prism_union_occluder']}
    return slab_validation.validate_case_reports(k,config_binding,bank_binding,[{**report,'view':view}],producer)

def back_courses(packet,assay,package_binding):
    rows,bank,validation=mid.validate_back(packet,assay,package_binding)
    with np.load(packet['paths']['path'],allow_pickle=False) as a:z=a['z'];height=a['height']
    seen=np.zeros(len(z),bool)
    for row in rows:
        ids=np.flatnonzero(z==row['TOP_native_mm']);mid.require(row['command_id_range']==[int(ids[0]),int(ids[-1])] and not seen[ids].any(),'Back course partition changed');seen[ids]=True;bottom,top=common_interval(z[ids],height[ids],-3.6,row['MID_installed_mm']);row.update(common_bottom_installed_mm=bottom,common_top_installed_mm=top,common_actual_HEIGHT_mm=top-bottom,actual_bottom_range_mm=[float(np.min(z[ids]-height[ids]-3.6)),float(np.max(z[ids]-height[ids]-3.6))],actual_top_range_mm=[float(np.min(z[ids]-3.6)),float(np.max(z[ids]-3.6))])
    mid.require(seen.all() and len(rows)==79,'Incomplete all79 actual HEIGHT cohort');del z,height,seen,ids;gc.collect();return rows,bank,validation

def run(contract_path):
    t=time.monotonic();c=json.loads(contract_path.read_text());mid.require(mid.binding(__file__)==c['producer'],'Common-HEIGHT producer binding');[mid.checked(d) for d in c['dependencies']];scope=mid.read(c['scope_contract']);mid.read(scope['method_contract']);mid.read(scope['actual_completed_composite']);indices=scope['fixed_residual_view_indices'];mid.require(indices==[2,3,5,8,9],'Changed reviewed residual scope');out=Path(c['output']);mid.require(not out.exists(),'Preserve earlier trial');out.mkdir()
    old_contract_path=mid.checked(c['existing_hybrid_contract']);old,cohort,k,j,lookup,omitted=hybrid.context(old_contract_path);packet=mid.read(c['back_packet']);assay=mid.read(c['back_assay']);courses,bank,back_validation=back_courses(packet,assay,c['back_package']);del packet,assay;gc.collect()
    result=dict(schema=SCHEMA,producer=mid.binding(__file__),contract=mid.binding(contract_path),scope_contract=c['scope_contract'],true_actual_back_common_HEIGHT_inventory=courses,back_validation=back_validation,view_reports=[],method='Existing proven-positive hybrid occluder UNION newly qualified positive common-HEIGHT back prisms; Q12front/Q32back explicit; no fabricated stock ceiling',print_authorized=False);mid.atom(out/'PREFIX.json',result)
    with open(bank['path'],'rb') as stream:
      for vi in indices:
        job=c['views'][indices.index(vi)];mid.require(job['view_index']==vi,'Fixed view order');base_path=mid.checked(job['existing_hybrid_report']);front_path=Path(old['jobs'][vi-2]['front_report']);hybrid.validate_pair(old,cohort,k,j,lookup,omitted,vi,front_path);base=hybrid.validate_hybrid(base_path,k,old,old_contract_path,cohort,vi);base_occ=mid.geom(base['hybrid_positive_occluder']);name,e,az=k['views'][vi];eye,u,v=camera(e,az);D,stock_vertex_count=stock_depth_bound(k,eye);viewout=out/('view-%02d'%vi);viewout.mkdir();vr=dict(schema=SCHEMA,producer=mid.binding(__file__),contract=mid.binding(contract_path),config=old['config'],bank=old['bank'],view_index=vi,view=base['view'],existing_positive_hybrid=job['existing_hybrid_report'],global_max_all_stock_camera_depth_mm=D,stock_prism_vertex_evaluations=stock_vertex_count,strict_positive_margin_mm=1e-6,courses=[],chunks=[],print_authorized=False);chunk=[]
        for row in courses:
            descriptor=row['geometry_descriptor'];stream.seek(descriptor['offset']);raw=gzip.decompress(stream.read(descriptor['length']));mid.require(hashlib.sha256(raw).hexdigest()==descriptor['raw_sha256'],'Saved Q32 ink descriptor hash');ink=shapely.from_wkb(raw);del raw;projection=project_positive_prism(ink,row['common_bottom_installed_mm'],row['common_top_installed_mm'],eye,u,v,D);pr=dict(**row,disposition=projection['disposition'],minimum_selected_eye_depth_margin_mm=projection['minimum_eye_depth_margin_mm'])
            if pr['disposition']=='CONTRIBUTED_VALID_COMMON_HEIGHT_POSITIVE_PRISM':
                pr['positive_projection']=mid.save(viewout,'COURSE-%02d-POSITIVE-PRISM'%row['group_id'],projection['swept']);chunk.append(projection['swept'])
            elif pr['disposition']=='OMITTED_ENTIRE_NUMERICALLY_INVALID_COURSE':
                stem='COURSE-%02d-INVALID-'%row['group_id'];pr['raw_original']=mid.save(viewout,stem+'ORIGINAL',ink);pr['raw_selected']=mid.save(viewout,stem+'SELECTED',projection['selected']);pr['raw_affine']=mid.save(viewout,stem+'AFFINE',projection['affine']);pr['raw_swept']=None if projection['swept'] is None else mid.save(viewout,stem+'SWEPT',projection['swept']);pr['reason']=projection['reason'];pr['sweep_not_attempted']=projection.get('sweep_not_attempted');validate_numerical_omission(pr,ink,eye,u,v,D)
            vr['courses'].append(pr)
            if len(chunk)==16:
                union=shapely.union_all(chunk);mid.require(union.is_valid,'Invalid chunk union');vr['chunks'].append(mid.save(viewout,'CHUNK-%02d'%len(vr['chunks']),union));chunk.clear();del union
            mid.atom(viewout/'PREFIX.json',vr);del projection,ink
        validate_course_inventory(vr['courses'],range(79))
        if chunk:
            union=shapely.union_all(chunk);mid.require(union.is_valid,'Invalid final chunk union');vr['chunks'].append(mid.save(viewout,'CHUNK-%02d'%len(vr['chunks']),union));chunk.clear();del union
        back_occ=shapely.union_all([mid.geom(b) for b in vr['chunks']]);occ=shapely.union_all([base_occ,back_occ]);mid.require(occ.is_valid,'Invalid positive union');vr['back_positive_common_HEIGHT_projection']=mid.save(viewout,'ALL79-POSITIVE-BACK-PRISMS',back_occ);vr['positive_prism_union_occluder']=mid.save(viewout,'EXISTING-HYBRID-PLUS-BACK-COMMON-HEIGHT-PRISMS',occ);mid.atom(viewout/'PREFIX.json',vr)
        _,cases,controls=hybrid.slab.evaluate_cases(k,vi,viewout,occ)
        for a,b in zip(cases+controls[:-1],base['cases']+base['controls'][:-1]):
            for key in ['view','elevation','azimuth','thickness_mm','pose_dx_dy_dz_mm','epsilon_floor_mm','control']:mid.require(a[key]==b[key],'Common HEIGHT baseline tuple changed')
            mid.require(mid.geom(a['white']).wkb==mid.geom(b['white']).wkb,'Common HEIGHT baseline WHITE changed')
        vr.update(cases=cases,controls=controls,thickness_summary=[dict(thickness_mm=th,empty=sum(x['nominal_white_coverage_complete'] for x in cases if x['thickness_mm']==th),cases=10) for th in k['thickness_probes_mm']]);vr['decision']='FINITE_NOMINAL_POSITIVE_COMMON_HEIGHT_SUBSET_SUFFICIENT' if all(x['nominal_white_coverage_complete'] for x in cases[:10]) else 'INCOMPLETE_POSITIVE_COMMON_HEIGHT_SUBSET_NOT_PAIR_FAILURE';mid.atom(viewout/'REPORT.json',vr)
        saved=json.loads((viewout/'REPORT.json').read_text());validate_case_rows(k,old['config'],old['bank'],saved,c['producer']);expected_union=shapely.union_all([mid.geom(base['hybrid_positive_occluder']),mid.geom(saved['back_positive_common_HEIGHT_projection'])]);mid.require(mid.geom(saved['positive_prism_union_occluder']).symmetric_difference(expected_union).is_empty,'Final union mismatch');result['view_reports'].append(mid.binding(viewout/'REPORT.json'));mid.atom(out/'PREFIX.json',result);print(json.dumps(dict(view=vi,name=name,summary=vr['thickness_summary'],dispositions=dict(collections.Counter(x['disposition'] for x in vr['courses'])),elapsed=time.monotonic()-t)),flush=True);del vr,saved,base,base_occ,back_occ,occ;gc.collect()
    reports=[mid.read(b) for b in result['view_reports']];result.update(all395_course_rows_reconciled=sum(len(r['courses']) for r in reports)==395,case_count=sum(len(r['cases']) for r in reports),control_count=sum(len(r['controls']) for r in reports),nominal_empty=sum(x['nominal_white_coverage_complete'] for r in reports for x in r['cases'][:10]),resource=dict(seconds=time.monotonic()-t,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss));result['decision']='FINITE_ALL50_RESIDUAL_NOMINAL_SUBSET_SUFFICIENT' if result['nominal_empty']==50 else 'INCOMPLETE_POSITIVE_SUBSET_NOT_PAIR_FAILURE';mid.atom(out/'REPORT.json',result);print(json.dumps(dict(report=mid.binding(out/'REPORT.json'),decision=result['decision'],resource=result['resource'])),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract',required=True,type=Path);a=p.parse_args();run(a.contract.resolve())
