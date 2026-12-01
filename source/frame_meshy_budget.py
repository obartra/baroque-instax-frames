#!/usr/bin/env python3
"""Shared campaign reservations. No network calls, generation or printer control."""
import argparse
import contextlib
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import re
import tempfile

DEFAULT = Path(__file__).resolve().parents[1] / 'workflows/frame-renewal/meshy-credit-ledger.json'
HELD = {'reserved', 'submitted', 'unknown'}
FRAME_SLUGS = frozenset({'segmental-arch', 'botanical-garland', 'acanthus-gallery',
    'floral-corners', 'cushion-cartouche', 'portrait-oval', 'landscape-oval', 'canted-octagon'})


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def balance(transactions, cap):
    spent = sum(t['charged_credits'] for t in transactions if t['state'] == 'settled')
    held = sum(t['reserved_credits'] for t in transactions if t['state'] in HELD)
    return {'cap_credits': cap, 'confirmed_spent': spent,
            'unresolved_reserved': held, 'available': cap - spent - held,
            'over_cap': spent + held > cap}


def totals(d):
    result = balance(d['transactions'], d['cap_credits'])
    if d['schema_version'] == 2:
        result['per_frame'] = {slug: balance([t for t in d['transactions'] if t['design'] == slug], cap)
                               for slug, cap in sorted(d['per_frame_caps'].items())}
        result['any_frame_over_cap'] = any(v['over_cap'] for v in result['per_frame'].values())
    return result


def validate(d):
    if type(d.get('schema_version')) is not int or d['schema_version'] not in {1, 2}:
        raise ValueError('Unexpected campaign schema/cap; never initialize or reset this ledger implicitly.')
    if d['schema_version'] == 1:
        if type(d.get('cap_credits')) is not int or d['cap_credits'] != 200:
            raise ValueError('Historical schema 1 requires its original 200-credit cap.')
    else:
        caps = d.get('per_frame_caps')
        if not isinstance(caps, dict) or set(caps) != FRAME_SLUGS or any(type(v) is not int or v != 100 for v in caps.values()):
            raise ValueError('Schema 2 requires the exact eight collection slugs, each with a 100-credit TOTAL cap.')
        if type(d.get('cap_credits')) is not int or d['cap_credits'] != sum(caps.values()):
            raise ValueError('Schema 2 aggregate cap must equal the explicit per-frame caps (800).')
        authority = d.get('authorization_update')
        if not isinstance(authority, dict) or any(not isinstance(authority.get(k), str) or not authority[k].strip()
                for k in ['user_instruction', 'authorized_local_date', 'evidence']):
            raise ValueError('Schema 2 requires an explicit authorization_update with user_instruction, authorized_local_date and evidence.')
        if type(authority.get('prior_cap_credits')) is not int or authority['prior_cap_credits'] != 200 or authority.get('existing_spend_counts_toward_per_frame_caps') is not True:
            raise ValueError('Schema 2 must preserve the prior 200-credit campaign and count all existing spend toward frame caps.')
    policy = d.get('new_reservation_policy')
    if policy is not None and policy != {'schema': 'frame-meshy-prepaid-policy/v1', 'required': True}:
        raise ValueError('Unknown prospective new-reservation policy; never infer or activate it implicitly.')
    seen = set()
    for t in d['transactions']:
        if t['id'] in seen:
            raise ValueError('Duplicate transaction ID in ledger.')
        seen.add(t['id'])
        if d['schema_version'] == 2 and t.get('design') not in FRAME_SLUGS:
            raise ValueError('Unbudgeted design in schema 2; reconcile its true history rather than silently omitting it.')
        if t['state'] not in HELD | {'released', 'settled'}:
            raise ValueError('Unknown transaction state.')
        if type(t['reserved_credits']) is not int or t['reserved_credits'] < 0:
            raise ValueError('Invalid reserved credits.')
        if t['state'] == 'settled' and (type(t.get('charged_credits')) is not int or t['charged_credits'] < 0):
            raise ValueError('Invalid settled charge.')


@contextlib.contextmanager
def ledger(path):
    if not path.is_file():
        raise ValueError('Ledger missing. Restore the existing campaign record; do not silently reset the budget.')
    with path.with_suffix(path.suffix + '.lock').open('a') as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        original = path.read_text()
        d = json.loads(original)
        validate(d)
        yield d
        validate(d)
        if json.loads(original) == d:
            return
        # Same-directory atomic replacement; lock lives in a stable separate inode.
        fd, tmp = tempfile.mkstemp(prefix='.' + path.name, dir=path.parent)
        try:
            with os.fdopen(fd, 'w') as stream:
                stream.write(json.dumps(d, indent=2, ensure_ascii=False) + '\n')
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)


