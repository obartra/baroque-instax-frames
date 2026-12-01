#!/usr/bin/env python3
"""Read-only, one-instance/one-assembly/one-normal-part 3MF source binding.

Experimental bounded adapter. Numerical serialization checks are not physical
fidelity, support-free, fit, process or dispatch approval. The frozen two-part
reader is imported, never patched or relaxed.
"""
from pathlib import Path
from zipfile import ZipFile
import argparse
import json
import re
import xml.etree.ElementTree as ET
import numpy as np
import frame_native_source_readback as shared
from frame_native_source_readback import (
    bind, bound, digest, transform, rigid, mesh_arrays, structure,
    validate_arrays, archive_member,
)


def checked(condition, message):
    if not condition:
        raise ValueError(message)


def positive_id(value):
    checked(type(value) is int and value > 0, 'Explicit positive integer resource/material IDs required.')
    return str(value)


def metadata_values(node):
    values = {}
    for entry in node.findall('metadata'):
        key = entry.get('key')
        if key is None:  # Bambu's face_count-only inventory entry.
            checked(set(entry.attrib) == {'face_count'}, 'Unrecognized metadata without key.')
            continue
        checked(key not in values, 'Duplicate metadata key.')
        checked(set(entry.attrib) == {'key', 'value'}, 'Unsupported metadata attributes.')
        checked(not re.search(r'paint|segmentation', key, re.I), 'Paint/segmentation metadata is unsupported.')
        values[key] = entry.get('value')
    return values


def normal_metadata(meta, assembly_id, part_id, extruder):
    objects = meta.findall('object')
    instances = meta.findall('./plate/model_instance')
    checked(len(objects) == 1 and len(meta.findall('plate')) == 1 and len(instances) == 1,
            'Exactly one metadata object/plate/instance required.')
    checked(objects[0].get('id') == assembly_id, 'Metadata assembly differs from actual build.')
    parts = objects[0].findall('part')
    checked(len(parts) == 1 and parts[0].get('id') == part_id and
            parts[0].get('subtype') == 'normal_part', 'Exactly one declared normal part, no modifiers required.')
    checked(set(objects[0].attrib) == {'id'} and
            all(k in ('id', 'subtype', 'uuid') for k in parts[0].attrib),
            'Unsupported metadata object/part attributes, including paint.')
    checked(all(c.tag in ('metadata', 'part') for c in objects[0]) and
            all(c.tag in ('metadata', 'mesh_stat') for c in parts[0]),
            'Unknown metadata part/object geometry policies are unsupported.')
    obj, part = metadata_values(objects[0]), metadata_values(parts[0])
    instance = metadata_values(instances[0])
    checked(instance.get('object_id') == assembly_id and instance.get('instance_id') == '0',
            'Metadata instance does not identify the one build object.')
    # Real one-part Bambu output inherits object material when its part omits it.
    actual = [d['extruder'] for d in (obj, part) if 'extruder' in d]
    checked(actual and all(x == str(extruder) for x in actual),
            'Normal part material is missing, conflicting or differs from declared extruder.')
    return {'object': obj, 'part': part, 'instance': instance,
            'resolved_extruder': extruder,
            'material_scope': 'part' if 'extruder' in part else 'object_inherited_by_single_part'}


def resources(root):
    rs = root.findall('{*}resources')
    checked(len(rs) == 1, 'Exactly one resources element required.')
    children = list(rs[0])
    checked(children and all(c.tag.rsplit('}', 1)[-1] == 'object' for c in children),
            'Extra material/extension resources are unsupported.')
    ids = [c.get('id') for c in children]
    checked(len(ids) == len(set(ids)) and all(x and x.isdecimal() and int(x) > 0 for x in ids),
            'Resource IDs must be unique positive integers.')
    for obj in children:
        checked(obj.get('type', 'model') == 'model', 'Only model resources are supported.')
        checked(all(k in ('id', 'type') or k.endswith('}UUID') for k in obj.attrib),
                'Object properties/material/paint/unknown attributes are unsupported.')
    return children


