#!/usr/bin/env python3
"""Compare global process provenance in actual editable and sliced archives.

This records changes; it does not approve a process or resolve object overrides.
Use --allow-change to fail a controlled trial on undeclared sliced-setting keys.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile


def sha_file(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def read_archive(path):
    path = Path(path).resolve()
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError('Duplicate archive members: ' + str(path))
        raw = archive.read('Metadata/project_settings.config')
        settings = json.loads(raw)
        if not isinstance(settings, dict):
            raise ValueError('Expected global settings object')
        members = {}
        for name in names:
            if name.endswith('.model') or name in (
                'Metadata/model_settings.config',
                'Metadata/custom_gcode_per_layer.xml',
            ):
                h = hashlib.sha256()
                with archive.open(name) as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                        h.update(chunk)
                members[name] = h.hexdigest()
        return {
            'path': str(path), 'sha256': sha_file(path),
            'settings_member_sha256': hashlib.sha256(raw).hexdigest(),
            'settings_count': len(settings), 'settings': settings,
            'scene_and_event_members': members,
            'gcode_members': [n for n in names if n.endswith('.gcode')],
        }


def differences(before, after):
    return {key: {'before_present': key in before, 'before': before.get(key),
                  'after_present': key in after, 'after': after.get(key)}
            for key in sorted(before.keys() | after.keys())
            if (key in before) != (key in after) or before.get(key) != after.get(key)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('before-editable', 'before-sliced', 'after-editable', 'after-sliced'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--allow-change', action='append', default=None)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        raise ValueError('Preserve previous report: ' + str(args.out))
    inputs = {name: read_archive(getattr(args, name)) for name in
              ('before_editable', 'before_sliced', 'after_editable', 'after_sliced')}
    changes = {phase: differences(inputs['before_' + phase]['settings'],
                                  inputs['after_' + phase]['settings'])
               for phase in ('editable', 'sliced')}
    unexpected = {phase: sorted(set(delta) - set(args.allow_change))
                  for phase, delta in changes.items()} if args.allow_change is not None else None
    report = {
        'schema': 'ACTUAL_ARCHIVE_GLOBAL_PROCESS_COMPARISON_V1',
        'producer': {'path': str(Path(__file__).resolve()),
                     'sha256': sha_file(Path(__file__))},
        'inputs': inputs, 'complete_cross_archive_changes': changes,
        'editable_to_sliced_changes': {
            side: differences(inputs[side + '_editable']['settings'],
                              inputs[side + '_sliced']['settings'])
            for side in ('before', 'after')},
        'allowed_change_keys': args.allow_change, 'unexpected_changes': unexpected,
        'undeclared_change_gate_pass': None if unexpected is None else not any(unexpected.values()),
        'limits': [
            'Global project settings only; inspect object/part overrides separately.',
            'Scene and height-event member hashes bind provenance, not material equivalence.',
            'No slice, geometry, physical, print or publication approval.'],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'report': str(args.out), 'sha256': sha_file(args.out),
                      'changed_keys': {p: list(c) for p, c in changes.items()},
                      'undeclared_change_gate_pass': report['undeclared_change_gate_pass']}))
    return 1 if unexpected is not None and any(unexpected.values()) else 0


if __name__ == '__main__':
    raise SystemExit(main())
