#!/usr/bin/env python3
"""Run one bound process-only slice, strict resource readback and complete screen.

No setting search, geometry edit, adoption, printer dispatch or publication.
The exact input config names the hypothesis and explicit process overrides.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[1]
def ref(p):
    p=Path(p).resolve()
    return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x): p.write_text(json.dumps(x,indent=2)+'\n')

def run(config,output):
    config=config.resolve();output=output.resolve()
    k=json.loads(config.read_text())
    required=['base_project','slicer','readback_template','baseline_screen']
    for key in required:
        if ref(k[key]['path'])['sha256']!=k[key]['sha256']:
            raise ValueError('Stale bound input: '+key)
    if not k.get('hypothesis') or not k.get('fixed_tests') or not k.get('stop_rule'):
        raise ValueError('Prospective hypothesis, complete comparisons and stop rule required')
    output.mkdir(exist_ok=False)
    save(output/'PRE-TRIAL-CONTRACT.json',{'config':ref(config),'producer':ref(__file__),
         'status':'ONE_LOCAL_PROCESS_CONTROL_NOT_APPROVAL','print_authorized':False})
    def stage(label,argv):
        save(output/(label+'-COMMAND.json'),{'argv':argv,'cwd':str(R),'producer':ref(argv[1])})
        with (output/(label+'.log')).open('w') as f:
            subprocess.run(argv,cwd=R,stdout=f,stderr=subprocess.STDOUT,check=True)
    py=sys.executable;n=output/'native';paths=n/'paths'
    stage('PROCESS',[py,str(R/'source/frame_native_process_trial.py'),'--config',str(config),'--output',str(n)])
    editable=n/'Process-Trial-Editable-UNAPPROVED.3mf';sliced=n/'Process-Trial-Sliced-UNAPPROVED.3mf';gcode=n/'plate_1.gcode'
    stage('PARSE',[py,str(R/'source/frame_native_parse.py'),'--project',str(editable),'--sliced',str(sliced),'--gcode',str(gcode),'--output',str(paths)])
    rb=json.loads(Path(k['readback_template']['path']).read_text())
    for key,path in [('editable',editable),('sliced',sliced),('gcode',gcode),('parse_audit',paths/'PARSE-AUDIT.json')]:
        rb[key]=ref(path)
    rbc=n/'SOURCE-READBACK-CONFIG.json';save(rbc,rb)
    stage('READBACK',[py,str(R/'source/frame_native_source_readback.py'),'--config',str(rbc),'--output',str(n/'SOURCE-READBACK.json')])
    print('PROCESS_SLICE_PARSE_STRICT_READBACK_COMPLETE',flush=True)
    stage('ALL-LAYERS',[py,str(R/'source/frame_native_layers.py'),'--paths-directory',str(paths),'--label',k.get('design_id','BoundProcessControl')])
    save(output/'RESULT.json',{'status':'ONE_COMPLETE_PROCESS_CONTROL_NOT_ADOPTED',
         'config':ref(config),'producer':ref(__file__),'readback':ref(n/'SOURCE-READBACK.json'),
         'screen':ref(paths/'ALL-LAYER-SCREEN.json'),
         'requires':'Independent exact current full cause/fidelity/cavity/material/heat/time/mass comparison; no approval from counts.',
         'print_authorized':False})
    print('LOCAL_PROCESS_CONTROL_COMPLETE',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();run(a.config,a.output)
