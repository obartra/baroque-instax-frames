"""Explicit ordered Mesh64 addition backend. No repair, dispatch or approval.

A separate operation from literal assembly: retain the operation order of the
source producer and every Boolean result facet, including residual components.
"""
from pathlib import Path
import argparse,importlib.metadata,json,platform
import numpy as np
from manifold3d import Manifold,Mesh64
import frame_factory_configured_assembly as a

def validate(cfg):
    if cfg.get('schema')!='frame-ordered-boolean-assembly/v1' or cfg.get('operation')!='left_fold_binary_add': raise a.ContractError('explicit ordered binary addition contract required')
    if len(cfg['operands'])<2: raise a.ContractError('two or more operands required')
    for rec in cfg['dependencies']:a.binding(rec)
    for p in cfg['operands']:a.binding(p['source']);a.matrix(p['to_assembly_4x4'],hardware=p.get('role')=='hardware')
    if cfg.get('expected_arrays'):a.binding(cfg['expected_arrays'])
    if cfg.get('claim') not in ['period_inspired','identified_object_reproduction','original_design']:raise a.ContractError('explicit claim required')
    return cfg

def build(cfg):
    validate(cfg);M=None;rows=[]
    for p in cfg['operands']:
        v,f=a.arrays(a.binding(p['source']));v=a.transform(v,a.matrix(p['to_assembly_4x4'],hardware=p.get('role')=='hardware'))
        Q=Manifold(Mesh64(np.array(v,dtype=np.float64,order='C'),np.array(f,dtype=np.uint64,order='C')))
        status=str(Q.status())
        if status!='Error.NoError':raise a.ContractError('input Mesh64 import failed: '+status)
        M=Q if M is None else M+Q
        step_status=str(M.status())
        if step_status!='Error.NoError':raise a.ContractError('ordered addition failed: '+step_status)
        rows.append({'source':p['source'],'input_vertices':len(v),'input_faces':len(f),'import_status':status,'step_status':step_status})
    q=M.to_mesh64();v=np.asarray(q.vert_properties)[:,:3];f=np.asarray(q.tri_verts,dtype=np.int64)
    return v,f,rows

def execute(cfg,out):
    validate(cfg);out=Path(out);out.mkdir(parents=True,exist_ok=False);v,f,rows=build(cfg)
    r={'scope':'ORDERED_BOOLEAN_FRONT_ASSEMBLY_ONLY_NOT_MASTER_RENEWAL_OR_BACK_FIT_OR_NATIVE_APPROVAL','producer':{'path':str(Path(__file__).resolve()),'sha256':a.sha(__file__)},'shared_input_adapter':{'path':str(Path(a.__file__).resolve()),'sha256':a.sha(a.__file__)},'runtime':{'python':platform.python_version(),'numpy':np.__version__,'manifold3d':importlib.metadata.version('manifold3d')},'design_id':cfg['design_id'],'claim':cfg['claim'],'ordered_imports':rows,'vertices':len(v),'faces':len(f),'array_digest':a.digest(v,f),'bounds_mm':[v.min(0).tolist(),v.max(0).tolist()],'representation':'Ordered binary Mesh64 union, every returned vertex and face preserved; no component/decomposition/area cutoff, no simplification or repair. This operation is not equivalent to literal assembly.','print_authorized':False,'publication_authorized':False}
    if cfg.get('expected_arrays'):
        ev,ef=a.arrays(a.binding(cfg['expected_arrays']));r['expected_arrays']=cfg['expected_arrays'];r['exact_expected_arrays']=bool(np.array_equal(v,ev)and np.array_equal(f,ef));del ev,ef
    r['status']='EXACT_ARRAY_REPLAY'if r.get('exact_expected_arrays') else'BOOLEAN_BUILT_NOT_EXACTLY_REPLAYED'
    if cfg.get('emit_meshes',False)or cfg.get('expected_arrays')and not r['exact_expected_arrays']:
        p=out/'ACTUAL-BOOLEAN-RESULT.npz';np.savez_compressed(p,vertices=v,faces=f);r['actual_result']={'path':str(p.resolve()),'sha256':a.sha(p)}
    (out/'BOOLEAN-REPLAY-REPORT.json').write_text(json.dumps(r,indent=2)+chr(10))
    if cfg.get('expected_arrays')and not r['exact_expected_arrays']:raise a.ContractError('exact expected array replay failed; actual result retained without equivalence waiver')
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('config');p.add_argument('--out',required=True);k=p.parse_args();r=execute(json.loads(Path(k.config).read_text()),k.out);print(json.dumps({'status':r['status'],'vertices':r['vertices'],'faces':r['faces']}))
if __name__=='__main__':main()
