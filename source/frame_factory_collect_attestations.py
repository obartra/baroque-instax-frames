#!/usr/bin/env python3
"""Collect explicit, current independent reports; never invent a PASS or dispatch.

Partial collections remain incomplete. The ordinary factory audit must still run
on the resulting file. This checks identity/completeness, not reviewer truth.
"""
import argparse
import hashlib
import json
from pathlib import Path

from frame_factory import CHECKS, REPORT_SUBJECTS, bound, review_roles


def record(path):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def collect(draft, reports, output):
    draft, output = Path(draft).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError('Preserve existing output: ' + str(output))
    d = json.loads(draft.read_text())
    if d.get('print_authorized') is not False or d.get('publication_authorized') is not False:
        raise ValueError('Explicit no-print/no-publication draft required')
    claim = d.get('claim', 'period_inspired')
    roles = review_roles(claim)
    expected = set(CHECKS) | set(roles)
    subjects = {**d['artifacts'], **{k: d[k] for k in ('source', 'config')}}
    for item in subjects.values():
        bound(draft.parent, item)
    # Always start from an unasserted inventory; do not silently inherit wrappers.
    for group, keys in (('checks', CHECKS), ('reviews', roles)):
        if set(d[group]) != set(keys):
            raise ValueError('Draft criteria differ from its current claim: ' + group)
        if any(d[group][key] != {'decision': 'INSUFFICIENT EVIDENCE', 'report': None} for key in keys):
            raise ValueError('Use the original unasserted draft, with every report explicitly supplied')
    seen, bindings = set(), []
    for path in reports:
        item = record(path)
        r = json.loads(Path(item['path']).read_text())
        key = r.get('criterion')
        if key not in expected or key in seen:
            raise ValueError('Unknown or duplicate report criterion: ' + str(key))
        seen.add(key)
        if r.get('design_id') != d['design_id'] or r.get('revision') != d['revision']:
            raise ValueError('Wrong report design/revision: ' + key)
        if (claim != 'period_inspired' and r.get('claim') != claim) or (
                'claim' in r and r['claim'] != claim):
            raise ValueError('Wrong or missing report claim: ' + key)
        if key in roles and 'role' in r and r['role'] != key:
            raise ValueError('Contradictory reviewer role: ' + key)
        decision = r.get('decision')
        if decision not in ('PASS', 'REVISE', 'INSUFFICIENT EVIDENCE'):
            raise ValueError('Explicit bounded decision required: ' + key)
        if not isinstance(r.get('blockers'), list) or (decision == 'PASS' and r['blockers']):
            raise ValueError('Contradictory or missing blockers: ' + key)
        for name in REPORT_SUBJECTS[key]:
            if r.get('subjects', {}).get(name) != subjects[name]['sha256']:
                raise ValueError('Report does not bind current ' + name + ': ' + key)
        group = 'checks' if key in CHECKS else 'reviews'
        d[group][key] = {'decision': decision, 'report': item}
        bindings.append(item)
    d['scope'] = ('Explicit independent attestation collection. Missing or unresolved criteria remain '
                  'incomplete; factory audit, formal prototype, physical acceptance and publication are separate.')
    d['attestation_collection'] = {'draft': record(draft), 'reports': bindings,
                                 'producer': record(__file__), 'approval_assertions_invented': 0}
    payload = json.dumps(d, indent=2, allow_nan=False) + '\n'
    output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation also prevents a concurrent collector overwriting a result.
    with output.open('x') as f:
        f.write(payload)
    return {'output': record(output), 'collected_reports': len(bindings),
            'missing_criteria': sorted(expected - seen),
            'print_authorized': False, 'publication_authorized': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--draft', type=Path, required=True)
    p.add_argument('--report', type=Path, action='append', required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    try:
        print(json.dumps(collect(a.draft, a.report, a.out), indent=2))
    except (ValueError, KeyError, OSError) as e:
        p.exit(2, str(e) + '\n')


if __name__ == '__main__':
    main()
