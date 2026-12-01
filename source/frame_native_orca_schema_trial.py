#!/usr/bin/env python3
"""One explicit foreign-engine schema diagnostic. Never dispatches a print.

This does not claim equivalence of algorithms or printer compatibility. The
prospect binds the two settings and every unchanged archive resource.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile
import xml.etree.ElementTree as ET


def binding(path):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def run(prospect, output, datadir):
    prospect, output, datadir = map(lambda p: Path(p).resolve(), (prospect, output, datadir))
    if output.exists():
        raise ValueError('Preserve every prior trial')
    request = json.loads(prospect.read_text())
    for name in ['base_project', 'engine', 'official_release', 'verified_download', 'source_provenance']:
        item = request[name]
        if binding(item['path']) != item:
            raise ValueError('Stale prospect input: ' + name)
    if [(r['key'], r['input_exact_value'], r['proposed_Orca_value']) for r in request['allowed_exact_project_setting_translations']] != [
            ('ensure_vertical_shell_thickness', 'enabled', 'ensure_all'),
            ('raft_first_layer_expansion', '-1', '0')]:
        raise ValueError('Only the reviewed two-field crosswalk is implemented')
    source = Path(request['base_project']['path'])
    with zipfile.ZipFile(source) as archive:
        infos = archive.infolist()
        if len({i.filename for i in infos}) != len(infos):
            raise ValueError('Duplicate archive resource names')
        resources = {i.filename: archive.read(i.filename) for i in infos}
    setting_name = 'Metadata/project_settings.config'
    guards = request['preconditions']
    if hashlib.sha256(resources[setting_name]).hexdigest() != guards['source_project_settings_resource_sha256']:
        raise ValueError('Changed project settings bytes')
    other = guards['exact_preserved_non_project_settings_resources_sha256']
    if set(resources) != set(other) | {setting_name}:
        raise ValueError('Unreviewed archive resource set')
    for name, digest in other.items():
        if hashlib.sha256(resources[name]).hexdigest() != digest:
            raise ValueError('Changed resource: ' + name)
    before = json.loads(resources[setting_name])
    for key, value in guards['nonoperative_support_guards'].items():
        if before.get(key) != value:
            raise ValueError('Support/raft guard not satisfied: ' + key)
    for key, value in guards['baseline_active_values_that_must_be_checked_after_import'].items():
        if before.get(key) != value:
            raise ValueError('Unexpected baseline active setting: ' + key)
    model_settings = ET.fromstring(resources['Metadata/model_settings.config'])
    subtypes = [{'id': p.attrib['id'], 'subtype': p.attrib.get('subtype')} for p in model_settings.iter('part')]
    if subtypes != guards['all_part_subtypes_normal']:
        raise ValueError('Unexpected parts/modifiers/enforcers')
    # This exact metadata resource is already bound above; additionally reject
    # any local support/raft override, even if a future prospect lists its hash.
    for element in model_settings.iter('metadata'):
        key = element.attrib.get('key', '').lower()
        if 'support' in key or 'raft' in key:
            raise ValueError('Local support/raft metadata is outside this adapter')
    after = dict(before)
    for row in request['allowed_exact_project_setting_translations']:
        key = row['key']
        if after[key] != row['input_exact_value']:
            raise ValueError('Crosswalk source value mismatch')
        after[key] = row['proposed_Orca_value']
    delta = {key: {'before': before.get(key), 'after': after.get(key)}
             for key in before.keys() | after.keys() if before.get(key) != after.get(key)}
    if set(delta) != {'ensure_vertical_shell_thickness', 'raft_first_layer_expansion'}:
        raise ValueError('Unexpected settings delta')
    output.mkdir(parents=True)
    translated = output / 'Explicit-TwoField-Translated-Editable-DIAGNOSTIC-NOT-FOR-PRINT.3mf'
    with zipfile.ZipFile(translated, 'w') as archive:
        for info in infos:
            payload = json.dumps(after, indent=2).encode() if info.filename == setting_name else resources[info.filename]
            archive.writestr(info, payload)
    with zipfile.ZipFile(translated) as archive:
        for name, value in resources.items():
            if name != setting_name and archive.read(name) != value:
                raise ValueError('Unchanged resource byte verification failed')
    effective = output / 'Orca-Actual-Exported-Settings.json'
    argv = [request['engine']['path'], '--datadir', str(datadir), '--allow-newer-file',
            '--slice', '0', '--orient', '0', '--arrange', '0', '--outputdir', str(output),
            '--export-settings', str(effective), '--export-statistics', '--export-3mf',
            'Orca-R33-Translated-Sliced-DIAGNOSTIC-NOT-FOR-PRINT.3mf', str(translated)]
    contract = {'status': 'ONE_EXPLICIT_TRANSLATED_ENGINE_DIAGNOSTIC_NOT_APPROVAL',
                'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                'prospect': binding(prospect), 'producer': binding(__file__),
                'source_project': binding(source), 'translated_project': binding(translated),
                'engine': request['engine'], 'exact_settings_delta': delta,
                'other_resource_sha256': other, 'command': argv,
                'stop_rule': 'One run only. Preserve all warnings, additional replacements and failures; no third mapping, no profile substitution, no retry or no-check. Output is geometry-only until independent exact settings/source/path audits.',
                'print_authorized': False, 'publication_authorized': False}
    contract_path = output / 'PRE-TRIAL-CONTRACT.json'
    contract_path.write_text(json.dumps(contract, indent=2) + '\n')
    log = output / 'slice.log'
    with log.open('w') as stream:
        process = subprocess.run(argv, stdout=stream, stderr=subprocess.STDOUT)
    result = {'exit_code': process.returncode, 'contract': binding(contract_path),
              'log': binding(log), 'files': [binding(p) for p in output.iterdir() if p.is_file()],
              'scope': 'Execution record only; inspect all settings/warnings/source and actual paths before interpreting any gain.',
              'print_authorized': False}
    (output / 'SLICE-EXECUTION.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prospect', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--datadir', type=Path, required=True)
    args = parser.parse_args()
    result = run(args.prospect, args.output, args.datadir)
    print(json.dumps({'exit_code': result['exit_code'], 'output': str(args.output)}), flush=True)