def operate(d, a):
    if a.command == 'status':
        return {**totals(d), 'pending': [t for t in d['transactions'] if t['state'] in HELD]}
    if not a.evidence.strip():
        raise ValueError('An evidence reference is required.')
    existing = next((t for t in d['transactions'] if t['id'] == a.id), None)
    if a.command == 'reserve':
        if not re.fullmatch(r'[a-z0-9][a-z0-9._-]{0,119}', a.id):
            raise ValueError('Use a stable lowercase transaction ID.')
        if a.credits < 0 or not re.fullmatch(r'[a-f0-9]{64}', a.request_sha256):
            raise ValueError('Require nonnegative integer credits and a SHA256 of the exact request/input/settings record.')
        fields = {'design': a.design, 'operation': a.operation,
                  'reserved_credits': a.credits, 'request_sha256': a.request_sha256}
        if existing:
            if all(existing.get(k) == v for k, v in fields.items()) and existing['state'] in HELD:
                return {'idempotent_existing_reservation': existing, **totals(d)}
            raise ValueError('ID already used; inspect its task. A settled/released ID cannot submit again.')
        if any(t['request_sha256'] == a.request_sha256 and t['state'] in HELD for t in d['transactions']):
            raise ValueError('Same request already unresolved. Reconcile before retrying.')
        # Prospective only: existing held IDs returned above retain their original
        # history/idempotence. No status/submitted/settled operation is re-gated.
        prepaid = None
        request_path = getattr(a, 'prepaid_request', None)
        if d.get('new_reservation_policy') is not None or request_path is not None:
            if request_path is None:
                raise ValueError('New selected-master/repair reservation requires --prepaid-request under opt-in policy.')
            from frame_meshy_prepaid_request import validate_request
            prepaid = validate_request(Path(request_path))
            if (prepaid['request']['sha256'] != a.request_sha256 or
                    prepaid['design_id'] != a.design or prepaid['operation'] != a.operation or
                    prepaid['quoted_credits'] != a.credits):
                raise ValueError('Reservation differs from exact reviewed request/quote.')
        status = totals(d)
        if status['over_cap'] or status.get('any_frame_over_cap'):
            raise ValueError('A verified charge has exceeded a campaign or frame cap. Stop new reservations and ask the user; never discard the charge.')
        if d['schema_version'] == 2:
            if a.design not in d['per_frame_caps']:
                raise ValueError('Unknown or unbudgeted frame. Use an exact authorized collection slug.')
            if status['per_frame'][a.design]['available'] < a.credits:
                raise ValueError('Insufficient budget for this frame; another frame\'s allocation cannot be borrowed.')
        if status['available'] < a.credits:
            raise ValueError('Insufficient campaign budget. Ask the user before increasing spending; do not reset the ledger.')
        existing = {'id': a.id, **fields, 'state': 'reserved', 'created_at': now(), 'events': []}
        if prepaid is not None:
            existing['prepaid_request_gate'] = {
                'request': prepaid['request'], 'subjects': prepaid['subjects'],
                'scope': 'Input/layout/quote identity only; no service/fit/print approval.'}
        d['transactions'].append(existing)
    else:
        if not existing:
            raise ValueError('Unknown reservation ID.')
        state = existing['state']
        if a.command == 'submitted':
            if state == 'submitted' and existing.get('task_id') == a.task_id:
                return {'idempotent_existing_submission': existing, **totals(d)}
            if state not in {'reserved', 'unknown'} or not a.task_id.strip():
                raise ValueError('Submission must link a reserved/uncertain task to a verified task/action ID.')
            existing['task_id'] = a.task_id
            existing['state'] = 'submitted'
        elif a.command == 'unknown':
            if state not in HELD:
                raise ValueError('Only unresolved tasks can become unknown.')
            existing['state'] = 'unknown'
        elif a.command == 'release':
            if state != 'reserved':
                raise ValueError('Only a definitely unsubmitted reservation can be released. Settle actual/uncertain tasks with charge evidence.')
            if not a.not_submitted:
                raise ValueError('Release requires --not-submitted and evidence of no submission.')
            existing['state'] = 'released'
        elif a.command == 'settle':
            if state == 'settled' and existing.get('charged_credits') == a.charged:
                return {'idempotent_existing_settlement': existing, **totals(d)}
            if state not in {'submitted', 'unknown'} or a.charged < 0:
                raise ValueError('Settle a submitted/unknown task with a nonnegative verified charge; do not assume a refund.')
            existing['charged_credits'] = a.charged
            existing['state'] = 'settled'
            existing['quote_exceeded'] = a.charged > existing['reserved_credits']
    existing['events'].append({'at': now(), 'action': a.command, 'evidence': a.evidence})
    d['updated_at'] = now()
    return {'transaction': existing, **totals(d)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ledger', type=Path, default=DEFAULT, help='Use a test copy only for verification; the live campaign has one shared ledger.')
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('status')
    for command in ['reserve', 'submitted', 'unknown', 'release', 'settle']:
        q = sub.add_parser(command)
        q.add_argument('--id', required=True)
        q.add_argument('--evidence', required=True)
        if command == 'reserve':
            q.add_argument('--design', required=True)
            q.add_argument('--operation', required=True)
            q.add_argument('--credits', type=int, required=True)
            q.add_argument('--request-sha256', required=True)
            q.add_argument('--prepaid-request', type=Path,
                           help='Current selected-concept/master request record; required only by opt-in new-reservation policy.')
        elif command == 'submitted':
            q.add_argument('--task-id', required=True)
        elif command == 'release':
            q.add_argument('--not-submitted', action='store_true')
        elif command == 'settle':
            q.add_argument('--charged', type=int, required=True)
    args = p.parse_args()
    try:
        with ledger(args.ledger.resolve()) as d:
            result = operate(d, args)
        print(json.dumps(result, indent=2))
    except (ValueError, KeyError, OSError, json.JSONDecodeError) as e:
        p.exit(2, f'Budget guard: {e}\n')


if __name__ == '__main__':
    main()
