"""Read-only mixed selected-scope cohort reconciliation; immutable prior views retained."""
from pathlib import Path
import argparse,json,time,resource
import numpy as np
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_paired_subject_adapter_v1 as adapter
import frame_native_paired_pose_positive_mask_v1 as pair
import frame_native_common_height_back_positive_prism_v1 as common
import frame_native_full_slab_subset_validation_v1 as validation

def run(path):
 T=time.monotonic();c=m.read(m.binding(path));[m.checked(q)for q in c['dependencies']];k=m.read(c['config']);proof=adapter.install(m.read(c['subject_contract']));b=m.read(c['selected_bank']);ex=m.read(c['execution']);m.require(ex['status']=='COMPLETE_FIXED_EXPANSION_REQUIRES_SAVED_AGGREGATE'and len(ex['rows'])==c['expected_executed_stages'] and all(q['exit']==0 for q in ex['rows']),'Incomplete execution')
 rows,bank,backproof=common.back_courses(m.read(c['back_packet']),m.read(c['back_assay']),c['back_package']);frontcases=[];frontcontrols=[];cases=[];controls=[];views=[];nonempty=[]
 for vi,job in enumerate(c['views']):
  m.require(job['view_index']==vi,'Incomplete view sequence');f=m.read(job['front']);r=m.read(job['paired']);viewbank=job['bank'];vb=m.read(viewbank);validation.validate_case_reports(k,c['config'],viewbank,[f],job['front_producer']);m.require(f['all_actual_commands_inventoried']==c['expected_commands']and f['selected_commands']==job['selected_commands']and f['group_reconciliation']['full_allgroup_projection_claim']is False,'False selected inventory scope')
  m.require(f['group_reconciliation']['all_group_ids']==vb['all_group_ids']and f['group_reconciliation']['selected_group_ids']==vb['selected_group_ids']and f['group_reconciliation']['intentionally_unselected_group_ids']==vb['unselected_group_ids'],'Changed full/selected inventory')
  m.require(r['FRONT_only_source']==job['front']and r['FRONT_group_reconciliation']==f['group_reconciliation']and r['actual79_BACK_courses']==rows,'Wrong paired FRONT/BACK binding')
  m.require(r['producer']==c['paired_producer']and len(r['cases'])==len(k['poses'])and len(r['controls'])==3,'Wrong paired method/cohort')
  name,e,a=k['views'][vi];eye,u,v=pair.camera(e,a)
  wanted=[(1.16,p,0,None)for p in k['poses']]+[(.0001,[0,0,0],eps,'positive_floor_epsilon')for eps in k['epsilon_floor_controls_mm']]
  for q,(th,p,eps,kind)in zip(r['cases']+r['controls'][:-1],wanted):
   m.require([q[x]for x in ['view','elevation','azimuth','thickness_mm','pose_dx_dy_dz_mm','epsilon_floor_mm','control']]==[name,e,a,th,p,eps,kind],'Changed finite paired tuple')
   white,image,_=pair.stock_white(np.asarray(k['sheet_center_xy'])+p[:2],k['sheet_xy_mm'],np.asarray(k['image_center_xy'])+p[:2],k['image_xy_mm'],k['floor_z_mm']+p[2]+eps,th,u,v)
   w=m.geom(q['white']);occ=m.geom(q['paired_positive_occluder']);missing=m.geom(q['uncovered'])
   m.require(w.wkb==white.wkb and missing.wkb==white.difference(occ).wkb and q['nominal_white_coverage_complete']==bool(missing.is_empty),'Saved paired WHITE/occluder/difference mismatch')
   m.require(q['image_projected_mm2']==image.area and q['image_occluded_mm2']==image.intersection(occ).area and q['image_unoccluded_mm2']==image.difference(occ).area,'Saved paired image areas mismatch')
  m.require(r['controls'][-1]==f['controls'][-1],'Removed enclosure control changed')
  frontcases.extend(f['cases']);frontcontrols.extend(f['controls']);cases.extend(r['cases']);controls.extend(r['controls'])
  for i,q in enumerate(r['cases']):
   g=m.geom(q['uncovered'])
   if not g.is_empty:nonempty.append(dict(view_index=vi,view=k['views'][vi][0],case_index=i,cohort='nominal100'if i<10 else'extra80_carrier_relief_bound',pose=q['pose_dx_dy_dz_mm'],uncovered=q['uncovered'],area_mm2=g.area,bounds=list(g.bounds),centroid=list(g.centroid.coords)[0],disposition='INCOMPLETE_POSITIVE_SUBSET_NOT_LOCATED_FULL_FRAME_EXPOSURE'))
  views.append(dict(view_index=vi,name=k['views'][vi][0],selected_commands=job['selected_commands'],selected_groups=vb['selected_group_ids'],bank=viewbank,front=job['front'],paired=job['paired'],selected_projected=f['group_reconciliation']['projected_group_ids'],selected_omitted=f['group_reconciliation']['selected_omitted_group_ids'],cached_selected_reused=f['selected_cached_projections_reused'],nominal_nonempty=sum(not q['nominal_white_coverage_complete']for q in r['cases'][:10]),extra_nonempty=sum(not q['nominal_white_coverage_complete']for q in r['cases'][10:]),epsilon_nonempty=sum(not q['nominal_white_coverage_complete']for q in r['controls'][:-1])))
 m.require(len(c['views'])==10 and len(cases)==c['expected_paired_cases']and len(frontcases)==len(k['poses'])*len(k['thickness_probes_mm'])*10 and len(frontcontrols)==len(controls)==30,'Missing cases or controls')
 nominal=[q for i,q in enumerate(cases)if i%len(k['poses'])<10];extra=[q for i,q in enumerate(cases)if i%len(k['poses'])>=10]
 summary=lambda qs:dict(cases=len(qs),EMPTY=sum(q['nominal_white_coverage_complete']for q in qs),nonempty=sum(not q['nominal_white_coverage_complete']for q in qs))
 report=dict(status='COMPLETE_FINITE_MIXED_SELECTED_POSITIVE_SUBSET_ASSESSMENT',decision='INCOMPLETE_POSITIVE_SUBSET_NOT_PAIR_FAILURE'if nonempty else'FINITE_NOMINAL_AND_EXTRA_PAIRED_WHITE_HIDDEN_BY_POSITIVE_SUBSET',producer=m.binding(__file__),contract=m.binding(path),source_front=c['source_front'],source_back=c['source_back'],config=c['config'],selected_bank=c['selected_bank'],execution=c['execution'],complete_native_inventory=dict(commands=c['expected_commands'],groups=b['all_groups'],maximum_selected_commands=c['expected_selected_commands'],maximum_selected_groups=b['selected_group_ids'],per_view_selected_scope=[dict(view_index=q['view_index'],groups=q['selected_groups'],commands=q['selected_commands'])for q in views],full_allgroup_projection_claim=False),nominal100=summary(nominal),separate_extra80=summary(extra),front_probe_summary={str(t):summary([q for q in frontcases if q['thickness_mm']==t])for t in k['thickness_probes_mm']},paired_controls=dict(actual_rows=30,epsilon_rows=20,epsilon_EMPTY=sum(q.get('nominal_white_coverage_complete',False)for q in controls if q['control']=='positive_floor_epsilon'),enclosure_removed_rows=10,enclosure_removed_exposure=sum(q.get('exposure_detected',False)for q in controls if q['control']=='enclosure_removed_expected_exposure')),front_controls_rows=len(frontcontrols),views=views,all_nonempty_paired_witnesses=nonempty,actual_back_inventory=backproof,loaded_case_white_projection_difference_and_image_tests_recomputed=True,subject_adapter=proof,limits=['Selected actual positive material is sufficient where differences EMPTY; nonempty proves only this subset insufficient.','Nominal100 and extra80 use fixed full54x86 stock, workingroom54.3x86.3 unchanged; extra poses use separate54.5x86.5 carrier-relief bound.','Actual epsilon controls retain floor+epsilon and0.0001 thickness; no invented high-floor cohort.','Finite orthographic cameras, nominal uncalibrated constantwidth native beads and floating set operations; not physical print/fit/opacity approval.','Unselected native groups remain inventoried but unprojected; do not infer full-frame gaps or patch geometry from subset residuals.'],resource=dict(seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),print_authorized=False,publication_authorized=False)
 m.atom(Path(c['output']),report);print(json.dumps(dict(report=m.binding(c['output']),nominal=report['nominal100'],extra=report['separate_extra80'],resource=report['resource'])))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--contract',type=Path,required=True);a=p.parse_args();run(a.contract.resolve())
