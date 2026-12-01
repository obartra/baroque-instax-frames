#!/usr/bin/env python3
"""Check finite/equivalent orthographic renderer inputs, not rendered appearance."""
import argparse
import hashlib
import json
from pathlib import Path
import warnings

import numpy as np
import trimesh
from render_utils import camera


def binding(path):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def run(config, output):
    config, output = Path(config), Path(output)
    if output.exists():
        raise ValueError('Preserve existing numeric checks; choose a fresh output')
    data = json.loads(config.read_text())
    rows = []
    for subject in data['subjects']:
        actual = binding(subject['path'])
        if actual['sha256'] != subject['sha256']:
            raise ValueError('Stale subject')
        with np.load(actual['path'], allow_pickle=False) as arrays:
            mesh = trimesh.Trimesh(arrays['vertices'], arrays['faces'], process=False)
        normals, triangles = mesh.face_normals, mesh.triangles
        if not np.isfinite(normals).all() or not np.isfinite(triangles).all():
            raise ValueError('Nonfinite geometry')
        for view in data['views']:
            eye, u, v, transform = camera(view['elevation'], view['azimuth'])
            light = np.asarray(view.get('light_direction', -.36*u+.48*v+.80*eye), float)
            if light.shape != (3,) or not np.isfinite(light).all() or np.linalg.norm(light) == 0:
                raise ValueError('Invalid light')
            light /= np.linalg.norm(light)
            half = light + eye
            if np.linalg.norm(half) == 0:
                raise ValueError('Degenerate half vector')
            half /= np.linalg.norm(half)
            with warnings.catch_warnings(record=True) as captured:
                warnings.simplefilter('always')
                products = [normals @ axis for axis in (eye, light, half)]
                projected = triangles @ transform
            explicit = [np.sum(normals*axis, axis=1) for axis in (eye, light, half)]
            alternate = np.einsum('...i,ij->...j', triangles, transform)
            finite = all(np.isfinite(x).all() for x in products + [projected])
            cull_equal = np.array_equal(products[0] > .0001, explicit[0] > .0001)
            dot_delta = max(float(np.max(np.abs(a-b), initial=0)) for a, b in zip(products, explicit))
            projection_delta = float(np.max(np.abs(projected-alternate), initial=0))
            passed = finite and cull_equal and dot_delta <= 1e-14 and projection_delta <= 1e-12
            rows.append({'subject': actual, 'view': view, 'finite': finite,
                         'cull_equal_explicit': cull_equal, 'max_dot_delta': dot_delta,
                         'max_projection_delta': projection_delta, 'passed': passed,
                         'runtime_warnings': [str(x.message) for x in captured]})
    passed = bool(rows) and all(x['passed'] for x in rows)
    report = {'status': 'FINITE_EQUIVALENT_INPUTS' if passed else 'NUMERIC_CHECK_FAILED',
              'config': binding(config), 'producer': binding(__file__),
              'renderer': binding(Path(__file__).with_name('critic_mesh_renderer.py')),
              'camera_helper': binding(Path(__file__).with_name('render_utils.py')),
              'rows': rows, 'limits': 'Orthographic arrays/culling only. Does not validate rasterizer, appearance, source preservation or physical output.',
              'print_authorized': False}
    output.write_text(json.dumps(report, indent=2)+'\n')
    if not passed:
        raise ValueError('Numeric check failed; report retained')
    return {'checks': len(rows), 'status': report['status'], 'output': str(output)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.config, args.output), indent=2))
