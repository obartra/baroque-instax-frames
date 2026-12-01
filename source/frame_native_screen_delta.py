#!/usr/bin/env python3
"""Retain complete native screen differences and current flagged parents.

Locations are correspondence candidates only, never geometry equivalence or a
safety waiver. The unchanged complete-parent contact adapter supplies nominal
prior/earlier contact evidence; all source/physical judgments remain separate.
"""
from pathlib import Path
import argparse,json,hashlib
import numpy as np
from frame_native_parent_contacts import measure,validate_flags


def bind(p):
    p=Path(p).resolve()
    return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())


def key(row):
    return row['z'],tuple(row['xy']),row['width'],row['role']


def location_delta(old_flags,new_flags):
    old={key(r):r for r in old_flags};new={key(r):r for r in new_flags}
    if len(old)!=len(old_flags) or len(new)!=len(new_flags):
        raise ValueError('Duplicate flag locations; correspondence is ambiguous.')
    pairs=[]
    for k in sorted(old.keys() & new.keys()):
        before,after=old[k],new[k]
        pairs.append(dict(baseline=before,candidate=after,all_differences={
            n:[before.get(n),after.get(n)] for n in set(before)|set(after)
            if before.get(n)!=after.get(n)}))
    return dict(location_pairs_all_raw_differences=pairs,
                removed_flag_locations=[old[k] for k in sorted(old.keys()-new.keys())],
                new_flag_locations=[new[k] for k in sorted(new.keys()-old.keys())])


def run(baseline,candidate,directory,screen_name):
    baseline,candidate,directory=[Path(p).resolve() for p in (baseline,candidate,directory)]
    if directory.exists():raise ValueError('Preserve existing evidence.')
    if screen_name not in ('ALL-LAYER-SCREEN.json','ALL-LAYER-SCREEN-PREPARED.json'):
        raise ValueError('Explicit recognized screen filename required.')
    screens=[];bindings=[];current=None
    for d in (baseline,candidate):
        sp=d/screen_name;ap=d/'PARSE-AUDIT.json';pp=d/'ACTUAL-PATHS.npz'
        s,audit=json.loads(sp.read_text()),json.loads(ap.read_text())
        if s['gcode_sha256']!=audit['gcode_sha256']:raise ValueError('Screen/parser Gcode mismatch.')
        with np.load(pp,allow_pickle=False) as a: arrays={k:a[k] for k in a.files}
        validate_flags(arrays,s['all_stroke_start_flags'])
        if s['positive_commands']!=len(arrays['line']):raise ValueError('Screen/path command mismatch.')
        screens.append(s);bindings.append([bind(x) for x in (sp,ap,pp)]);current=arrays
    old,new=screens
    names=('logical_layers_completed','positive_commands','whole_layer_no_prior_overlap_component_count','stroke_start_flag_count')
    result=dict(scope=__doc__,producer=bind(__file__),baseline_inputs=bindings[0],candidate_inputs=bindings[1],
                counts={label:{n:s[n] for n in names} for label,s in zip(('baseline','candidate'),screens)},
                **location_delta(old['all_stroke_start_flags'],new['all_stroke_start_flags']),
                all_baseline_bridge_records=old['all_bridge_group_checks'],
                all_candidate_bridge_records=new['all_bridge_group_checks'],
                all_baseline_components_by_course=[dict(top=r['z'],components=r['no_prior_overlap_components']) for r in old['rows']],
                all_candidate_components_by_course=[dict(top=r['z'],components=r['no_prior_overlap_components']) for r in new['rows']],
                provenance_limit='Verify external parser/factory output bindings separately; matching internal labels alone do not authenticate NPZ derivation.',
                print_authorized=False,manufacturing_approval=False)
    directory.mkdir(parents=True)
    cp=directory/'COMPLETE-NATIVE-COMPARISON.json';cp.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(counts=result['counts'],new_flags=len(result['new_flag_locations']),removed_flags=len(result['removed_flag_locations']),comparison=bind(cp))),flush=True)
    rows=measure(current,[r['stroke'] for r in new['all_stroke_start_flags']],quadrant_segments=12)
    parents=dict(scope='All current complete flagged parents; prior and strictly earlier other-parent contact. No component cutoff or safety approval.',
                 producer=bind(__file__),unchanged_parent_helper=bind(Path(__file__).parent/'frame_native_parent_contacts.py'),inputs=bindings[1],
                 all_retained_flags=new['all_stroke_start_flags'],cases=rows,
                 parents_with_no_previous_or_earlier_contact=[r['stroke'] for r in rows if not r['previous_contact'] and not r['strictly_earlier_contact']],
                 print_authorized=False,manufacturing_approval=False)
    pp=directory/'ALL-CURRENT-FLAGGED-PARENTS.json';pp.write_text(json.dumps(parents,indent=2,allow_nan=False)+'\n')
    return dict(comparison=bind(cp),parents=bind(pp),zero_contact_parents=parents['parents_with_no_previous_or_earlier_contact'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-directory',type=Path,required=True)
    p.add_argument('--candidate-directory',type=Path,required=True)
    p.add_argument('--output-directory',type=Path,required=True)
    p.add_argument('--screen-name',default='ALL-LAYER-SCREEN-PREPARED.json')
    a=p.parse_args()
    print(json.dumps(run(a.baseline_directory,a.candidate_directory,a.output_directory,a.screen_name),indent=2))
