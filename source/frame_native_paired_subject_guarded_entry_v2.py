"""Run frozen BACK/paired geometry with an explicit generic physical guard mode."""
from pathlib import Path
import argparse,json
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_paired_subject_adapter_v1 as frozen_adapter
import frame_native_paired_subject_guard_modes_v2 as guard
import frame_native_paired_subject_back_prism_v1 as back
import frame_native_paired_pose_positive_mask_v1 as pair

def run(path,vi,phase):
 c=m.read(m.binding(path));m.require(c['guarded_entry_producer']==m.binding(__file__),'Guarded entry changed');[m.checked(q)for q in c['dependencies']]
 if phase=='back':
  old=frozen_adapter.install;frozen_adapter.install=guard.install
  try:back.run(path,vi)
  finally:frozen_adapter.install=old
  p=Path(c['views'][vi]['pure_back_output'])/'REPORT.json'
 else:
  proof=guard.install(m.read(c['subject_contract']));pair.run(path,vi);p=Path(c['views'][vi]['output'])/'REPORT.json'
 r=json.loads(p.read_text());r['guard_mode_execution_entry']=m.binding(__file__)
 if phase=='pair':r['current_subject_validation_adapter']=proof
 m.atom(p,r)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--phase',choices=['back','pair'],required=True);p.add_argument('--contract',type=Path,required=True);p.add_argument('--view-index',type=int,required=True);a=p.parse_args();run(a.contract.resolve(),a.view_index,a.phase)
