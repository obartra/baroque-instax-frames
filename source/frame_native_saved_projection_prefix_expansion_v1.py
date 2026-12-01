"""Bounded saved-only positive projection prefix expansion; no projections made."""
from pathlib import Path
import argparse,json,time,resource,gc
import shapely
from shapely.geometry import Polygon
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_full_slab_conservative_subset_v1 as frozen
import frame_native_full_slab_subset_validation_v1 as validation

def run(path):
 T=time.monotonic();c=m.read(m.binding(path));[m.checked(q)for q in c['dependencies']];m.read(c['prior_complete_prefix_validation']);p=m.read(c['prefix']);b=m.read(c['full_bank']);r=m.read(c['paired_report']);f=m.read(c['selected_front_report']);k=m.read(c['config']);vi=c['view_index'];out=Path(c['output']);m.require(not out.exists(),'Preserve raw expansion');out.mkdir(parents=True)
 m.require(p['producer']==m.binding(frozen.__file__)and p['validation_producer']==m.binding(validation.__file__)and p['config']==b['config']==f['config']==r['config']==c['config']and p['bank']==c['full_bank']and p['view_index']==f['view_index']==r['view_index']==vi,'Changed saved prefix subject/method/view')
 m.require([q['group_id']for q in p['projection_records']]==c['expected_prefix_group_ids']and f['group_reconciliation']['selected_group_ids']==c['selected_group_ids']and r['FRONT_only_source']==c['selected_front_report'],'Changed complete prefix/selected ownership')
 cases=r['cases']+r['controls'][:-1];m.require(len(cases)==len(k['poses'])+2,'Wrong complete paired pose/control cohort');whites=[m.geom(q['white'])for q in cases];bases=[m.geom(q['paired_positive_occluder'])for q in cases];extra=Polygon();records=[];first_physical=None;first_all=None;last=[]
 for item in p['projection_records']:
  gi=item['group_id'];g=b['groups'][gi];m.require(item['source_footprint']==g['full_footprint']and item['command_ids']==g['command_ids']and g['eligible_whole_slab'],'Wrong saved native group/source/positive-depth binding')
  if gi in c['selected_group_ids']:continue
  m.require(item['status']=='PROJECTED_UNCHANGED_SLAB','Unknown/omitted saved group cannot be added')
  q=validation.geometry(item['projection']);extra=shapely.union_all([extra,q]);m.require(extra.is_valid,'Invalid saved-positive union; stop no repair');del q
  outcomes=[]
  for i,(w,base)in enumerate(zip(whites,bases)):
   occ=shapely.union_all([base,extra]);m.require(occ.is_valid,'Invalid expanded positive union');missing=w.difference(occ);m.require(missing.is_valid,'Invalid missing witness');outcomes.append(dict(case_index=i,cohort='physical_paired'if i<len(k['poses'])else'actual_epsilon_control',EMPTY=bool(missing.is_empty),area_mm2=missing.area,uncovered=m.save(out,'PREFIX-%02d-CASE-%02d-UNCOVERED'%(gi,i),missing)))
  added=[q['group_id']for q in records]+[gi];row=dict(group_id=gi,TOP_native_mm=g['TOP_native_mm'],HEIGHT_actual_mm=g['HEIGHT_actual_mm'],positive_commands=g['positive_commands'],projection=item['projection'],added_group_ids=added,physical_nonempty=sum(not q['EMPTY']for q in outcomes[:len(k['poses'])]),epsilon_nonempty=sum(not q['EMPTY']for q in outcomes[len(k['poses']):]),cases=outcomes);records.append(row);last=outcomes
  if row['physical_nonempty']==0 and first_physical is None:first_physical=dict(last_group_id=gi,selected_plus_added_group_ids=c['selected_group_ids']+added)
  if row['physical_nonempty']==row['epsilon_nonempty']==0:first_all=dict(last_group_id=gi,selected_plus_added_group_ids=c['selected_group_ids']+added)
  m.atom(out/'PREFIX.json',dict(contract=m.binding(path),view_index=vi,records=records,first_full_physical=first_physical,first_physical_and_epsilon=first_all));gc.collect()
  if first_all:break
 report=dict(status='COMPLETE_BOUNDED_SAVED_PREFIX_POSITIVE_EXPANSION',producer=m.binding(__file__),contract=m.binding(path),view_index=vi,first_full_physical=first_physical,first_physical_and_epsilon=first_all,records=records,available_prefix_group_ids=c['expected_prefix_group_ids'],projected_group_regeneration=False,selected_prefix_union=m.save(out,'FINAL-ADDITIONAL-POSITIVE-UNION',extra),all_original_physical_and_control_rows_retained=True,removed_control=r['controls'][-1],decision='SAVED_POSITIVE_PREFIX_SUFFICIENT_FOR_FIXED_PHYSICAL_POSES'if first_physical else'INCOMPLETE_POSITIVE_SUBSET_NOT_FULL_FRAME_EXPOSURE',limits=['Only previously qualified actual saved projections added; no new source/native/capsule/projection.','First complete ordered prefix is not a minimal arbitrary group subset or proof of other views.','All actual epsilon-floor controls retained separately; no area or tolerance waiver.'],resource=dict(seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),print_authorized=False);m.atom(out/'REPORT.json',report);print(json.dumps(dict(report=m.binding(out/'REPORT.json'),first_physical=first_physical,first_all=first_all,resource=report['resource'])))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--contract',type=Path,required=True);a=p.parse_args();run(a.contract.resolve())
