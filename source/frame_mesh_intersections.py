#!/usr/bin/env python3
"""Read-only MeshLab face-intersection selection, not an exact geometry proof.

Retains every selected and degenerate face. Never repairs, deletes, welds,
remeshes or excuses a baseline defect. Compare exact current/control arrays
and inspect reported contacts before drawing a manufacturing conclusion.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import time

import numpy as np
import pymeshlab


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def select(vertices, faces):
    v, f = np.asarray(vertices), np.asarray(faces)
    if (v.ndim != 2 or v.shape[1] != 3 or v.dtype.kind != 'f' or
            v.dtype.itemsize not in (4, 8) or not len(v) or not np.isfinite(v).all() or
            f.ndim != 2 or f.shape[1] != 3 or not len(f) or
            not np.issubdtype(f.dtype, np.integer) or f.min() < 0 or
            f.max() >= len(v) or f.max() > np.iinfo(np.int32).max):
        raise ValueError('Finite real IEEE32/64 vertices and valid int32-range integer faces required.')
    v = np.array(v, dtype=np.float64, order='C', copy=True)
    f = np.array(f, dtype=np.int32, order='C', copy=True)
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(vertex_matrix=v, face_matrix=f))
    ms.apply_filter('compute_selection_by_self_intersections_per_face')
    out = ms.current_mesh()
    if not np.array_equal(out.vertex_matrix(), v) or not np.array_equal(out.face_matrix(), f):
        raise ValueError('Consumer changed/reordered source arrays; face correspondence is invalid.')
    selected = np.asarray(out.face_selection_array(), bool)
    if selected.shape != (len(f),):
        raise ValueError('Consumer selection is not aligned with every input face.')
    area2 = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    if not np.isfinite(area2).all():
        raise ValueError('Nonfinite triangle metric; no output classification.')
    return np.flatnonzero(selected), np.flatnonzero(area2 == 0)


def run(mesh, directory):
    mesh, directory = Path(mesh).resolve(), Path(directory).resolve()
    if directory.exists():
        raise ValueError('Preserve prior diagnostic; choose a new output directory.')
    before = digest(mesh)
    with np.load(mesh, allow_pickle=False) as data:
        v, f = data['vertices'], data['faces']
    started = time.monotonic()
    selected, zero = select(v, f)
    if digest(mesh) != before:
        raise ValueError('Source file changed during diagnosis.')
    directory.mkdir(parents=True)
    indices = directory / 'ALL-FACE-INDICES.npz'
    np.savez_compressed(indices, selected_face_ids=selected, zero_area_face_ids=zero)
    report = {'status': 'FINITE_PRECISION_INTERSECTION_DIAGNOSTIC_NOT_APPROVAL',
              'mesh': {'path': str(mesh), 'sha256': before},
              'producer': {'path': str(Path(__file__).resolve()), 'sha256': digest(__file__)},
              'packages': {n: importlib.metadata.version(n) for n in ('pymeshlab', 'numpy')},
              'vertices': len(v), 'faces': len(f), 'selected_faces': len(selected),
              'zero_area_faces': len(zero), 'seconds': time.monotonic() - started,
              'input_arrays_retained_exactly': True,
              'all_indices': {'path': str(indices), 'sha256': digest(indices)},
              'limits': ['MeshLab numerical face selection, not an exact-arithmetic or global solid-validity certificate.',
                         'Known positive coplanar-overlap control is NOT selected by this filter. Coplanar/near-coplanar overlaps require a separate method.',
                         'No area filter, baseline waiver or deletion. Selected faces require contact classification.',
                         'No selected faces does not establish wall thickness, adhesion, printability or appearance.'],
              'print_authorized': False, 'publication_authorized': False}
    (directory / 'REPORT.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mesh', type=Path, required=True)
    p.add_argument('--directory', type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(run(args.mesh, args.directory), indent=2))
