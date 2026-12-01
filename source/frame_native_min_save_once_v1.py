#!/usr/bin/env python3
"""One actual, guarded native minimum-save slice; no geometry or printer action.

The minimum archive is path evidence, never a post-slice geometry readback.
Invoke only through the bound v5 guard after the root's storage release.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
from zipfile import ZipFile
import xml.etree.ElementTree as ET


def require(ok, message):
    if not ok:
        raise ValueError(message)


def stream_hash(stream, algorithm='sha256'):
    h = hashlib.new(algorithm)
    for data in iter(lambda: stream.read(1024 * 1024), b''):
        h.update(data)
    return h.hexdigest()


def binding(path):
    p = Path(path).resolve()
    with p.open('rb') as f:
        return {'path': str(p), 'sha256': stream_hash(f)}


def checked(record):
    p = Path(record['path']).resolve()
    require(binding(p) == record, 'Stale bound input: ' + str(p))
    return p


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def event_structure(data):
    root = ET.fromstring(data)
    return [(e.tag, dict(e.attrib)) for e in root.iter()]


def run(config):
    config = Path(config).resolve()
    k = json.loads(config.read_text())
    D = config.parent
    # This file is deliberately absent during preparation. Root must issue it.
    release = json.loads(Path(k['root_release_path']).read_text())
    require(release['status'] == 'RELEASED', 'No root storage release')
    require(release['config'] == binding(config), 'Release names another config')
    require(release['lease'] == k['lease'], 'Release changes the resource lease')
    engine, editable = checked(k['engine']), checked(k['editable'])
    event = checked(k['event'])
    strict = json.loads(checked(k['strict_editable_readback']).read_text())
    require(strict['project'] == k['editable'], 'Strict reader names another editable')
    require(strict['all_native_float32_coordinates_bitwise_exact'] is True and
            strict['all_source_integer_faces_exact'] is True and
            strict['normal_volume_count'] == k['normal_volume_count'],
            'Strict editable source identities incomplete')
    for rec in k['dependency_bindings']:
        checked(rec)
    with ZipFile(editable) as z:
        settings_bytes = z.read('Metadata/project_settings.config')
        input_event = z.read('Metadata/custom_gcode_per_layer.xml')
        settings = json.loads(settings_bytes)
    require(len(settings) == k['input_settings_count'], 'Input settings count changed')
    require(hashlib.sha256(settings_bytes).hexdigest() == k['input_settings_member_sha256'],
            'Complete input settings changed')
    require(hashlib.sha256(input_event).hexdigest() == k['input_event_member_sha256'],
            'Input height event changed')
    require(json.loads(event.read_text()) == k['event_value'], 'CLI event changed')
    out = Path(k['output_directory'])
    require(out.parent == D and not out.exists(), 'Fresh owned output required')
    argv = [str(engine), '--load-custom-gcodes', str(event), '--slice', '0',
            '--orient', '0', '--arrange', '0', '--min-save', '--outputdir',
            str(out), '--export-3mf', k['native_filename'], str(editable)]
    require(argv == k['argv'], 'Frozen engine argv changed')
    save(D / 'ENTRY-BEFORE-ENGINE.json', dict(config=binding(config),
         producer=binding(__file__), root_release=binding(k['root_release_path']),
         editable=k['editable'], strict_editable_readback=k['strict_editable_readback'],
         full_input_settings=settings, input_height_event=input_event.decode(),
         argv=argv, no_geometry_operation=True, print_authorized=False,
         publication_authorized=False))
    out.mkdir()
    start = time.monotonic()
    with (D / 'RAW-ENGINE-LOG.txt').open('wb') as log:
        p = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, check=False)
    inventory = {str(f.relative_to(D)): dict(binding(f), bytes=f.stat().st_size)
                 for f in out.rglob('*') if f.is_file()}
    save(D / 'RAW-RESULT-BEFORE-ASSERTIONS.json', dict(exit_code=p.returncode,
         seconds=time.monotonic() - start, outputs=inventory, auto_retry=False))
    require(p.returncode == 0, 'Engine failed; raw result preserved, no retry')
    native, plain = out / k['native_filename'], out / 'plate_1.gcode'
    with ZipFile(native) as z:
        names = z.namelist()
        native_settings = json.loads(z.read('Metadata/project_settings.config'))
        actual_event = z.read('Metadata/custom_gcode_per_layer.xml')
        with z.open('Metadata/plate_1.gcode') as f:
            embedded_sha = stream_hash(f)
        model_text = {n: z.read(n).decode() for n in names if n.endswith('.model')}
        delta = {key: [settings.get(key), native_settings.get(key)]
                 for key in sorted(settings.keys() | native_settings.keys())
                 if settings.get(key) != native_settings.get(key)}
        raw = dict(native=binding(native), gcode=binding(plain),
                   actual_native_members=[dict(name=i.filename,
                     uncompressed_bytes=i.file_size, compressed_bytes=i.compress_size)
                     for i in z.infolist()], full_native_settings=native_settings,
                   actual_dictionary_delta=delta, actual_height_event=actual_event.decode(),
                   embedded_gcode_sha256=embedded_sha, actual_model_member_text=model_text,
                   crc_error=z.testzip(), duplicate_members=len(names) != len(set(names)))
        save(D / 'RAW-READBACK-BEFORE-ASSERTIONS.json', raw)
    require(not raw['duplicate_members'] and raw['crc_error'] is None, 'Invalid native archive')
    require(len(native_settings) == k['native_settings_count'], 'Native settings count mismatch')
    require(delta == k['expected_exact_engine_delta'], 'Unexplained full effective process change')
    require(event_structure(actual_event) == event_structure(input_event), 'Native height event changed')
    require(embedded_sha == raw['gcode']['sha256'], 'Embedded/plain Gcode differs')
    for text in model_text.values():
        require(not any(e.tag.rsplit('}', 1)[-1] in ('mesh', 'object', 'item')
                        for e in ET.fromstring(text).iter()),
                'Unexpected geometry in minimum archive; scope must be reviewed')
    save(D / 'MIN-SAVE-READBACK.json', dict(status='ACTUAL_NATIVE_MIN_SAVE_PROCESS_EVENT_AND_GCODE_IDENTITY_PASS',
         config=binding(config), native=raw['native'], gcode=raw['gcode'],
         input_settings_count=len(settings), native_settings_count=len(native_settings),
         actual_dictionary_delta=delta, actual_embedded_plain_gcode_identical=True,
         actual_height_event_unchanged=True, strict_editable_readback=k['strict_editable_readback'],
         post_slice_internal_geometry_readback='NOT_AVAILABLE_MIN_SAVE_OMITS_GEOMETRY',
         actual_path_source_feature_fidelity='PENDING', all_100_actual_film_mask_cases='PENDING',
         adoption=False, print_authorized=False, publication_authorized=False))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', required=True, type=Path)
    run(p.parse_args().config)
