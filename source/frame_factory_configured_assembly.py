"""Configured geometry assembly and original-hardware envelopes; never dispatches.

This is a bounded Stage-2 adapter, not raw-master renewal or a quality gate.
Literal assembly preserves overlapping shells. It is deliberately not a Boolean
union, automatic underside constructor, snap-fit proof, or native slice.
"""
from __future__ import annotations
import argparse, hashlib, importlib.util, importlib.metadata, json, platform
from pathlib import Path
import numpy as np

class ContractError(ValueError): pass

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def binding(rec):
    p=Path(rec['path']).resolve()
    if sha(p)!=rec['sha256']: raise ContractError(f'stale binding: {p}')
    return p

def matrix(value, *, hardware=False):
    a=np.asarray(value,dtype=np.float64)
    if a.shape!=(4,4) or not np.isfinite(a).all() or not np.array_equal(a[3],[0,0,0,1]):
        raise ContractError('finite affine 4x4 required')
    q=a[:3,:3]; s=float(np.linalg.norm(q[:,0]))
    if not np.isfinite(s) or s<=0:
        raise ContractError('finite positive uniform source scale required')
    # Test relative shape, independent of source units. Absolute tolerance on
    # q.T@q admits arbitrary anisotropy/shear when q is sufficiently small.
    rotation=q/s
    if not np.allclose(rotation.T@rotation,np.eye(3),rtol=1e-12,atol=1e-12) or np.linalg.det(rotation)<=0:
        raise ContractError('only positive uniform similarity; no shear, reflection or anisotropic scale')
    if hardware and not np.isclose(s,1,rtol=0,atol=1e-14): raise ContractError('original hardware cannot be scaled')
    return a

def arrays(path):
    with np.load(path,allow_pickle=False) as q: v=np.asarray(q['vertices']); f=np.asarray(q['faces'])
    if not (np.issubdtype(v.dtype,np.floating) or np.issubdtype(v.dtype,np.integer)) or v.dtype.itemsize>8:
        raise ContractError('real coordinates representable without unsupported precision conversion required')
    if np.issubdtype(v.dtype,np.integer):
        # Every integer in this interval has an exact float64 representation.
        # Reject larger integers rather than silently moving supplied vertices.
        if np.any(v>2**53) or (np.issubdtype(v.dtype,np.signedinteger) and np.any(v<-(2**53))):
            raise ContractError('integer coordinates exceed qualified exact float64 interval')
    v=np.asarray(v,dtype=np.float64)
    if v.ndim!=2 or v.shape[1]!=3 or f.ndim!=2 or f.shape[1]!=3 or not np.isfinite(v).all(): raise ContractError('invalid triangle arrays')
    if not np.issubdtype(f.dtype,np.integer) or (f.size and (f.min()<0 or f.max()>=len(v))): raise ContractError('invalid face indices')
    return v,np.asarray(f,dtype=np.int64)

def digest(v,f):
    h=hashlib.sha256()
    for q in [np.asarray(v,dtype='<f8',order='C'),np.asarray(f,dtype='<i8',order='C')]:
        h.update(str(q.shape).encode());h.update(q.tobytes())
    return h.hexdigest()

def transform(v,t):
    # Identity is an actual no-op; preserves exact source arrays, including signed zero.
    if np.array_equal(t,np.eye(4)): return v
    return v@t[:3,:3].T+t[:3,3]

def validate(cfg):
    if cfg.get('schema')!='frame-configured-assembly/v1': raise ContractError('unknown schema')
    if cfg.get('claim') not in ['period_inspired','identified_object_reproduction','original_design']: raise ContractError('explicit claim required')
    if sorted(cfg['platform']['photo_room_mm'][:2])!=[54.3,86.3] or cfg['platform']['photo_room_mm'][2]!=1.2: raise ContractError('unqualified photo format')
    if cfg['platform']['hardware_scale']!=1 or cfg['platform']['peg_full_height_mm']!=8: raise ContractError('full original hardware required')
    for rec in cfg.get('dependencies',[]): binding(rec)
    if cfg.get('socket_sites'):
        binding(cfg['original_profile_helper']);binding(cfg['original_profile_implementation'])
    ids=set()
    for obj in cfg['objects']:
        if obj['id'] in ids: raise ContractError('duplicate object id')
        ids.add(obj['id'])
        if obj['operation']=='literal_concat':
            if len(obj['parts'])<2: raise ContractError('literal assembly requires at least two component inputs; no identity-copy conversion')
            for p in obj['parts']:
                binding(p['source']);matrix(p['to_assembly_4x4'],hardware=p.get('role')=='hardware')
            if obj.get('expected_arrays'): binding(obj['expected_arrays'])
        elif obj['operation']=='rectangular_rail':
            outer=np.array(obj['outer_xy_mm']);inner=np.array(obj['inner_xy_mm'])
            if not (outer.shape==(2,) and inner.shape==(2,) and np.isfinite(outer).all() and np.isfinite(inner).all() and np.all(outer>inner) and np.all(inner>0) and np.isfinite(obj['height_mm']) and obj['height_mm']>0 and np.isfinite(obj.get('bottom_z_mm',0))): raise ContractError('invalid rail dimensions')
        else: raise ContractError('unsupported geometry operation; no implicit Boolean backend')
    for s in cfg.get('socket_sites',[]):
        if not np.isfinite([*s['xy'],s['rotation_deg']]).all(): raise ContractError('invalid site')
    return cfg

