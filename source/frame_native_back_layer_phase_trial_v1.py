#!/usr/bin/env python3
"""One explicitly bound black-back .08 to .10 layer-phase diagnostic; never prints."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import argparse,json,hashlib,re,subprocess,time,shutil

def bind(p):
 p=Path(p).resolve();h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return dict(path=str(p),sha256=h.hexdigest())
def checked(r):
 assert bind(r['path'])==r,'Stale explicit input';return Path(r['path'])
def run(config):
 k=json.loads(config.read_text());assert k['diagnostic_only'] is True and k['print_authorized'] is False
 base=checked(k['base_project']);engine=checked(k['engine']);prospective=json.loads(checked(k['frozen_phase_plan']).read_text());out=Path(k['output']);assert not out.exists();out.mkdir()
 member='Metadata/project_settings.config';preserved={};removed=[]
 with ZipFile(base) as zi:
  assert zi.testzip() is None and len(zi.namelist())==len(set(zi.namelist()))
  original=zi.read(member);before=json.loads(original);assert before['layer_height']=='0.08' and before['initial_layer_print_height']=='0.2'
  assert before['enable_support']=='0' and before['enable_prime_tower']=='0' and before['raft_layers']=='0' and before['brim_type']=='no_brim'
  matches=list(re.finditer(rb'("layer_height"\s*:\s*)"0.08"',original));assert len(matches)==1;m=matches[0];changed=original[:m.end(1)]+b'"0.10"'+original[m.end():];after=json.loads(changed)
  delta={key:[before.get(key),after.get(key)] for key in before.keys()|after.keys() if before.get(key)!=after.get(key)};assert delta=={'layer_height':['0.08','0.10']};assert after==prospective['fullprospective_settings'],'Exact prospective settings differ'
  editable=out/'Back-Phase-Editable-UNAPPROVED.3mf'
  with ZipFile(editable,'w',ZIP_DEFLATED) as zo:
   for name in zi.namelist():
    if name.startswith(('Metadata/plate_','Metadata/top_','Metadata/pick_')):removed.append(name);continue
    if name==member:zo.writestr(name,changed)
    else:
     data=zi.read(name);preserved[name]=hashlib.sha256(data).hexdigest();zo.writestr(name,data)
 with ZipFile(editable) as z:
  assert z.testzip() is None
  for name,h in preserved.items():assert hashlib.sha256(z.read(name)).hexdigest()==h
 argv=[str(engine),'--slice','0','--orient','0','--arrange','0','--outputdir',str(out),'--export-3mf','Back-Phase-Sliced-UNAPPROVED.3mf',str(editable)]
 report=dict(status='ONE_BLACK_BACK_PHASE_DIAGNOSTIC_PREPARED_NOT_APPROVAL',config=bind(config),producer=bind(__file__),base=bind(base),editable=bind(editable),only_setting_delta=delta,all_other_settings_literal_bytes_unchanged=True,preserved_members=preserved,removed_stale_members=removed,argv=argv,print_authorized=False)
 (out/'PREPARATION-READBACK.json').write_text(json.dumps(report,indent=2)+'\n');start=time.monotonic()
 with (out/'native.log').open('x') as log:r=subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT)
 report.update(exit_code=r.returncode,seconds=time.monotonic()-start,outputs=[bind(p) for p in [editable,out/'Back-Phase-Sliced-UNAPPROVED.3mf',out/'plate_1.gcode',out/'result.json'] if p.is_file()]);(out/'NATIVE-CAPTURE.json').write_text(json.dumps(report,indent=2)+'\n');assert r.returncode==0 and len(report['outputs'])==4;print('ONE_BACK_PHASE_NATIVE_EXITED',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',required=True,type=Path);run(p.parse_args().config.resolve())
