#!/usr/bin/env python3
"""Create an honest per-design work record. Never generates, slices or prints."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'workflows/frame-renewal'


def file_record(path):
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    if not p.is_file():
        return {'path': str(p), 'exists': False}
    return {'path': str(p), 'exists': True, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='action', required=True)
    n = sub.add_parser('new')
    n.add_argument('slug')
    n.add_argument('--revision', default='r01')
    n.add_argument('--output', type=Path, help='Optional isolated output for verification.')
    a = p.parse_args()
    if not re.fullmatch(r'[a-z0-9-]+', a.revision):
        p.error('Revision must be lowercase alphanumeric/hyphens.')
    campaign = json.loads((WORK / 'campaign.json').read_text())
    entry = next((x for x in campaign['designs'] if x['slug'] == a.slug), None)
    if not entry:
        p.error('Choose a catalog design slug from campaign.json.')
    directory = a.output or ROOT / 'studies/frame-renewal' / a.slug / a.revision
    if directory.exists():
        p.error('Output exists; preserve it and choose a new revision instead of overwriting.')
    recipe = json.loads((WORK / 'shared-engineering-contract.json').read_text())
    job = {'schema_version': 1, 'design_id': a.slug, 'name': entry['name'],
           'revision': a.revision, 'created_at': dt.datetime.now(dt.timezone.utc).isoformat(),
           'status': 'INVENTORY_AND_BRIEF_PENDING_NOT_APPROVED',
           'scope': 'Development; no automatic Meshy spend, print or publication from scaffolding.',
           'original_collection_identity': entry['identity'],
           'orientation': entry['orientation'], 'shape': entry['shape'],
           'inputs': {k: file_record(v) for k, v in entry['inputs'].items()},
           'shared_engineering_contract': recipe,
           'geometry_contract': {'frozen': False, 'features': [], 'references': [],
                                 'design_specific_views': [], 'source_transform': None,
                                 'outer_target_mm': None, 'image_mask_overlay': None,
                                 'matching_back_compatibility': 'MUST_TEST_NOT_INHERITED'},
           'meshy': {'credit_ledger': str(WORK / 'meshy-credit-ledger.json'),
                     'tasks': [], 'source_images': [], 'request_sha256': None,
                     'generation_needed': 'DECIDE_AFTER_SOURCE_REVIEW'},
           'iterations': [],
           'reviews': {'concept_historian': 'PENDING', 'concept_sculptor': 'PENDING',
                       'geometry_historian': 'PENDING', 'geometry_sculptor': 'PENDING',
                       'manufacturing': 'PENDING', 'physical': 'PENDING'},
           'artifacts': {}, 'print_submitted': False, 'print_started': False,
           'completed': False, 'physical_user_acceptance': False, 'published': False}
    directory.mkdir(parents=True)
    (directory / 'JOB.json').write_text(json.dumps(job, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({'created': str(directory / 'JOB.json'),
                      'missing_inputs': [k for k,v in job['inputs'].items() if not v['exists']],
                      'status': job['status']}, indent=2))


if __name__ == '__main__':
    main()
