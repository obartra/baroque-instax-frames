"""Actual triangle preview using the existing bounded rasterizer, NumPy only.

No mesh repair, simplification, source transforms, or cosmetic image edits.
NPZ source parts are explicitly required to be in installed coordinates.
"""
from pathlib import Path
import argparse, ast, hashlib, json, struct, time, zlib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


class Mesh:
    def __init__(self, path):
        with np.load(path, allow_pickle=False) as a:
            self.vertices = a['vertices']
            self.faces = a['faces']
        if (self.vertices.ndim != 2 or self.vertices.shape[1] != 3
                or not len(self.vertices) or not np.isfinite(self.vertices).all()
                or self.faces.ndim != 2 or self.faces.shape[1] != 3
                or not len(self.faces) or self.faces.dtype.kind not in 'iu'
                or self.faces.min() < 0 or self.faces.max() >= len(self.vertices)):
            raise ValueError('Malformed source mesh: ' + str(path))
        self.triangles = self.vertices[self.faces]
        n = np.cross(self.triangles[:, 1] - self.triangles[:, 0],
                     self.triangles[:, 2] - self.triangles[:, 0])
        length = np.linalg.norm(n, axis=1)
        self.face_normals = np.divide(n, length[:, None],
                                      out=np.zeros_like(n), where=length[:, None] != 0)
        self.triangles_center = self.triangles.mean(axis=1)


class Sink:
    def imshow(self, rgb, **kwargs):
        self.rgb = rgb

    def set_aspect(self, *args):
        pass

    def axis(self, *args):
        pass


def png(path, rgb):
    # Rasterizer origin is lower; PNG rows run from top to bottom.
    a = np.rint(np.clip(rgb[::-1], 0, 1) * 255).astype(np.uint8)
    h, w, _ = a.shape
    raw = b''.join(b'\0' + row.tobytes() for row in a)
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                     + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))


def renderer():
    utils = ROOT / 'source/render_utils.py'
    bounded = ROOT / 'source/critic_mesh_renderer_bounded_v2.py'
    tree = ast.parse(utils.read_text())
    camera = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'camera')
    env = {'np': np, 'BG': np.array([.9294, .9098, .8745]),
           'METAL': np.array([.60, .65, .69])}
    exec(compile(ast.Module(body=[camera], type_ignores=[]), str(utils), 'exec'), env)
    # Execute the existing function unchanged, omitting only its dependency import.
    t = ast.parse(bounded.read_text())
    nodes = [n for n in t.body if isinstance(n, (ast.Assign, ast.FunctionDef))]
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(bounded), 'exec'), env)
    return env, [dict(path=str(p), sha256=sha(p)) for p in (utils, bounded)]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--config', required=True)
    a = p.parse_args()
    cfgpath = Path(a.config).resolve()
    cfg = json.loads(cfgpath.read_text())
    from frame_storage_budget import check_budget as check
    check(reserve_bytes=int(cfg.get('maximum_output_bytes', 8 * 1024**2)))
    out = Path(cfg['output']).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if cfg['coordinate_contract'] != 'raw_npz_already_installed_identity':
        raise ValueError('This adapter does not guess mesh transforms')
    env, helpers = renderer()
    meshes, bindings = {}, []
    for row in cfg['meshes']:
        if row['id'] in meshes:
            raise ValueError('Duplicate mesh ID: ' + row['id'])
        path = Path(row['path'])
        actual = sha(path)
        if actual != row['sha256']:
            raise ValueError('Input hash mismatch: ' + str(path))
        m = Mesh(path)
        meshes[row['id']] = (m, np.array(row['color'], float))
        bindings.append(dict(row, vertices=len(m.vertices), faces=len(m.faces),
                             bounds_mm=[m.vertices.min(0).tolist(), m.vertices.max(0).tolist()]))
    views = []
    for view in cfg['views']:
        allowed = {'id', 'mesh_ids', 'elev', 'azim', 'width', 'limits', 'camera_roll', 'light_direction'}
        if set(view) - allowed:
            raise ValueError('Unsupported view fields: ' + ', '.join(sorted(set(view) - allowed)))
        started = time.monotonic()
        sink = Sink()
        items = [meshes[k] for k in view['mesh_ids']]
        opts = {k: view[k] for k in ('elev', 'azim', 'width', 'limits', 'camera_roll', 'light_direction') if k in view}
        data = env['render'](sink, items, return_buffers=True, **opts)
        target = out / (view['id'] + '.png')
        png(target, sink.rgb)
        views.append(dict(view, output=str(target), sha256=sha(target),
                          camera_matrix=data['camera'].tolist(), lo=data['lo'].tolist(), hi=data['hi'].tolist(),
                          image_shape=list(sink.rgb.shape), elapsed_seconds=time.monotonic()-started))
        print(view['id'], 'saved', flush=True)
    report = dict(scope='ACTUAL_ALL_SOURCE_TRIANGLES_SUPPLIED_TO_PREVIEW_NOT_FIT_NATIVE_OR_STYLE_APPROVAL',
                  config=dict(path=str(cfgpath), sha256=sha(cfgpath)),
                  producer=dict(path=str(Path(__file__)), sha256=sha(__file__)),
                  exercised_rasterizer_sources=helpers, numpy=np.__version__,
                  coordinate_contract=cfg['coordinate_contract'], meshes=bindings, views=views,
                  no_simplification=True, no_geometry_changes=True, no_image_retouching=True,
                  standard_backface_and_zero_projected_area_culling=True,
                  material_scope='Explicit RGB and legacy lighting/specular rules; not calibrated physical PLA appearance')
    (out / 'PREVIEW-BINDINGS.json').write_text(json.dumps(report, indent=2) + '\n')
    check(reserve_bytes=0)


if __name__ == '__main__':
    main()
