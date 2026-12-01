#!/usr/bin/env python3
"""Render raw plane sections of complete meshes; no geometry repair or approval."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import trimesh
from matplotlib.collections import LineCollection
from frame_factory_lighting_views import binding
from render_utils import plt


def run(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    data = json.loads(config.read_text())
    subjects = []
    for subject in data['subjects']:
        if binding(subject['path'])['sha256'] != subject['sha256']:
            raise ValueError('Stale subject')
        with np.load(subject['path'], allow_pickle=False) as source:
            subjects.append((subject['label'], trimesh.Trimesh(
                source['vertices'], source['faces'], process=False)))
    names = [group['name'] for group in data['groups']]
    if len(set(names)) != len(names) or any(not name or name != Path(name).name for name in names):
        raise ValueError('Invalid or duplicate group name')
    for group in data['groups']:
        if group['axis'] not in (0, 1) or not group['levels_mm']:
            raise ValueError('Expected X or Y sections')
        if not np.isfinite(group['levels_mm']).all():
            raise ValueError('Invalid plane level')
    output.mkdir(parents=True, exist_ok=False)
    evidence, rows, raw = [], [], {}
    for gi, group in enumerate(data['groups']):
        axis = group['axis']
        fig, axes = plt.subplots(len(group['levels_mm']), len(subjects),
                                 figsize=(6 * len(subjects), 3 * len(group['levels_mm'])),
                                 dpi=135, squeeze=False)
        for pi, level in enumerate(group['levels_mm']):
            normal, origin = np.zeros(3), np.zeros(3)
            normal[axis], origin[axis] = 1, level
            for si, (label, mesh) in enumerate(subjects):
                segments, face_ids = trimesh.intersections.mesh_plane(
                    mesh, normal, origin, return_faces=True)
                key = f'g{gi}_p{pi}_s{si}'
                raw[key + '_segments'], raw[key + '_face_ids'] = segments, face_ids
                ax = axes[pi, si]
                ax.add_collection(LineCollection(segments[:, :, [1 - axis, 2]],
                                                 colors='#3d444d', linewidths=.65))
                ax.set_xlim(group['horizontal_limits_mm'])
                ax.set_ylim(group['z_limits_mm'])
                ax.set_aspect('equal')
                ax.grid(alpha=.2)
                ax.set_title(f'{label} / {"XY"[axis]}={level:g} mm')
                ax.set_xlabel('YX'[axis] + ' mm')
                ax.set_ylabel('Z mm')
                rows.append({'key': key, 'group': group['name'], 'subject': label,
                             'axis': axis, 'level_mm': level, 'segments': len(segments)})
        fig.suptitle('UNAPPROVED / raw full-mesh intersections, equal physical axes\n' + group['name'])
        fig.tight_layout()
        image = output / (group['name'] + '.png')
        fig.savefig(image)
        plt.close(fig)
        evidence.append(binding(image))
    archive = output / 'RAW-FULL-MESH-SECTIONS.npz'
    np.savez_compressed(archive, **raw)
    helpers = [Path(__file__).with_name(x) for x in
               ('frame_factory_lighting_views.py', 'render_utils.py')]
    manifest = {'scope': __doc__, 'config': binding(config), 'subjects': data['subjects'],
                'producer': binding(__file__), 'helpers': [binding(x) for x in helpers],
                'argv': [sys.executable, str(Path(__file__).resolve()), '--config', str(config),
                         '--output', str(output)],
                'section_extraction': 'trimesh.intersections.mesh_plane; full input meshes, no pruning. '
                                      'Displayed windows only crop plots. Coplanar-face conventions are '
                                      'those of the extractor; these finite planes do not certify a solid.',
                'rows': rows, 'raw_sections': binding(archive), 'images': evidence,
                'print_authorized': False}
    (output / 'MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return {'output': str(output), 'images': len(evidence), 'print_authorized': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.config, args.output), indent=2))
