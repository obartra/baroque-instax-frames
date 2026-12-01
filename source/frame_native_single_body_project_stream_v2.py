#!/usr/bin/env python3
"""Stream one exact full normal mesh into an exercised inline native archive.

Explicit alternative to frame_native_single_body_project.py, which stays immutable.
No geometry operation, Studio execution, print or publication. The diagnostic v1
configuration and its source/height/process bindings are unchanged. This adapter
additionally rejects unknown model container structure and oversized metadata.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED
import xml.etree.ElementTree as ET
import numpy as np

NS = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
ET.register_namespace('', NS)
CORE = '{' + NS + '}'
MODEL = '3D/3dmodel.model'
META = 'Metadata/model_settings.config'
SETTINGS = 'Metadata/project_settings.config'
EVENT = 'Metadata/custom_gcode_per_layer.xml'
CHUNK = 1024 * 1024
ROWS = 8192
METADATA_LIMIT = 8 * CHUNK
ROOT_METADATA_LIMIT = CHUNK
MARKER = b'<!--FULL-NORMAL-MESH-STREAM-V2-->'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def stream_hash(stream):
    h = hashlib.sha256()
    while True:
        data = stream.read(CHUNK)
        if not data:
            return h.hexdigest()
        h.update(data)


def binding(path):
    p = Path(path).resolve()
    with p.open('rb') as stream:
        digest = stream_hash(stream)
    return {'path': str(p), 'sha256': digest}


def checked(record):
    p = Path(record['path']).resolve()
    require(binding(p) == {'path': str(p), 'sha256': record['sha256']}, 'Stale bound input: ' + str(p))
    return p


def arrays(path):
    with np.load(path, allow_pickle=False) as z:
        v, f = z['vertices'], z['faces']
    require(v.ndim == 2 and v.shape[1] == 3 and len(v), 'Invalid vertices')
    require(f.ndim == 2 and f.shape[1] == 3 and len(f) and
            np.issubdtype(f.dtype, np.integer), 'Invalid faces')
    for start in range(0, len(v), ROWS):
        require(np.isfinite(v[start:start + ROWS]).all(), 'Invalid vertices')
    for start in range(0, len(f), ROWS):
        q = f[start:start + ROWS]
        require(q.min() >= 0 and q.max() < len(v), 'Invalid faces')
    return v, f


def limited_read(z, name, limit=METADATA_LIMIT):
    require(z.getinfo(name).file_size <= limit, 'Unsupported oversized metadata: ' + name)
    with z.open(name) as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit, 'Unsupported oversized metadata: ' + name)
    return data


def small_xml(z, name):
    """Clone bounded metadata while removing every processed input child."""
    require(z.getinfo(name).file_size <= METADATA_LIMIT, 'Unsupported oversized metadata: ' + name)
    parents, copies = [], []
    root = None
    with z.open(name) as stream:
        for event, elem in ET.iterparse(stream, events=('start', 'end')):
            if event == 'start':
                clone = ET.Element(elem.tag, dict(elem.attrib))
                if copies:
                    copies[-1].append(clone)
                else:
                    root = clone
                parents.append(elem)
                copies.append(clone)
            else:
                copies[-1].text, copies[-1].tail = elem.text, elem.tail
                copies.pop()
                parents.pop()
                if parents:
                    parents[-1].remove(elem)
                elem.clear()
    return root


class ArrayReadback:
    def __init__(self, v, f, part_id):
        self.source = {'vertex': v, 'triangle': f}
        self.buffers = {'vertex': np.empty((ROWS, 3), dtype=np.float64),
                        'triangle': np.empty((ROWS, 3), dtype=np.int64)}
        self.used = {'vertex': 0, 'triangle': 0}
        self.count = {'vertex': 0, 'triangle': 0}
        self.part_id = part_id

    def flush(self, kind):
        used, count = self.used[kind], self.count[kind]
        if used:
            source = self.source[kind]
            require(count + used <= len(source) and
                    np.array_equal(source[count:count + used], self.buffers[kind][:used]),
                    'Full normal serialization changed source arrays: ' + kind)
            self.count[kind] += used
            self.used[kind] = 0

    def add(self, kind, attrs, object_id):
        require(object_id == self.part_id, 'Unexpected output mesh')
        keys = ('x', 'y', 'z') if kind == 'vertex' else ('v1', 'v2', 'v3')
        cast = float if kind == 'vertex' else int
        self.buffers[kind][self.used[kind]] = [cast(attrs[key]) for key in keys]
        self.used[kind] += 1
        if self.used[kind] == ROWS:
            self.flush(kind)

    def finish(self):
        for kind in self.source:
            self.flush(kind)
            require(self.count[kind] == len(self.source[kind]), 'Changed source array count: ' + kind)


def model_skeleton(z, k, readback=None):
    """Validate every source template node, retaining no vertex/triangle nodes."""
    assembly_id, part_id = str(k['assembly_id']), str(k['part_id'])
    expected_ids = k['expected_resource_ids']
    parents, names, clones = [], [], []
    root, resources, objects = None, None, {}
    ids, components, build = [], [], []
    object_children, mesh_children = {}, {}
    root_children, current_id = [], None
    root_metadata_bytes = 0
    with z.open(MODEL) as stream:
        for event, elem in ET.iterparse(stream, events=('start', 'end')):
            if event == 'start':
                require(elem.tag.startswith(CORE), 'Unknown model namespace')
                name = elem.tag[len(CORE):]
                path = tuple(names)
                clone = None
                if not names:
                    require(name == 'model' and elem.attrib == {'unit': 'millimeter'},
                            'Only plain millimeter model supported')
                    root = clone = ET.Element(elem.tag, dict(elem.attrib))
                elif path == ('model',):
                    require(name in ('metadata', 'resources', 'build'), 'Unknown model child')
                    root_children.append(name)
                    clone = ET.SubElement(root, elem.tag, dict(elem.attrib))
                    if name in ('resources', 'build'):
                        require(not elem.attrib, 'Unknown model container properties')
                    if name == 'resources':
                        require(resources is None, 'Resources required')
                        resources = clone
                elif path == ('model', 'resources'):
                    require(name == 'object' and set(elem.attrib) == {'id', 'type'} and
                            elem.get('type') == 'model', 'Unknown resource properties')
                    current_id = elem.get('id')
                    ids.append(current_id)
                    require(ids == expected_ids[:len(ids)] and len(ids) <= len(expected_ids),
                            'Unexpected resource inventory')
                    require(current_id not in objects, 'Unexpected resource inventory')
                    clone = ET.SubElement(resources, elem.tag, dict(elem.attrib))
                    objects[current_id] = clone
                    object_children[current_id] = []
                elif path == ('model', 'resources', 'object'):
                    object_children[current_id].append(name)
                    require(not elem.attrib, 'Unknown object container properties')
                    require(name == ('components' if current_id == assembly_id else 'mesh'),
                            'Plain assembly/mesh required')
                    clone = ET.SubElement(objects[current_id], elem.tag)
                    if name == 'mesh':
                        mesh_children[current_id] = []
                elif path == ('model', 'resources', 'object', 'components'):
                    require(name == 'component' and set(elem.attrib) == {'objectid'},
                            'Inline identity components required')
                    components.append(dict(elem.attrib))
                    clone = ET.SubElement(clones[-1], elem.tag, dict(elem.attrib))
                elif path == ('model', 'resources', 'object', 'mesh'):
                    require(name in ('vertices', 'triangles') and not elem.attrib,
                            'Unknown mesh container properties')
                    mesh_children[current_id].append(name)
                elif path == ('model', 'resources', 'object', 'mesh', 'vertices'):
                    require(name == 'vertex' and set(elem.attrib) == {'x', 'y', 'z'},
                            'Paint/material mesh properties cannot be discarded')
                elif path == ('model', 'resources', 'object', 'mesh', 'triangles'):
                    require(name == 'triangle' and set(elem.attrib) == {'v1', 'v2', 'v3'},
                            'Paint/material mesh properties cannot be discarded')
                elif path == ('model', 'build'):
                    require(name == 'item', 'Unknown build child')
                    build.append(dict(elem.attrib))
                    clone = ET.SubElement(clones[-1], elem.tag, dict(elem.attrib))
                else:
                    raise ValueError('Unknown nested model properties')
                parents.append(elem)
                names.append(name)
                clones.append(clone)
            else:
                name = names[-1]
                if readback is not None and name in ('vertex', 'triangle'):
                    readback.add(name, elem.attrib, current_id)
                clone = clones.pop()
                if clone is not None:
                    clone.text, clone.tail = elem.text, elem.tail
                if tuple(names) == ('model', 'metadata'):
                    root_metadata_bytes += len(ET.tostring(elem, encoding='UTF-8'))
                    require(root_metadata_bytes <= ROOT_METADATA_LIMIT, 'Unsupported oversized model metadata')
                names.pop()
                parents.pop()
                if parents:
                    parents[-1].remove(elem)
                elem.clear()
    require(root is not None and root_children.count('resources') == 1 and
            root_children.count('build') == 1, 'Resources/build required')
    require(ids == expected_ids and len(ids) == len(set(ids)), 'Unexpected resource inventory')
    require(assembly_id != part_id and part_id in ids and assembly_id in objects,
            'Distinct assembly/part IDs required')
    require(components == k['expected_components'], 'Changed components/poses')
    mesh_ids = [x['objectid'] for x in components]
    require(set(mesh_ids) == set(ids) - {assembly_id} and len(mesh_ids) == len(set(mesh_ids)),
            'Every nonassembly resource must be a unique normal mesh')
    for identifier in ids:
        require(object_children[identifier] == (['components'] if identifier == assembly_id else ['mesh']),
                'Plain assembly/mesh required')
        if identifier != assembly_id:
            require(mesh_children[identifier] == ['vertices', 'triangles'], 'Plain mesh containers required')
    require(build == k['expected_build_items'], 'Changed build pose')
    if readback is not None:
        readback.finish()
    return root, resources, objects, mesh_ids


def validated_metadata(z, assembly_id, mesh_ids):
    meta = small_xml(z, META)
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
    return meta, obj, parts


def write_model(stream, root, v, f):
    skeleton = ET.tostring(root, encoding='UTF-8', xml_declaration=True)
    require(skeleton.count(MARKER) == 1, 'Missing unique model stream marker')
    prefix, suffix = skeleton.split(MARKER)
    stream.write(prefix)
    stream.write(b'<mesh><vertices>')
    chunk = bytearray()
    for xyz in v:
        text = '<vertex x="{}" y="{}" z="{}" />'.format(*(format(float(x), '.17g') for x in xyz))
        chunk.extend(text.encode('ascii'))
        if len(chunk) >= CHUNK:
            stream.write(chunk)
            chunk.clear()
    stream.write(chunk)
    stream.write(b'</vertices><triangles>')
    chunk.clear()
    for tri in f:
        text = '<triangle v1="{}" v2="{}" v3="{}" />'.format(*(str(int(x)) for x in tri))
        chunk.extend(text.encode('ascii'))
        if len(chunk) >= CHUNK:
            stream.write(chunk)
            chunk.clear()
    stream.write(chunk)
    stream.write(b'</triangles></mesh>')
    stream.write(suffix)


def prepare(config_path):
    config_path = Path(config_path).resolve()
    producer_path = Path(__file__).resolve()
    entry_producer = binding(producer_path)
    # Interpret the exact bytes whose identity is frozen here, not a second
    # read following a separate hash operation.
    config_bytes = config_path.read_bytes()
    entry_config = {'path': str(config_path),
                    'sha256': hashlib.sha256(config_bytes).hexdigest()}
    k = json.loads(config_bytes)
    require(k['schema'] == 'frame-native-single-body-project/v1' and k['diagnostic_only'] is True,
            'Explicit diagnostic-only schema required')
    out = Path(k['output_directory']).resolve()
    require(not out.exists(), 'Preserve existing outputs')
    base, source = checked(k['base_project']), checked(k['full_normal_mesh'])
    checked(k['current_geometry_handoff'])
    v, f = arrays(source)
    assembly_id, part_id = str(k['assembly_id']), str(k['part_id'])
    with ZipFile(base) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) and z.testzip() is None, 'Bad archive')
        require(not any('layer_config_ranges' in n or 'layer_heights_profile' in n for n in names),
                'Layer overrides unsupported')
        settings_bytes = limited_read(z, SETTINGS)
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
        with z.open(EVENT) as event:
            require(stream_hash(event) == k['height_event_xml_sha256'], 'Changed height event')
        root, resources, objects, mesh_ids = model_skeleton(z, k)
        meta, obj, parts = validated_metadata(z, assembly_id, mesh_ids)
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
        for node in meta.findall("plate/metadata[@key='plater_name']"):
            node.set('value', k['label'])
        for obj_model in list(resources):
            if obj_model.get('id') not in (assembly_id, part_id): resources.remove(obj_model)
        target = objects[part_id]
        target.remove(target.find('{*}mesh'))
        target.append(ET.Comment('FULL-NORMAL-MESH-STREAM-V2'))
        components = objects[assembly_id].find('{*}components')
        for c in list(components): components.remove(c)
        ET.SubElement(components, CORE + 'component', {'objectid': part_id})
        meta_bytes = ET.tostring(meta, encoding='UTF-8', xml_declaration=True)
        stale = [n for n in names if n.startswith(('Metadata/plate_', 'Metadata/top_', 'Metadata/pick_'))]
        unchanged = {}
        # No output-directory claim before complete generated archive readback.
        temp_parent = out.parent
        while not temp_parent.exists(): temp_parent = temp_parent.parent
        with tempfile.TemporaryDirectory(prefix='.single-normal-stream-v2-', dir=temp_parent) as temp:
            staged = Path(temp) / 'Single-Body-Height-Editable-UNAPPROVED.3mf'
            with ZipFile(staged, 'w', ZIP_DEFLATED) as result:
                for name in names:
                    if name in stale: continue
                    if name == MODEL:
                        with result.open(name, 'w', force_zip64=True) as member:
                            write_model(member, root, v, f)
                    elif name == META:
                        result.writestr(name, meta_bytes)
                    else:
                        h = hashlib.sha256()
                        with z.open(name) as src, result.open(name, 'w', force_zip64=True) as dst:
                            while True:
                                data = src.read(CHUNK)
                                if not data: break
                                h.update(data)
                                dst.write(data)
                        unchanged[name] = h.hexdigest()
            output_k = dict(k, expected_resource_ids=[i for i in k['expected_resource_ids']
                                                       if i in (assembly_id, part_id)],
                            expected_components=[{'objectid': part_id}])
            with ZipFile(staged) as result:
                require(result.namelist() == [n for n in names if n not in stale], 'Changed output member inventory')
                model_skeleton(result, output_k, ArrayReadback(v, f, part_id))
                validated_metadata(result, assembly_id, [part_id])
                require(limited_read(result, META) == meta_bytes, 'Changed selected metadata')
                for name, digest in unchanged.items():
                    with result.open(name) as member:
                        require(stream_hash(member) == digest, 'Unselected archive member changed: ' + name)
            # Recheck identity rather than publish a report bound to a mid-run input change.
            checked(k['base_project']); checked(k['full_normal_mesh']); checked(k['current_geometry_handoff'])
            require(binding(config_path) == entry_config, 'Configuration changed during preparation')
            require(binding(producer_path) == entry_producer, 'Producer changed during preparation')
            out.mkdir(parents=True)
            project = out / staged.name
            os.replace(staged, project)
    report = {'status': 'SINGLE_FULL_NORMAL_PREPARED_NOT_EQUIVALENCE_OR_APPROVAL',
              'config': entry_config, 'producer': entry_producer, 'base': binding(base),
              'full_normal_mesh': binding(source), 'project': binding(project),
              'vertices': len(v), 'faces': len(f), 'source_arrays_exact': True,
              'unchanged_member_sha256': unchanged, 'removed_stale_members': stale,
              'retired_normal_resource_ids': [i for i in mesh_ids if i != part_id],
              'equivalence_to_retired_partition_union': 'NOT_CLAIMED',
              'streaming_representation': {'version': 2, 'ZIP_chunk_bytes': CHUNK,
                  'array_readback_rows': ROWS, 'metadata_limit_bytes': METADATA_LIMIT,
                  'root_metadata_limit_bytes': ROOT_METADATA_LIMIT,
                  'processed_XML_children_removed': True, 'full_generated_XML_tree_retained': False,
                  'vertex_format': '.17g', 'all_source_faces_and_order_preserved': True,
                  'config_and_producer_entry_frozen_and_precommit_rechecked': True,
                  'selected_XML_limit': 'Inter-element whitespace tails may differ from DOM serialization; '
                      'no universal selected MODEL/META byte identity beyond tested inputs. '
                      'Meaningful mixed-content templates remain outside this exercised contract.'},
              'native_executed': False, 'print_authorized': False, 'publication_authorized': False}
    (out / 'PREPARATION-REPORT.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    print(json.dumps(prepare(parser.parse_args().config), indent=2))
