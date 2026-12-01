#!/usr/bin/env python3
"""Bind existing native files to the shared parser and ordered-path screen.

Prepares a fresh local recipe only. It does not slice, operate a printer, or
approve the resulting paths. Every flagged component remains for review.
"""
import argparse
import json
from pathlib import Path
import sys

from frame_factory import bound, digest, init, load, save

SOURCE = Path(__file__).resolve().parent


def screen_spec(engine):
    """Select an exact producer and its own outputs; old recipes stay unchanged."""
    if engine not in ('original', 'prepared'):
        raise ValueError('Unknown ordered-screen engine.')
    suffix = '-PREPARED' if engine == 'prepared' else ''
    script = SOURCE / ('frame_native_layers_prepared.py' if suffix else
                       'frame_native_layers.py')
    return script, tuple('ALL-LAYER-' + name + suffix + '.json'
                         for name in ('CHECKPOINT', 'SCREEN'))


def prepare(config, directory, interpreter, screen_engine='original'):
    config = config.resolve()
    directory = directory.resolve()
    # Resolving a venv's symlink launches the base Python without its packages.
    interpreter = interpreter.expanduser().absolute()
    if directory.exists():
        raise ValueError('Preserve existing stage directories; choose a new revision.')
    if not interpreter.is_file():
        raise ValueError('Supply the actual existing Python interpreter.')
    k = load(config)
    if not isinstance(k.get('design_id'), str) or not k['design_id'].strip():
        raise ValueError('The native config needs a design_id.')
    files = {name: bound(config.parent, k[name])
             for name in ('project', 'sliced', 'gcode')}
    layers, screen_outputs = screen_spec(screen_engine)
    directory.mkdir(parents=True)
    frozen = directory / 'NATIVE-CONFIG.json'
    save(frozen, {**k, **files})
    recipe = directory / 'recipe.json'
    init(recipe, 'Exact native evidence; style review is external', k['design_id'],
         diagnostic_purpose='Exact native evidence only; no whole-product approval.')
    r = load(recipe)
    r['revision'] = directory.name
    r['scope'] = ('Actual native parser and conservative ordered nominal-bead '
                  'screen only; not sculpture, fit, adhesion or print approval.')
    r['origin_config'] = {'path': str(config), 'sha256': digest(config)}
    output = directory / 'paths'
    parser = SOURCE / 'frame_native_parse.py'
    r['ordered_screen_engine'] = screen_engine
    r['stages'] = [
        {
            'id': 'parse-native', 'kind': 'local_processing',
            'script': {'path': str(parser), 'sha256': digest(parser)},
            'argv': [str(interpreter), str(parser),
                     *[arg for name in files for arg in ('--' + name, files[name]['path'])],
                     '--output', str(output)],
            'cwd': str(SOURCE.parent),
            'inputs': [{'path': str(frozen), 'sha256': digest(frozen)}, *files.values()],
            'outputs': [str(output / name) for name in ('ACTUAL-PATHS.npz', 'PARSE-AUDIT.json')],
            'code_dependencies': [], 'packages': ['numpy', 'shapely'],
            'no_printer_or_network_actions': True, 'depends_on': [],
        },
        {
            'id': 'ordered-screen', 'kind': 'local_processing',
            'script': {'path': str(layers), 'sha256': digest(layers)},
            'argv': [str(interpreter), str(layers), '--paths-directory', str(output),
                     '--label', k['design_id']],
            'cwd': str(SOURCE.parent), 'inputs': [],
            'outputs': [str(output / name) for name in screen_outputs],
            'code_dependencies': [], 'packages': ['numpy', 'shapely'],
            'no_printer_or_network_actions': True, 'depends_on': ['parse-native'],
        },
    ]
    save(recipe, r)
    return {'recipe': str(recipe), 'status': 'PREPARED_NOT_RUN_NOT_APPROVED'}


def prepare_trial(config, directory, interpreter, screen_engine='original'):
    """Register process change → exact archive parse → ordered screen once."""
    config = config.resolve(); directory = directory.resolve()
    interpreter = interpreter.expanduser().absolute()
    if directory.exists():
        raise ValueError('Preserve existing stage directories; choose a new revision.')
    if not interpreter.is_file():
        raise ValueError('Supply the actual existing Python interpreter.')
    k = load(config)
    if not isinstance(k.get('design_id'), str) or not k['design_id'].strip():
        raise ValueError('The native config needs a design_id.')
    files = {name: bound(config.parent, k[name]) for name in ('base_project', 'slicer')}
    layers, screen_outputs = screen_spec(screen_engine)
    directory.mkdir(parents=True)
    frozen = directory / 'PROCESS-CONFIG.json'; save(frozen, {**k, **files})
    recipe = directory / 'recipe.json'
    init(recipe, 'Exact native process diagnostic; style review is external', k['design_id'],
         diagnostic_purpose='Exact native process diagnostic only; no whole-product approval.')
    r = load(recipe); r['revision'] = directory.name
    r['origin_config'] = {'path': str(config), 'sha256': digest(config)}
    r['scope'] = 'Process-only local diagnostic; every finding still needs classification. No print approval.'
    native = directory / 'native'; paths = directory / 'paths'
    process = SOURCE / 'frame_native_process_trial.py'
    parser = SOURCE / 'frame_native_parse.py'
    r['ordered_screen_engine'] = screen_engine
    specs = [
        ('native-process', process,
         ['--config', str(frozen), '--output', str(native)],
         [{'path': str(frozen), 'sha256': digest(frozen)}, *files.values()],
         [str(native / name) for name in ('Process-Trial-Editable-UNAPPROVED.3mf',
          'Process-Trial-Sliced-UNAPPROVED.3mf', 'plate_1.gcode', 'result.json',
          'PROCESS-TRIAL.json', 'slice.log')], [], []),
        ('parse-native', parser,
         ['--project', str(native / 'Process-Trial-Editable-UNAPPROVED.3mf'),
          '--sliced', str(native / 'Process-Trial-Sliced-UNAPPROVED.3mf'),
          '--gcode', str(native / 'plate_1.gcode'), '--output', str(paths)], [],
         [str(paths / name) for name in ('ACTUAL-PATHS.npz', 'PARSE-AUDIT.json')],
         ['numpy', 'shapely'], ['native-process']),
        ('ordered-screen', layers,
         ['--paths-directory', str(paths), '--label', k['design_id']], [],
         [str(paths / name) for name in screen_outputs],
         ['numpy', 'shapely'], ['parse-native']),
    ]
    r['stages'] = [{'id': name, 'kind': 'local_processing',
        'script': {'path': str(script), 'sha256': digest(script)},
        'argv': [str(interpreter), str(script), *argv], 'cwd': str(SOURCE.parent),
        'inputs': inputs, 'outputs': outputs, 'code_dependencies': [],
        'packages': packages, 'no_printer_or_network_actions': True, 'depends_on': deps}
        for name, script, argv, inputs, outputs, packages, deps in specs]
    save(recipe, r)
    return {'recipe': str(recipe), 'status': 'PREPARED_NOT_RUN_NOT_APPROVED'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--python', type=Path, default=Path(sys.executable))
    p.add_argument('--mode', choices=['existing', 'process-trial'], default='existing')
    p.add_argument('--screen-engine', choices=['original', 'prepared'], default='original',
                   help='Prepared reuses unchanged geometry predicates faster; outputs retain a PREPARED suffix.')
    a = p.parse_args()
    fn = prepare if a.mode == 'existing' else prepare_trial
    print(json.dumps(fn(a.config, a.directory, a.python, a.screen_engine), indent=2))
