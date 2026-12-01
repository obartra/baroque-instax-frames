#!/usr/bin/env python3
"""Read-only canonical two-normal-part 3MF/source-array binding.

Experimental diagnostic, not a mesh, process, appearance or manufacturing PASS.
Accepts one build instance and one assembly of two plain normal mesh parts.
3MF's twelve-number row-vector transforms are decoded into column-vector 4x4
matrices; actual component and build transforms are read, never invented.
"""
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
import argparse, hashlib, json, re
import xml.etree.ElementTree as ET
import numpy as np


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bound(root, record):
    p = Path(record['path'])
    if not p.is_absolute():
        p = root / p
    p = p.resolve()
    if digest(p) != record['sha256']:
        raise ValueError('Stale bound input: ' + str(p))
    return p


def bind(path):
    return {'path': str(Path(path).resolve()), 'sha256': digest(path)}


def rigid(matrix):
    t = np.asarray(matrix, float)
    if (t.shape != (4, 4) or not np.isfinite(t).all() or
            not np.array_equal(t[3], [0, 0, 0, 1]) or
            not np.allclose(t[:3, :3].T @ t[:3, :3], np.eye(3), rtol=0, atol=1e-12) or
            abs(np.linalg.det(t[:3, :3]) - 1) > 1e-12):
        raise ValueError('Only declared finite proper rigid millimetre transforms are supported.')
    return t


def transform(text):
    if text is None:
        return np.eye(4)
    raw = np.asarray([float(x) for x in text.split()], float)
    if raw.shape != (12,) or not np.isfinite(raw).all():
        raise ValueError('3MF transform requires twelve finite values.')
    t = np.eye(4)
    t[:3, :3] = raw[:9].reshape(3, 3).T
    t[:3, 3] = raw[9:]
    return rigid(t)


def archive_member(path):
    name = path.lstrip('/')
    p = PurePosixPath(name)
    if not name or '..' in p.parts or '\\' in name:
        raise ValueError('Unsupported archive reference.')
    return str(p)


def structure(data):
    # Large plain meshes are decoded by bounded canonical regex below. Remove
    # mesh payloads for the small structural XML parse, not for geometry tests.
    small = re.sub(rb'<mesh\b[^>]*>.*?</mesh>', b'<mesh/>', data, flags=re.S)
    root = ET.fromstring(small)
    if root.get('unit', 'millimeter') != 'millimeter':
        raise ValueError('Only millimetre packages are supported.')
    return root


def mesh_arrays(data, identifier):
    if not str(identifier).isdecimal():
        raise ValueError('Canonical positive mesh resource ID required.')
    pattern = rb'<object\b[^>]*\bid="' + str(identifier).encode() + rb'"[^>]*>(.*?)</object>'
    hits = list(re.finditer(pattern, data, re.S))
    if len(hits) != 1:
        raise ValueError('Mesh object is absent or ambiguous.')
    body = hits[0].group(1)
    if b'<components' in body or len(re.findall(rb'<mesh\b', body)) != 1:
        raise ValueError('Expected one plain inline triangle mesh.')
    vr = re.compile(rb'<vertex\s+x="([^"]+)"\s+y="([^"]+)"\s+z="([^"]+)"\s*/>')
    fr = re.compile(rb'<triangle\s+v1="([^"]+)"\s+v2="([^"]+)"\s+v3="([^"]+)"\s*/>')
    v = np.fromiter((float(q) for m in vr.finditer(body) for q in m.groups()), float).reshape(-1, 3)
    f = np.fromiter((int(q) for m in fr.finditer(body) for q in m.groups()), np.int64).reshape(-1, 3)
    if (len(v) != sum(1 for _ in re.finditer(rb'<vertex\b', body)) or
            len(f) != sum(1 for _ in re.finditer(rb'<triangle\b', body))):
        raise ValueError('Unsupported vertex/triangle attributes or canonical serialization; refuse to discard them.')
    validate_arrays(v, f)
    return v, f


def validate_arrays(v, f):
    if (v.ndim != 2 or v.shape[1] != 3 or not len(v) or
            not np.issubdtype(v.dtype, np.number) or np.iscomplexobj(v) or
            not np.isfinite(v).all() or f.ndim != 2 or f.shape[1] != 3 or
            not len(f) or f.dtype.kind not in 'iu' or f.min() < 0 or f.max() >= len(v)):
        raise ValueError('Invalid finite source/normal triangle arrays.')


def part_metadata(meta, identifier, extruder):
    objects = meta.findall('object')
    if len(objects) != 1 or len(meta.findall('./plate/model_instance')) != 1:
        raise ValueError('Expected one metadata object/instance.')
    parts = objects[0].findall('part')
    if len(parts) != 2 or any(p.get('subtype') != 'normal_part' for p in parts):
        raise ValueError('Expected exactly two normal parts and no modifiers.')
    selected = [p for p in parts if p.get('id') == str(identifier)]
    if len(selected) != 1:
        raise ValueError('Declared metadata normal part is absent/ambiguous.')
    values = {}
    for e in selected[0].findall('metadata'):
        key = e.get('key')
        if key in values:
            raise ValueError('Ambiguous duplicate part metadata.')
        values[key] = e.get('value')
    if values.get('extruder') != str(extruder):
        raise ValueError('Normal part material differs from declared extruder.')
    return values


