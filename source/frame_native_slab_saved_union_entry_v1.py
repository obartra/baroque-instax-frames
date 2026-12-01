"""Validate full saved projection prefix, then frozen union/cases; no group replay."""
from pathlib import Path
import argparse
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_paired_subject_adapter_v1 as adapter
import frame_native_full_slab_conservative_subset_v1 as subset

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--subject-contract',type=Path,required=True);p.add_argument('--config',type=Path,required=True);p.add_argument('--bank',type=Path,required=True);p.add_argument('--affine-map',type=Path,required=True);p.add_argument('--view-index',type=int,required=True);p.add_argument('--resume-prefix',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    c=m.read(m.binding(a.subject_contract));adapter.install_config_guard(c)
    previous=m.read(m.binding(a.resume_prefix));bank=m.read(m.binding(a.bank));m.require(len(previous['projection_records'])==len(bank['groups'])==c['front_groups'],'Union requires complete all-group saved prefix; no projections may run')
    subset.run_view(a.config.resolve(),a.bank.resolve(),a.affine_map.resolve(),a.view_index,a.output.resolve(),a.resume_prefix.resolve())
