"""Display-only exact planar material partition for installed NPZ triangles.

Source files stay untouched. Facets crossing the color plane are clipped and
triangulated on their original plane; no caps, extrusion or smoothing is added.
"""
from pathlib import Path
import argparse, json, time
import numpy as np
from frame_lightweight_mesh_preview import Mesh, Sink, renderer, png, sha
from frame_storage_budget import check_budget


class Facets:
    def __init__(self, triangles):
        self.triangles = np.asarray(triangles, dtype=float).reshape(-1, 3, 3)
        n = np.cross(self.triangles[:, 1] - self.triangles[:, 0],
                     self.triangles[:, 2] - self.triangles[:, 0])
        lengths = np.linalg.norm(n, axis=1)
        self.face_normals = np.divide(n, lengths[:, None], out=np.zeros_like(n),
                                      where=lengths[:, None] != 0)
        self.triangles_center = self.triangles.mean(axis=1)


def clipped(triangle, plane, lower):
    polygon = []
    for a, b in zip(triangle, np.roll(triangle, -1, axis=0)):
        inside_a = a[2] <= plane if lower else a[2] >= plane
        inside_b = b[2] <= plane if lower else b[2] >= plane
        if inside_a:
            polygon.append(a)
        if inside_a != inside_b:
            if a[2] == plane:
                point = a.copy()
            elif b[2] == plane:
                point = b.copy()
            else:
                point = a + (plane - a[2]) / (b[2] - a[2]) * (b - a)
                point[2] = plane
            polygon.append(point)
    # Exact repeated vertices at an existing plane vertex carry no area.
    clean = []
    for p in polygon:
        if not clean or not np.array_equal(p, clean[-1]):
            clean.append(p)
    if len(clean) > 1 and np.array_equal(clean[0], clean[-1]):
        clean.pop()
    return [np.array([clean[0], clean[i], clean[i+1]]) for i in range(1, len(clean)-1)]


def partition(triangles, plane):
    lo, hi = triangles[:, :, 2].min(1), triangles[:, :, 2].max(1)
    lower = hi <= plane  # Entirely coplanar source faces belong to lower once.
    upper = (lo >= plane) & ~lower
    crosses = ~(lower | upper)
    result = []
    for side, keep in ((True, lower), (False, upper)):
        fragments = [t for tri in triangles[crosses] for t in clipped(tri, plane, side)]
        result.append(np.concatenate([triangles[keep], np.asarray(fragments).reshape(-1,3,3)]))
    return result, dict(source_faces=len(triangles), crossing_source_faces=int(crosses.sum()),
                       lower_display_faces=len(result[0]), upper_display_faces=len(result[1]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True)
    args = parser.parse_args()
    config = Path(args.config).resolve(); cfg = json.loads(config.read_text())
    check_budget(reserve_bytes=cfg.get('maximum_output_bytes', 4_194_304))
    if cfg['coordinate_contract'] != 'raw_npz_already_installed_identity':
        raise ValueError('Installed coordinates required')
    out = Path(cfg['output']); out.mkdir(parents=True, exist_ok=True)
    env, helpers = renderer(); meshes = {}; bindings = []
    for row in cfg['meshes']:
        if sha(row['path']) != row['sha256'] or row['id'] in meshes:
            raise ValueError('Hash mismatch or duplicate ID')
        source = Mesh(row['path']); details = {}
        if 'height_color' in row:
            color = row['height_color']; parts, details = partition(source.triangles, color['plane_mm'])
            meshes[row['id']] = [(Facets(parts[0]), np.asarray(color['lower_color'])),
                                  (Facets(parts[1]), np.asarray(color['upper_color']))]
        else:
            meshes[row['id']] = [(source, np.asarray(row['color']))]
        bindings.append(dict(row, partition=details))
    views = []
    for view in cfg['views']:
        start = time.monotonic(); sink = Sink()
        opts = {k: view[k] for k in ('elev','azim','width','limits','camera_roll','light_direction') if k in view}
        data = env['render'](sink, [item for k in view['mesh_ids'] for item in meshes[k]], return_buffers=True, **opts)
        path = out / (view['id']+'.png'); png(path, sink.rgb)
        views.append(dict(view, output=str(path), sha256=sha(path), camera_matrix=data['camera'].tolist(),
                          lo=data['lo'].tolist(), hi=data['hi'].tolist(), elapsed_seconds=time.monotonic()-start))
        print(view['id'], 'saved', flush=True)
    report = dict(scope='INTENDED_HEIGHT_COLORS_EXACT_DISPLAY_PARTITION_NOT_PHYSICAL_OR_QUALITY_APPROVAL',
                  config=dict(path=str(config),sha256=sha(config)), producer=dict(path=__file__,sha256=sha(__file__)),
                  display_helpers=helpers, loader=dict(path=str(Path(__file__).with_name('frame_lightweight_mesh_preview.py')),
                  sha256=sha(Path(__file__).with_name('frame_lightweight_mesh_preview.py'))), meshes=bindings, views=views,
                  source_files_unchanged=True, no_caps_or_new_solid=True, no_smoothing=True,
                  display_tessellation='Exact linear intersections with color plane; fragments cover original facet, no physical geometry edit',
                  material_scope='Intended Gray and Black RGB, legacy lighting; no calibrated PLA reflectance, no cast shadows')
    (out/'PREVIEW-BINDINGS.json').write_text(json.dumps(report,indent=2)+'\n')
    check_budget(reserve_bytes=0)


if __name__ == '__main__':
    main()