def decode_archive(path, specs, expected, stage):
    rows = []
    with ZipFile(path) as z:
        if len(z.namelist()) != len(set(z.namelist())) or z.testzip() is not None:
            raise ValueError('Corrupt or duplicate-member archive.')
        data = z.read('3D/3dmodel.model')
        root = structure(data)
        items = root.findall('{*}build/{*}item')
        if len(items) != 1:
            raise ValueError('Expected one build instance.')
        item = items[0]
        build = transform(item.get('transform'))
        assemblies = [p for p in root.findall('{*}resources/{*}object') if p.get('id') == item.get('objectid')]
        if len(assemblies) != 1 or assemblies[0].find('{*}mesh') is not None:
            raise ValueError('Build must reference one component assembly.')
        components = assemblies[0].findall('{*}components/{*}component')
        if len(components) != 2:
            raise ValueError('Expected exactly two normal mesh components.')
        meta = ET.fromstring(z.read('Metadata/model_settings.config'))
        settings = json.loads(z.read('Metadata/project_settings.config'))
        used_indices, used_metadata = set(), set()
        cache = {'3D/3dmodel.model': data}
        for spec in specs:
            selector = spec[stage]
            index = selector['component_index']
            if type(index) is not int or index not in (0, 1) or index in used_indices:
                raise ValueError('Each actual component must be mapped exactly once.')
            used_indices.add(index)
            part_id = selector.get('metadata_part_id', spec['metadata_part_id'])
            if part_id in used_metadata:
                raise ValueError('Metadata part mapped more than once.')
            used_metadata.add(part_id)
            values = part_metadata(meta, part_id, spec['extruder'])
            c = components[index]
            identifier = c.get('objectid')
            if identifier != str(selector['object_id']):
                raise ValueError('Actual component resource differs from declared selector.')
            refs = [value for key, value in c.attrib.items() if key.endswith('}path') or key == 'path']
            if len(refs) > 1:
                raise ValueError('Ambiguous component resource reference.')
            member = archive_member(refs[0]) if refs else '3D/3dmodel.model'
            if member not in cache:
                cache[member] = z.read(member)
                structure(cache[member])  # mm units/valid XML; no nested component fallback.
            v, f = mesh_arrays(cache[member], identifier)
            component = transform(c.get('transform'))
            total = build @ component
            sv, sf = expected[spec['name']]
            if not np.array_equal(f, sf) or v.shape != sv.shape:
                raise ValueError('Source vertex count or exact ordered face indices changed: ' + spec['name'])
            desired = rigid(spec['source_to_native_4x4'])
            if stage == 'editable':
                if not np.array_equal(v, sv):
                    raise ValueError('Editable normal coordinates differ from exact expected NPZ: ' + spec['name'])
                if not np.allclose(total, desired, rtol=0, atol=1e-12):
                    raise ValueError('Editable actual placement differs from explicit source pose.')
            # Slicers may recenter resource coordinates and compensate through
            # component/build transforms. Compare complete actual placement.
            inverse = np.eye(4)
            inverse[:3, :3] = desired[:3, :3].T
            inverse[:3, 3] = -desired[:3, :3].T @ desired[:3, 3]
            actual_to_source = rigid(inverse @ total)
            # Explicit affine columns avoid platform BLAS warnings for a large
            # homogeneous matmul; refuse nonfinite transformed coordinates.
            source_coords = np.column_stack([
                v[:, 0] * actual_to_source[j, 0] +
                v[:, 1] * actual_to_source[j, 1] +
                v[:, 2] * actual_to_source[j, 2] + actual_to_source[j, 3]
                for j in range(3)])
            if not np.isfinite(source_coords).all():
                raise ValueError('Nonfinite actual source-frame coordinates.')
            delta = np.abs(source_coords - sv)
            if not np.isfinite(delta).all():
                raise ValueError('Nonfinite actual source-frame deltas.')
            tri = v[f]; source_tri = sv[sf]
            area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
            source_area = np.linalg.norm(np.cross(source_tri[:, 1] - source_tri[:, 0], source_tri[:, 2] - source_tri[:, 0]), axis=1)
            rows.append({'name': spec['name'], 'stage': stage, 'expected_source': spec['source_mesh'],
                         'metadata_part_id': part_id, 'subtype': 'normal_part', 'extruder': spec['extruder'],
                         'actual_part_metadata': values, 'component_index': index, 'resource_object_id': identifier,
                         'resource_member': member, 'vertices': len(v), 'faces': len(f),
                         'exact_ordered_face_indices_equal': True,
                         'editable_resource_vertices_exact': bool(np.array_equal(v, sv)) if stage == 'editable' else None,
                         'maximum_source_coordinate_delta_mm': float(delta.max()),
                         'maximum_delta_by_axis_mm': delta.max(axis=0).tolist(),
                         'actual_zero_area_faces': int((area == 0).sum()),
                         'source_zero_area_faces': int((source_area == 0).sum()),
                         'positive_source_faces_collapsed': int(((source_area > 0) & (area == 0)).sum()),
                         'all_indexed_components_retained': True,
                         'component_retention_basis': 'All source vertices retained in order/count and every face row/vertex index exact; no component filtering, welding, repair or cleanup. Coordinate collapses are separately reported.',
                         'actual_build_4x4': build.tolist(), 'actual_component_4x4': component.tolist(),
                         'actual_total_4x4': total.tolist(), 'declared_source_to_native_4x4': desired.tolist()})
        gcode_members = [n for n in z.namelist() if n.endswith('.gcode')]
        return rows, settings, z.read(gcode_members[0]) if len(gcode_members) == 1 else None, gcode_members


