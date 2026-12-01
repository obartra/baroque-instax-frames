#!/usr/bin/env python3
"""Prepare exactly one bound native string-setting change, without slicing.

All other archive members and every unrelated settings byte remain unchanged.
This diagnostic does not infer manufacturing or geometry approval.
"""
import argparse, hashlib, json, re, shutil
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from frame_native_process_trial import ALLOWED


def bind(path):
    p = Path(path).resolve()
    return {'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}


def run(config):
    config = Path(config).resolve(); k = json.loads(config.read_text())
    assert k['diagnostic_only'] is True
    base = Path(k['base_project']['path']).resolve()
    assert bind(base) == k['base_project']
    output = Path(k['output_directory']).resolve()
    assert not output.exists(), 'Preserve existing outputs'
    key, before, after = k['setting'], k['expected_before'], k['after']
    assert key in ALLOWED and type(before) is str and type(after) is str and before != after
    member = 'Metadata/project_settings.config'
    with ZipFile(base) as zin:
        assert len(zin.namelist()) == len(set(zin.namelist())) and zin.testzip() is None
        original = zin.read(member); old = json.loads(original)
        assert old[key] == before
        # Require a single literal field occurrence, then preserve all other bytes.
        pattern = re.compile(rb'("' + re.escape(key.encode()) + rb'"\s*:\s*)' + re.escape(json.dumps(before).encode()))
        matches = list(pattern.finditer(original)); assert len(matches) == 1
        m = matches[0]; start, stop = m.end(1), m.end()
        changed = original[:start] + json.dumps(after).encode() + original[stop:]
        new = json.loads(changed); delta = {name: [old.get(name), new.get(name)] for name in old.keys() | new.keys() if old.get(name) != new.get(name)}
        assert delta == {key: [before, after]}
        assert key in set(old.get('different_settings_to_system', [''])[0].split(';')), 'Override must already be declared; no hidden metadata patch'
        output.mkdir(parents=True); editable = output/'Candidate-Editable-UNAPPROVED.3mf'
        with ZipFile(editable, 'w', ZIP_DEFLATED) as zout:
            for name in zin.namelist():
                if name == member: zout.writestr(name, changed)
                else:
                    with zin.open(name) as src, zout.open(name, 'w') as dst: shutil.copyfileobj(src, dst, length=1024*1024)
    with ZipFile(base) as zin, ZipFile(editable) as zout:
        assert zin.namelist() == zout.namelist() and zout.testzip() is None
        hashes = {}
        for name in zin.namelist():
            if name != member:
                a, b = hashlib.sha256(zin.read(name)).hexdigest(), hashlib.sha256(zout.read(name)).hexdigest()
                assert a == b; hashes[name] = a
        assert zout.read(member) == changed
    report = dict(scope='ONE_SETTING_PREPARED_ONLY_NOT_APPROVAL', config=bind(config), producer=bind(__file__), base=bind(base), editable=bind(editable), exact_setting_delta=delta, settings_before_sha256=hashlib.sha256(original).hexdigest(), settings_after_sha256=hashlib.sha256(changed).hexdigest(), settings_literal_value_byte_range=[start, stop], settings_literal_before=original[start:stop].decode(), settings_literal_after=changed[start:start+len(json.dumps(after).encode())].decode(), all_other_settings_bytes_unchanged=True, all_other_archive_members_byte_identical=hashes, native_executed=False, print_authorized=False)
    (output/'PREPARATION-REPORT.json').write_text(json.dumps(report, indent=2)+'\n')
    return report


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config', required=True, type=Path)
    print(json.dumps(run(p.parse_args().config), indent=2))
