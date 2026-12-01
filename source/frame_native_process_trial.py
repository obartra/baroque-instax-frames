#!/usr/bin/env python3
"""Slice one explicit process-only change while preserving native mesh resources.

This local diagnostic never sends a job. The caller binds its config, source
project and slicer in a factory recipe. Findings need independent interpretation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
from zipfile import ZipFile, ZIP_DEFLATED

ALLOWED = {'wall_generator', 'min_bead_width', 'min_feature_size',
           'wall_transition_length', 'wall_transition_filter_deviation',
           'wall_transition_angle', 'wall_distribution_count',
           'detect_thin_wall',
           # Reserved for separately preregistered source-solid underlay tests;
           # inclusion does not authorize a density trial or exterior-void fill.
           'sparse_infill_density', 'sparse_infill_pattern'}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(config, output):
    config = config.resolve(); output = output.resolve()
    k = json.loads(config.read_text())
    base = Path(k['base_project']['path'])
    if not base.is_absolute():
        base = config.parent / base
    base = base.resolve()
    if digest(base) != k['base_project']['sha256']:
        raise ValueError('Stale base project.')
    slicer = Path(k['slicer']['path']).resolve()
    if digest(slicer) != k['slicer']['sha256']:
        raise ValueError('Stale slicer binary.')
    overrides = k['overrides']
    if not overrides or set(overrides) - ALLOWED:
        raise ValueError('Only explicit wall-process diagnostic overrides are allowed.')
    if any(not isinstance(v, str) for v in overrides.values()):
        raise ValueError('Use the native string representation for each setting.')
    if output.exists():
        raise ValueError('Preserve existing output directories; choose a new revision.')
    with ZipFile(base) as z:
        if len(z.namelist()) != len(set(z.namelist())):
            raise ValueError('Duplicate archive member names are ambiguous; refuse process trial.')
        if z.testzip():
            raise ValueError('Corrupt base archive.')
        resources = {name: z.read(name) for name in z.namelist()}
    original = json.loads(resources['Metadata/project_settings.config'])
    resolved = {**original, **overrides}
    delta = {name: [original.get(name), value] for name, value in overrides.items()
             if original.get(name) != value}
    if not delta:
        raise ValueError('No process setting changed.')
    different = list(resolved.get('different_settings_to_system', ['']))
    different[0] = ';'.join(sorted((set(different[0].split(';')) | set(overrides)) - {''}))
    resolved['different_settings_to_system'] = different
    resources['Metadata/project_settings.config'] = json.dumps(resolved, indent=2).encode()
    # Existing native toolpaths and thumbnails are not this experiment's output.
    removed = [name for name in resources if name.startswith(
        ('Metadata/plate_', 'Metadata/top_', 'Metadata/pick_'))]
    for name in removed:
        del resources[name]
    output.mkdir(parents=True)
    editable = output / 'Process-Trial-Editable-UNAPPROVED.3mf'
    sliced = output / 'Process-Trial-Sliced-UNAPPROVED.3mf'
    with ZipFile(editable, 'w', ZIP_DEFLATED) as z:
        for name, data in resources.items():
            z.writestr(name, data)
    command = [str(slicer), '--slice', '0', '--orient', '0', '--arrange', '0',
               '--outputdir', str(output), '--export-3mf', sliced.name, str(editable)]
    report = {'status': 'PROCESS_ONLY_TRIAL_NOT_APPROVAL', 'print_authorized': False,
        'base_project': {'path': str(base), 'sha256': digest(base)},
        'slicer': {'path': str(slicer), 'sha256': digest(slicer)},
        'config': {'path': str(config), 'sha256': digest(config)},
        'script_sha256': digest(__file__), 'setting_delta': delta,
        'metadata_delta': ['different_settings_to_system'],
        'preserved_resources_sha256': {name: hashlib.sha256(data).hexdigest()
            for name, data in resources.items() if name != 'Metadata/project_settings.config'},
        'removed_stale_resources': removed, 'command': command}
    report_path = output / 'PROCESS-TRIAL.json'
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    started = time.monotonic()
    with (output / 'slice.log').open('w') as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
    report.update(exit_code=result.returncode, seconds=time.monotonic() - started)
    required = [editable, sliced, output / 'result.json', output / 'plate_1.gcode']
    report['outputs'] = [{'path': str(p), 'sha256': digest(p)}
                         for p in required if p.is_file()]
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    if result.returncode:
        raise ValueError('Native child failed: ' + str(result.returncode))
    if not all(p.is_file() for p in required):
        raise ValueError('Native child omitted required outputs.')
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(run(a.config, a.output), indent=2))
