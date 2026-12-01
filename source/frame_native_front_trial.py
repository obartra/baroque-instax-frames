#!/usr/bin/env python3
"""Run one frozen local front slice/readback/ordered screen. Never sends a print.

Config binds pair manifest, current sculpture review, previous native screen,
readback template, selected min-bead and a prospective hypothesis. Existing
output directories are rejected; all source faces and raw flags are retained.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[1]
def ref(p):
 p=Path(p).resolve();return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def loadbound(x):
 assert ref(x['path'])['sha256']==x['sha256'],x['path'];return json.loads(Path(x['path']).read_text())
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);a=p.parse_args();k=json.loads(a.config.read_text());man=loadbound(k['pair']);art=loadbound(k['sculpture']);loadbound(k['baseline_screen']);old=loadbound(k['readback_template'])
assert any(art.get(n)=='PASS'for n in ['decision','verdict','overall']),'Current scoped sculpture review required'
parts={n:man['artifacts'][n]for n in ['Front-Gray','Front-Black']}
def hashes(x):
 if isinstance(x,dict):
  if isinstance(x.get('sha256'),str):yield x['sha256']
  for z in x.values():yield from hashes(z)
 elif isinstance(x,list):
  for z in x:yield from hashes(z)
ah=set(hashes(art));assert k['pair']['sha256']in ah or all(x['sha256']in ah for x in parts.values()),'Review must bind this exact pair or both production parts'
for x in parts.values():assert ref(x['path'])['sha256']==x['sha256']
D=Path(k['output']).resolve();D.mkdir(exist_ok=False);I=D/'inputs';I.mkdir()
for n,x in parts.items():(I/(n+'.npz')).symlink_to(Path(x['path']))
contract=dict(status='ONE_FROZEN_LOCAL_NATIVE_TRIAL_NOT_APPROVAL',config=ref(a.config),producer=ref(__file__),pair=k['pair'],sculpture=k['sculpture'],baseline_screen=k['baseline_screen'],parts=parts,hypothesis=k['hypothesis'],fixed_checks=['Every actual source resource face/pose via strict unchanged readback','Complete ordered all-layer parse, detached components/starts/bridges without area cutoff','Actual heat and single gray-to-black transition; settings audit retained','No count-only approval; source-owner classification required'],preset='P2S0.4 PLA220/55 .20first/.08detail supports/PETG/tower/raft/brimOFF; Gray.36 Black.44',min_bead=k['min_bead'],limits=k['limits'],print_authorized=False)
save(D/'PRE-TRIAL-CONTRACT.json',contract);O=D/'native';name=k['name'];py=sys.executable
stages=[('PACKAGE',[py,str(R/'studies/frame-renewal/author-toolkit-r06/package_native.py'),'--pair',str(I),'--kind','front','--name',name,'--out',str(O),'--min-bead',k['min_bead']])]
def run(label,argv):
 save(D/(label+'-COMMAND.json'),dict(argv=argv,cwd=str(R),producer=ref(argv[1])if argv[1].endswith('.py')else None))
 with (D/(label+'.log')).open('w')as f:subprocess.run(argv,cwd=R,stdout=f,stderr=subprocess.STDOUT,check=True)
for label,argv in stages:run(label,argv)
package=json.loads((O/'PACKAGE-REPORT.json').read_text());assert package['exit_code']==0,'Slice failed; retained log'
editable=O/(name+'-Editable-UNAPPROVED.3mf');sliced=O/(name+'-Sliced-UNAPPROVED.3mf');gc=O/'plate_1.gcode';paths=O/'paths'
run('PARSE',[py,str(R/'source/frame_native_parse.py'),'--project',str(editable),'--sliced',str(sliced),'--gcode',str(gc),'--output',str(paths)])
for n,f in [('editable',editable),('sliced',sliced),('gcode',gc),('parse_audit',paths/'PARSE-AUDIT.json')]:old[n]=ref(f)
for part in old['parts']:part['source_mesh']=ref(I/part['name'])
cfg=O/'SOURCE-READBACK-CONFIG.json';save(cfg,old)
run('READBACK',[py,str(R/'source/frame_native_source_readback.py'),'--config',str(cfg),'--output',str(O/'SOURCE-READBACK.json')])
print('PACKAGE_PARSE_STRICT_READBACK_COMPLETE',flush=True)
run('ALL-LAYERS',[py,str(R/'source/frame_native_layers.py'),'--paths-directory',str(paths),'--label',name])
save(D/'TRIAL-RESULT.json',dict(status='SLICE_AND_COMPLETE_ORDERED_SCREEN_FINISHED_NOT_MANUFACTURING_APPROVAL',contract=ref(D/'PRE-TRIAL-CONTRACT.json'),parse=ref(paths/'PARSE-AUDIT.json'),readback=ref(O/'SOURCE-READBACK.json'),all_layers=ref(paths/'ALL-LAYER-SCREEN.json'),needs='Current source/feature/parent-contact classification and independent manufacturing review. Unchanged back exact-hash evidence separately scoped.',print_authorized=False))
print('LOCAL_NATIVE_TRIAL_COMPLETE',flush=True)
