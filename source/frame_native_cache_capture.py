#!/usr/bin/env python3
"""Capture one unchanged Bambu project's stock intermediate slice cache.

Diagnostic only: no setting overrides, archive mutation, cache replay or dispatch.
An export cache does not include every internal Arachne transformation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time
from zipfile import ZipFile


def binding(path):
    path = Path(path).resolve()
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            h.update(block)
    return {'path': str(path), 'sha256': h.hexdigest()}


def run(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    request = json.loads(config.read_text())
    if output.exists():
        raise ValueError('Preserve earlier capture evidence.')
    inputs = {}
    for key in ('base_project', 'slicer'):
        record = request[key]
        path = Path(record['path']).resolve()
        if binding(path) != record:
            raise ValueError('Stale input: ' + key)
        inputs[key] = path
    if set(request) - {'base_project', 'slicer', 'maximum_seconds',
                       'maximum_output_bytes', 'minimum_free_bytes', 'purpose'}:
        raise ValueError('Unsupported capture setting; no process overrides.')
    with ZipFile(inputs['base_project']) as archive:
        if len(archive.namelist()) != len(set(archive.namelist())) or archive.testzip():
            raise ValueError('Corrupt or ambiguous input archive.')
        settings = json.loads(archive.read('Metadata/project_settings.config'))
    maximum_seconds = int(request['maximum_seconds'])
    maximum_bytes = int(request['maximum_output_bytes'])
    minimum_free = int(request['minimum_free_bytes'])
    if min(maximum_seconds, maximum_bytes, minimum_free) <= 0:
        raise ValueError('Explicit positive resource limits required.')
    if shutil.disk_usage(output.parent).free < minimum_free:
        raise ValueError('Insufficient free space before capture.')
    output.mkdir()
    cache = output / 'cache'
    cache.mkdir()
    sliced = output / 'Unchanged-Source-Cache-Capture-NOT-FOR-PRINT.3mf'
    effective = output / 'Actual-Exported-Settings.json'
    # Bambu executes action flags in their argv order. Cache export is a flag
    # consumed during slicing, so it must precede --slice (unlike 3MF export).
    argv = [str(inputs['slicer']), '--export-slicedata', str(cache),
            '--slice', '0', '--orient', '0', '--arrange', '0',
            '--outputdir', str(output), '--export-3mf',
            sliced.name, '--export-settings',
            str(effective), str(inputs['base_project'])]
    report = {'status': 'FROZEN_UNCHANGED_SOURCE_CACHE_CAPTURE_NOT_APPROVAL',
              'config': binding(config), 'producer': binding(__file__),
              'base_project': request['base_project'], 'slicer': request['slicer'],
              'argv': argv, 'setting_overrides': {},
              'original_settings_sha256': hashlib.sha256(
                  json.dumps(settings, sort_keys=True).encode()).hexdigest(),
              'purpose': request['purpose'], 'print_authorized': False,
              'publication_authorized': False}
    journal = output / 'CAPTURE-EXECUTION.json'
    journal.write_text(json.dumps(report, indent=2) + '\n')
    started = time.monotonic()
    stopped = None
    with (output / 'slice.log').open('w') as log:
        child = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT)
        while child.poll() is None:
            elapsed = time.monotonic() - started
            size = sum(p.stat().st_size for p in output.rglob('*') if p.is_file())
            if elapsed > maximum_seconds:
                stopped = 'declared capture time limit'
            elif size > maximum_bytes:
                stopped = 'declared total output byte limit'
            elif shutil.disk_usage(output).free < minimum_free:
                stopped = 'declared minimum free-space limit'
            if stopped:
                child.terminate()
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
                break
            time.sleep(0.5)
    report.update(exit_code=child.returncode, elapsed_seconds=time.monotonic() - started,
                  resource_stop=stopped, outputs=[binding(p) for p in sorted(
                      output.rglob('*')) if p.is_file() and p != journal])
    missing = [str(p) for p in (sliced, effective) if not p.is_file()]
    if not list(cache.rglob('*.json')):
        missing.append('cache/*.json')
    report['missing_required_outputs'] = missing
    report['status'] = ('CAPTURE_PROCESS_COMPLETE_REQUIRES_SOURCE_CACHE_SETTINGS_READBACK'
                        if child.returncode == 0 and not stopped and not missing else
                        'CAPTURE_STOP_PRESERVE_PARTIAL_OUTPUTS')
    journal.write_text(json.dumps(report, indent=2) + '\n')
    if child.returncode or stopped:
        raise ValueError('Capture failed: ' + str(stopped or child.returncode))
    if missing:
        raise ValueError('Capture omitted required output; do not claim cache evidence.')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = run(args.config, args.output)
    print(json.dumps({'status': result['status'], 'output': str(args.output)}))
