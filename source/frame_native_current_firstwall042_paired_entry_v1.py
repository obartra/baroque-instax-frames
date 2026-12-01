#!/usr/bin/env python3
"""Invoke unchanged qualified paired-pose producer with explicit current guard adapter."""
from pathlib import Path
import argparse,json
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_current_firstwall042_subject_adapter_v1 as adapter
import frame_native_paired_pose_positive_mask_v1 as frozen

def run(path,vi):
    c=json.loads(path.read_text());m.require(m.binding(__file__)==c['entry_producer'],'Entry changed');proof=adapter.install(m.read(c['subject_contract']));frozen.run(path,vi)
    p=Path(c['views'][vi]['output'])/'REPORT.json';r=json.loads(p.read_text());r['current_subject_validation_adapter']=proof;r['execution_entry']=m.binding(__file__);m.atom(p,r)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--contract',type=Path,required=True);p.add_argument('--view-index',type=int,required=True);a=p.parse_args();run(a.contract.resolve(),a.view_index)
