"""Apply a declared rigid print pose to NPZ arrays; never rebuild or dispatch.

Uses the existing assembly validator/transform. No automatic bed placement,
scaling, repair, face reordering, merging or selection of a print orientation.
"""
from pathlib import Path
import argparse, json
import numpy as np
import frame_factory_configured_assembly as a


def execute(k, output):
    if k.get('schema') != 'frame-mesh-print-pose/v1' or k.get('source_units') != 'mm':
        raise a.ContractError('explicit millimetre print-pose schema required')
    for rec in k.get('dependencies', []): a.binding(rec)
    source = a.binding(k['source_mesh'])
    t = a.matrix(k['source_to_print_4x4'], hardware=True)
    v, f = a.arrays(source)
    posed = a.transform(v, t)
    if len(v) == 0 or not np.isfinite(posed).all():
        raise a.ContractError('finite nonempty posed vertices required')
    # Exact declared bed placement is required, rather than silently recentering.
    z = k.get('required_minimum_print_z_mm')
    if type(z) not in (float, int) or z != 0 or float(posed[:, 2].min()) != z:
        raise a.ContractError('declared exact bed plane differs from actual minimum')
    out = Path(output).resolve()
    out.mkdir(parents=True, exist_ok=False)
    target = out / 'Print-Pose.npz'
    np.savez_compressed(target, vertices=posed, faces=f)
    rv, rf = a.arrays(target)
    if not (np.array_equal(rv, posed) and np.array_equal(rf, f)):
        raise a.ContractError('saved array readback differs')
    inv = np.eye(4); inv[:3, :3] = t[:3, :3].T
    inv[:3, 3] = -inv[:3, :3] @ t[:3, 3]
    report = dict(
        status='EXACT_ORDERED_ARRAYS_DECLARED_RIGID_PRINT_POSE_ONLY',
        source_mesh=k['source_mesh'], source_to_print_4x4=t.tolist(),
        producer=dict(path=str(Path(__file__).resolve()), sha256=a.sha(__file__)),
        shared_transform=dict(path=str(Path(a.__file__).resolve()), sha256=a.sha(a.__file__)),
        dependencies=k.get('dependencies', []),
        print_mesh=dict(path=str(target), sha256=a.sha(target)),
        vertices=len(v), faces=len(f), ordered_faces_exact=True,
        ordered_vertices_exact_declared_transform=True,
        source_bounds_mm=[v.min(0).tolist(), v.max(0).tolist()],
        print_bounds_mm=[rv.min(0).tolist(), rv.max(0).tolist()],
        maximum_inverse_float_rounding_mm=float(np.abs(a.transform(posed, inv)-v).max()),
        geometry_rebuilt=False, profile_scaled=False, native_executed=False,
        print_authorized=False, publication_authorized=False,
        scope='Array transport only; no physical fit, path, sculpture or manufacturing approval.')
    (out/'POSE-REPORT.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args(); print(json.dumps(execute(json.loads(args.config.read_text()), args.output)))
