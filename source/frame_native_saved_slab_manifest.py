#!/usr/bin/env python3
"""Adopt complete saved nominal slab footprints with exact native row inventory.

This authenticates saved producer/input lineage and every file; it does not
recompute capsule unions or independently prove that a producer was executed.
Independent parser/cache provenance remains a separate manufacturing check.
"""
from pathlib import Path
import argparse,gzip,json
import numpy as np
from frame_native_oblique_film_mask import binding,checked

def run(config,output):
    if output.exists():raise ValueError('Preserve prior manifest.')
    k=json.loads(config.read_text());paths=checked(k['actual_paths']);audit=checked(k['parse_audit']);prior=checked(k['cached_frozen_inputs'])
    frozen=json.loads(prior.read_text())
    if frozen['inputs']['actual_paths']!=binding(paths) or frozen['inputs']['parse_audit']!=binding(audit):raise ValueError('Cache lineage native input mismatch.')
    for item in frozen['producers']:checked(item)
    for item in k['prior_execution_evidence']:checked(item)
    a=np.load(paths,allow_pickle=False);z,h=a['z'],a['height'];n=len(z)
    if h.shape!=z.shape or not np.isfinite([z,h]).all() or np.any(h<=0):raise ValueError('Invalid actual TOP/HEIGHT.')
    groups=[];directory=Path(k['cached_footprint_directory']);unique=np.unique(np.column_stack([z,h]),axis=0)
    expected={directory/('GROUP-'+str(i)+'.wkb.gz')for i in range(len(unique))}
    if set(directory.glob('GROUP-*.wkb.gz'))!=expected:raise ValueError('Incomplete or extra cached footprint set.')
    for gid,(top,height) in enumerate(unique):
        ids=np.flatnonzero((z==top)&(h==height));groups.append({'group_id':gid,'TOP_native_mm':float(top),'HEIGHT_actual_mm':float(height),'bottom_installed_mm':float(top-height+k['native_Z_translation_mm']),'top_installed_mm':float(top+k['native_Z_translation_mm']),'command_ids':ids.tolist(),'positive_commands':len(ids),'footprint':binding(directory/('GROUP-'+str(gid)+'.wkb.gz'))})
    evidence=[binding(paths),binding(audit),binding(prior),binding(config),binding(__file__)]+frozen['producers']+k['prior_execution_evidence']
    result={'status':'SAVED_GROUP_ADOPTION_WITH_COMPLETE_NATIVE_INVENTORY_NOT_RECOMPUTED','actual_positive_command_count':n,'exact_group_count':len(groups),'gcode_sha256':json.loads(audit.read_text())['gcode_sha256'],'evidence_bindings':evidence,'groups':groups,'limitation':__doc__,'print_authorized':False}
    output.parent.mkdir(parents=True,exist_ok=True);output.write_bytes(gzip.compress(json.dumps(result,separators=(',',':')).encode(),mtime=0));print(n,len(groups),binding(output))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.config.resolve(),a.output.resolve())
