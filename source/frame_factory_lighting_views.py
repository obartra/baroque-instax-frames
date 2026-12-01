#!/usr/bin/env python3
"""Render matched whole-mesh lighting comparisons; never grants approval."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import sys

import numpy as np
import trimesh
from critic_mesh_renderer import render
from render_utils import camera, plt


def binding(path):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def run(config, output, numeric_checks=False):
    config, output = Path(config).resolve(), Path(output).resolve()
    data = json.loads(config.read_text())
    bounds = np.asarray(data['world_bounds_mm'], dtype=float)
    if bounds.shape != (2, 3) or not np.isfinite(bounds).all() or np.any(bounds[1] <= bounds[0]):
        raise ValueError('Expected finite, ordered world bounds')
    meshes = []
    inputs = []
    compositions = []
    for subject in data['subjects']:
        parts = subject.get('parts')
        if parts is not None and (not isinstance(parts, list) or not parts):
            raise ValueError('Expected nonempty material parts')
        items, records = [], []
        for part in parts if parts is not None else [subject]:
            actual = binding(part['path'])
            if actual['sha256'] != part['sha256']:
                raise ValueError('Stale subject: ' + actual['path'])
            with np.load(actual['path'], allow_pickle=False) as source:
                vertices, faces = source['vertices'], source['faces']
                if vertices.ndim != 2 or vertices.shape[1] != 3 or not np.isfinite(vertices).all():
                    raise ValueError('Invalid vertices')
                mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
            color = np.asarray(part['color'] if parts is not None else [.68] * 3, float)
            if color.shape != (3,) or not np.isfinite(color).all() or np.any((color < 0) | (color > 1)):
                raise ValueError('Expected finite RGB material in0..1')
            if not np.array_equal(mesh.vertices, vertices) or not np.array_equal(mesh.faces, faces):
                raise ValueError('Loading changed actual mesh arrays')
            items.append((mesh, color)); inputs.append(actual)
            records.append({**actual, 'color': color.tolist(), 'vertices': len(vertices),
                            'faces': len(faces), 'source_arrays_exact': True,
                            'transform': 'identity; no vertex/face edits'})
        meshes.append((subject['label'], items))
        compositions.append({'label': subject['label'], 'parts': records})
    if not meshes or not data['views']:
        raise ValueError('At least one subject and view required')
    for view in data['views']:
        if view['name'] != Path(view['name']).name or view['name'] in ('.', '..'):
            raise ValueError('Invalid view name')
        values = [view['elevation'], view['azimuth']]
        if not np.isfinite(values).all():
            raise ValueError('Invalid camera')
        light = view.get('light_direction')
        if light is not None:
            light = np.asarray(light, dtype=float)
            if light.shape != (3,) or not np.isfinite(light).all() or np.linalg.norm(light) == 0:
                raise ValueError('Invalid light')
    if len({x['name'] for x in data['views']}) != len(data['views']):
        raise ValueError('Duplicate view names')
    output.mkdir(parents=True, exist_ok=False)
    corners = np.asarray(list(itertools.product(*zip(bounds[0], bounds[1]))))
    views = []
    numeric = []
    for view in data['views']:
        elevation, azimuth = view['elevation'], view['azimuth']
        projected = corners @ camera(elevation, azimuth)[3]
        limits = projected[:, :2].min(0) - .5, projected[:, :2].max(0) + .5
        fig, axes = plt.subplots(1, len(meshes), figsize=(6 * len(meshes), 6),
                                 dpi=135, squeeze=False)
        for axis, (label, items) in zip(axes.flat, meshes):
            buffers = render(axis, items, elevation, azimuth,
                             limits=limits, width=1100, light_direction=view.get('light_direction'),
                             return_buffers=numeric_checks)
            if numeric_checks:
                rgb, depth = buffers['rgb'], buffers['depth']
                valid = (np.isfinite(rgb).all() and np.all((rgb >= 0) & (rgb <= 1))
                         and not np.isnan(depth).any() and not np.isposinf(depth).any())
                numeric.append({'view': view['name'], 'subject': label, 'passed': bool(valid),
                                'rgb_min': float(rgb.min()), 'rgb_max': float(rgb.max()),
                                'finite_depth_pixels': int(np.isfinite(depth).sum()),
                                'background_negative_infinity_expected': True})
                if not valid:
                    raise ValueError('Nonfinite/invalid renderer buffers')
            axis.set_title(label)
        fig.suptitle('UNAPPROVED / actual whole triangles / matched camera, scale and light\n' + view['name'])
        fig.tight_layout()
        image = output / (view['name'] + '.png')
        fig.savefig(image)
        plt.close(fig)
        views.append({**view, 'camera_limits_mm': [x.tolist() for x in limits], 'image': binding(image)})
    manifest = {'scope': __doc__, 'config': binding(config), 'subjects': inputs,
                'producer': binding(__file__),
                'helpers': [binding(Path(__file__).with_name(name)) for name in
                            ('critic_mesh_renderer.py', 'render_utils.py')],
                'argv': [sys.executable, str(Path(__file__).resolve()), '--config', str(config),
                         '--output', str(output)],
                'views': views, 'print_authorized': False}
    if any('parts' in subject for subject in data['subjects']) or numeric_checks:
        manifest['literal_subject_compositions'] = compositions
        manifest['numeric_buffer_checks'] = numeric
        manifest['numeric_limits'] = ('Finite RGB/depth buffers and exact loaded arrays only; '
                                      'not raster correctness, appearance or approval.')
        if numeric_checks:
            manifest['argv'].append('--numeric-checks')
    (output / 'MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return {'output': str(output), 'images': len(views), 'print_authorized': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--numeric-checks', action='store_true')
    args = parser.parse_args()
    print(json.dumps(run(args.config, args.output, args.numeric_checks), indent=2))
