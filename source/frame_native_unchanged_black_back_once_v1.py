"""Bound unchanged-source Black back: editable strict input, then one native run.

No CSG, repair, hardware relocation, print or publication. Native minimum output
has no geometry; editable input readback is a distinct, explicitly scoped check.
"""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import argparse, hashlib, json, os, subprocess, time
import xml.etree.ElementTree as ET
import numpy as np
import frame_native_single_body_project_stream_v2 as s
import frame_native_positive_volumes_project_stream_v2 as v2
from frame_native_positive_volumes_editable_readback_v2 import NativeFloat32ArrayReadback


def atom(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def setup(config):
    k = json.loads(config.read_text())
    release = json.loads(Path(k['root_release_path']).read_text())
    assert release['status'] == 'RELEASED' and release['config'] == s.binding(config)
    assert release['lease'] == k['lease']
    for ref in k['bindings']:
        s.checked(ref)
    assert os.statvfs(config.parent).f_bavail * os.statvfs(config.parent).f_frsize > k['lease']['disk_floor_bytes']
    return k, config.parent


def prepare(config):
    k, D = setup(config)
    O = D / 'editable'
    assert not O.exists()
    O.mkdir()
    source = s.checked(k['source'])
    v, f = s.arrays(source)
    assert len(v) == k['source_vertices'] and len(f) == k['source_faces']
    translation = np.asarray(k['source_to_print_translation_mm'], dtype=float)
    assert translation.shape == (3,) and np.isfinite(translation).all()
    assert np.array_equal(np.array([v.min(axis=0), v.max(axis=0)]), k['source_bounds_mm'])
    pv = v + translation
    assert all(np.array_equal(pv[:, axis], v[:, axis] + translation[axis]) for axis in range(3))
    assert pv[:, 2].min() == 0.0
    label = k['label']
    meta = ET.Element('config')
    plate = ET.SubElement(meta, 'plate')
    for key, value in [('plater_id', '1'), ('plater_name', label)]:
        ET.SubElement(plate, 'metadata', key=key, value=value)
    instance = ET.SubElement(plate, 'model_instance')
    for key, value in [('object_id', '3'), ('instance_id', '0'), ('identify_id', '103')]:
        ET.SubElement(instance, 'metadata', key=key, value=value)
    obj = ET.SubElement(meta, 'object', id='3')
    for key, value in [('name', label), ('extruder', '1')]:
        ET.SubElement(obj, 'metadata', key=key, value=value)
    ET.SubElement(obj, 'metadata', face_count=str(len(f)))
    part = ET.SubElement(obj, 'part', id='1', subtype='normal_part')
    for key, value in [('name', label), ('extruder', '1'), ('source_file', str(source))]:
        ET.SubElement(part, 'metadata', key=key, value=value)
    ET.SubElement(part, 'mesh_stat', face_count=str(len(f)))
    metadata = ET.tostring(meta, encoding='UTF-8', xml_declaration=True)
    project = O / k['editable_filename']
    with ZipFile(project, 'w', ZIP_DEFLATED) as z:
        with z.open(s.MODEL, 'w', force_zip64=True) as out:
            out.write(('<?xml version="1.0" encoding="UTF-8"?><model xmlns="' + s.NS +
                       '" unit="millimeter"><metadata name="Application">BambuStudio-02.09.02.62</metadata>'
                       '<resources><object id="1" type="model">').encode())
            v2.write_mesh(out, pv, f)
            out.write(('</object><object id="3" type="model"><components><component objectid="1"/>'
                       '</components></object></resources><build><item objectid="3" '
                       'transform="' + k['build_transform'] + '" printable="1"/></build></model>').encode())
        z.writestr(s.META, metadata)
        for member, ref in k['literal_metadata_members'].items():
            z.writestr(member, s.checked(ref).read_bytes())
    atom(D / 'RAW-EDITABLE-BEFORE-ASSERTIONS.json', dict(project=s.binding(project),
         source=k['source'], vertices=len(v), faces=len(f), source_translation=translation.tolist(),
         serialization='native_float32_9g', no_geometry_operation=True))
    structure = dict(assembly_id=3, part_id=1, expected_resource_ids=['1', '3'],
                     expected_components=[dict(objectid='1')],
                     expected_build_items=[dict(objectid='3', transform=k['build_transform'], printable='1')])
    reader = NativeFloat32ArrayReadback(pv, f, '1')
    with ZipFile(project) as z:
        assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist()))
        assert set(z.namelist()) == {s.MODEL, s.META, *k['literal_metadata_members']}
        root, resources, objects, meshids = s.model_skeleton(z, structure, reader)
        actual_meta, actual_obj, parts = s.validated_metadata(z, '3', meshids)
        assert z.read(s.META) == metadata and parts[0].attrib == {'id': '1', 'subtype': 'normal_part'}
        for member, ref in k['literal_metadata_members'].items():
            assert hashlib.sha256(z.read(member)).hexdigest() == ref['sha256']
        settings = json.loads(z.read(s.SETTINGS))
        assert settings == k['required_settings'] and len(settings) == 637
        assert not any('custom_gcode_per_layer' in n or 'layer_config' in n or 'layer_heights_profile' in n for n in z.namelist())
    s.checked(k['source'])
    atom(D / 'STRICT-EDITABLE-BACK-READBACK.json', dict(
         status='STRICT_EDITABLE_ALL_NATIVE_FLOAT32_BITS_ORDERED_INTEGER_FACES_NORMAL_METADATA_POSES_AND637_SETTINGS_PASS',
         config=s.binding(config), producer=s.binding(__file__), project=s.binding(project), source=k['source'],
         vertices=len(v), faces=len(f), all_native_float32_vertex_bits_exact=True,
         all_ordered_source_integer_faces_exact=True, all_complete_source_components_retained=True,
         master_float64_identity_claimed=False, source_to_print_translation_mm=translation.tolist(),
         build_transform=k['build_transform'], native_to_installed_translation_mm=k['native_to_installed_translation_mm'],
         normal_volume_count=1, all_parent_and_part_extruder1_Black=True, full_settings_count=637,
         full_settings_member=k['literal_metadata_members'][s.SETTINGS], no_height_events=True,
         source_architecture_hardware_unchanged_by_complete_arrays=True, native_executed=False,
         adopted=False, print_authorized=False, publication_authorized=False))


