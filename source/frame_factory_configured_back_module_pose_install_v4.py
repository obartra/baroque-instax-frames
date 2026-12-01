"""Explicit v3 whole-platform installation for all-component exact source clip.

Legacy pose/clip-v2 adapters remain unchanged.
Whole-platform rigid-install wrapper for the existing configured back.

Canonical construction, tail order and complete original hardware stay in the
bound existing adapter. This wrapper never changes axes piecemeal, scales a
profile, copies a finished back, or qualifies an installed pair.
"""
from pathlib import Path
import argparse,json
import numpy as np
import shapely
from shapely.affinity import affine_transform
from manifold3d import Manifold
import frame_factory_configured_assembly as a
import frame_factory_configured_back_module_pose_clip_v4 as back
import frame_factory_back_invariants_module_pose_v2 as invariants


def transform(v,t):
    return np.column_stack([v[:,0]*t[j,0]+v[:,1]*t[j,1]+v[:,2]*t[j,2]+t[j,3]for j in range(3)])


def resolved(k):
    if k.get('schema')!='frame-configured-back-rigid-install-all-component-clip-module-pose-v4/v1':raise a.ContractError('explicit whole-platform pose schema required')
    for rec in k['dependencies']:a.binding(rec)
    if a.sha(back.__file__)!=k['canonical_producer']['sha256']or str(Path(back.__file__).resolve())!=str(a.binding(k['canonical_producer'])):raise a.ContractError('frozen canonical constructor required')
    c=json.loads(a.binding(k['canonical_config']).read_text());master=back.validate(c)
    t=a.matrix(k['canonical_to_installed_4x4'],hardware=True)
    if not np.array_equal(t[2],[0,0,1,0])or not np.array_equal(t[:2,2],[0,0]):raise a.ContractError('bed-preserving whole XY rigid installation only')
    room=np.array(invariants.plans(c,master)['room'].exterior.coords);rv=transform(np.c_[room,np.zeros(len(room))],t);size=np.ptp(rv[:,:2],axis=0)
    if not np.allclose(size,k['installed_room_mm'][:2],rtol=0,atol=1e-12)or k['installed_room_mm'][2]!=1.2:raise a.ContractError('installed room must be transported complete canonical room, not redefined')
    return c,master,t


def preflight(k):
    c,master,t=resolved(k);plans,report=invariants.resolve(c,master)
    if not report['pass']:raise a.ContractError('canonical necessary invariants failed')
    inv=np.eye(4);inv[:3,:3]=t[:3,:3].T;inv[:3,3]=-np.array([sum(inv[j,i]*t[i,3]for i in range(3))for j in range(3)])
    aff=[t[0,0],t[0,1],t[1,0],t[1,1],t[0,3],t[1,3]];iaff=[inv[0,0],inv[0,1],inv[1,0],inv[1,1],inv[0,3],inv[1,3]];transport=[]
    for name,value in plans.items():
        items=value if isinstance(value,list)else[value]
        for i,p in enumerate(items):
            installed=affine_transform(p,aff);restored=affine_transform(installed,iaff)
            transport.append(dict(plan=name,index=i,canonical_bounds=list(p.bounds),installed_bounds=list(installed.bounds),full_plan_inverse_exact=bool(p.equals_exact(restored,0)),canonical_area_mm2=p.area,installed_area_mm2=installed.area))
    pv,pf=a.arrays(a.binding(master['peg']));iv=transform(pv,t);roundtrip=transform(iv,inv)
    points={name:transform(np.array([[*c[name],0.]]),t)[0,:2].tolist()for name in ['image_center_xy','room_center_xy']}
    return dict(scope='RIGID_INSTALL_AND_CANONICAL_PLANAR_PREFLIGHT_ONLY_NO_BODY',canonical_config=k['canonical_config'],canonical_producer=k['canonical_producer'],canonical_to_installed_4x4=t.tolist(),installed_room_mm=k['installed_room_mm'],installed_datums=points,canonical_necessary_invariants=report,complete_plan_transport=transport,original_hardware=dict(manifest=c['platform']['canonical_profile_manifest'],peg=master['peg'],socket=master['socket'],full_peg_vertices=len(pv),full_peg_faces=len(pf),canonical_height_mm=float(np.ptp(pv[:,2])),installed_height_mm=float(np.ptp(iv[:,2])),inverse_vertex_array_exact=bool(np.array_equal(pv,roundtrip)),faces_reindexed=False,profile_scaled=False),tail_patches=c['tail_patches'],tail_order='Existing canonical adapter applies rigid-stock tails before final full original spring/peg union. Whole finished mechanical graph then gets ONE rigid installation transform.',construction_or_native_executed=False,fit_or_style_approved=False,print_authorized=False)


def build(k,clip_evidence_dir):
    c,master,t=resolved(k);g,parts=back.build(c,clip_evidence_dir)
    installed={name:value.transform(t[:3,:])if isinstance(value,Manifold)else value for name,value in parts.items()}
    for name,value in installed.items():
        if isinstance(value,Manifold):g.check(value)
    return g,installed


def execute(k,out):
    """Only called by a separately released future body trial."""
    out=Path(out);out.mkdir(parents=True,exist_ok=False);g,parts=build(k,out/'clip-evidence');v,f=g.tri(parts['back']);p=out/'ACTUAL-CONSTRUCTED-INSTALLED-BACK.npz';np.savez_compressed(p,vertices=v,faces=f)
    report=dict(scope='NEW_CONSTRUCTED_RIGID_INSTALLED_BACK_ONLY_NOT_APPROVAL',actual_result=dict(path=str(p.resolve()),sha256=a.sha(p)),producer=dict(path=str(Path(__file__).resolve()),sha256=a.sha(__file__)),canonical_config=k['canonical_config'],canonical_to_installed_4x4=k['canonical_to_installed_4x4'],vertices=len(v),faces=len(f),bounds_mm=[v.min(0).tolist(),v.max(0).tolist()],finished_back_used_as_input=False,all_parts_received_same_whole_rigid_pose=True,print_authorized=False)
    (out/'CONSTRUCTION-REPORT.json').write_text(json.dumps(report,indent=2)+'\n');return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('config',type=Path);p.add_argument('--preflight-output',type=Path);p.add_argument('--construct-output',type=Path);args=p.parse_args()
    if bool(args.preflight_output)==bool(args.construct_output):p.error('Choose exactly one explicit preflight or separately released construction output')
    k=json.loads(args.config.read_text())
    if args.preflight_output:
        if args.preflight_output.exists():raise a.ContractError('Preserve prior preflight')
        args.preflight_output.write_text(json.dumps(preflight(k),indent=2,allow_nan=False)+'\n')
    else:execute(k,args.construct_output)
