#!/usr/bin/env python3
"""Bind completed configured-pair outputs to pending evidence, never execute it.

Templates use exact one-key tokens: $binding/$path/$sha256 (front_mesh or
back_mesh), $context (JSON pointer into the bound pair config), $inventory,
and $output (a relative future output path). No string interpolation occurs.
Legacy metadata without construction ownership stays IE. Existing renderers
consume installed coordinates, so nonidentity installation requires a separate
qualified pose adapter and is pending here, never silently ignored.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re

import frame_factory as factory
from frame_factory_configured_assembly import matrix

ADAPTERS = {'renderer': 'frame_factory_lighting_views.py',
            'coverage': 'frame_factory_view_coverage.py',
            'optical': 'frame_factory_optical_recipe.py',
            'native_preparation': 'frame_native_single_body_project.py'}


def binding(path):
    path = Path(path).resolve(); h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''): h.update(chunk)
    return {'path': str(path), 'sha256': h.hexdigest()}


def checked(row, base):
    p = Path(row['path']); p = p if p.is_absolute() else base / p
    actual = binding(p)
    if actual['sha256'] != row['sha256']: raise ValueError('Stale binding: ' + str(p))
    return actual


def pointer(value, path):
    if not isinstance(path, str) or not path.startswith('/'): raise ValueError('JSON pointer required')
    for key in path[1:].split('/'):
        key = key.replace('~1', '/').replace('~0', '~')
        value = value[int(key)] if isinstance(value, list) else value[key]
    return copy.deepcopy(value)


def no_approval(value):
    if isinstance(value, dict):
        for k, v in value.items():
            if k in {'checks', 'reviews', 'decision', 'gcode', 'sliced', 'project', 'native_subjects'}:
                raise ValueError('Old approval/native evidence cannot be a preparation template: ' + k)
            if k in {'approved', 'qualified', 'approval', 'print_authorized', 'publication_authorized'} and v is not False:
                raise ValueError('Preparation cannot assert approval: ' + k)
            no_approval(v)
    elif isinstance(value, list):
        for x in value: no_approval(x)


def current_owner(recipe_path, stage_id, output):
    contract = factory.stage_contract(recipe_path, stage_id)
    cache_path = recipe_path.parent / '.factory-cache' / (stage_id + '.json')
    cache = factory.load(cache_path)
    if cache['status'] != 'COMPLETE' or cache['cache_key'] != contract['cache_key']:
        raise ValueError('Construction cache incomplete/stale: ' + stage_id)
    if [x['path'] for x in cache['outputs']] != contract['outputs']:
        raise ValueError('Construction output inventory differs')
    actual = [checked(x, recipe_path.parent) for x in cache['outputs']]
    p = Path(output); p = (p if p.is_absolute() else recipe_path.parent / p).resolve()
    matches = [x for x in actual if x['path'] == str(p)]
    if len(matches) != 1: raise ValueError('Exact declared artifact output owner required')
    return matches[0], binding(cache_path)


def _prepare(config, directory):
    config = Path(config).resolve(); directory = Path(directory).resolve()
    if directory.exists(): raise ValueError('Preserve existing preparation; select a new directory')
    k = factory.load(config)
    if k.get('schema') != 'frame-pair-evidence-bind/v1': raise ValueError('Unknown binder schema')
    no_approval(k.get('templates', {}))
    pair_binding = checked(k['pair_config'], config.parent); pair = factory.load(pair_binding['path'])
    context = copy.deepcopy(pair); downstream = None
    if k.get('downstream_context'):
        downstream = checked(k['downstream_context'], config.parent); extra = factory.load(downstream['path'])
        if extra.get('schema') != 'frame-pair-evidence-context/v1' or extra.get('state') != 'provisional':
            raise ValueError('Downstream context must be separately bound and unqualified')
        if extra.get('qualified') or extra.get('approved'): raise ValueError('Downstream context cannot qualify a pair')
        for key in ('artifact_poses', 'mat'):
            if key in extra:
                if key in pair and pair[key] != extra[key]: raise ValueError('Conflicting construction context: ' + key)
                context[key] = copy.deepcopy(extra[key])
    assets = {}
    for name, value in k.get('assets', {}).items():
        if value.get('role') != 'preparation_seed': raise ValueError('Assets are preparation seeds, never current native evidence')
        assets[name] = checked(value['binding'], config.parent)
    gaps = []; subjects = {}; caches = {}; recipe_binding = None; master = None; resolved = None
    if k.get('recipe') is None:
        gaps.append('Construction recipe/output ownership unavailable; legacy metadata only')
    else:
        recipe_binding = checked(k['recipe'], config.parent); recipe_path = Path(recipe_binding['path'])
        recipe = factory.load(recipe_path)
        if recipe['design_id'] != pair['design_id']: raise ValueError('Pair/recipe design mismatch')
        if recipe.get('source'): master = checked(recipe['source'], recipe_path.parent)
        else: gaps.append('Reviewed/raw master binding unresolved')
        manifest_binding = checked(k['construction_manifest'], config.parent)
        manifest = factory.load(manifest_binding['path'])
        if manifest['recipe'] != recipe_binding or manifest['config'] != pair_binding or recipe.get('compiled_from') != pair_binding:
            raise ValueError('Construction/pair configuration lineage differs')
        resolved = checked(pair['resolved_pair_config'], Path(pair_binding['path']).parent)
        if resolved not in manifest['verified_inputs']: raise ValueError('Resolved construction configuration not compiler-bound')
        planned = factory.load(checked(manifest['inventory'], Path(manifest_binding['path']).parent)['path'])
        for role in ('front_mesh', 'back_mesh'):
            owner = k.get('owners', {}).get(role)
            if owner is None:
                gaps.append(role + ': construction owner unresolved'); continue
            stages = [s for s in manifest['stages'] if s.get('artifact') == role]
            if len(stages) != 1 or stages[0]['id'] != owner['stage'] or planned['artifacts'][role]['planned_path'] != owner['output']:
                raise ValueError('Artifact role differs from compiler ownership')
            subjects[role], caches[role] = current_owner(recipe_path, owner['stage'], owner['output'])
        if len(subjects) == 2 and subjects['front_mesh']['path'] == subjects['back_mesh']['path']:
            raise ValueError('Front/back require distinct artifact outputs')
    room = pair.get('photo_room_mm'); seat = pair.get('installed_seat'); poses = context.get('artifact_poses')
    if poses is None: gaps.append('Artifact-to-installed poses unresolved')
    else:
        if set(poses) != {'front_mesh', 'back_mesh'}: raise ValueError('Full per-part installed poses required')
        for value in poses.values(): matrix(value, hardware=True)
    if room is None: gaps.append('Photo room configuration unresolved')
    elif len(room) != 3 or sorted(room[:2]) != [54.3, 86.3] or room[2] != 1.2:
        raise ValueError('Working photo room changed')
    if not pair.get('process'): gaps.append('Process configuration unresolved')
    pose = None
    if seat is None: gaps.append('Installed seat unresolved')
    else:
        if seat.get('approved') or seat.get('qualified'): raise ValueError('Seat is a scoped claim, not qualification')
        pose = matrix(seat['source_to_installed_4x4'], hardware=True)
        if seat.get('state') == 'native_derived_claim':
            if not subjects or seat.get('subjects') != subjects or not seat.get('evidence'):
                raise ValueError('Old/native seat subjects do not qualify new outputs')
            for x in seat['evidence']: checked(x, Path(pair_binding['path']).parent)
        elif seat.get('state') != 'provisional': raise ValueError('Explicit seat state required')
        if seat['state'] == 'provisional': gaps.append('Native bearing provisional; evidence preparation only')
    directory.mkdir(parents=True)
    inventory = {'schema': 'frame-pair-evidence-pending/v1', 'design_id': pair.get('design_id'),
                 'status': 'PENDING_NOT_HANDOFF', 'recipe': recipe_binding, 'pair_config': pair_binding,
                 'source_master': master, 'resolved_construction_config': resolved,
                 'artifacts': {role: ({'state': 'PRODUCED_UNQUALIFIED', **subjects[role]} if role in subjects
                                      else {'state': 'PENDING', 'path': None, 'sha256': None})
                               for role in factory.ARTIFACTS},
                 'downstream_context_unqualified': downstream,
                 'resolved_context': {key: copy.deepcopy(context.get(key)) for key in
                                      ('photo_room_mm', 'process', 'mat', 'artifact_poses')},
                 'installed_seat': {'state': seat.get('state') if seat else 'unresolved',
                                    'source_to_installed_4x4': seat.get('source_to_installed_4x4') if seat else None,
                                    'subjects': subjects, 'qualified': False,
                                    'origin_claim_reference_only': pair_binding},
                 'current_subjects': subjects, 'checks': {x: {'decision': 'INSUFFICIENT EVIDENCE'} for x in factory.CHECKS},
                 'reviews': {x: {'decision': 'INSUFFICIENT EVIDENCE'} for x in factory.review_roles(pair.get('claim', 'period_inspired'))},
                 'print_authorized': False, 'publication_authorized': False}
    ip = directory / 'PENDING-INVENTORY.json'; factory.save(ip, inventory)
    prepared = []; pending = []
    if set(k.get('templates', {})) - ADAPTERS.keys(): raise ValueError('Unknown evidence adapter')
    for name in ADAPTERS:
        spec = k.get('templates', {}).get(name)
        if not spec or not spec.get('config'):
            pending.append({'adapter': name, 'reason': (spec or {}).get('reason', 'Template unresolved')}); continue
        if len(subjects) != 2:
            pending.append({'adapter': name, 'reason': 'Complete constructed subjects unavailable'}); continue
        identity = [[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]
        if name in ('renderer', 'optical') and (pose is None or pose.tolist() != identity or poses is None or any(x != identity for x in poses.values())):
            pending.append({'adapter': name, 'reason': 'Existing adapter consumes installed coordinates; nonidentity pose adapter unresolved'}); continue
        if name == 'coverage':
            pending.append({'adapter': name, 'reason': 'Actual rendered coverage manifest/images not yet produced'}); continue
        used = set()
        def expand(x):
            if isinstance(x, dict):
                tokens = [a for a in x if a.startswith('$')]
                if tokens:
                    if len(x) != 1: raise ValueError('Typed token must be the entire mapping')
                    token = tokens[0]; value = x[token]
                    if token in ('$binding', '$path', '$sha256'):
                        if value not in subjects: raise ValueError('Unknown current subject token')
                        used.add(value); return copy.deepcopy(subjects[value]) if token == '$binding' else subjects[value][token[1:]]
                    if token == '$context':
                        if not any(value == '/' + a or value.startswith('/' + a + '/') for a in
                                   ('photo_room_mm','process','mat','artifact_poses')) and value not in (
                                       '/installed_seat/source_to_installed_4x4', '/installed_seat/virtual_film_floor_z_mm'):
                            raise ValueError('Context outside typed manufacturing fields')
                        result = pointer(context, value); no_approval(result); return result
                    if token == '$asset':
                        if name != 'native_preparation' or value not in assets: raise ValueError('Explicit native preparation seed required')
                        return copy.deepcopy(assets[value])
                    if token == '$inventory':
                        if value is not True: raise ValueError('Inventory token requires true')
                        return binding(ip)
                    if token == '$output':
                        p = Path(value)
                        if p.is_absolute() or '..' in p.parts: raise ValueError('Relative future output required')
                        return str(directory / 'future' / p)
                    raise ValueError('Unknown typed substitution')
                if {'path', 'sha256'} <= x.keys():
                    if not all(isinstance(x[a], dict) and set(x[a]) == {'$' + a} for a in ('path', 'sha256')):
                        raise ValueError('Literal file bindings forbidden in templates; use current subject tokens')
                return {a: expand(b) for a, b in x.items()}
            if isinstance(x, list): return [expand(a) for a in x]
            return x
        cfg = expand(spec['config'])
        if name == 'renderer':
            expected = {'front_only': {'front_mesh'}, 'back_only': {'back_mesh'}, 'installed_pair': set(subjects)}
            if spec.get('scope') not in expected or not cfg.get('subjects'):
                raise ValueError('Explicit nonempty renderer subject scope required')
            for subject in cfg.get('subjects', []):
                found = set()
                for part in subject.get('parts', [subject]):
                    record = {a: part[a] for a in ('path', 'sha256')}
                    if record not in subjects.values(): raise ValueError('Renderer must consume exact current subject bindings')
                    found.add(next(a for a, b in subjects.items() if b == record))
                if found != expected[spec['scope']]:
                    raise ValueError('Each renderer panel must match its declared subject scope')
        if name == 'optical' and (cfg.get('front') != subjects['front_mesh'] or cfg.get('back') != subjects['back_mesh']):
            raise ValueError('Optical must use both current subjects in their proper roles')
        if name == 'native_preparation':
            if spec.get('subject') != 'front_mesh':
                pending.append({'adapter': name, 'reason': 'Only explicitly declared front_mesh single-body preparation is supported'}); continue
            if cfg.get('schema') != 'frame-native-single-body-project/v1' or cfg.get('diagnostic_only') is not True:
                raise ValueError('Existing single-body preparation schema required')
            if cfg.get('full_normal_mesh') != subjects['front_mesh'] or cfg.get('current_geometry_handoff') != binding(ip):
                raise ValueError('Native preparation requires current normal subject and current pending inventory')
            if cfg.get('base_project') not in assets.values(): raise ValueError('Native base is an explicit preparation seed only')
        if not used: raise ValueError('Evidence config must consume current subjects')
        cp = directory / (name + '-CONFIG.json'); factory.save(cp, cfg)
        prepared.append({'adapter': name, 'config': binding(cp), 'producer': binding(Path(__file__).with_name(ADAPTERS[name])),
                         'state': 'PREPARED_NOT_EXECUTED_NOT_QUALIFIED', 'consumes_current_subjects': sorted(used)})
    report = {'schema': 'frame-pair-evidence-preparation/v1', 'status': 'PENDING_EVIDENCE_NOT_APPROVAL',
              'input': binding(config), 'producer': binding(__file__), 'inventory': binding(ip),
              'verified_construction_caches': caches, 'current_subjects': subjects,
              'source_master': master, 'resolved_construction_config': resolved,
              'prepared': prepared, 'pending_adapters': pending, 'gaps': gaps,
              'geometry_render_slice_executed': False, 'print_authorized': False, 'publication_authorized': False}
    factory.save(directory / 'PREPARATION-REPORT.json', report); return report


def prepare(config, directory):
    directory = Path(directory).resolve()
    if directory.exists(): raise ValueError('Preserve existing preparation; select a new directory')
    try: return _prepare(config, directory)
    except Exception as exc:
        directory.mkdir(parents=True, exist_ok=True)
        factory.save(directory / 'FAILURE.json', {'status': 'PREPARATION_FAILED_NO_APPROVAL',
                     'error': repr(exc), 'config': binding(config), 'producer': binding(__file__)})
        raise


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--config', type=Path, required=True); p.add_argument('--directory', type=Path, required=True)
    a = p.parse_args(); print(json.dumps(prepare(a.config, a.directory), indent=2))