def native(config):
    k, D = setup(config)
    strict = json.loads((D / 'STRICT-EDITABLE-BACK-READBACK.json').read_text())
    project = s.checked(strict['project'])
    assert strict['config'] == s.binding(config) and strict['source'] == k['source']
    assert strict['all_native_float32_vertex_bits_exact'] and strict['all_ordered_source_integer_faces_exact']
    O = D / 'native'
    assert not O.exists() and not (D / 'ENTRY-BEFORE-ENGINE.json').exists()
    engine = s.checked(k['engine'])
    argv = [str(engine), '--slice', '0', '--orient', '0', '--arrange', '0', '--min-save',
            '--outputdir', str(O), '--export-3mf', k['native_filename'], str(project)]
    atom(D / 'ENTRY-BEFORE-ENGINE.json', dict(config=s.binding(config), producer=s.binding(__file__),
         strict_editable=s.binding(D / 'STRICT-EDITABLE-BACK-READBACK.json'), argv=argv,
         full_input_settings=k['required_settings'], no_height_events=True, one_engine_only=True,
         old_native_identity_claimed=False, print_authorized=False, publication_authorized=False))
    # A CLI engine must be absent before this once-only invocation.
    ps = subprocess.run(['ps', '-Ao', 'pid=,args='], capture_output=True, text=True, check=True).stdout
    assert not any(str(engine) in line and '--slice' in line for line in ps.splitlines()), 'Another native engine is running'
    O.mkdir()
    start = time.monotonic()
    with (D / 'RAW-ENGINE-LOG.txt').open('wb') as log:
        p = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, check=False)
    atom(D / 'RAW-ENGINE-RESULT-BEFORE-ASSERTIONS.json', dict(exit_code=p.returncode,
         seconds=time.monotonic() - start, files=[dict(s.binding(f), bytes=f.stat().st_size)
         for f in O.rglob('*') if f.is_file()], auto_retry=False))
    assert p.returncode == 0, 'No automatic retry; raw native failure preserved'
    archive, gcode = O / k['native_filename'], O / 'plate_1.gcode'
    with ZipFile(archive) as z:
        names = z.namelist()
        settings = json.loads(z.read(s.SETTINGS))
        delta = {key: [k['required_settings'].get(key), settings.get(key)]
                 for key in sorted(k['required_settings'].keys() | settings.keys())
                 if k['required_settings'].get(key) != settings.get(key)}
        with z.open('Metadata/plate_1.gcode') as f:
            embedded_sha = s.stream_hash(f)
        models = {n: z.read(n).decode() for n in names if n.endswith('.model')}
        raw = dict(native=s.binding(archive), gcode=s.binding(gcode), full_native_settings=settings,
                   actual_dictionary_delta=delta, embedded_gcode_sha256=embedded_sha, actual_model_member_text=models,
                   members=[dict(name=i.filename, bytes=i.file_size, compressed_bytes=i.compress_size) for i in z.infolist()],
                   crc_error=z.testzip(), no_height_events=not any('custom_gcode_per_layer' in n for n in names),
                   duplicate_names=len(names) != len(set(names)))
    atom(D / 'RAW-NATIVE-READBACK-BEFORE-ASSERTIONS.json', raw)
    assert not raw['duplicate_names'] and raw['crc_error'] is None
    assert len(settings) == 643 and delta == k['expected_engine_delta']
    assert raw['no_height_events'] and embedded_sha == raw['gcode']['sha256']
    for text in models.values():
        assert not any(e.tag.rsplit('}', 1)[-1] in ('mesh', 'object', 'item') for e in ET.fromstring(text).iter())
    atom(D / 'ACTUAL-BACK-MINIMUM-NATIVE-READBACK.json', dict(
         status='FRESH_UNCHANGED_BLACK_BACK_ACTUAL_NATIVE643_SETTINGS_DECLARED_DELTAS_NO_EVENTS_AND_GCODE_IDENTITY_PASS',
         config=s.binding(config), native=raw['native'], gcode=raw['gcode'],
         input_settings_count=637, native_settings_count=643, exact_engine_delta=delta,
         no_height_events=True, embedded_plain_gcode_identical=True, crc_error=None,
         source=k['source'], strict_editable=s.binding(D / 'STRICT-EDITABLE-BACK-READBACK.json'),
         old_native_or_paths_identity_claimed=False,
         post_slice_geometry_readback='UNAVAILABLE_MIN_SAVE_OMITS_GEOMETRY',
         actual_black_only_paths_heat_and_features='PENDING_CANONICAL_PARSE',
         physical_fit_and_pair_mask='PENDING', adopted=False, print_authorized=False, publication_authorized=False))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', required=True, type=Path)
    p.add_argument('--phase', choices=['prepare', 'native'], required=True)
    a = p.parse_args()
    (prepare if a.phase == 'prepare' else native)(a.config.resolve())
