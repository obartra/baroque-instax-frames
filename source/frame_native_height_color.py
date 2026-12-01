#!/usr/bin/env python3
"""Prepare a guarded native height-based Gray→Black change; never run a slicer.

Exercised Bambu02.09.02.62 flat editable assembly form. All mesh/relationship
resources and process settings stay byte-identical. A bound manufactured mat
primitive supplies geometry/ownership; actual parsed native courses supply the
schedule. Neither source labels nor the largest Gray Z establish mat height.
"""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, BadZipFile, is_zipfile
import argparse
import copy
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
import numpy as np
from frame_native_source_readback import (archive_member, bind, mesh_arrays,
                                          rigid, structure, transform,
                                          validate_arrays)

SCHEMA = 'frame-native-height-color/v1'
IMPLEMENTATION_REVISION = 'r03'
REQUIRED = {'schema', 'diagnostic_only', 'base_project', 'slicer',
            'capability_evidence', 'expected_parts', 'mat',
            'native_course_evidence', 'first_black_course_top_z_mm',
            'gray_filament', 'black_filament', 'event_display_color',
            'expected_filament_colours'}
FORBIDDEN_MEMBERS = ('custom_gcode_per_layer', 'layer_config_ranges',
                     'layer_heights_profile')
SELECTORS = {'wall_filament', 'sparse_infill_filament', 'solid_infill_filament'}
OFF = {'enable_support': '0', 'enable_prime_tower': '0', 'raft_layers': '0',
       'brim_type': 'no_brim'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(value, name):
    require(type(value) in (int, float) and math.isfinite(value),
            name + ' must be a finite JSON number')
    return float(value)


def checked(record, root):
    require(isinstance(record, dict) and 'path' in record and 'sha256' in record,
            'A hash-bound file record is required')
    p = Path(record['path'])
    p = (root / p).resolve() if not p.is_absolute() else p.resolve()
    require(p.is_file() and bind(p)['sha256'] == record['sha256'],
            'Stale/missing bound input: ' + str(p))
    return p


def metadata_values(element):
    result = {}
    for child in element.findall('metadata'):
        key = child.get('key')
        if key is not None:
            require(key not in result, 'Ambiguous duplicate metadata: ' + key)
            result[key] = child.get('value')
    return result


def off_and_selectors(values, scope, required=False):
    for key, value in OFF.items():
        if required or key in values:
            require(str(values.get(key)) == value,
                    scope + ': supports/tower/raft/brim must be OFF: ' + key)
    for key in SELECTORS:
        require(key not in values or str(values[key]) in ('0', '1'),
                scope + ': a feature-filament override prevents single-extruder mode: ' + key)


def settings_guard(settings, request):
    off_and_selectors(settings, 'project', required=True)
    require(settings.get('print_sequence') == 'by layer',
            'Per-height changes require by-layer printing')
    require(settings.get('multi_nozzle_diameter_mode') == '0' and
            settings.get('nozzle_diameter') == ['0.4'] and
            settings.get('printer_model') == 'Bambu Lab P2S',
            'Only the exercised P2S single0.4mm nozzle mode is supported')
    require(settings.get('single_extruder_multi_material') == '1',
            'single_extruder_multi_material must be explicitly enabled')
    mixed_flags = ('filament_is_mixed', 'enable_mixed_color_sublayer',
                   'filament_mixed_gradient', 'filament_mixed_gradient_per_part')
    mixed_recipes = ('filament_mixed_components', 'filament_mixed_sublayer_ratios',
                     'filament_mixed_gradient_curve', 'filament_mixed_gradient_range')
    for key in mixed_flags + mixed_recipes:
        if key not in settings:
            continue
        values = settings[key] if isinstance(settings[key], list) else [settings[key]]
        if key in mixed_flags:
            plain = len(values) > 0 and all(v in ('0', 0, False) for v in values)
        else:
            plain = len(values) > 0 and all(isinstance(v, str) and not v.strip() for v in values)
        require(plain, 'Mixed-filament setting is outside the plain-PLA height-change contract: ' + key)
    types = settings.get('filament_type')
    require(isinstance(types, list) and len(types) >= 2 and
            all(v == 'PLA' for v in types), 'Multiple plain PLA filaments are required')
    require(settings.get('filament_diameter') == ['1.75'] * len(types),
            'Every configured PLA filament must have the exercised1.75mm diameter')
    require(settings.get('filament_colour') == request['expected_filament_colours'] and
            len(request['expected_filament_colours']) == len(types),
            'Actual filament colours differ from the explicit contract')
    require(type(request['gray_filament']) is int and request['gray_filament'] == 1,
            'Every normal object/part must start on Gray filament1')
    black = request['black_filament']
    require(type(black) is int and 1 < black <= len(types),
            'Black must be a different configured PLA filament')
    require(isinstance(request['event_display_color'], str) and
            re.fullmatch(r'#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?',
                         request['event_display_color']) is not None,
            'An explicit hex event display colour is required')


def plate_guard(metadata):
    # The release importer has plate-level process/filament setters, including
    # print_sequence, mappings and dynamic switcher state. This exercised form
    # has no such overrides. Reject rather than silently merging/stripping them.
    plates = metadata.findall('plate')
    require(len(plates) == 1, 'Only one explicit plate1 is exercised')
    plate = plates[0]
    values = metadata_values(plate)
    require(values.get('plater_id') == '1', 'Native height event requires explicit plate1')
    for key in values:
        require(key in {'plater_id', 'plater_name'},
                'Plate-level override is not exercised: ' + key)
    instances = plate.findall('model_instance')
    require(len(instances) == 1, 'Only one plate1 model instance is exercised')
    for child in plate:
        require(child.tag in {'metadata', 'model_instance'}, 'Unsupported plate structure: ' + child.tag)
    for instance in instances:
        for key in metadata_values(instance):
            require(key in {'object_id', 'instance_id', 'identify_id'},
                    'Plate-level override inside model_instance is not exercised: ' + key)
        require(all(c.tag == 'metadata' and len(c) == 0 for c in instance),
                'Unsupported nested plate instance structure')
    require(all(len(c) == 0 for c in plate.findall('metadata')),
            'Unsupported nested plate metadata structure')
    return {'plate1_metadata': values,
            'model_instance_metadata': metadata_values(instances[0]),
            'effective_plate_process_or_filament_overrides': {},
            'policy': 'Only explicit plate1/descriptive name and model-instance identity metadata; '
                      'all plate process/filament/device/unknown overrides are rejected unchanged.'}


def assembly_guard(data, metadata, request):
    root = structure(data)
    builds = root.findall('./{*}build/{*}item')
    require(len(builds) == 1, 'Only one build instance is exercised')
    build = transform(builds[0].get('transform'))
    resources = root.findall('./{*}resources/{*}object')
    resources_by_id = {o.get('id'): o for o in resources}
    require(len(resources_by_id) == len(resources), 'Duplicate resource IDs')
    assembly = resources_by_id.get(builds[0].get('objectid'))
    require(assembly is not None, 'Missing build assembly')
    components = assembly.findall('./{*}components/{*}component')
    objects = metadata.findall('object')
    require(len(objects) == len(metadata.findall('./plate/model_instance')) == 1 and
            objects[0].get('id') == assembly.get('id'),
            'Only one matching metadata object/instance is exercised')
    # These values select native objects, not just display labels. The supported
    # form has exactly one build item, so its actual assembly ID and instance0
    # must be explicitly represented in plate metadata. Never repair the input.
    identity = metadata_values(metadata.find('./plate/model_instance'))
    object_id = identity.get('object_id')
    require(isinstance(object_id, str) and
            re.fullmatch(r'[1-9][0-9]*', object_id) is not None and
            object_id == builds[0].get('objectid') == assembly.get('id'),
            'Plate model-instance object_id must explicitly match the actual sole build assembly')
    instance_id = identity.get('instance_id')
    require(isinstance(instance_id, str) and
            re.fullmatch(r'0|[1-9][0-9]*', instance_id) is not None and
            int(instance_id) == 0,
            'Plate model-instance instance_id must explicitly match sole build instance0')
    obj = objects[0]
    values = metadata_values(obj)
    require(values.get('extruder') in {str(i + 1) for i in range(len(request['expected_filament_colours']))}, 'Object filament must be an explicit configured PLA slot')
    off_and_selectors(values, 'object')
    parts = obj.findall('part')
    require(len(parts) == len(components) and len(parts) > 0,
            'Part/component inventory mismatch')
    inventory, used = [], set()
    for part, component in zip(parts, components):
        oid = part.get('id')
        require(oid == component.get('objectid') and oid not in used,
                'Part/component IDs differ or repeat')
        used.add(oid)
        require(not any(k.endswith('}path') or k == 'path' for k in component.attrib),
                'External/nested resource assemblies require separate exercise')
        resource = resources_by_id.get(oid)
        require(resource is not None and len(resource.findall('./{*}mesh')) == 1 and
                not resource.findall('./{*}components'), 'Only flat inline plain meshes are exercised')
        role = part.get('subtype')
        require(role in ('normal_part', 'modifier_part'), 'Unsupported part role: ' + str(role))
        val = metadata_values(part)
        off_and_selectors(val, 'part' + oid)
        if role == 'normal_part':
            require(val.get('extruder') in {str(i + 1) for i in range(len(request['expected_filament_colours']))}, 'Normal part filament must be an explicit configured PLA slot')
        else:
            require(val.get('extruder', '0') in ('0', '1'),
                    'Modifier filament override prevents single-extruder mode')
        require(not any('paint' in k or 'segmentation' in k for k in val),
                'Painted material assignments are not exercised')
        total = build @ transform(component.get('transform'))
        rigid(total)
        v, f = mesh_arrays(data, oid)  # Every normal/modifier, not only the mat owner.
        inventory.append({'id': oid, 'subtype': role, 'metadata': val, 'source_vertices': len(v), 'source_faces': len(f),
                          'source_to_native_4x4': total.tolist()})
    require(len(root.findall('./{*}resources/*')) == len(resources_by_id), 'Standard material/texture/paint resource tables require separate exercise')
    require(set(resources_by_id) == used | {assembly.get('id')},
            'Unaccounted mesh or assembly resource')
    counts = {'normal_parts': sum(p['subtype'] == 'normal_part' for p in inventory),
              'modifier_parts': sum(p['subtype'] == 'modifier_part' for p in inventory)}
    require(counts == request['expected_parts'] and counts['normal_parts'] > 0,
            'Unexpected normal/modifier resource inventory')
    return obj, inventory


def audit_mat(request, root, data, inventory):
    from manifold3d import Manifold, Mesh64
    spec = request['mat']
    require(set(spec) == {'mesh', 'owner_normal_part_id', 'ownership_evidence'},
            'Mat requires its actual primitive, owner part and semantic ownership evidence')
    path = checked(spec['mesh'], root)
    evidence = checked(spec['ownership_evidence'], root)
    owner = [p for p in inventory if p['id'] == spec['owner_normal_part_id'] and
             p['subtype'] == 'normal_part']
    require(len(owner) == 1, 'Mat owner must be an actual normal part')
    owner = owner[0]
    pose = np.array(owner['source_to_native_4x4'])
    require(np.array_equal(pose[2, :3], [0, 0, 1]),
            'Tilted mat/bed coordinate systems are not exercised')
    with np.load(path, allow_pickle=False) as q:
        vertices, faces = q['vertices'].copy(), q['faces'].copy()
    validate_arrays(vertices, faces)
    t = vertices[faces]
    cross = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    up = np.flatnonzero(cross[:, 2] > 0)
    down = np.flatnonzero(cross[:, 2] < 0)
    zmin, zmax = float(vertices[:, 2].min()), float(vertices[:, 2].max())
    require(len(up) > 0 and len(down) > 0 and zmax > zmin and
            np.all(t[up, :, 2] == zmax) and np.all(t[down, :, 2] == zmin),
            'Actual manufactured mat must have a complete flat upper/lower course; '
            'raised Gray stock or a sloped carving is not a mat-height datum')
    require(zmin + pose[2, 3] == 0, 'Actual mat must extend from the native bed')
    M = Manifold(Mesh64(np.asarray(vertices, dtype=np.float64),
                        np.asarray(faces, dtype=np.uint64)))
    require(str(M.status()) == 'Error.NoError' and M.volume() > 0,
            'Mat is not an oriented positive closed solid')
    residual = M
    ownership_queries = []
    ordered = [owner] + [p for p in inventory if p['subtype'] == 'normal_part' and p != owner]
    for part in ordered:
        if residual.is_empty():
            break  # Never trim/import a fabricated empty normal to hide ownership.
        v, f = mesh_arrays(data, part['id'])
        local = np.linalg.inv(pose) @ np.array(part['source_to_native_4x4'])
        if not np.array_equal(local, np.eye(4)):
            v = v @ local[:3, :3].T + local[:3, 3]
        body = Manifold(Mesh64(np.asarray(v, dtype=np.float64),
                               np.asarray(f, dtype=np.uint64)))
        require(str(body.status()) == 'Error.NoError', 'Normal body failed read-only mat ownership import')
        residual = residual - body
        ownership_queries.append({'part_id': part['id'],
                                  'remaining_faces': int(residual.num_tri()),
                                  'raw_signed_volume_mm3': float(residual.volume())})
    require(residual.is_empty(), 'Source mat is not exactly owned by current normal solids; '
            'retain/attribute the nonempty read-only residual before preparation: ' +
            json.dumps(ownership_queries))
    result = {'source_primitive': bind(path), 'semantic_owner_evidence': bind(evidence),
              'owner_part_id': owner['id'], 'source_to_native_4x4': pose.tolist(),
              'raw_vertices': len(vertices), 'raw_faces': len(faces),
              'all_upward_source_face_ids': up.tolist(),
              'all_downward_source_face_ids': down.tolist(),
              'all_zero_cross_source_face_ids': np.flatnonzero(np.all(cross == 0, axis=1)).tolist(),
              'literal_native_floor_Z_mm': zmin + float(pose[2, 3]),
              'derived_literal_native_completed_mat_top_Z_mm': zmax + float(pose[2, 3]),
              'source_mat_missing_from_actual_normals_raw_queries': ownership_queries,
              'source_mat_missing_result_empty': True,
              'role_limit': 'Primitive and semantic evidence must identify the intended even mat. '
                            'Geometry cannot decide that a raised source panel is a legitimate mat.'}
    return result, M, float(pose[2, 3])


def audit_courses(request, root, base, mat, M, tz):
    spec = request['native_course_evidence']
    require(set(spec) == {'paths', 'parse_audit', 'gcode', 'sliced_project'},
            'Actual courses need bound parsed paths/audit and their raw Gcode/sliced project')
    paths = {k: checked(v, root) for k, v in spec.items()}
    audit = json.loads(paths['parse_audit'].read_text())
    require(audit.get('project_sha256') == bind(base)['sha256'] and
            audit.get('gcode_sha256') == bind(paths['gcode'])['sha256'] and
            audit.get('sliced_sha256') == bind(paths['sliced_project'])['sha256'] and
            audit.get('embedded_gcode_equal') is True and audit.get('archive_crc_error') is None,
            'Native course evidence is not bound to this exact base project/raw native output')
    with np.load(paths['paths'], allow_pickle=False) as q:
        z, h = q['z'].copy(), q['height'].copy()
    require(z.ndim == h.ndim == 1 and len(z) == len(h) > 0 and
            np.isfinite(z).all() and np.isfinite(h).all() and
            np.all(h > 0) and np.all(z >= h) and np.all(np.diff(z) >= 0),
            'Actual native TOP/heights are invalid or nonsequential')
    # Extrusion heights may differ for bridges/features at one TOP. The actual
    # course header, rather than a per-bead maximum or guessed .08, defines MID.
    global_courses = []
    pending, layer_z = False, None
    with paths['gcode'].open() as stream:
        for line_number, line in enumerate(stream, 1):
            line = line.strip()
            if line == '; CHANGE_LAYER':
                require(not pending, 'Incomplete prior native course header')
                pending, layer_z = True, None
            elif pending and line.startswith('; Z_HEIGHT:'):
                require(layer_z is None, 'Duplicate TOP in native course header')
                layer_z = float(line.split(':', 1)[1])
            elif pending and line.startswith('; LAYER_HEIGHT:'):
                require(layer_z is not None, 'Course height precedes its TOP')
                height = float(line.split(':', 1)[1])
                require(math.isfinite(layer_z) and math.isfinite(height) and height > 0 and
                        layer_z >= height and (not global_courses or layer_z > global_courses[-1][0]),
                        'Invalid/nonsequential actual native course header')
                global_courses.append([layer_z, height])
                pending = False
    require(not pending and len(global_courses) > 1, 'No complete native course header table')
    pairs = np.array(global_courses, dtype=float)
    tops, heights = pairs[:, 0], pairs[:, 1]
    require(np.isin(np.unique(z), tops).all(), 'Parsed model TOP absent from native course headers')
    mids = tops - heights / 2
    top = mat['derived_literal_native_completed_mat_top_Z_mm']
    require(not np.any(mids == top), 'Mat roof exactly coincides with a native MID; '
            'boundary ownership needs a separate actual native audit')
    indices = np.flatnonzero((mids > 0) & (mids < top))
    require(len(indices) > 0 and np.array_equal(indices, np.arange(len(indices))),
            'Mat has no complete initial contiguous native sampling courses')
    last = int(indices[-1])
    require(last + 1 < len(tops), 'No following Black course exists in actual native evidence')
    supplied = number(request['first_black_course_top_z_mm'], 'first_black_course_top_z_mm')
    require(float(tops[last]) in z and float(tops[last + 1]) in z, 'Critical mat transition course has no actual model paths')
    require(supplied == float(tops[last + 1]),
            'Provided first Black TOP is not the immediate actual course after completed mat: '
            + repr(float(tops[last + 1])))
    sections, loops = {}, {}
    for label, index in [('last_Gray', last), ('first_Black', last + 1)]:
        cs = M.slice(float(mids[index] - tz))
        contours = cs.to_polygons()
        sections[label] = {'TOP_mm': float(tops[index]), 'height_mm': float(heights[index]),
                           'MID_mm': float(mids[index]), 'mat_cross_section_area_mm2': float(cs.area()),
                           'all_native_contours': len(contours)}
        for n, loop in enumerate(contours):
            loops[label + '_contour_' + str(n)] = np.array(loop)
    require(sections['last_Gray']['mat_cross_section_area_mm2'] > 0 and
            sections['first_Black']['all_native_contours'] == 0,
            'Actual mat still occurs in first Black MID or is absent from last Gray MID')
    result = {'evidence': {k: bind(p) for k, p in paths.items()},
              'all_native_TOP_height_MID_courses_mm': np.column_stack([tops, heights, mids]).tolist(),
              'course_height_source': 'Bound raw Gcode CHANGE_LAYER header; per-command bridge heights are not course heights.',
              'all_distinct_model_TOP_percommand_height_pairs_mm': np.unique(np.column_stack([z, h]), axis=0).tolist(),
              'provided_first_Black_TOP_mm': supplied,
              'derived_last_mat_Gray_TOP_mm': float(tops[last]),
              'literal_source_mat_top_Z_mm': top, 'critical_actual_mat_sections': sections,
              'limit': 'Source mat top and native last-sampling TOP are distinct facts. '
                       'No layer height is guessed; no physical layer/shape fidelity is approved.'}
    return result, loops


def prepare(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    require(not output.exists(), 'Preserve prior outputs; output directory already exists')
    k = json.loads(config.read_text())
    require(isinstance(k, dict), 'Configuration must be a JSON object')
    require(set(k) == REQUIRED and k['schema'] == SCHEMA and k['diagnostic_only'] is True,
            'Exact diagnostic v1 schema required; unknown/omitted options are not ignored')
    root = config.parent
    base, slicer = checked(k['base_project'], root), checked(k['slicer'], root)
    capability = checked(k['capability_evidence'], root)
    proof = json.loads(capability.read_text())
    require(proof.get('schema') == 'frame-native-height-color-capability/v1' and
            proof.get('slicer') == bind(slicer) and
            proof.get('cli_option') == '--load-custom-gcodes' and
            proof.get('mode') == 'MultiAsSingle' and
            proof.get('event_type') == 'ToolChange' and
            proof.get('one_native_change_verified') is True,
            'Configured binary has no matching bound per-height native capability witness')
    verified_handoff = checked(proof['verified_native_handoff'], capability.parent)
    require(set(k['expected_parts']) == {'normal_parts', 'modifier_parts'} and
            all(type(v) is int and v >= 0 for v in k['expected_parts'].values()),
            'Explicit nonnegative normal/modifier counts are required')
    require(is_zipfile(base), 'Corrupt/unsupported base archive')
    with ZipFile(base) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) and z.testzip() is None,
                'Corrupt/duplicate-member base archive')
        require(len(names) == len({n.casefold() for n in names}),
                'Case-insensitive archive alias collision')
        require(sum(i.file_size for i in z.infolist()) <= 768 * 2**20,
                'Editable archive exceeds the exercised bounded-memory input size')
        for name in names:
            archive_member(name)
        require(not any(n.casefold().endswith('.gcode') or any(t in n.casefold() for t in FORBIDDEN_MEMBERS)
                        for n in names), 'Reject inherited Gcode/another height event/variable-layer profiles (case-insensitive)')
        require([n for n in names if n.casefold().endswith('.model')] == ['3D/3dmodel.model'],
                'Only the exercised single inline geometry member is supported')
        original = {n: hashlib.sha256(z.read(n)).hexdigest() for n in names}
        data, meta_bytes = z.read('3D/3dmodel.model'), z.read('Metadata/model_settings.config')
        settings_bytes = z.read('Metadata/project_settings.config')
    settings = json.loads(settings_bytes)
    settings_guard(settings, k)
    meta = ET.fromstring(meta_bytes)
    effective_plate_audit = plate_guard(meta)
    obj, inventory = assembly_guard(data, meta, k)
    effective_plate_audit['validated_build_binding'] = {
        'object_id': obj.get('id'), 'instance_id': 0, 'build_instance_count': 1}
    mat, M, tz = audit_mat(k, root, data, inventory)
    courses, loops = audit_courses(k, root, base, mat, M, tz)
    # Only extruder metadata on the normal object and its normal parts changes.
    before = copy.deepcopy(meta)
    for node in [obj] + [p for p in obj.findall('part') if p.get('subtype') == 'normal_part']:
        node.find("metadata[@key='extruder']").set('value', '1')
    require(all(metadata_values(p).get('extruder') == '1' for p in
                [obj] + [p for p in obj.findall('part') if p.get('subtype') == 'normal_part']),
            'Every emitted normal object/part must use filament1')
    for old, new in zip(before.findall('object/part'), meta.findall('object/part')):
        if old.get('subtype') == 'modifier_part':
            require(ET.tostring(old) == ET.tostring(new), 'Modifier metadata changed')
    event = {'mode': 'MultiAsSingle', 'gcodes': [{'type': 'ToolChange',
             'print_z': courses['provided_first_Black_TOP_mm'], 'extruder': k['black_filament'],
             'color': k['event_display_color'], 'extra': ''}]}
    xmlroot = ET.Element('custom_gcodes_per_layer')
    plate = ET.SubElement(xmlroot, 'plate')
    ET.SubElement(plate, 'plate_info', id='1')
    ET.SubElement(plate, 'layer', top_z=repr(event['gcodes'][0]['print_z']), type='2',
                  extruder=str(k['black_filament']), color=k['event_display_color'],
                  extra='', gcode='tool_change')
    ET.SubElement(plate, 'mode', value='MultiAsSingle')
    xml = ET.tostring(xmlroot, encoding='utf-8', xml_declaration=True)
    output.mkdir(parents=True)
    event_path, editable = output/'ONE-HEIGHT-TOOLCHANGE.json', output/'Height-Color-Editable-UNAPPROVED.3mf'
    event_path.write_text(json.dumps(event, indent=2) + '\n')
    with ZipFile(base) as zin, ZipFile(editable, 'w', ZIP_DEFLATED) as zout:
        for name in names:
            zout.writestr(name, ET.tostring(meta, encoding='utf-8', xml_declaration=True)
                          if name == 'Metadata/model_settings.config' else zin.read(name))
        zout.writestr('Metadata/custom_gcode_per_layer.xml', xml)
    with ZipFile(editable) as z:
        require(z.testzip() is None and len(z.namelist()) == len(set(z.namelist())),
                'Output archive verification failed')
        now = {n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
        changed = [n for n in original if original[n] != now[n]]
        require(set(changed) <= {'Metadata/model_settings.config'} and
                set(now) - set(original) == {'Metadata/custom_gcode_per_layer.xml'},
                'Geometry/settings/original archive resource bytes changed')
        require(z.read('Metadata/project_settings.config') == settings_bytes and
                z.read('3D/3dmodel.model') == data, 'Source geometry/settings changed')
    raw = output/'ALL-CRITICAL-MAT-CROSSSECTION-CONTOURS.npz'
    np.savez_compressed(raw, **loops)
    argv = [str(slicer), '--slice', '0', '--orient', '0', '--arrange', '0',
            '--outputdir', str(output), '--export-3mf', 'Height-Color-Sliced-UNAPPROVED.3mf',
            '--load-custom-gcodes', str(event_path), str(editable)]
    report = {'status': 'PREPARED_ONLY_SOURCE_IDENTICAL_NATIVE_HEIGHT_COLOR_NOT_APPROVAL',
              'schema': SCHEMA, 'implementation_revision': IMPLEMENTATION_REVISION, 'effective_plate_audit': effective_plate_audit, 'mixed_filament_guard': 'No active flags or nonempty mixed/gradient recipes; explicit single_extruder_multi_material1.', 'config': bind(config), 'producer': bind(__file__),
              'base_project': bind(base), 'slicer': bind(slicer),
              'provided_capability_evidence': bind(capability), 'verified_native_capability_handoff': bind(verified_handoff), 'editable': bind(editable),
              'event_JSON': bind(event_path), 'event': event, 'actual_mat_audit': mat,
              'actual_native_course_audit': courses, 'all_critical_mat_contours': bind(raw),
              'all_original_parts': inventory, 'original_member_sha256': original,
              'prepared_member_sha256': now, 'only_changed_original_members': changed,
              'all_mesh_resources_relationships_and_settings_byte_identical': True,
              'all_modifier_geometry_and_metadata_unchanged': True,
              'all_emitted_normal_object_part_extruders': '1', 'command': argv,
              'native_execution_performed': False, 'print_authorized': False,
              'required_after_execution': ['Strict complete normal/modifier face/transform readback, '
                'same-stage effective settings comparison and exported event readback.',
                'Raw Gcode parse: all model paths Gray through actual mat course, one Black change '
                'at the provided next TOP, no reset; actual thermal/material/support/tower evidence.',
                'Ordered source-feature/complete-parent contacts, omissions and gain/loss contexts; '
                'a color change repairs no floating cap.', 'Unchanged geometry does not approve '
                'source sculpture, film masking, sockets, back, physical AMS or printing.']}
    path = output/'PREPARATION-AUDIT.json'
    path.write_text(json.dumps(report, indent=2) + '\n')
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    a = p.parse_args()
    try:
        r = prepare(a.config, a.output)
    except (ValueError, KeyError, TypeError, OSError, BadZipFile) as exc:
        p.exit(2, json.dumps({'status': 'REJECTED_NO_NATIVE_EXECUTION', 'error': str(exc)}) + '\n')
    print(json.dumps({'editable': r['editable'], 'audit': bind(a.output/'PREPARATION-AUDIT.json'),
                      'native_execution_performed': False}, indent=2))


if __name__ == '__main__':
    main()