def collapsed_inventory(v, source_v, faces):
    actual, original = v[faces], source_v[faces]
    aa = np.linalg.norm(np.cross(actual[:, 1] - actual[:, 0], actual[:, 2] - actual[:, 0]), axis=1) / 2
    sa = np.linalg.norm(np.cross(original[:, 1] - original[:, 0], original[:, 2] - original[:, 0]), axis=1) / 2
    ids = np.flatnonzero((sa > 0) & (aa == 0))
    return {
        'actual_zero_area_face_indices': np.flatnonzero(aa == 0).tolist(),
        'source_zero_area_face_indices': np.flatnonzero(sa == 0).tolist(),
        'positive_source_faces_collapsed': [
            {'face_index': int(i), 'vertex_indices': faces[i].tolist(),
             'source_triangle': original[i].tolist(), 'actual_source_frame_triangle': actual[i].tolist(),
             'source_area_mm2': float(sa[i]), 'actual_area_mm2': float(aa[i])}
            for i in ids],
    }


def decode(path, spec, expected, stage, numerical_limit):
    selector = spec[stage]
    checked(selector.get('component_index') == 0 and type(selector['component_index']) is int,
            'The single component must be explicitly selected as index zero.')
    assembly_id = positive_id(selector['assembly_object_id'])
    identifier = positive_id(selector['object_id'])
    part_id = positive_id(selector.get('metadata_part_id', spec['metadata_part_id']))
    member_expected = archive_member(selector['resource_member'])
    with ZipFile(path) as z:
        names = z.namelist()
        checked(len(names) == len(set(names)) and z.testzip() is None, 'Corrupt or duplicate-member archive.')
        root_data = z.read('3D/3dmodel.model')
        root = structure(root_data)
        items = root.findall('{*}build/{*}item')
        checked(len(root.findall('{*}build')) == 1 and len(items) == 1, 'Exactly one build instance required.')
        item = items[0]
        checked(item.get('objectid') == assembly_id and item.get('printable', '1') == '1',
                'Build object differs or is not printable.')
        checked(all(k in ('objectid', 'transform', 'printable') or k.endswith('}UUID') for k in item.attrib),
                'Unknown build references/properties are unsupported.')
        objs = resources(root)
        assembly = [o for o in objs if o.get('id') == assembly_id]
        checked(len(assembly) == 1 and assembly[0].find('{*}mesh') is None,
                'Build must reference one component assembly, not a direct mesh.')
        checked(len(assembly[0].findall('{*}components')) == 1, 'One assembly component list required.')
        checked(all(c.tag.rsplit('}', 1)[-1] == 'components' for c in assembly[0]),
                'Assembly has extra geometry/paint children.')
        components = assembly[0].findall('{*}components/{*}component')
        checked(len(components) == 1, 'Exactly one normal mesh component required.')
        checked(all(c.tag.rsplit('}', 1)[-1] == 'component'
                    for c in assembly[0].find('{*}components')), 'Unknown assembly component children are unsupported.')
        c = components[0]
        checked(c.get('objectid') == identifier, 'Actual mesh resource differs from declared selector.')
        checked(all(k in ('objectid', 'transform', 'path') or k.endswith('}path') or k.endswith('}UUID')
                    for k in c.attrib), 'Unknown component properties are unsupported.')
        refs = [v for k, v in c.attrib.items() if k == 'path' or k.endswith('}path')]
        checked(len(refs) <= 1, 'Ambiguous component member.')
        member = archive_member(refs[0]) if refs else '3D/3dmodel.model'
        checked(member == member_expected, 'Actual resource member differs from explicit selector.')
        mesh_data = root_data if member == '3D/3dmodel.model' else z.read(member)
        if member == '3D/3dmodel.model':
            checked(len(objs) == 2 and {o.get('id') for o in objs} == {assembly_id, identifier},
                    'Inline assembly must contain only its one selected mesh.')
            mesh_root = root
        else:
            checked(len(objs) == 1, 'Root contains extra unused objects.')
            mesh_root = structure(mesh_data)
            # Bambu emits a harmless schema-empty <build/> in external parts.
            # It must not introduce an instance or a second build container.
            external_builds = mesh_root.findall('{*}build')
            checked(len(external_builds) <= 1 and all(not list(b) for b in external_builds),
                    'External mesh resource must not add build instances or duplicate builds.')
            external = resources(mesh_root)
            checked(len(external) == 1 and external[0].get('id') == identifier,
                    'External member contains extra or wrong mesh objects.')
        mesh_obj = [o for o in resources(mesh_root) if o.get('id') == identifier]
        checked(len(mesh_obj) == 1 and len(mesh_obj[0].findall('{*}mesh')) == 1 and
                mesh_obj[0].find('{*}components') is None, 'One plain normal mesh required.')
        checked(all(c.tag.rsplit('}', 1)[-1] == 'mesh' for c in mesh_obj[0]),
                'Mesh object has extra geometry/paint children.')
        checked(set(n for n in names if n.lower().endswith('.model')) == {'3D/3dmodel.model', member},
                'Extra unused model resource members are unsupported.')
        checked(not re.search(rb'<(?:mesh|vertices|triangles)\s+[^>]+>', mesh_data),
                'Mesh containers with properties/paint attributes are unsupported.')
        v, faces = mesh_arrays(mesh_data, identifier)
        source_v, source_f = expected
        checked(v.shape == source_v.shape and np.array_equal(faces, source_f),
                'Vertex count or exact ordered source face indices changed.')
        build, component = transform(item.get('transform')), transform(c.get('transform'))
        total = rigid(build @ component)
        desired = rigid(spec['source_to_native_4x4'])
        if stage == 'editable':
            checked(np.array_equal(v, source_v), 'Editable coordinates differ from exact NPZ source.')
            checked(np.allclose(total, desired, rtol=0, atol=1e-12), 'Editable actual source pose differs.')
        inverse = np.eye(4)
        inverse[:3, :3] = desired[:3, :3].T
        inverse[:3, 3] = -desired[:3, :3].T @ desired[:3, 3]
        a = rigid(inverse @ total)
        actual = np.column_stack([v[:, 0] * a[j, 0] + v[:, 1] * a[j, 1] +
                                  v[:, 2] * a[j, 2] + a[j, 3] for j in range(3)])
        delta = np.abs(actual - source_v)
        checked(np.isfinite(actual).all() and np.isfinite(delta).all(), 'Nonfinite source-coordinate readback.')
        if stage == 'sliced':
            checked(float(delta.max()) <= numerical_limit,
                    'Sliced coordinates/pose exceed the explicit numerical serialization envelope.')
        meta = normal_metadata(ET.fromstring(z.read('Metadata/model_settings.config')),
                               assembly_id, part_id, spec['extruder'])
        settings = json.loads(z.read('Metadata/project_settings.config'))
        ft = settings.get('filament_type')
        checked(type(ft) is list and len(ft) >= spec['extruder'] and
                ft[spec['extruder'] - 1] == spec['filament_type'], 'Configured filament differs from declared material.')
        gc = [n for n in names if n.lower().endswith('.gcode')]
        row = {'name': spec['name'], 'stage': stage, 'source': spec['source_mesh'],
               'resource_member': member, 'resource_object_id': identifier, 'assembly_object_id': assembly_id,
               'metadata_part_id': part_id, 'component_index': 0, 'normal_part_metadata': meta,
               'vertices': len(v), 'faces': len(faces), 'exact_ordered_face_indices_equal': True,
               'editable_coordinates_exact': bool(np.array_equal(v, source_v)) if stage == 'editable' else None,
               'maximum_source_coordinate_delta_mm': float(delta.max()),
               'maximum_delta_by_axis_mm': delta.max(axis=0).tolist(),
               'actual_build_4x4': build.tolist(), 'actual_component_4x4': component.tolist(),
               'actual_total_4x4': total.tolist(), 'declared_source_to_native_4x4': desired.tolist(),
               'all_indexed_source_vertices_and_faces_retained': True,
               'component_retention_basis': 'Exact face rows/indices and full ordered vertex count; no filtering or welding. Geometric collapses remain explicit.',
               'literal_collapses': collapsed_inventory(actual, source_v, faces)}
        return row, settings, z.read(gc[0]) if len(gc) == 1 else None, gc