def readback(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError('Preserve earlier readback evidence.')
    k = json.loads(config.read_text())
    inputs = {n: bound(config.parent, k[n]) for n in ('editable', 'sliced', 'gcode', 'parse_audit')}
    specs = k['parts']
    if len(specs) != 2 or len({s['name'] for s in specs}) != 2 or any(type(s['extruder']) is not int or s['extruder'] <= 0 for s in specs):
        raise ValueError('Exactly two named expected normal material parts required.')
    expected, sources = {}, []
    for spec in specs:
        p = bound(config.parent, spec['source_mesh']); sources.append(bind(p))
        with np.load(p, allow_pickle=False) as a:
            v, f = a['vertices'], a['faces']; validate_arrays(v, f)
            expected[spec['name']] = (v.copy(), f.copy())
    audit = json.loads(inputs['parse_audit'].read_text())
    for key, name in [('project', 'editable'), ('sliced', 'sliced'), ('gcode', 'gcode')]:
        if audit[key + '_sha256'] != digest(inputs[name]):
            raise ValueError('Parse audit payload hash differs: ' + name)
    if not audit.get('embedded_gcode_equal'):
        raise ValueError('Parser did not verify embedded G-code.')
    erows, esettings, _, _ = decode_archive(inputs['editable'], specs, expected, 'editable')
    srows, ssettings, embedded, members = decode_archive(inputs['sliced'], specs, expected, 'sliced')
    if len(members) != 1 or embedded != inputs['gcode'].read_bytes():
        raise ValueError('Exactly one matching embedded sliced G-code required.')
    roles, tools = audit['roles'], audit['tools']
    if (not roles or not tools or any(type(n) is not int or n < 0 for n in list(roles.values()) + list(tools.values())) or sum(roles.values()) != sum(tools.values())):
        raise ValueError('Invalid positive model role/tool evidence.')
    critical = ['printer_settings_id', 'printer_variant', 'nozzle_diameter', 'wall_generator', 'wall_loops',
                'min_bead_width', 'min_feature_size', 'initial_layer_print_height', 'layer_height',
                'enable_support', 'support_filament', 'support_interface_filament', 'enable_prime_tower',
                'brim_type', 'raft_layers', 'filament_type', 'filament_colour', 'nozzle_temperature',
                'nozzle_temperature_initial_layer', 'textured_plate_temp', 'textured_plate_temp_initial_layer',
                'sparse_infill_density', 'sparse_infill_pattern', 'wall_sequence']
    report = {'status': 'BOUNDED_EXACT_EDITABLE_SOURCE_BINDING_AND_SLICED_COORDINATE_READBACK_NOT_APPROVAL',
              'producer': bind(Path(__file__)), 'config': bind(config),
              'inputs': {**{n: bind(p) for n, p in inputs.items()}, 'expected_material_sources': sources},
              'parts': erows + srows, 'embedded_gcode_equal': True,
              'literal_indexed_component_retention': 'Every expected face row/index and vertex count/order retained; changed coordinates and geometric collapses reported separately.',
              'sliced_settings_differences': {key: [esettings.get(key), ssettings.get(key)] for key in sorted(esettings.keys() | ssettings.keys()) if esettings.get(key) != ssettings.get(key)},
              'critical_editable_settings': {key: esettings.get(key) for key in critical},
              'critical_sliced_settings': {key: ssettings.get(key) for key in critical},
              'bound_parser_roles': roles, 'bound_parser_tools': tools,
              'bound_parser_tool_model_z_ranges': audit['tool_model_z_ranges'],
              'bound_parser_actual_heat_commands': audit['heat_commands'],
              'bound_parser_actual_tool_commands': audit['actual_tool_commands'],
              'limits': ['Canonical one-instance/two-plain-normal-part package only, with explicit component/resource/material selectors.',
                         'Exact editable NPZ arrays and face-index equality are binding checks, not a support-free or aesthetic PASS.',
                         'Sliced coordinate deltas and collapsed faces are reported without a physical-tolerance waiver or automatic sliced-fidelity approval.',
                         'Heat/roles are observations from the hash-bound existing parser, not independently reimplemented G-code parsing.',
                         'Original semantic source/reference-feature identity remains a separate source/control check.',
                         'No native slice, geometry mutation, printer or publication action.'],
              'print_authorized': False, 'publication_authorized': False}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n')
    return bind(output)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(); print(json.dumps(readback(a.config, a.output), indent=2))
