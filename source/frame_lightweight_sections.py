"""Finite actual-triangle plane sections, without plotting/geometry dependencies.

Linework is not a solid-union or universal continuity certificate. Coplanar face
edges and isolated tangent points are retained separately in the raw evidence.
"""
from pathlib import Path
import argparse, hashlib, json
import numpy as np
from frame_lightweight_mesh_preview import png, sha
from frame_storage_budget import check_budget


def section(v, f, axis, level):
    q = v[f]
    ids = np.flatnonzero((q[:, :, axis].min(1) <= level)
                         & (q[:, :, axis].max(1) >= level))
    lines, faces, coplanar, tangent = [], [], [], []
    for fid in ids:
        t = q[fid]
        d = t[:, axis] - level
        if np.all(d == 0):
            coplanar.append(t)
            continue
        pts = [t[j] for j in range(3) if d[j] == 0]
        for j, k in ((0, 1), (1, 2), (2, 0)):
            if (d[j] < 0 < d[k]) or (d[k] < 0 < d[j]):
                pts.append(t[j] + d[j] / (d[j] - d[k]) * (t[k] - t[j]))
        unique = []
        for point in pts:
            if not any(np.array_equal(point, other) for other in unique):
                unique.append(point)
        if len(unique) == 2:
            lines.append(unique); faces.append(fid)
        elif len(unique) == 1:
            tangent.append(unique[0])
        elif len(unique) > 2:
            raise ValueError('Unexpected noncoplanar triangle intersection')
    return (np.asarray(lines, float).reshape(-1, 2, 3), np.asarray(faces, np.int64),
            np.asarray(coplanar, float).reshape(-1, 3, 3), np.asarray(tangent, float).reshape(-1, 3))


def draw(image, lines, horizontal_axis, bounds, color):
    lo, hi = np.array(bounds[0]), np.array(bounds[1])
    h, w = image.shape[:2]
    xy = lines[:, :, [horizontal_axis, 2]]
    xy = (xy - lo) / (hi - lo) * [w - 1, h - 1]
    for p0, p1 in xy:
        count = max(1, int(np.ceil(np.max(np.abs(p1 - p0))))) + 1
        points = np.rint(p0 + np.linspace(0, 1, count)[:, None] * (p1 - p0)).astype(int)
        ok = (points[:, 0] >= 0) & (points[:, 0] < w) & (points[:, 1] >= 0) & (points[:, 1] < h)
        points = points[ok]
        image[points[:, 1], points[:, 0]] = color


def main():
    p = argparse.ArgumentParser(); p.add_argument('--config', required=True)
    config = Path(p.parse_args().config).resolve(); cfg = json.loads(config.read_text())
    check_budget(reserve_bytes=cfg['maximum_output_bytes'])
    if cfg['coordinate_contract'] != 'raw_npz_already_installed_identity':
        raise ValueError('No implicit transforms')
    out = Path(cfg['output']); out.mkdir(parents=True, exist_ok=False)
    arrays, rows, models = {}, [], []
    for model in cfg['meshes']:
        if sha(model['path']) != model['sha256']: raise ValueError('Input hash mismatch')
        with np.load(model['path'], allow_pickle=False) as a: v, f = a['vertices'], a['faces']
        models.append(dict(model, vertices=len(v), faces=len(f)))
        for i, plane in enumerate(cfg['planes']):
            axis, level = plane['axis'], plane['level_mm']
            lines, face_ids, coplanar, tangent = section(v, f, axis, level)
            prefix = model['id'] + '_' + str(i)
            for name, value in [('segments', lines), ('face_ids', face_ids), ('coplanar_triangles', coplanar), ('tangent_points', tangent)]:
                arrays[prefix + '_' + name] = value
            rows.append(dict(model=model['id'], plane=i, segments=len(lines),
                             coplanar_faces=len(coplanar), tangent_points=len(tangent), prefix=prefix))
    raw = out / 'ACTUAL-FINITE-SECTIONS.npz'; np.savez_compressed(raw, **arrays)
    panels = []
    for i, plane in enumerate(cfg['planes']):
        bounds = cfg['plot_bounds_horizontal_z_mm']; lo, hi = np.array(bounds[0]), np.array(bounds[1])
        width = cfg.get('width', 1200); height = int(round(width * (hi[1]-lo[1]) / (hi[0]-lo[0])))
        picture = np.full((height, width, 3), .98)
        horizontal_axis = 1 - plane['axis']
        # Explicit guides only, never included as geometry/solid evidence.
        for z, color in [(0, [.7,.7,.7]), (.36, [.8,.55,.3])]:
            guide = np.zeros((1,2,3)); guide[0,:,horizontal_axis] = [lo[0],hi[0]]; guide[0,:,2] = z
            draw(picture, guide, horizontal_axis, bounds, color)
        for model in cfg['meshes']:
            prefix = model['id'] + '_' + str(i)
            draw(picture, arrays[prefix+'_segments'], horizontal_axis, bounds, model['color'])
            c = arrays[prefix+'_coplanar_triangles']
            if len(c):
                draw(picture, np.concatenate([c[:,[0,1]],c[:,[1,2]],c[:,[2,0]]]), horizontal_axis, bounds, [.8,.2,.3])
        target = out / ('PLANE-' + str(i) + '.png'); png(target, picture)
        panels.append(dict(plane, image=dict(path=str(target.resolve()),sha256=sha(target)),
                           bounds_horizontal_z_mm=bounds, horizontal_axis=horizontal_axis))
    report = dict(scope='FINITE_ACTUAL_TRIANGLE_LINEWORK_NOT_SOLID_UNION_OR_UNIVERSAL_CONTINUITY',
                  config=dict(path=str(config),sha256=sha(config)), producer=dict(path=str(Path(__file__)),sha256=sha(__file__)),
                  coordinate_contract=cfg['coordinate_contract'], models=models, planes=panels, rows=rows,
                  raw=dict(path=str(raw.resolve()),sha256=sha(raw)), coplanar_edges_color='red',
                  guide_scope='Gray Z0 and ochre Z0.36 are labelled guides, not source material; no target boundary is inferred',
                  no_area_or_segment_length_cutoff=True, print_authorized=False)
    (out/'REPORT.json').write_text(json.dumps(report,indent=2)+'\n')
    page=['<!doctype html><meta charset="utf-8"><title>Actual finite sections</title><style>body{font:16px system-ui;max-width:1250px;margin:auto}img{width:100%}</style>',
          '<h1>Actual finite triangle sections</h1><p>True horizontal/Z scale. Gray Z0 and ochre Z0.36 are guides. Red means a whole coplanar triangle edge; other colors identify source parts. Finite linework does not prove a solid union or universal rail continuity.</p>']
    for i, panel in enumerate(panels):
        page += [f'<h2>Plane {i}: {"X" if panel["axis"]==0 else "Y"} = {panel["level_mm"]} mm</h2>',
                 f'<img src="{panel["image"]["path"]}">']
    (out/'Review.html').write_text('\n'.join(page))
    check_budget(reserve_bytes=0)
    print('Saved',len(panels),'finite planes')


if __name__ == '__main__': main()
