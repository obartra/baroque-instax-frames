"""Check explicit positive additions against unchanged protected operands.

This does not import or qualify the source frame, run a source Boolean, or
establish native bearing. Raw intersection meshes are retained before verdicts.
"""
import argparse
import hashlib
import json
from pathlib import Path

import manifold3d as m
import numpy as np
from shapely import from_wkb, to_wkb
from shapely.ops import unary_union
from shapely.geometry import Polygon


def bind(p):
    p = Path(p).absolute()
    return dict(path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest())


def save(p, d):
    Path(p).write_text(json.dumps(d, indent=2) + '\n')


def checked(b):
    assert bind(b['path']) == b, 'Changed input: ' + b['path']
    return Path(b['path'])


def arrays(b):
    with np.load(checked(b)) as a:
        vk = 'V' if 'V' in a else 'vertices'
        fk = 'F' if 'F' in a else 'faces'
        return np.asarray(a[vk], dtype=np.float64), np.asarray(a[fk], dtype=np.uint64)


def body(v, f):
    return m.Manifold(m.Mesh64(v, f))


def run(config):
    config = Path(config)
    k = json.loads(config.read_text())
    out = Path(k['output_directory'])
    assert not out.exists(), 'Fresh output required'
    out.mkdir(parents=True)
    save(out / 'ENTRY.json', dict(config=bind(config), producer=bind(__file__), scope=k['scope']))
    results = []
    for s in k['stocks']:
        v, f = arrays(s['mesh'])
        stock = body(v, f)
        zero = np.flatnonzero(np.all(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) == 0, axis=1))
        np.savez_compressed(out / (s['name'] + '-ALL-ZERO-FACE-IDS.npz'), face_ids=zero)
        entry = dict(name=s['name'], mesh=s['mesh'], vertices=len(v), faces=len(f),
                     bounds=[v.min(axis=0).tolist(), v.max(axis=0).tolist()],
                     kernel_status=str(stock.status()), zero_face_ids=zero.tolist(), checks=[])
        save(out / (s['name'] + '-INPUT-READBACK.json'), entry)
        assert stock.status() == m.Error.NoError, 'Input kernel representation failed'
        for negative in k['negative_meshes']:
            nv, nf = arrays(negative['mesh'])
            nb = [nv.min(axis=0), nv.max(axis=0)]
            separated = bool(np.any(v.max(axis=0) < nb[0]) or np.any(nb[1] < v.min(axis=0)))
            row = dict(name=negative['name'], mesh=negative['mesh'], negative_bounds=[x.tolist() for x in nb], strictly_disjoint_AABB=separated)
            if separated:
                row.update(empty=True, method='Strict AABB separation; no kernel intersection needed')
            else:
                neg = body(nv, nf)
                row['negative_kernel_status'] = str(neg.status())
                assert neg.status() == m.Error.NoError
                hit = stock ^ neg
                raw = hit.to_mesh64()
                target = out / (s['name'] + '-' + negative['name'] + '-ALL-RAW-INTERSECTION.npz')
                np.savez_compressed(target, V=np.asarray(raw.vert_properties)[:, :3], F=np.asarray(raw.tri_verts))
                row.update(raw=bind(target), kernel_status=str(hit.status()), empty=hit.is_empty(), volume_mm3=hit.volume())
            entry['checks'].append(row)
            save(out / (s['name'] + '-PROGRESS.json'), entry)
        # All triangle projections, including degenerate zero-area boundary cases,
        # remain in the union; no positive-area cutoff is applied.
        projected = unary_union([Polygon(v[t, :2]) for t in f])
        for negative in k['negative_projections']:
            p = checked(negative['geometry'])
            ng = from_wkb(p.read_bytes())
            hit = projected.intersection(ng)
            target = out / (s['name'] + '-' + negative['name'] + '-ALL-RAW-INTERSECTION.wkb')
            target.write_bytes(to_wkb(hit))
            entry['checks'].append(dict(name=negative['name'], geometry=negative['geometry'],
                                       raw=bind(target), empty=hit.is_empty, area_mm2=hit.area,
                                       length_mm=hit.length, geometry_type=hit.geom_type))
            save(out / (s['name'] + '-PROGRESS.json'), entry)
        results.append(entry)
    raw = dict(status='RAW_ALL_PROTECTED_INTERSECTIONS_SAVED', config=bind(config), producer=bind(__file__), stocks=results,
               source_imported=False, source_Boolean=False, native_executed=False,
               print_authorized=False, publication_authorized=False, scope=k['scope'])
    save(out / 'RAW-RESULT-BEFORE-VERDICT.json', raw)
    raw['status'] = 'PASS_LITERAL_EMPTY_PROTECTED_INTERSECTIONS' if all(c['empty'] for s in results for c in s['checks']) else 'HOLD_NONEMPTY_PROTECTED_INTERSECTION'
    save(out / 'REPORT.json', raw)
    return bind(out / 'REPORT.json')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--config', required=True)
    print(json.dumps(run(p.parse_args().config), indent=2))
