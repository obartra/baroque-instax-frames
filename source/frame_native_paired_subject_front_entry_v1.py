"""Orchestrate frozen current FRONT prep/view with explicit pose-domain guard."""
from pathlib import Path
import argparse,json
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_paired_subject_adapter_v1 as adapter
import frame_native_full_slab_film_mask_cached_v2 as cached
import frame_native_full_slab_conservative_subset_v1 as subset

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['prepare','view']);p.add_argument('--subject-contract',type=Path,required=True);p.add_argument('--config',type=Path,required=True);p.add_argument('--bank',type=Path);p.add_argument('--affine-map',type=Path);p.add_argument('--view-index',type=int);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    c=m.read(m.binding(a.subject_contract));adapter.install_config_guard(c)
    if a.phase=='prepare':cached.prepare(a.config.resolve(),a.output.resolve())
    else:subset.run_view(a.config.resolve(),a.bank.resolve(),a.affine_map.resolve(),a.view_index,a.output.resolve())
