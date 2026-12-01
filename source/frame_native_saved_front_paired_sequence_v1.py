"""One fixed data-driven BACK provider + paired sequence on saved FRONT views.

Uses frozen geometry producers through an explicit generic guard-mode entry.
"""
from pathlib import Path
import argparse,json,hashlib,subprocess,sys,time,copy

def binding(p):
 p=Path(p).resolve();h=hashlib.sha256()
 with p.open('rb')as f:
  for z in iter(lambda:f.read(1024*1024),b''):h.update(z)
 return dict(path=str(p),sha256=h.hexdigest())
def checked(b):assert binding(b['path'])==b;return Path(b['path'])
def atom(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def run(path):
 c=json.loads(path.read_text());assert binding(__file__)==c['producer'];[checked(q)for q in c['dependencies']];root=Path(c['output_root']);assert not(root/'EXECUTION.json').exists();state=dict(status='RUNNING_FIXED_SAVED_FRONT_PAIRED_SEQUENCE',producer=binding(__file__),contract=binding(path),rows=[],scope=c['scope'],print_authorized=False);atom(root/'EXECUTION.json',state)
 def stage(D,name,args,vi):
  D.mkdir(parents=True,exist_ok=True);G=dict(id=name,root_released=True,producer=c['base_run']['guarded_entry_producer'],bindings=[binding(D.parent/'RUN-CONTRACT.json')],args=args,**c['per_stage_caps']);atom(D/'GUARD.json',G);p=subprocess.run([sys.executable,str(checked(c['stage_guard'])),str(D/'GUARD.json')],capture_output=True,text=True);print(p.stdout[-2200:],flush=True);print(p.stderr[-1000:],flush=True);w=json.loads((D/(name+'-RESOURCE-WATCH.json')).read_text());state['rows'].append(dict(view_index=vi,stage=name,watch=binding(D/(name+'-RESOURCE-WATCH.json')),exit=w['exit']));atom(root/'EXECUTION.json',state);assert p.returncode==0 and w['exit']==0 and w['stop_reason']is None,name
 try:
  assert [q['view_index']for q in c['views']]==list(range(len(c['views'])))
  for vi,source in enumerate(c['views']):
   f=json.loads(checked(source['front']).read_text());V=root/('view-%02d'%vi);V.mkdir();r=copy.deepcopy(c['base_run']);r['views']=[dict(view_index=i)for i in range(len(c['views']))];job=dict(view_index=vi,pure_back_output=str(V/'back/output'),output=str(V/'paired/output'),FRONT_only=source['front'],FRONT_group_reconciliation=f['group_reconciliation'],pure_BACK_kind='COMMON_HEIGHT',pure_BACK=None);r['views'][vi]=job;atom(V/'RUN-CONTRACT.json',r);stage(V/'back','BACK',['--phase','back','--contract',str(V/'RUN-CONTRACT.json'),'--view-index',str(vi)],vi)
   job['pure_BACK']=binding(V/'back/output/REPORT.json');method=dict(pose_semantics='FRONT_FIXED_BACK_DZ_EQUALS_STOCK_DZ_STOCK_ONLY_XY',bindings={q:r[q]for q in ['config','front_bank','front_affine_map','back_packet','back_assay','back_package','saved_MID_cohort']},views=[{q:v for q,v in j.items()if q!='output'}for j in r['views']],scope=c['scope']);atom(V/'PAIRED-METHOD.json',method);r['method_contract']=binding(V/'PAIRED-METHOD.json');atom(V/'PAIRED-RUN-CONTRACT.json',r)
   # Preserve the BACK input contract byte-for-byte; paired gets its own binding.
   D=V/'paired';D.mkdir();G=dict(id='PAIRED',root_released=True,producer=c['base_run']['guarded_entry_producer'],bindings=[binding(V/'PAIRED-RUN-CONTRACT.json')],args=['--phase','pair','--contract',str(V/'PAIRED-RUN-CONTRACT.json'),'--view-index',str(vi)],**c['per_stage_caps']);atom(D/'GUARD.json',G);p=subprocess.run([sys.executable,str(checked(c['stage_guard'])),str(D/'GUARD.json')],capture_output=True,text=True);print(p.stdout[-2200:],flush=True);print(p.stderr[-1000:],flush=True);w=json.loads((D/'PAIRED-RESOURCE-WATCH.json').read_text());state['rows'].append(dict(view_index=vi,stage='PAIRED',watch=binding(D/'PAIRED-RESOURCE-WATCH.json'),exit=w['exit']));atom(root/'EXECUTION.json',state);assert p.returncode==0 and w['exit']==0 and w['stop_reason']is None,'PAIRED'
   result=json.loads((V/'paired/output/REPORT.json').read_text());print(json.dumps(dict(view_index=vi,physical_nonempty=sum(not q['nominal_white_coverage_complete']for q in result['cases']))),flush=True)
  state['status']=c['complete_execution_status'];atom(root/'EXECUTION.json',state)
 except BaseException as e:state.update(status='STOPPED_SAVED_RAW_RETAINED',error=repr(e));atom(root/'EXECUTION.json',state);raise
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--contract',type=Path,required=True);a=p.parse_args();run(a.contract.resolve())
