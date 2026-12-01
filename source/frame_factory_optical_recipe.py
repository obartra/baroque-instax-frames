#!/usr/bin/env python3
"""Register an existing exact optical config as a reproducible factory stage.

This prepares a recipe; it does not execute a screen or grant an approval.
The screen's nonzero finding exit remains a failed factory stage, with evidence.
"""
import argparse
import json
from pathlib import Path
import sys

from frame_factory import bound, digest, init, load, save

SOURCE = Path(__file__).resolve().parent


def prepare(config, directory, interpreter):
    config = config.resolve(); directory = directory.resolve()
    # Preserve the venv launch path; its executable may symlink to base Python.
    interpreter = interpreter.expanduser().absolute()
    if directory.exists():
        raise ValueError('Preserve existing stage directories; choose a new revision.')
    if not interpreter.is_file():
        raise ValueError('Supply the actual existing Python interpreter.')
    k = load(config)
    if not k.get('design_id'):
        raise ValueError('The optical config needs a design_id.')
    # Resolve relative mesh paths before the config changes directory.
    meshes = {name: bound(config.parent, k[name]) for name in ('front', 'back')}
    directory.mkdir(parents=True)
    frozen = directory / 'OPTICAL-CONFIG.json'
    save(frozen, {**k, **meshes})
    recipe = directory / 'recipe.json'
    init(recipe, 'Existing sculptural master; style review is external', k['design_id'],
         diagnostic_purpose='Finite film-border screen only; no whole-product approval.')
    r = load(recipe)
    r['revision'] = directory.name
    r['source'] = meshes['front']
    r['scope'] = ('Bounded actual-mesh digital film-border screening only; '
                  'not source sculpture, measured stock, fit, native or print approval.')
    r['origin_config'] = {'path': str(config), 'sha256': digest(config)}
    result = directory / 'result'
    script = SOURCE / 'frame_film_screen.py'
    r['stages'] = [{
        'id': 'film-border-screen', 'kind': 'local_processing',
        'script': {'path': str(script), 'sha256': digest(script)},
        'argv': [str(interpreter), str(script), '--config', str(frozen),
                 '--output', str(result)],
        'cwd': str(SOURCE.parent),
        'inputs': [{'path': str(frozen), 'sha256': digest(frozen)}, *meshes.values()],
        'outputs': [str(result / f) for f in ('PRETRIAL.json', 'REPORT.json', 'WORST-CASE.npz')],
        'code_dependencies': [{'path': str(SOURCE / f), 'sha256': digest(SOURCE / f)}
                              for f in ('critic_mesh_renderer.py', 'render_utils.py', 'paths.py')],
        'packages': ['numpy', 'trimesh', 'matplotlib', 'shapely'],
        'no_printer_or_network_actions': True, 'depends_on': [],
    }]
    save(recipe, r)
    return {'recipe': str(recipe), 'status': 'PREPARED_NOT_RUN_NOT_APPROVED'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--python', type=Path, default=Path(sys.executable))
    a = p.parse_args()
    print(json.dumps(prepare(a.config, a.directory, a.python), indent=2))