def readback(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    checked(not output.exists(), 'Preserve previous readback evidence.')
    k = json.loads(config.read_text())
    checked(type(k['parts']) is list and len(k['parts']) == 1, 'Exactly one expected normal part required.')
    spec = k['parts'][0]
    checked(type(spec['name']) is str and bool(spec['name']), 'One nonempty part name required.')
    positive_id(spec['metadata_part_id']); positive_id(spec['extruder'])
    checked(type(spec['filament_type']) is str and bool(spec['filament_type']), 'Explicit filament type required.')
    limit = k['sliced_coordinate_serialization_abs_limit_mm']
    checked(type(limit) in (float, int) and np.isfinite(limit) and limit >= 0,
            'Declare a finite nonnegative numerical serialization limit, not physical tolerance.')
    paths = {n: bound(config.parent, k[n]) for n in ('editable', 'sliced', 'gcode', 'parse_audit')}
    source = bound(config.parent, spec['source_mesh'])
    with np.load(source, allow_pickle=False) as a:
        sv, sf = a['vertices'].copy(), a['faces'].copy()
    validate_arrays(sv, sf)
    audit = json.loads(paths['parse_audit'].read_text())
    for key, name in [('project', 'editable'), ('sliced', 'sliced'), ('gcode', 'gcode')]:
        checked(audit[key + '_sha256'] == digest(paths[name]), 'Parse audit payload hash differs: ' + name)
    checked(audit.get('embedded_gcode_equal') is True, 'Parser did not verify matching embedded G-code.')
    erow, es, eg, em = decode(paths['editable'], spec, (sv, sf), 'editable', limit)
    srow, ss, embedded, members = decode(paths['sliced'], spec, (sv, sf), 'sliced', limit)
    checked(not em, 'Editable input must not carry stale embedded G-code.')
    checked(len(members) == 1 and embedded == paths['gcode'].read_bytes(),
            'Exactly one byte-identical embedded sliced G-code required.')
    roles, tools = audit['roles'], audit['tools']
    checked(type(roles) is dict and type(tools) is dict and bool(roles) and bool(tools) and
            all(type(n) is int and n >= 0 for n in [*roles.values(), *tools.values()]) and
            all(type(n) is str and n for n in roles) and
            sum(roles.values()) == sum(tools.values()) > 0, 'Positive model role/tool counts required.')
    checked(set(tools) == {str(spec['extruder'] - 1)}, 'Model commands use an undeclared material tool.')
    ranges = audit['tool_model_z_ranges']
    checked(set(ranges) == set(tools), 'Model tool/Z evidence differs from role/tool counts.')
    for pair in ranges.values():
        checked(type(pair) is list and len(pair) == 2 and np.isfinite(pair).all() and pair[0] > 0 and pair[1] >= pair[0],
                'Finite positive ordered model Z ranges required.')
    checked(type(audit['heat_commands']) is list and type(audit['actual_tool_commands']) is list,
            'Hash-bound heat/tool command observations required.')
    # The existing parser records these editable settings; do not reinterpret G-code.
    for key, value in audit.get('settings', {}).items():
        checked(es.get(key) == value, 'Parser settings do not match bound editable project: ' + key)
    report = {'status': 'BOUNDED_SINGLE_NORMAL_PART_SOURCE_READBACK_NOT_APPROVAL',
              'producer': bind(__file__), 'shared_reader': bind(shared.__file__), 'config': bind(config),
              'inputs': {**{n: bind(p) for n, p in paths.items()}, 'source': bind(source)},
              'parts': [erow, srow], 'embedded_gcode_equal': True,
              'numerical_serialization_contract': {'absolute_coordinate_limit_mm': limit, 'physical_tolerance': False,
                                                   'physical_fidelity_approved': False},
              'editable_settings': es, 'sliced_settings': ss,
              'sliced_settings_differences': {key: [es.get(key), ss.get(key)] for key in sorted(es.keys() | ss.keys()) if es.get(key) != ss.get(key)},
              'bound_parser_roles': roles, 'bound_parser_tools': tools,
              'bound_parser_tool_model_z_ranges': ranges,
              'bound_parser_actual_heat_commands': audit['heat_commands'],
              'bound_parser_actual_tool_commands': audit['actual_tool_commands'],
              'limits': ['Only declared one-instance/one-assembly/one-plain-normal-part packages; no direct-mesh fallback, modifiers, paint or unused model resources.',
                         'The numerical serialization envelope rejects inconsistent coordinates/placement; it is not a physical feature-size waiver.',
                         'Every collapsed face is retained and inventoried. Geometry, fine forms, native anchorage, cavities and fit require separate review.',
                         'Roles/heat/tool observations come from the hash-bound parser audit, not a second G-code parser.',
                         'No native execution, geometry modification, printer or publication action.'],
              'print_authorized': False, 'publication_authorized': False}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n')
    return bind(output)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(readback(a.config, a.output), indent=2))
