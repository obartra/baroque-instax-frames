#!/usr/bin/env python3
"""Register exact parsed native/source observations; no automatic decisions.

Preparation freezes the reviewed helper and its local import so other frame
work cannot change those producer files during this stage's execution.
"""
import argparse
import json
from pathlib import Path
import sys

from frame_factory import bound, digest, init, load, save

SOURCE=Path(__file__).resolve().parent
INPUTS=('paths','parse_audit','parse_record','project','sliced','gcode','source_mesh')


def prepare(config,directory,interpreter):
    config=config.resolve();directory=directory.resolve()
    # The symlink path selects the venv and must not become bare base Python.
    interpreter=interpreter.expanduser().absolute()
    if directory.exists():raise ValueError('Preserve existing stage directories; choose a new revision.')
    if not interpreter.is_file():raise ValueError('Supply the actual existing Python interpreter.')
    k=load(config)
    if not isinstance(k.get('design_id'),str)or not k['design_id'].strip():raise ValueError('A design_id is required.')
    inputs={name:bound(config.parent,k[name])for name in INPUTS}
    extra=k.get('additional_source_meshes',[])
    if not isinstance(extra,list):raise ValueError('Additional sources require a list of hash-bound material solids.')
    additional=[bound(config.parent,q)for q in extra]
    directory.mkdir(parents=True)
    executed=directory/'executed';executed.mkdir()
    for name in ('frame_native_source_probe.py','frame_factory.py'):
        (executed/name).write_bytes((SOURCE/name).read_bytes())
    frozen=directory/'SOURCE-PROBE-CONFIG.json';save(frozen,{**k,**inputs,'additional_source_meshes':additional})
    recipe=directory/'recipe.json';init(recipe,'Exact source/native diagnosis; style review is external',k['design_id'],
        diagnostic_purpose='Finite source/native diagnosis only; no whole-product approval.')
    r=load(recipe);r['revision']=directory.name;r['source']=inputs['source_mesh']
    r['scope']='Finite source rays and ordered nominal contacts only; no manufacturing, anatomy, physical or print approval.'
    r['origin_config']={'path':str(config),'sha256':digest(config)}
    script=executed/'frame_native_source_probe.py';dependency=executed/'frame_factory.py'
    r['stages']=[{'id':'source-native-probe','kind':'local_processing',
        'script':{'path':str(script),'sha256':digest(script)},
        'argv':[str(interpreter),str(script),'--config',str(frozen),'--output',str(directory/'OBSERVATIONS.json')],
        'cwd':str(SOURCE.parent),'inputs':[{'path':str(frozen),'sha256':digest(frozen)},*inputs.values(),*additional],
        'outputs':[str(directory/'OBSERVATIONS.json')],
        'code_dependencies':[{'path':str(dependency),'sha256':digest(dependency)}],
        'packages':['numpy','shapely','manifold3d'],'no_printer_or_network_actions':True,'depends_on':[]}]
    save(recipe,r)
    return {'recipe':str(recipe),'status':'PREPARED_NOT_RUN_NOT_APPROVED'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True)
    p.add_argument('--directory',type=Path,required=True);p.add_argument('--python',type=Path,default=Path(sys.executable))
    a=p.parse_args();print(json.dumps(prepare(a.config,a.directory,a.python),indent=2))
