#!/usr/bin/env python3
"""Bind an explicit artifact inventory into a factory draft; never create approvals."""
import argparse
import hashlib
import json
from pathlib import Path

from frame_factory import ARTIFACTS, CHECKS, bound, execution_policy, load, review_roles, save


def bind(base, value):
    item = {'path': value} if isinstance(value, (str, Path)) else dict(value)
    if 'zip_member' in item:
        # Preserve the distinct engine-container and embedded-output identities.
        # No loose Gcode copy is needed merely to construct the draft.
        return bound(base, item)
    path = Path(item['path'])
    path = (path if path.is_absolute() else base / path).resolve()
    if not path.is_file():
        raise ValueError(f'Missing subject: {path}')
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if item.get('sha256') and item['sha256'] != actual:
        raise ValueError(f'Stale subject: {path}')
    return {'path': str(path), 'sha256': actual}


def build(inventory_path, output):
    if output.exists():
        raise ValueError('Draft already exists; preserve it and select a new output.')
    data = json.loads(inventory_path.read_text())
    if not data.get('design_id') or not data.get('revision'):
        raise ValueError('Explicit design_id and revision required.')
    if data.get('print_authorized') or data.get('publication_authorized'):
        raise ValueError('A draft must not grant print or publication authority.')
    missing = sorted(set(ARTIFACTS) - data.get('artifacts', {}).keys())
    if missing:
        raise ValueError('Incomplete artifact inventory: ' + ', '.join(missing))
    base = inventory_path.parent
    claim = data.get('claim', 'period_inspired')
    roles = review_roles(claim)
    recipe_binding = bind(base, data['recipe']) if data.get('recipe') else None
    policy = execution_policy(load(recipe_binding['path'])) if recipe_binding else None
    if data.get('execution_scope') == 'production' and not recipe_binding:
        raise ValueError('New production handoff scope requires a bound current recipe.')
    if policy and data.get('execution_scope', policy['execution_scope']) != policy['execution_scope']:
        raise ValueError('Handoff execution_scope contradicts its bound recipe.')
    result = {
        'schema_version': 2 if recipe_binding else 1,
        **({'recipe': recipe_binding, 'execution_scope': policy['execution_scope']} if recipe_binding else {}),
        'design_id': data['design_id'],
        'revision': data['revision'],
        'claim': claim,
        'scope': 'Exact artifact inventory DRAFT. All criterion decisions remain pending.',
        'source': bind(base, data['source']),
        'config': bind(base, data['config']),
        'artifacts': {key: bind(base, item) for key, item in data['artifacts'].items()},
        'nominal_mat': data['nominal_mat'],
        'dimensions_mm': data.get('dimensions_mm'),
        'estimates': data.get('estimates'),
        'evidence': {key: bind(base, item) for key, item in data.get('evidence', {}).items()},
        'checks': {key: {'decision': 'INSUFFICIENT EVIDENCE', 'report': None} for key in CHECKS},
        'reviews': {key: {'decision': 'INSUFFICIENT EVIDENCE', 'report': None}
                    for key in roles},
        'inventory_input': bind(base, inventory_path.resolve()),
        'print_authorized': False,
        'publication_authorized': False,
        'validation_risks': data.get('validation_risks', []),
    }
    save(output, result)
    return {'draft': str(output.resolve()), 'bound_artifacts': len(result['artifacts']),
            'approval_assertions_created': 0, 'status': 'REVIEW_REQUIRED'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inventory', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    try:
        print(json.dumps(build(args.inventory.resolve(), args.out.resolve()), indent=2))
    except (ValueError, KeyError, OSError) as error:
        p.exit(2, str(error) + '\n')


if __name__ == '__main__':
    main()
