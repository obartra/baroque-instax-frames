#!/usr/bin/env python3
"""Two-stage frame recipe, cached local processing, and fail-closed handoff audit.

Does not operate Meshy, accept reviews, send prints, or publish anything.
Style/reference decisions stay in a JSON recipe; local stages use frozen argv.
"""
from __future__ import annotations
import argparse
import fcntl
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import time
from zipfile import ZipFile, BadZipFile

ROOT = Path(__file__).resolve().parents[1]
CLAIMS = ('period_inspired', 'identified_object_reproduction', 'original_design')
MASTER_METHODS = ('meshy', 'direct_cad')
CHECKS = ('source_and_appearance', 'ground_and_native_paths',
          'concealed_front_sockets', 'matching_back',
          'photo_fit_and_masking', 'even_mat', 'bounded_size_selection',
          'color_and_heat')
ARTIFACTS = ('front_mesh', 'back_mesh', 'front_project', 'back_project',
             'front_slice', 'back_slice', 'front_gcode', 'back_gcode',
             'front_material', 'oblique_left', 'oblique_right',
             'bottom_edges', 'installed', 'critical_sections', 'toolpath_critical')
APPEARANCE = ('source', 'config', 'front_mesh', 'back_mesh', 'front_material',
              'oblique_left', 'oblique_right', 'bottom_edges', 'installed', 'critical_sections')
NATIVE = ('config', 'front_mesh', 'back_mesh', 'front_project', 'back_project',
          'front_slice', 'back_slice', 'front_gcode', 'back_gcode', 'toolpath_critical')
REPORT_SUBJECTS = {
    'source_and_appearance': APPEARANCE,
    'ground_and_native_paths': NATIVE,
    'concealed_front_sockets': ('front_mesh', 'front_gcode', 'critical_sections', 'toolpath_critical'),
    'matching_back': ('front_mesh', 'back_mesh', 'back_gcode', 'installed', 'toolpath_critical'),
    'photo_fit_and_masking': ('config', 'front_mesh', 'back_mesh', 'installed', 'critical_sections'),
    'even_mat': ('config', 'front_mesh', 'front_material', 'critical_sections'),
    'bounded_size_selection': ('source', 'config', 'front_mesh', 'back_mesh'),
    'color_and_heat': ('config', 'front_project', 'back_project', 'front_gcode', 'back_gcode'),
    'historian': APPEARANCE, 'design_expert': APPEARANCE, 'sculpture': APPEARANCE,
    'manufacturing': tuple(dict.fromkeys((*APPEARANCE, *NATIVE))),
}

def review_roles(claim='period_inspired'):
    if claim not in CLAIMS:
        raise ValueError('Unsupported frame claim.')
    return ('design_expert' if claim == 'original_design' else 'historian',
            'sculpture', 'manufacturing')

