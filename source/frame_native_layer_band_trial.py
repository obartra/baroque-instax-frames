#!/usr/bin/env python3
"""Source-identical Bambu layer-band diagnostic, with no printer dispatch.

Adds one explicit range resource to a hash-bound simple two-normal-part archive.
Every original archive resource remains byte-identical. Actual native planes,
geometry readback and affected sculpture still require independent inspection.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import time
import xml.etree.ElementTree as ET
import zipfile


def binding(path):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def checked(record):
    if binding(record['path']) != record:
        raise ValueError('Stale exact input: ' + record['path'])
    return Path(record['path'])


def run(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError('Preserve all prior trials')
    request = json.loads(config.read_text())
    base, slicer = checked(request['base_project']), checked(request['slicer'])
    if request.get('diagnostic_only') is not True:
        raise ValueError('A diagnostic-only contract is required')
    with zipfile.ZipFile(base) as archive:
        infos = archive.infolist()
        if archive.testzip() or len(infos) != len({i.filename for i in infos}):
            raise ValueError('Invalid/ambiguous archive')
        resources = {i.filename: archive.read(i.filename) for i in infos}
    if any('layer_config_ranges' in name or 'layer_heights_profile' in name for name in resources):
        raise ValueError('Do not combine inherited variable-layer profiles')
    metadata = ET.fromstring(resources['Metadata/model_settings.config'])
    objects = metadata.findall('object')
    if len(objects) != 1 or len(metadata.findall('./plate/model_instance')) != 1:
        raise ValueError('Only the exercised single-object form is supported')
    parts = objects[0].findall('part')
    if len(parts) != 2 or any(part.get('subtype') != 'normal_part' for part in parts):
        raise ValueError('Exactly two normal parts, no modifiers, are required')
    settings = json.loads(resources['Metadata/project_settings.config'])
    for key, value in request['required_unchanged_settings'].items():
        if settings.get(key) != value:
            raise ValueError('Unexpected baseline setting: ' + key)
    original = {name: hashlib.sha256(data).hexdigest() for name, data in resources.items()}
    root = ET.Element('objects')
    # The exercised Bambu range format uses one-based model ordering, not the
    # resource/assembly ID. The native roundtrip must confirm it was applied.
    ranges = ET.SubElement(root, 'object', id='1')
    last = -math.inf
    bands = request['layer_bands']
    if not bands:
        raise ValueError('An explicit nonempty band prescription is required')
    for lo, hi, height in bands:
        if not all(type(v) in (float, int) and math.isfinite(v) for v in (lo, hi, height)):
            raise ValueError('Finite numeric bands required')
        if lo < last or lo < 0.2 or hi <= lo or height <= 0 or height > 0.28:
            raise ValueError('Invalid/overlapping diagnostic layer band')
        last = hi
        band = ET.SubElement(ranges, 'range', min_z=format(lo, '.17g'), max_z=format(hi, '.17g'))
        ET.SubElement(band, 'option', opt_key='layer_height').text = format(height, '.17g')
    extra_name = 'Metadata/layer_config_ranges.xml'
    extra = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    output.mkdir(parents=True)
    editable = output / 'Layer-Band-Trial-Editable-UNAPPROVED.3mf'
    sliced = output / 'Layer-Band-Trial-Sliced-UNAPPROVED.3mf'
    with zipfile.ZipFile(editable, 'w', zipfile.ZIP_DEFLATED) as archive:
        for info in infos:
            archive.writestr(info, resources[info.filename])
        archive.writestr(extra_name, extra)
    with zipfile.ZipFile(editable) as archive:
        if set(archive.namelist()) != set(resources) | {extra_name}:
            raise ValueError('Unexpected output archive resources')
        for name, data in resources.items():
            if archive.read(name) != data:
                raise ValueError('Original resource bytes changed')
    argv = [str(slicer), '--slice', '0', '--orient', '0', '--arrange', '0',
            '--outputdir', str(output), '--export-3mf', sliced.name, str(editable)]
    report = {'status': 'ONE_SOURCE_IDENTICAL_VARIABLE_LAYER_DIAGNOSTIC_NOT_APPROVAL',
              'config': binding(config), 'producer': binding(__file__),
              'base_project': request['base_project'], 'slicer': request['slicer'],
              'unchanged_original_resource_sha256': original,
              'only_added_resource': {'name': extra_name, 'sha256': hashlib.sha256(extra).hexdigest()},
              'layer_bands': bands, 'command': argv,
              'scope': 'Changing sampling changes manufactured detail even with unchanged source. Verify actual Z/height/planes and all affected forms before interpreting gains. No source loss waiver.',
              'print_authorized': False}
    report_path = output / 'LAYER-BAND-TRIAL.json'
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    start = time.monotonic()
    with (output / 'slice.log').open('w') as stream:
        process = subprocess.run(argv, stdout=stream, stderr=subprocess.STDOUT)
    report.update(exit_code=process.returncode, seconds=time.monotonic() - start,
                  outputs=[binding(p) for p in [editable, sliced, output / 'plate_1.gcode', output / 'result.json'] if p.is_file()])
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    if process.returncode or len(report['outputs']) != 4:
        raise RuntimeError('Native band diagnostic failed; preserve partial evidence')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = run(args.config, args.output)
    print(json.dumps({'exit_code': result['exit_code'], 'output': str(args.output)}), flush=True)
