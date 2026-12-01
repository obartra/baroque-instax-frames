#!/usr/bin/env python3
"""Prepare one full normal mesh with an existing native height-color event.

This is an explicit representation change, not a boolean union or an equivalence
claim for the retired material partitions. Never executes Studio or sends a job.
Only the exercised inline, one-assembly, all-normal-part archive is accepted.
"""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import xml.etree.ElementTree as ET
import numpy as np

NS = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
ET.register_namespace('', NS)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def binding(path):
    p = Path(path).resolve()
    return {'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}


def checked(record):
    p = Path(record['path']).resolve()
    require(binding(p) == {'path': str(p), 'sha256': record['sha256']}, 'Stale bound input: ' + str(p))
    return p


def arrays(path):
    with np.load(path, allow_pickle=False) as z:
        v, f = z['vertices'].copy(), z['faces'].copy()
    require(v.ndim == 2 and v.shape[1] == 3 and len(v) and np.isfinite(v).all(), 'Invalid vertices')
    require(f.ndim == 2 and f.shape[1] == 3 and len(f) and
            np.issubdtype(f.dtype, np.integer) and f.min() >= 0 and f.max() < len(v), 'Invalid faces')
    return v, f


def prepare(config_path):
    config_path = Path(config_path).resolve()
    k = json.loads(config_path.read_text())
    require(k['schema'] == 'frame-native-single-body-project/v1' and k['diagnostic_only'] is True,
            'Explicit diagnostic-only schema required')
    out = Path(k['output_directory']).resolve()
    require(not out.exists(), 'Preserve existing outputs')
    base, source = checked(k['base_project']), checked(k['full_normal_mesh'])
    # Bound the interpretation and source of the whole-body geometry explicitly.
    checked(k['current_geometry_handoff'])
    v, f = arrays(source)
    with ZipFile(base) as z:
        require(len(z.namelist()) == len(set(z.namelist())) and z.testzip() is None, 'Bad archive')
        members = {n: z.read(n) for n in z.namelist()}
    settings_bytes = members['Metadata/project_settings.config']
    settings = json.loads(settings_bytes)
    for key, value in k['required_settings'].items():
        require(settings.get(key) == value, 'Changed process: ' + key)
    for key, value in {'enable_support': '0', 'enable_prime_tower': '0', 'raft_layers': '0',
                       'brim_type': 'no_brim', 'print_sequence': 'by layer'}.items():
        require(settings.get(key) == value, 'Unsupported process: ' + key)
    require(settings.get('printer_model') == 'Bambu Lab P2S' and settings.get('nozzle_diameter') == ['0.4'],
            'P2S 0.4 mode required')
    require(settings.get('filament_type') == ['PLA', 'PLA'], 'Two PLA filaments required')
    require(settings.get('layer_height') == '0.08' and settings.get('initial_layer_print_height') == '0.2',
            'Exercised layer schedule required')
    event_name = 'Metadata/custom_gcode_per_layer.xml'
    require(hashlib.sha256(members[event_name]).hexdigest() == k['height_event_xml_sha256'],
            'Changed height event')
    require(not any('layer_config_ranges' in n or 'layer_heights_profile' in n for n in members),
            'Layer overrides unsupported')
    root = ET.fromstring(members['3D/3dmodel.model'])
    require(root.attrib == {'unit': 'millimeter'}, 'Only plain millimeter model supported')
    resources = root.find('{*}resources')
    require(resources is not None and len(root.findall('{*}resources')) == 1, 'Resources required')
    ids = [x.get('id') for x in resources]
    require(ids == k['expected_resource_ids'] and len(ids) == len(set(ids)), 'Unexpected resource inventory')
    assembly_id, part_id = str(k['assembly_id']), str(k['part_id'])
    require(assembly_id != part_id and part_id in ids, 'Distinct assembly/part IDs required')
    objects = {o.get('id'): o for o in resources}
    require(all(o.tag == '{' + NS + '}object' and set(o.attrib) == {'id', 'type'} and
                o.get('type') == 'model' for o in resources), 'Unknown resource properties')
    assembly = objects[assembly_id]
    require([x.tag for x in assembly] == ['{' + NS + '}components'], 'Plain assembly required')
    components = assembly.find('{*}components')
    require([dict(x.attrib) for x in components] == k['expected_components'], 'Changed components/poses')
    require(all(set(x.attrib) == {'objectid'} for x in components), 'Inline identity components required')
    mesh_ids = [x.get('objectid') for x in components]
    require(set(mesh_ids) == set(ids) - {assembly_id} and len(mesh_ids) == len(set(mesh_ids)),
            'Every nonassembly resource must be a unique normal mesh')
    for identifier in mesh_ids:
        o = objects[identifier]
        require([x.tag for x in o] == ['{' + NS + '}mesh'], 'Plain mesh required')
        m = o.find('{*}mesh')
        require(all(set(x.attrib) == {'x', 'y', 'z'} for x in m.findall('{*}vertices/{*}vertex')) and
                all(set(x.attrib) == {'v1', 'v2', 'v3'} for x in m.findall('{*}triangles/{*}triangle')),
                'Paint/material mesh properties cannot be discarded')
    require([dict(x.attrib) for x in root.findall('{*}build/{*}item')] == k['expected_build_items'],
            'Changed build pose')
    meta = ET.fromstring(members['Metadata/model_settings.config'])
    require(len(meta.findall('object')) == 1 and meta.find('object').get('id') == assembly_id,
            'One metadata assembly required')
    obj = meta.find('object')
    parts = obj.findall('part')
    require([p.get('id') for p in parts] == mesh_ids and
            all(p.get('subtype') == 'normal_part' and set(p.attrib) == {'id', 'subtype'} for p in parts),
            'Normal-only metadata; modifiers must not be dropped')
    allowed = {'name', 'extruder', 'source_file'}
    for node in [obj, *parts]:
        require(all(e.get('key') in allowed or set(e.attrib) == {'face_count'}
                    for e in node.findall('metadata')), 'Unknown part override')
        tools = node.findall("metadata[@key='extruder']")
        require(len(tools) == 1 and tools[0].get('value') == '1', 'Every part starts Gray')
    retained = next(p for p in parts if p.get('id') == part_id)
    for p in parts:
        if p is not retained:
            obj.remove(p)
    for node in retained.findall('metadata'):
        if node.get('key') == 'name': node.set('value', k['label'])
        if node.get('key') == 'source_file': node.set('value', str(source))
    stats = retained.find('mesh_stat')
    require(stats is not None, 'Missing mesh statistics')
    stats.set('face_count', str(len(f)))
    for node in obj.findall('metadata'):
        if 'face_count' in node.attrib: node.set('face_count', str(len(f)))
        if node.get('key') == 'name': node.set('value', k['label'])
    for node in meta.findall("plate/metadata[@key='plater_name']"): node.set('value', k['label'])
    for o in list(resources):
        if o.get('id') not in (assembly_id, part_id): resources.remove(o)
    target = objects[part_id]
    target.remove(target.find('{*}mesh'))
    mesh = ET.SubElement(target, '{' + NS + '}mesh')
    vertices = ET.SubElement(mesh, '{' + NS + '}vertices')
    triangles = ET.SubElement(mesh, '{' + NS + '}triangles')
    for xyz in v:
        ET.SubElement(vertices, '{' + NS + '}vertex', dict(zip(('x', 'y', 'z'), (format(float(x), '.17g') for x in xyz))))
    for tri in f:
        ET.SubElement(triangles, '{' + NS + '}triangle', dict(zip(('v1', 'v2', 'v3'), (str(int(x)) for x in tri))))
    for c in list(components): components.remove(c)
    ET.SubElement(components, '{' + NS + '}component', {'objectid': part_id})
    members['3D/3dmodel.model'] = ET.tostring(root, encoding='UTF-8', xml_declaration=True)
    members['Metadata/model_settings.config'] = ET.tostring(meta, encoding='UTF-8', xml_declaration=True)
    stale = [n for n in members if n.startswith(('Metadata/plate_', 'Metadata/top_', 'Metadata/pick_'))]
    for n in stale: del members[n]
    # Exact source serialization readback, before making the output directory.
    parsed = ET.fromstring(members['3D/3dmodel.model'])
    m = next(o for o in parsed.findall('{*}resources/{*}object') if o.get('id') == part_id).find('{*}mesh')
    rv = np.array([[float(x.get(a)) for a in ('x', 'y', 'z')] for x in m.findall('{*}vertices/{*}vertex')])
    rf = np.array([[int(x.get(a)) for a in ('v1', 'v2', 'v3')] for x in m.findall('{*}triangles/{*}triangle')])
    require(np.array_equal(v, rv) and np.array_equal(f, rf), 'Full normal serialization changed source arrays')
    out.mkdir(parents=True)
    project = out / 'Single-Body-Height-Editable-UNAPPROVED.3mf'
    with ZipFile(project, 'w', ZIP_DEFLATED) as z:
        for name, data in members.items(): z.writestr(name, data)
    changed = {'3D/3dmodel.model', 'Metadata/model_settings.config'}
    with ZipFile(base) as z:
        unchanged = {n: hashlib.sha256(data).hexdigest() for n, data in members.items() if n not in changed}
        require(all(z.read(n) == members[n] for n in unchanged), 'Unselected archive member changed')
    report = {'status': 'SINGLE_FULL_NORMAL_PREPARED_NOT_EQUIVALENCE_OR_APPROVAL',
              'config': binding(config_path), 'producer': binding(__file__), 'base': binding(base),
              'full_normal_mesh': binding(source), 'project': binding(project),
              'vertices': len(v), 'faces': len(f), 'source_arrays_exact': True,
              'unchanged_member_sha256': unchanged, 'removed_stale_members': stale,
              'retired_normal_resource_ids': [i for i in mesh_ids if i != part_id],
              'equivalence_to_retired_partition_union': 'NOT_CLAIMED',
              'native_executed': False, 'print_authorized': False, 'publication_authorized': False}
    (out / 'PREPARATION-REPORT.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    print(json.dumps(prepare(p.parse_args().config), indent=2))
