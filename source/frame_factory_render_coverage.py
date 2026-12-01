#!/usr/bin/env python3
"""Bind current pair-render records to the shared camera-coverage validator.

Consumes actual saved lighting-view records and independently bound construction
outputs. No rendering, mesh edits, qualification or claim of all-surface visibility.
"""
import argparse
import copy
import itertools
import json
from pathlib import Path

import numpy as np

from frame_factory_pair_evidence import binding, checked
from frame_factory_view_coverage import run as check_coverage
from render_utils import camera


def prepare(config, directory):
    config, directory = Path(config).resolve(), Path(directory).resolve()
    if directory.exists():
        raise FileExistsError('Keep earlier evidence; choose a new directory')
    k = json.loads(config.read_text())
    if k.get('schema') != 'frame-render-coverage-bind/v1':
        raise ValueError('Unknown binding schema')
    records = {}
    for key in ('preparation', 'rendered_manifest'):
        records[key] = checked(k[key], config.parent)
    prep = json.loads(Path(records['preparation']['path']).read_text())
    raw = json.loads(Path(records['rendered_manifest']['path']).read_text())
    if prep.get('schema') != 'frame-pair-evidence-preparation/v1' or prep.get('status') != 'PENDING_EVIDENCE_NOT_APPROVAL':
        raise ValueError('Current unqualified pair-evidence preparation required')
    if checked(prep['producer'], config.parent) != binding(Path(__file__).with_name('frame_factory_pair_evidence.py')):
        raise ValueError('Unqualified pair-evidence preparation producer version')
    inventory = checked(prep['inventory'], config.parent)
    inv = json.loads(Path(inventory['path']).read_text())
    if inv.get('schema') != 'frame-pair-evidence-pending/v1' or inv.get('status') != 'PENDING_NOT_HANDOFF':
        raise ValueError('Pending constructed inventory required, not an older approved pair')
    subjects = {role: checked(inv['current_subjects'][role], config.parent)
                for role in ('front_mesh', 'back_mesh')}
    if subjects != prep['current_subjects']:
        raise ValueError('Preparation and pending construction subjects differ')
    if len({x['path'] for x in subjects.values()}) != 2:
        raise ValueError('Front and back must be distinct constructed artifacts')
    identity = np.eye(4).tolist()
    poses = inv['resolved_context']['artifact_poses']
    if set(poses) != set(subjects) or any(v != identity for v in poses.values()):
        raise ValueError('Current renderer needs identity installed part coordinates')
    seat = inv.get('installed_seat', {}).get('source_to_installed_4x4')
    if seat != identity:
        raise ValueError('Nonidentity installed seat needs a qualified pose adapter')
    spec = [x for x in prep['prepared'] if x['adapter'] == 'renderer']
    if len(spec) != 1 or set(spec[0]['consumes_current_subjects']) != set(subjects):
        raise ValueError('Complete current-pair rendering preparation required')
    producer = checked(spec[0]['producer'], config.parent)
    if producer != binding(Path(__file__).with_name('frame_factory_lighting_views.py')):
        raise ValueError('Unqualified rendering producer version')
    if checked(raw['producer'], config.parent) != producer:
        raise ValueError('Render producer differs from prepared producer')
    render_config = checked(spec[0]['config'], config.parent)
    if checked(raw['config'], config.parent) != render_config:
        raise ValueError('Render does not bind the prepared configuration')
    rc = json.loads(Path(render_config['path']).read_text())
    helpers = [checked(x, config.parent) for x in raw['helpers']]
    for name in ('render_utils.py', 'critic_mesh_renderer.py'):
        if binding(Path(__file__).with_name(name)) not in helpers:
            raise ValueError('Current camera/raster helper provenance missing')
    compositions = raw.get('literal_subject_compositions', [])
    if not compositions or len(compositions) != len(rc['subjects']):
        raise ValueError('Actual per-panel compositions required')
    expected = []
    for index, (composition, declared) in enumerate(zip(compositions, rc['subjects'])):
        if any(x.get('source_arrays_exact') is not True or
               x.get('transform') != 'identity; no vertex/face edits'
               for x in composition['parts']):
            raise ValueError('Each actual part needs exact arrays and explicit identity/no-edits pose')
        actual = [checked(x, config.parent) for x in composition['parts']]
        intended = [checked(x, config.parent) for x in declared['parts']]
        if actual != intended or len(actual) != 2 or set(x['path'] for x in actual) != set(x['path'] for x in subjects.values()):
            raise ValueError('Each panel must contain the exact constructed front and back')
        if any(x not in subjects.values() for x in actual):
            raise ValueError('A current constructed mesh was replaced')
        expected.append({'id': 'installed-pair-' + str(index), 'parts': [
            {'id': role, 'mesh': subjects[role], 'to_world_4x4': poses[role]}
            for role in subjects]})
    if len(raw['views']) != len(rc['views']):
        raise ValueError('Rendered view inventory differs')
    corners = np.asarray(list(itertools.product(*zip(*rc['world_bounds_mm']))))
    views = []
    for observed, declared in zip(raw['views'], rc['views']):
        if any(observed.get(key) != value for key, value in declared.items()):
            raise ValueError('Rendered camera declarations differ')
        image = checked(observed['image'], config.parent)
        matrix = camera(declared['elevation'], declared['azimuth'])[3]
        projected = corners @ matrix
        lo, hi = projected[:, :2].min(0), projected[:, :2].max(0)
        if not np.allclose(observed['camera_limits_mm'], [lo - .5, hi + .5], atol=1e-9, rtol=0):
            raise ValueError('Saved camera limits differ from renderer framing')
        for subject in expected:
            views.append({'id': str(len(views)), 'subject_id': subject['id'], 'image': image,
                          'camera': {'projection': 'orthographic',
                                     'convention': 'row-vector-world-to-camera',
                                     'matrix_3x3': matrix.tolist()},
                          'viewport': {'projected_bounds': [lo.tolist(), hi.tolist()],
                                       'limits': observed['camera_limits_mm']}})
    normalized = {'schema': 'frame-view-coverage/v1', 'subjects': copy.deepcopy(expected),
                  'views': views, 'provenance': {'producer': binding(__file__),
                  'helpers': [producer, *helpers], 'manifests': [records['preparation'],
                   records['rendered_manifest'], render_config, inventory]}}
    directory.mkdir(parents=True)
    output = directory / 'COVERAGE-CONFIG.json'
    output.write_text(json.dumps({'manifest': normalized, 'expected_subjects': expected,
                      'object_basis': k['object_basis'], 'policy': k['policy']}, indent=2) + '\n')
    result = check_coverage(output, directory / 'REPORT.json')
    report = {'state': 'BOUND_DECLARATIONS_ONLY_NOT_PAIR_APPROVAL', 'config': binding(config),
              'producer': binding(__file__), 'inputs': records,
              'constructed_subjects': subjects, 'coverage': binding(directory / 'REPORT.json'),
              'coverage_status': result['status'], 'limits': [
              'Verifies saved records and the known renderer camera calculation, not execution authenticity.',
              'Framing checks declared world bounds, not mesh-derived all-surface containment.',
              'Provisional seat remains provisional; no fit, sculpture, manufacturing or print approval.'],
              'print_authorized': False, 'publication_authorized': False}
    (directory / 'BINDING-REPORT.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--directory', type=Path, required=True)
    a = p.parse_args()
    result = prepare(a.config, a.directory)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['coverage_status'] == 'PASS' else 2)
