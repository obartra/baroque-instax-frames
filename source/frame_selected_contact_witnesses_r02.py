"""Strict input guard around the unchanged R01 selected-contact classifier.

R01 remains frozen for existing reports. This wrapper validates the current
selector schema and every selected index before the existing bounded algorithm.
"""
from pathlib import Path
import argparse, json
import numpy as np
from frame_selected_contact_witnesses import bind, run as classify

def run(mesh,selection_report,predicate,output):
    if Path(output).exists():
        raise ValueError('Preserve existing classification; use a new output.')
    selection=json.loads(Path(selection_report).read_text())
    if bind(mesh)!=selection.get('mesh'):
        raise ValueError('Selection does not bind current mesh.')
    info=selection.get('all_indices',{})
    if 'path' not in info or bind(info['path'])!=info:
        raise ValueError('Selection-index binding mismatch.')
    with np.load(mesh,allow_pickle=False) as a:
        v,f=a['vertices'],a['faces']
    if v.ndim!=2 or v.shape[1]!=3 or not np.isfinite(v).all():
        raise ValueError('Expected finite Nx3 vertices.')
    if f.ndim!=2 or f.shape[1]!=3 or f.dtype.kind not in 'iu':
        raise ValueError('Expected integer Nx3 faces.')
    if f.size and (f.min()<0 or f.max()>=len(v)):
        raise ValueError('Mesh vertex index outside current array.')
    for field,count in [('vertices',len(v)),('faces',len(f))]:
        if type(selection.get(field)) is not int or selection[field]!=count:
            raise ValueError('Selector '+field+' count does not match current mesh.')
    with np.load(info['path'],allow_pickle=False) as a:
        ids=a['selected_face_ids']
    if ids.ndim!=1 or ids.dtype.kind not in 'iu':
        raise ValueError('Selected face IDs must be a one-dimensional integer array.')
    if ids.size and (ids.min()<0 or ids.max()>=len(f)):
        raise ValueError('Selected face ID outside current mesh.')
    if len(np.unique(ids))!=len(ids):
        raise ValueError('Selected face IDs must be unique.')
    if type(selection.get('selected_faces')) is not int or selection['selected_faces']!=len(ids):
        raise ValueError('Selector selected_faces count does not match index array.')
    result=classify(mesh,selection_report,predicate,output)
    report=json.loads(Path(output).read_text())
    for control in report['controls']:
        if control['result']['nonshared_contact'] is not control['expected_nonshared_contact']:
            raise ValueError('Predicate control failed.')
    report['input_guard_producer']=bind(__file__)
    report['input_guard_scope']='Explicit current bindings/counts; finite Nx3 mesh; unique, ranged one-dimensional integer selection, including honest zero-selection metadata. Immutable inputs required during execution.'
    Path(output).write_text(json.dumps(report,indent=2)+'\n')
    result['report']=bind(output)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mesh',required=True);p.add_argument('--selection-report',required=True)
    p.add_argument('--predicate-producer',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();print(json.dumps(run(a.mesh,a.selection_report,a.predicate_producer,a.output)))