def cache_key(cfg):
    validate(cfg)
    # Whole effective config: conservative by design. No selective-cache claim.
    return hashlib.sha256(json.dumps({'adapter_sha256':sha(__file__),'runtime':{'python':platform.python_version(),'numpy':np.__version__,'manifold3d':importlib.metadata.version('manifold3d'),'trimesh':importlib.metadata.version('trimesh')},'effective_config':cfg},sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def literal(parts):
    vv=[];ff=[];offset=0;ranges=[]
    for p in parts:
        v,f=arrays(binding(p['source']));v=transform(v,matrix(p['to_assembly_4x4'],hardware=p.get('role')=='hardware'))
        vv.append(v);ff.append(f+offset);ranges.append({'source':p['source'],'vertex_range':[offset,offset+len(v)],'faces':len(f),'transform':p['to_assembly_4x4']});offset+=len(v)
    return np.concatenate(vv),np.concatenate(ff),ranges

def original_hardware(cfg):
    rec=cfg['original_profile_helper'];p=binding(rec)
    spec=importlib.util.spec_from_file_location('configured_pair_original_profiles',p);g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    implementation=binding(cfg['original_profile_implementation'])
    if Path(g.bc.__file__).resolve()!=implementation: raise ContractError('profile implementation import differs from bound dependency')
    profiles=g.profiles();out={}
    for i,s in enumerate(cfg.get('socket_sites',[])):
        for role in ['socket','peg','roof']:
            m=g.pose(profiles[role],s,z=(-3.6 if role=='peg' else 0));q=g.tri(m)
            out[f'{i}-{role}']=(np.asarray(q.vertices),np.asarray(q.faces,dtype=np.int64))
    return out

def execute(cfg,out):
    validate(cfg);out=Path(out);out.mkdir(parents=True,exist_ok=False)
    report={'scope':'CONFIGURED_ASSEMBLY_ONLY_NOT_PAIR_FIT_OR_STYLE_OR_NATIVE_APPROVAL','claim':cfg['claim'],'design_id':cfg['design_id'],'cache_key':cache_key(cfg),'objects':{},'hardware':{},'print_authorized':False,'publication_authorized':False}
    for obj in cfg['objects']:
        if obj['operation']=='literal_concat': v,f,ranges=literal(obj['parts'])
        else:
            from manifold3d import Manifold
            o=obj['outer_xy_mm'];i=obj['inner_xy_mm'];h=obj['height_mm'];m=Manifold.cube([*o,h],True)-Manifold.cube([*i,h+2],True);m=m.translate([0,0,obj.get('bottom_z_mm',0)+h/2]);q=m.to_mesh64();v=np.asarray(q.vert_properties)[:,:3];f=np.asarray(q.tri_verts,dtype=np.int64);ranges=[]
        rec={'vertices':len(v),'faces':len(f),'array_digest':digest(v,f),'bounds_mm':[v.min(0).tolist(),v.max(0).tolist()],'source_ranges':ranges}
        if obj.get('expected_arrays'):
            ev,ef=arrays(binding(obj['expected_arrays']));rec['exact_expected_arrays']=bool(np.array_equal(v,ev) and np.array_equal(f,ef))
            if not rec['exact_expected_arrays']:
                (out/'FAILED-REPLAY.json').write_text(json.dumps(rec,indent=2)+'\n');raise ContractError(f"exact replay mismatch: {obj['id']}")
        if cfg.get('emit_meshes',False):
            p=out/(obj['id']+'.npz');np.savez_compressed(p,vertices=v,faces=f);rec['emitted']={'path':str(p.resolve()),'sha256':sha(p)}
        report['objects'][obj['id']]=rec
        del v,f
    if cfg.get('socket_sites'):
        for name,(v,f) in original_hardware(cfg).items():
            report['hardware'][name]={'array_digest':digest(v,f),'vertices':len(v),'faces':len(f),'bounds_mm':[v.min(0).tolist(),v.max(0).tolist()]}
            if cfg.get('emit_meshes',False): np.savez_compressed(out/(name+'.npz'),vertices=v,faces=f)
    (out/'REPLAY-REPORT.json').write_text(json.dumps(report,indent=2)+'\n');return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('config');p.add_argument('--out',required=True);a=p.parse_args();cfg=json.loads(Path(a.config).read_text());r=execute(cfg,a.out);print(json.dumps({'report':str(Path(a.out)/'REPLAY-REPORT.json'),'cache_key':r['cache_key'],'objects':list(r['objects'])}))
if __name__=='__main__': main()
