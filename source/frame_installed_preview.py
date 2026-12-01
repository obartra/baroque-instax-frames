#!/usr/bin/env python3
"""Render unchanged frame parts with declared virtual film; never proves fit."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
import trimesh
from critic_mesh_renderer import render
from render_utils import camera, plt


def binding(path):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def run(config, output):
    config, output = Path(config), Path(output)
    data = json.loads(config.read_text())
    if output.exists():
        raise ValueError('Choose a fresh output; preserve earlier previews')
    parts, colors, inputs = [], [], []
    for subject in data['subjects']:
        actual = binding(subject['path'])
        if actual['sha256'] != subject['sha256']:
            raise ValueError('Stale subject')
        with np.load(actual['path'], allow_pickle=False) as a:
            mesh = trimesh.Trimesh(a['vertices'], a['faces'], process=False)
        color = np.asarray(subject['color'], float)
        if not np.isfinite(mesh.vertices).all() or color.shape != (3,) or not np.isfinite(color).all() or np.any((color < 0) | (color > 1)):
            raise ValueError('Invalid mesh or color')
        parts.append(mesh); colors.append(color); inputs.append(actual)
    sheet = data['film']
    dims = np.asarray([*sheet['sheet_xy_mm'], sheet['thickness_mm']], float)
    image_dims = np.asarray(sheet['image_xy_mm'], float)
    center = np.asarray(sheet['sheet_center_xy'], float)
    image_center = np.asarray(sheet['image_center_xy'], float)
    floor = float(sheet['floor_z_mm'])
    if dims.shape != (3,) or image_dims.shape != (2,) or center.shape != (2,) or image_center.shape != (2,) or not np.isfinite(np.r_[dims, image_dims, center, image_center, floor]).all() or np.any(dims <= 0) or np.any(image_dims <= 0):
        raise ValueError('Invalid virtual film dimensions/pose')
    if np.any(np.abs(image_center-center)+image_dims/2 > dims[:2]/2):
        raise ValueError('Image lies outside the declared sheet')
    film = trimesh.creation.box(extents=dims)
    film.apply_translation([*center, floor+dims[2]/2])
    parts.append(film); colors.append(np.array([.98, .98, .96]))
    ink = []
    palette = [[.37,.50,.54], [.63,.70,.65], [.75,.65,.50], [.43,.57,.61]]
    for (sx, sy), color in zip(itertools.product([-1, 1], repeat=2), palette):
        x0, x1 = sorted([image_center[0], image_center[0]+sx*image_dims[0]/2])
        y0, y1 = sorted([image_center[1], image_center[1]+sy*image_dims[1]/2])
        z = floor+dims[2]+1e-5
        mesh = trimesh.Trimesh([[x0,y0,z],[x1,y0,z],[x1,y1,z],[x0,y1,z]], [[0,1,2],[0,2,3]], process=False)
        parts.append(mesh); colors.append(np.asarray(color)); ink.append(mesh)
    output.mkdir(parents=True, exist_ok=False)
    for name, mesh in [('VIRTUAL-FILM',film), ('VIRTUAL-IMAGE',trimesh.util.concatenate(ink))]:
        np.savez_compressed(output/(name+'.npz'), vertices=mesh.vertices, faces=mesh.faces)
    rows = []
    all_vertices = np.vstack([m.vertices for m in parts])
    for view in data['views']:
        name = view['name']
        if name != Path(name).name or name in ('.', '..'):
            raise ValueError('Invalid view name')
        e, az = float(view['elevation']), float(view['azimuth'])
        if not np.isfinite([e,az]).all():
            raise ValueError('Invalid camera')
        projected = np.einsum('ij,jk->ik', all_vertices, camera(e,az)[3])
        lo, hi = projected[:,:2].min(0)-3, projected[:,:2].max(0)+3
        fig, ax = plt.subplots(figsize=(10,9), dpi=135)
        render(ax, list(zip(parts,colors)), e, az, limits=(lo,hi), width=1050)
        fig.suptitle(data['title']+' · '+name, fontsize=13)
        fig.text(.5,.035, 'Actual unchanged meshes with declared virtual uncut film and colored image.\nDevelopment preview only; no fit, all-angle masking, manufacture or print approval.', ha='center', fontsize=9)
        fig.tight_layout(rect=[0,.075,1,.94]); path=output/(name+'.png')
        fig.savefig(path); plt.close(fig)
        rows.append({'id':name, 'camera':[e,az], 'projected_limits_mm':[lo.tolist(),hi.tolist()], 'image':binding(path)})
    report={'status':'ACTUAL_MESH_VIRTUAL_FILM_PREVIEW_NOT_APPROVAL', 'config':binding(config),
            'producer':binding(__file__), 'renderer':binding(Path(__file__).with_name('critic_mesh_renderer.py')),
            'camera_helper':binding(Path(__file__).with_name('render_utils.py')), 'subjects':inputs,
            'film':sheet, 'virtual_film':binding(output/'VIRTUAL-FILM.npz'), 'virtual_image':binding(output/'VIRTUAL-IMAGE.npz'),
            'ink_visualization_offset_mm':1e-5, 'views':rows, 'print_authorized':False}
    (output/'NEUTRAL-INSTALLED-PREVIEW.json').write_text(json.dumps(report,indent=2)+'\n')
    return {'output':str(output), 'views':len(rows), 'print_authorized':False}


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,required=True); p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(); print(json.dumps(run(a.config,a.output),indent=2))
