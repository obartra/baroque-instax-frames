#!/usr/bin/env python3
"""Lease-gated fixed eight-view continuation; no automatic partial-job retry."""
from pathlib import Path
import argparse,json,subprocess,sys
from frame_native_combined_positive_mid_subset_v1 import binding,checked,read,require,atom

def run(contract_path,lease,views):
    c=json.loads(contract_path.read_text());require(binding(__file__)==c['orchestrator'],'Orchestrator changed');require(lease=='ROOT_GRANTED_HEAVY2','Explicit current root Heavy2 lease required')
    require(all(type(i)is int and i in range(2,10) for i in views) and len(views)==len(set(views)),'Invalid continuation cohort')
    for d in c['dependencies']:checked(d)
    D=contract_path.parent;prefix=dict(schema='FROZEN_EIGHT_VIEW_HYBRID_CONTINUATION_V1',contract=binding(contract_path),orchestrator=binding(__file__),lease=lease,selected_view_indices=views,complete_views=[],print_authorized=False);atom(D/'CONTINUATION-PREFIX.json',prefix)
    for vi in views:
        job=c['jobs'][vi-2];require(job['view_index']==vi,'Job view mismatch');guard=read(job['existing_slab_guard']);front=Path(job['front_report'])
        if front.exists():
            require(front.name=='REPORT.json','Not a complete source report')
        else:
            require(not Path(guard['args'][guard['args'].index('--output')+1]).exists(),'Partial slab output requires separately reviewed resume')
            print('START_FROZEN_SLAB_VIEW',vi,flush=True);p=subprocess.run([sys.executable,c['bounded_job_guard']['path'],'--config',job['existing_slab_guard']['path']]);require(p.returncode==0,'Frozen slab job failed; no automatic retry')
        hybrid=Path(job['hybrid_report']);hybrid_guard=Path(job['hybrid_guard_path']);hg=json.loads(hybrid_guard.read_text());require(hg['producer']==c['hybrid_producer'] and hg['args']==['--contract',str(contract_path),'--view-index',str(vi),'--output',str(hybrid.parent)],'Hybrid guard semantic mismatch');require([hg[x] for x in ['time_seconds','max_RSS_bytes','max_output_bytes','disk_floor_bytes']]==[180,6442450944,536870912,8589934592],'Hybrid guard limits changed');require(binding(contract_path) in hg['bindings'],'Hybrid guard contract unbound')
        if hybrid.exists():
            argv=[sys.executable,c['hybrid_producer']['path'],'--contract',str(contract_path),'--view-index',str(vi),'--output',str(hybrid.parent),'--validate-existing'];p=subprocess.run(argv);require(p.returncode==0,'Existing hybrid invalid')
        else:
            require(not hybrid.parent.exists(),'Partial hybrid output requires separate causal approval');print('START_SAVED_ONLY_HYBRID_UNION_VIEW',vi,flush=True);p=subprocess.run([sys.executable,c['bounded_job_guard']['path'],'--config',str(hybrid_guard)]);require(p.returncode==0,'Hybrid job failed; no automatic retry')
        report=json.loads(hybrid.read_text());require(report['producer']==c['hybrid_producer'],'Hybrid actual producer');prefix['complete_views'].append(dict(view_index=vi,report=binding(hybrid),decision=report['decision'],thickness_summary=report['thickness_summary']));atom(D/'CONTINUATION-PREFIX.json',prefix);print('COMPLETE_HYBRID_VIEW',vi,report['decision'],flush=True)
    prefix['status']='REQUESTED_FIXED_CONTINUATION_COMPLETE';atom(D/'CONTINUATION-REPORT.json',prefix)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract',required=True,type=Path);p.add_argument('--lease-token',required=True);p.add_argument('--views',type=int,nargs='+',default=list(range(2,10)));a=p.parse_args();run(a.contract.resolve(),a.lease_token,a.views)
