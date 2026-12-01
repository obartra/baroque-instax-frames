"""Run frozen case-ceiling BACK math with the existing explicit pose guard mode.
Only the subject-install entry changes; all prism/HEIGHT/WHITE math is unchanged.
"""
from pathlib import Path
import argparse,json
import frame_native_case_ceiling_back_height_positive_v1 as frozen
import frame_native_paired_subject_guard_modes_v2 as guard
import frame_native_combined_positive_mid_subset_v1 as m
def run(path,phase):
 c=m.read(m.binding(path));m.require(c['guarded_entry_producer']==m.binding(__file__),'Entry changed');m.checked(c['producer']);m.checked(c['guard_mode_producer'])
 before=frozen.adapter.install;frozen.adapter.install=guard.install
 try:frozen.run(path,phase)
 finally:frozen.adapter.install=before
 p=Path(c['output'])/phase/'REPORT.json';r=json.loads(p.read_text());r['guard_mode_execution_entry']=m.binding(__file__);r['actual_known_native_control']=c['actual_known_native_control'];r['known_native_control_caption_scope']='Frozen helper legacy message mentions61249. Actualexactcommand/HEIGHT/control identity is the explicitly bound actual_known_native_control, not that legacy number.';m.atom(p,r)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--contract',type=Path,required=True);p.add_argument('--phase',choices=['preflight','project'],required=True);a=p.parse_args();run(a.contract.resolve(),a.phase)