def load(p): return json.loads(Path(p).read_text())
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(v): return hashlib.sha256(json.dumps(v, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
def save(p, v):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    q = p.with_name(p.name + '.tmp')
    q.write_text(json.dumps(v, indent=2, ensure_ascii=False) + '\n'); q.replace(p)
def resolve(base, p):
    p = Path(p); return (p if p.is_absolute() else base / p).resolve()
def bound(base, item):
    p = resolve(base, item['path'])
    if not p.is_file(): raise ValueError(f'Missing file: {p}')
    if 'zip_member' in item:
        # A retained engine archive already contains the exact sliced output.
        # Bind both the complete container and streamed member, never a new ZIP.
        container = digest(p)
        if item.get('container_sha256') != container:
            raise ValueError(f'Stale or absent container hash: {p}')
        try:
            with ZipFile(p) as z:
                names = [entry.filename for entry in z.infolist()]
                if names.count(item['zip_member']) != 1:
                    raise ValueError(f'Missing or ambiguous ZIP member: {p}:{item["zip_member"]}')
                h = hashlib.sha256()
                with z.open(item['zip_member']) as f:
                    for chunk in iter(lambda: f.read(1024 * 1024), b''): h.update(chunk)
                actual = h.hexdigest()
        except (BadZipFile, KeyError) as exc:
            raise ValueError(f'Unreadable ZIP member: {p}') from exc
    else:
        actual = digest(p)
    if item.get('sha256') != actual: raise ValueError(f'Stale or absent hash: {p}')
    result = {'path': str(p), 'sha256': actual}
    if 'zip_member' in item:
        result.update(zip_member=item['zip_member'], container_sha256=container)
    return result

def environment_fingerprint(executable, packages):
    program = '''import importlib.metadata as m, json, platform, sys
versions={}
for package in json.loads(sys.argv[1]):
 try: versions[package]=m.version(package)
 except m.PackageNotFoundError: versions[package]=None
print(json.dumps({'python':sys.version,'machine':platform.machine(),'packages':versions}))
'''
    p = subprocess.run([executable, '-c', program, json.dumps(packages)],
                       capture_output=True, text=True, check=True, shell=False)
    return json.loads(p.stdout)

def execution_policy(recipe):
    """Recipe scope cannot be weakened by a stage flag or a cached output."""
    version = recipe.get('schema_version', 1)
    if type(version) is not int or version not in (1, 2):
        raise ValueError('Unsupported recipe schema_version.')
    if version == 1:
        if recipe.get('execution_scope') not in (None, 'diagnostic'):
            raise ValueError('Legacy recipes cannot assert new production eligibility; use a reviewed schema-v2 recipe.')
        return {'execution_scope': 'legacy_diagnostic', 'production_master_intake_required': False,
                'approval_granted': False,
                'meaning': 'Legacy replay only; not new production or handoff approval.'}
    scope = recipe.get('execution_scope')
    if scope not in ('production', 'diagnostic'):
        raise ValueError('Schema-v2 recipes require explicit production or diagnostic execution_scope.')
    purpose = recipe.get('diagnostic_purpose')
    if scope == 'diagnostic':
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError('Diagnostic recipes require a bounded diagnostic_purpose.')
        if recipe.get('handoff'):
            raise ValueError('A diagnostic recipe cannot assert a production handoff.')
    elif purpose is not None:
        raise ValueError('Production recipes cannot carry a diagnostic_purpose; choose one scope.')
    if recipe.get('print_authorized') is not False or recipe.get('publication_authorized') is not False:
        raise ValueError('Recipe processing must not grant print or publication authorization.')
    return {'execution_scope': scope, 'production_master_intake_required': scope == 'production',
            'approval_granted': False,
            'meaning': ('Current reviewed-master intake required; local processing is not quality or handoff approval.'
                        if scope == 'production' else
                        'Bounded diagnostic only; not new production or handoff approval.')}


def init(path, style, design, claim='period_inspired', master_method='meshy', *, diagnostic_purpose=None):
    if path.exists(): raise ValueError('Recipe exists; preserve it and choose a new revision.')
    if claim not in CLAIMS or master_method not in MASTER_METHODS:
        raise ValueError('Unsupported claim or master method.')
    recipe = {
        'schema_version': 2, 'design_id': design, 'revision': 'r01',
        'execution_scope': 'production' if diagnostic_purpose is None else 'diagnostic',
        'diagnostic_purpose': diagnostic_purpose,
        'stage1': {'style': style, 'claim': claim, 'master_method': master_method,
                   'design_intent': '', 'region': '',
                   'date_range': '', 'architecture': '', 'references': [],
                   'features': [], 'concept_images': [], 'historical_review': None},
        'stage2': {'photo_room_mm': [86.3, 54.3, 1.2],
                   'uniform_carving_scale': True, 'mat': 'even_nominal_border',
                   'coherent_low_body': True, 'preserve_volumetric_ornament': True,
                   'connector': 'original_full_split_pegs_and_rear_blind_sockets',
                   'printer': 'Bambu Lab P2S', 'nozzle_mm': 0.4,
                   'first_layer_mm': 0.2, 'detail_layer_mm': 0.08,
                   'material': 'PLA', 'supports': False, 'petg': False,
                   'tower': False, 'raft': False, 'brim': False,
                   'color_sequence': ['gray_until_mat_complete', 'black'],
                   'bounded_size_cohort': [], 'stock_assumptions': None},
        'source': None, 'master_intake': None, 'stages': [], 'handoff': None,
        'print_authorized': False, 'publication_authorized': False,
    }
    execution_policy(recipe)
    save(path, recipe); return {'recipe': str(path), 'status': 'BRIEF_REQUIRED'}

def prompts(path, out):
    # Lazy import keeps local manufacturing stages independent of style drafting.
    from frame_style_prompts import compile_prompts
    return compile_prompts(path, out)


def stage_contract(recipe_path, stage_id, recipe=None, stack=()):
    """Validate the *current* transitive recipe, without executing a dependency."""
    recipe = load(recipe_path) if recipe is None else recipe
    policy = execution_policy(recipe)
    base = recipe_path.parent
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', stage_id):
        raise ValueError('Stage ID must be lowercase alphanumeric/hyphens.')
    if stage_id in stack: raise ValueError('Cyclic stage dependency: ' + ' -> '.join((*stack, stage_id)))
    ids = [x['id'] for x in recipe['stages']]
    if len(ids) != len(set(ids)): raise ValueError('Duplicate stage IDs are ambiguous.')
    owners={}
    for candidate in recipe['stages']:
        for output in candidate.get('outputs',[]):
            name=str(resolve(base,output))
            if name in owners:
                raise ValueError(f'Output has multiple stage owners: {name}')
            owners[name]=candidate['id']
    settings = recipe['stage2']
    expected = {'photo_room_mm': [86.3, 54.3, 1.2], 'supports': False,
                'petg': False, 'tower': False, 'raft': False, 'brim': False,
                'uniform_carving_scale': True, 'preserve_volumetric_ornament': True}
    if any(settings.get(k) != v for k, v in expected.items()):
        raise ValueError('Current manufacturing contract changed; resolve it before processing.')
    if stage_id not in ids: raise ValueError(f'Unknown stage dependency or ID: {stage_id}')
    stage = next(x for x in recipe['stages'] if x['id'] == stage_id)
    if stage.get('kind') != 'local_processing':
        raise ValueError('Runner accepts local_processing only; paid/UI/review/dispatch stages remain external.')
    required_intake = stage.get('requires_master_intake', False)
    if type(required_intake) is not bool:
        raise ValueError('requires_master_intake must be an explicit boolean.')
    intake = None
    if policy['execution_scope'] == 'production' or required_intake:
        from frame_factory_master_intake import validate_intake
        intake = validate_intake(recipe_path, recipe)
    # A stage is an explicit, hash-bound local program, not shell text.
    script = bound(base, stage['script']); argv = list(stage['argv'])
    if len(argv) < 2 or resolve(base, argv[1]) != Path(script['path']):
        raise ValueError('argv[1] must be the exact bound Python script.')
    if not Path(argv[0]).is_absolute() or not Path(argv[0]).is_file():
        raise ValueError('Freeze an absolute existing interpreter path in argv[0].')
    if stage.get('no_printer_or_network_actions') is not True:
        raise ValueError('Local script must be reviewed and declared free of printer/network actions.')
    if not isinstance(stage.get('code_dependencies'), list):
        raise ValueError('Explicit code_dependencies list required, including imported local helpers.')
    if not isinstance(stage.get('packages'), list):
        raise ValueError('Explicit packages list required, including geometry distributions.')
    code_dependencies = [bound(base, x) for x in stage['code_dependencies']]
    inputs = [bound(base, x) for x in stage['inputs']]
    outputs = [str(resolve(base, x)) for x in stage['outputs']]
    if not outputs or len(outputs) != len(set(outputs)):
        raise ValueError('Declare a nonempty, unique output contract.')
    dependencies = []
    for dep in stage.get('depends_on', []):
        current = stage_contract(recipe_path, dep, recipe, (*stack, stage_id))
        previous = load(base / '.factory-cache' / (dep + '.json'))
        if previous['status'] != 'COMPLETE': raise ValueError(f'Dependency incomplete: {dep}')
        if previous['cache_key'] != current['cache_key']:
            raise ValueError(f'Dependency contract changed: {dep}; retain evidence and use a new revision.')
        if [x['path'] for x in previous['outputs']] != current['outputs']:
            raise ValueError(f'Dependency cached output identity/count changed: {dep}')
        for x in previous['outputs']: bound(base, x)
        dependencies.append({'id': dep, 'cache_key': previous['cache_key']})
    key = canonical({'id': stage_id, 'script': script, 'argv': argv, 'inputs': inputs,
                     **({'execution_policy': policy, 'diagnostic_purpose': recipe.get('diagnostic_purpose')}
                        if recipe.get('schema_version', 1) == 2 else {}),
                     'outputs': outputs,
                     'settings': recipe['stage2'], 'dependencies': dependencies,
                     'code_dependencies': code_dependencies,
                     **({'master_intake': intake['verified_files'],
                         'intake_validator_sha256': digest(Path(__file__).with_name('frame_factory_master_intake.py')),
                         'intake_reference_validator_sha256': digest(Path(__file__).with_name('frame_style_prompts.py'))}
                        if intake is not None else {}),
                     'environment': environment_fingerprint(argv[0], stage.get('packages', [])),
                     'cwd': str(resolve(base, stage.get('cwd', '.'))),
                     'interpreter_sha256': digest(argv[0])})
    return {'cache_key': key, 'stage': stage, 'argv': argv,
            'outputs': outputs, 'base': base, 'execution_policy': {
                **policy, 'production_master_intake_checked': policy['production_master_intake_required'] and intake is not None}}

def run_stage(recipe_path, stage_id):
    # Serialize one recipe directory. Different isolated frame recipes may run
    # in parallel; two workers must never write a stage/cache/output together.
    cache_dir=recipe_path.parent/'.factory-cache'
    cache_dir.mkdir(exist_ok=True)
    with (cache_dir/'run.lock').open('a') as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError('Another worker is processing this recipe directory; do not launch a duplicate.')
        return _run_stage_locked(recipe_path,stage_id)

def _run_stage_locked(recipe_path, stage_id):
    contract = stage_contract(recipe_path, stage_id)
    base, stage, argv, key = (contract[k] for k in ('base', 'stage', 'argv', 'cache_key'))
    cache = base / '.factory-cache' / (stage_id + '.json')
    if cache.exists():
        previous = load(cache)
        if previous['cache_key'] != key:
            raise ValueError('Stage inputs/settings changed; preserve outputs and use a new revision/stage ID.')
        if previous.get('status') != 'COMPLETE':
            raise ValueError('Prior stage failed; retain its evidence and use a new stage/revision after diagnosis.')
        if [x['path'] for x in previous['outputs']] != contract['outputs']:
            raise ValueError('Cached output identity/count differs from the declared contract.')
        for x in previous['outputs']: bound(base, x)
        return {'status': 'CACHE_HIT', 'cache_key': key, 'outputs': previous['outputs'],
                **contract['execution_policy']}
    from frame_storage_budget import check_budget
    check_budget(reserve_bytes=int(stage.get('storage_reserve_bytes', 64*1024**2)))
    outputs = [Path(x) for x in contract['outputs']]
    if any(p.exists() for p in outputs):
        raise ValueError('Uncached output exists; do not overwrite it automatically.')
    cache.parent.mkdir(exist_ok=True)
    started = time.monotonic()
    with (cache.parent / (stage_id + '.log')).open('w') as log:
        proc = subprocess.run(argv, cwd=resolve(base, stage.get('cwd', '.')),
                              stdout=log, stderr=subprocess.STDOUT, shell=False)
    check_budget()
    report = {'status': 'FAILED', 'cache_key': key, 'argv': argv,
              **contract['execution_policy'],
              'seconds': time.monotonic()-started, 'exit_code': proc.returncode,
              'outputs': []}
    if proc.returncode == 0 and all(p.is_file() for p in outputs):
        report['outputs'] = [{'path': str(p), 'sha256': digest(p)} for p in outputs]
        report['status'] = 'COMPLETE'
    save(cache, report)
    if report['status'] != 'COMPLETE': raise ValueError(f'Stage failed; inspect {cache}')
    return report

def audit(path):
    d = load(path); base = path.parent; errors = []; verified = 0
    package_scope = 'legacy_unbound'
    production_intake_current = False
    claim = d.get('claim', 'period_inspired')
    try:
        roles = review_roles(claim)
    except ValueError as exc:
        errors.append(str(exc)); roles = ()
    subjects = {**d.get('artifacts', {}), **{k:d[k] for k in ('source','config') if d.get(k)}}
    def check(item):
        nonlocal verified
        try: bound(base, item); verified += 1
        except (KeyError, ValueError) as exc: errors.append(str(exc))
    # Old exact evidence packages retain completeness screening. Only a bound,
    # current schema-v2 production recipe can assert the new production intake.
    if d.get('recipe'):
        try:
            recipe_file = bound(base, d['recipe']); verified += 1
            recipe_path = Path(recipe_file['path']); recipe = load(recipe_path)
            policy = execution_policy(recipe); package_scope = policy['execution_scope']
            if d.get('execution_scope', package_scope) != package_scope:
                raise ValueError('Handoff execution_scope contradicts its bound recipe.')
            if (recipe.get('design_id') != d.get('design_id') or recipe.get('revision') != d.get('revision')
                    or recipe.get('stage1', {}).get('claim') != claim):
                raise ValueError('Handoff recipe does not bind current design, revision and claim.')
            if package_scope == 'production':
                from frame_factory_master_intake import validate_intake
                validate_intake(recipe_path, recipe)
                if bound(recipe_path.parent, recipe['source']) != bound(base, d['source']):
                    raise ValueError('Handoff source differs from the current reviewed master.')
                production_intake_current = True
        except (KeyError, ValueError, OSError, TypeError) as exc:
            errors.append(f'Production intake/scope: {exc}')
    elif d.get('schema_version') == 2 or d.get('execution_scope') == 'production':
        errors.append('New production handoff scope requires a bound current recipe.')
    def report(key, wrapper):
        if not wrapper.get('report'):
            errors.append(f'Missing {key} report'); return
        check(wrapper['report'])
        try:
            r=load(resolve(base,wrapper['report']['path']))
            if (r.get('decision') != 'PASS' or r.get('blockers') != []
                    or r.get('design_id') != d.get('design_id')
                    or not d.get('revision') or r.get('revision') != d.get('revision')):
                errors.append(f'Unresolved, contradictory or wrong-revision report: {key}')
            if r.get('criterion') != key: errors.append(f'Wrong report criterion: {key}')
            if (claim != 'period_inspired' and r.get('claim') != claim) or (
                    'claim' in r and r['claim'] != claim):
                errors.append(f'Report {key} does not bind current claim')
            if key in roles and 'role' in r and r['role'] != key:
                errors.append(f'Report {key} declares a contradictory reviewer role')
            for name in REPORT_SUBJECTS[key]:
                expected=subjects.get(name, {}).get('sha256')
                if not expected or r.get('subjects',{}).get(name) != expected:
                    errors.append(f'Report {key} does not bind current {name}')
        except (OSError, ValueError, AttributeError, TypeError) as exc:
            errors.append(f'Report {key} must be a structured current decision: {exc}')
    for key in ('source', 'config'):
        if d.get(key): check(d[key])
        else: errors.append(f'Missing {key}')
    for key in ARTIFACTS:
        if key not in d.get('artifacts', {}): errors.append(f'Missing artifact: {key}')
    for item in d.get('artifacts', {}).values(): check(item)
    for key in CHECKS:
        c = d.get('checks', {}).get(key, {})
        if c.get('decision') != 'PASS': errors.append(f'Check incomplete: {key}')
        report(key,c)
    m = d.get('nominal_mat', {})
    borders = m.get('borders_mm', [])
    tol = m.get('tolerance_mm')
    def finite_number(x):
        return type(x) in (float, int) and math.isfinite(x)
    if (len(borders) != 4 or not all(finite_number(x) and x > 0 for x in borders)
            or not finite_number(tol) or tol < 0):
        errors.append('Even mat needs measured four borders and a prior tolerance.')
    elif max(borders)-min(borders) > tol:
        errors.append('Nominal mat is uneven outside declared tolerance.')
    if not m.get('basis'): errors.append('Mat measurement basis absent; flower occlusion is separate.')
    for role in roles:
        review = d.get('reviews', {}).get(role, {})
        if review.get('decision') != 'PASS': errors.append(f'Independent {role} review pending')
        report(role,review)
    if d.get('print_authorized') is not False: errors.append('Factory handoff must not grant print authorization.')
    return {'design_id': d.get('design_id'), 'status': 'EVIDENCE_PACKAGE_COMPLETE_NOT_QUALITY_APPROVAL' if not errors else 'INCOMPLETE',
            'blockers': errors, 'verified_files': verified,
            'execution_scope': package_scope,
            'new_production_intake_current': production_intake_current,
            'approval_granted': False,
            'meaning': 'Completeness/hash screening, not a visual judgment, formal prototype gate, physical validation or print approval.'}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('new'); p.add_argument('recipe', type=Path); p.add_argument('--style', required=True); p.add_argument('--design', required=True)
    p.add_argument('--claim', choices=CLAIMS, default='period_inspired')
    p.add_argument('--master-method', choices=MASTER_METHODS, default='meshy')
    p.add_argument('--diagnostic-purpose', help='Create a bounded diagnostic recipe, never a production/handoff approval.')
    p = sub.add_parser('prompts'); p.add_argument('recipe', type=Path); p.add_argument('--out', type=Path, required=True)
    p = sub.add_parser('intake'); p.add_argument('recipe', type=Path)
    p = sub.add_parser('run'); p.add_argument('recipe', type=Path); p.add_argument('stage')
    p = sub.add_parser('audit'); p.add_argument('handoff', type=Path); p.add_argument('--out', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'new': report = init(args.recipe, args.style, args.design, args.claim, args.master_method,
                                                 diagnostic_purpose=args.diagnostic_purpose)
        elif args.command == 'prompts': report = prompts(args.recipe, args.out)
        elif args.command == 'intake':
            from frame_factory_master_intake import validate_intake
            report = validate_intake(args.recipe)
        elif args.command == 'run':
            if args.stage == 'all':
                stages = load(args.recipe)['stages']
                if not stages: raise ValueError('No processing adapters registered; an empty recipe is not a conversion.')
                report = {'status': 'LOCAL_PROCESSING_COMPLETE_NOT_APPROVAL',
                          'stages': [run_stage(args.recipe, x['id']) for x in stages],
                          **execution_policy(load(args.recipe))}
            else: report = run_stage(args.recipe, args.stage)
        else:
            report = audit(args.handoff)
            if args.out: save(args.out, report)
        print(json.dumps(report, indent=2))
        return 1 if report.get('status') == 'INCOMPLETE' else 0
    except (ValueError, KeyError, StopIteration, OSError, subprocess.CalledProcessError) as exc:
        print(json.dumps({'status': 'STOPPED', 'reason': str(exc)})); return 2

if __name__ == '__main__': sys.exit(main())
