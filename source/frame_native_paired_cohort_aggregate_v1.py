"""Saved-only full WHITE semantic readback for declared paired pose cohorts."""
from pathlib import Path
import argparse,json,time,resource,gc
import numpy as np
import shapely
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_paired_pose_positive_mask_v1 as qualified
from frame_native_oblique_film_mask import camera,stock_white

def run(root,out):
    m.require(not out.exists(),'Preserve earlier aggregate');out.mkdir();T=time.monotonic()
    execute=m.read(m.binding(root/'EXECUTION.json'));K=m.read(m.binding(root/'FROZEN-EXECUTABLE-CONTRACT.json'));subject=m.read(K['subject_contract']);k=m.read(K['config']);pre=m.read(K['implementation_preflight'])
    m.require(execute['status']=='COMPLETE_ALL10_VIEWS18POSES_REQUIRES_SEPARATE_AGGREGATE'and len(execute['paired_reports'])==len(k['views'])and len(execute['rows'])==2+3*len(k['views']),'Incomplete fixed sequence')
    cohorts=k['pose_cohorts'];nposes=len(k['poses']);cases=[];controls=[];views=[];allseen=set()
    for vi,binding in enumerate(execute['paired_reports']):
        r=m.read(binding);name,e,a=k['views'][vi];eye,u,v=camera(e,a)
        m.require(r['view_index']==vi and r['view']==dict(name=name,eye=eye.tolist(),u=u.tolist(),v=v.tolist()),'Camera/index changed')
        m.require(r['pose_semantics']==qualified.POSE_SEMANTICS and r['schema']==qualified.SCHEMA and len(r['cases'])==nposes and len(r['controls'])==3,'Method/count scope changed')
        m.require(r['producer']==m.binding(qualified.__file__)and r['execution_entry']==m.binding(Path(__file__).with_name('frame_native_paired_subject_entry_v1.py')),'Producer changed')
        proof=r['current_subject_validation_adapter'];m.require(proof['AST_changes']==pre['generic_adapter_proof']['AST_changes']and proof['adapter']==m.binding(Path(__file__).with_name('frame_native_paired_subject_adapter_v1.py')),'Subject/cohort AST proof changed')
        c=m.read(r['contract']);[m.checked(b)for b in c['dependencies']];m.read(c['method_contract']);m.require(r['config']==K['config']==c['config']and c['subject_contract']==K['subject_contract'],'Current config/subject changed')
        m.require(r['actual_BACK_inventory']['positive_commands']==subject['back_commands']and r['actual_BACK_inventory']['groups']==subject['back_courses'],'Incomplete current BACK inventory')
        front=m.read(r['FRONT_only_source']);m.require(front['bank']==c['front_bank']and front['affine_map']==c['front_affine_map'],'Current bank/map changed');m.require(r['FRONT_group_reconciliation']==front['group_reconciliation']and r['FRONT_group_reconciliation']['all_group_ids']==list(range(subject['front_groups'])),'Incomplete FRONT inventory')
        per=[];eps=[]
        for index,q in enumerate(r['cases']+r['controls'][:-1]):
            control=index>=nposes;pi=index if not control else None;p=[0,0,0]if control else k['poses'][pi];epsilon=k['epsilon_floor_controls_mm'][index-nposes]if control else 0;th=.0001 if control else 1.16;kind='positive_floor_epsilon'if control else None
            m.require([q[x]for x in ['view','elevation','azimuth','thickness_mm','pose_dx_dy_dz_mm','epsilon_floor_mm','control']]==[name,e,a,th,p,epsilon,kind],'Wrong finite tuple')
            m.require(q['back_dz_mm']==p[2]and q['front_dz_mm']==0,'Wrong paired pose')
            white=m.geom(q['white']);occ=m.geom(q['paired_positive_occluder']);missing=m.geom(q['uncovered']);w,image,_=stock_white(np.asarray(k['sheet_center_xy'])+p[:2],k['sheet_xy_mm'],np.asarray(k['image_center_xy'])+p[:2],k['image_xy_mm'],k['floor_z_mm']+p[2]+epsilon,th,u,v)
            m.require(w.wkb==white.wkb,'Full physical WHITE changed');m.require(missing.wkb==white.difference(occ).wkb,'Loaded full difference changed');m.require(type(q['nominal_white_coverage_complete'])is bool and q['nominal_white_coverage_complete']==missing.is_empty,'Stale coverage flag');m.require(q['image_projected_mm2']==image.area and q['image_occluded_mm2']==image.intersection(occ).area and q['image_unoccluded_mm2']==image.difference(occ).area,'Stale image area')
            if control:controls.append(dict(view_index=vi,control_index=index-nposes,report=binding,case=q));eps.append(bool(missing.is_empty))
            else:
                tags=[tag for tag,cohort in cohorts.items()if pi in cohort['pose_indices']];m.require(len(tags)==1,'Wrong cohort membership');m.require((vi,pi)not in allseen,'Duplicate tuple');allseen.add((vi,pi));cases.append(dict(view_index=vi,pose_index=pi,cohort=tags[0],report=binding,case=q));per.append(bool(missing.is_empty))
            del white,occ,missing,w,image;gc.collect()
        removed=r['controls'][-1];m.require(removed==front['controls'][-1]and removed['control']=='enclosure_removed_expected_exposure'and removed['exposure_detected']==(not m.geom(removed['white']).is_empty),'Removed enclosure control changed');controls.append(dict(view_index=vi,control_index=2,report=binding,case=removed));m.require(r['nominal_empty']==sum(per),'Summary changed')
        views.append(dict(view_index=vi,name=name,all_cases=nposes,all_positive_empty=sum(per),cohorts={tag:dict(cases=len(cohort['pose_indices']),positive_empty=sum(r['cases'][i]['nominal_white_coverage_complete']for i in cohort['pose_indices']))for tag,cohort in cohorts.items()},epsilon_control_coverage=eps,removed_enclosure_exposure=removed['exposure_detected'],FRONT_group_reconciliation=r['FRONT_group_reconciliation'],raw_paired_report=binding));m.atom(out/'PREFIX.json',dict(views=views,cases_reconciled=len(cases),controls_reconciled=len(controls)));del r,c,front;gc.collect()
    m.require(len(cases)==len(k['views'])*nposes and len(controls)==3*len(k['views']),'Incomplete final inventory')
    summaries={tag:dict(expected_cases=cohort['cases'],cases=sum(q['cohort']==tag for q in cases),positive_empty=sum(q['cohort']==tag and q['case']['nominal_white_coverage_complete']for q in cases),nonempty_residuals=[dict(view_index=q['view_index'],pose_index=q['pose_index'],area_mm2=q['case']['uncovered']['area_mm2'],raw=q['case']['uncovered'])for q in cases if q['cohort']==tag and not q['case']['nominal_white_coverage_complete']])for tag,cohort in cohorts.items()}
    m.require(all(s['expected_cases']==s['cases']for s in summaries.values()),'Cohort inventory differs')
    result=dict(status='COMPLETE_FINITE_PAIRED_POSITIVE_SUBSET_SUFFICIENCY'if all(q['case']['nominal_white_coverage_complete']for q in cases)else'INCOMPLETE_POSITIVE_SUBSET_NOT_FULL_PAIR_FAILURE',schema='DECLARED_CURRENT_PAIRED_NATIVE_COHORT_SEMANTIC_READBACK_V1',producer=m.binding(__file__),execution=m.binding(root/'EXECUTION.json'),executable_contract=m.binding(root/'FROZEN-EXECUTABLE-CONTRACT.json'),config=K['config'],current_subject_contract=K['subject_contract'],views=views,all_current_cases=cases,all_current_controls=controls,cohort_summaries=summaries,controls_summary=dict(removed_enclosure_exposed=sum(q['case'].get('exposure_detected',False)for q in controls),epsilon_positive_empty=sum(q['case'].get('nominal_white_coverage_complete',False)for q in controls),epsilon_controls=2*len(k['views'])),scope=['Nominal100 and conservative carrier-relief extra80 remain separate. No old mask/source approval inherited.','Loaded fullWHITE, exact difference, boolean, image areas, every tuple/control and currentsubject AST proof rechecked. No area cutoff.','Q12 FRONT fullslab positive subsets and Q32 BACK actual commonHEIGHT/localMID positive subsets. All invalid witnesses remain raw.','Nonempty positive-subset differences are INCOMPLETE; finite actual-current ownership/counterexamples needed before claiming exposed film. No automatic patch.','No physical opacity/bead/spring/fit calibration, continuous/all-angle or print/publication approval.'],resource=dict(seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),print_authorized=False,publication_authorized=False)
    m.atom(out/'REPORT.json',result);print(json.dumps(dict(report=m.binding(out/'REPORT.json'),cohort_summaries=summaries,resource=result['resource'])))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.root.resolve(),a.output.resolve())
