"""Adversarial identity/material/instance controls for the bounded one-part reader."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json
import tempfile
import unittest
import numpy as np
from frame_native_source_readback import bind, digest
from frame_native_single_part_readback import readback


def serialize(t):
    return ' '.join('%.17g' % x for x in [*t[:3, :3].T.ravel(), *t[:3, 3]])


class SinglePartTests(unittest.TestCase):
    def fixture(self, root, rotated=False, recentered=False, collapse=False):
        v = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1e-8 if collapse else 1., 0.], [0., 0., 1.]])
        faces = np.array([[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]])
        source = root / 'source.npz'
        np.savez_compressed(source, vertices=v, faces=faces)
        build = np.eye(4); build[:3, 3] = [128, 129, 3.6]
        component = np.eye(4)
        if rotated:
            build[:3, :3] = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]
            component[:3, :3] = [[0, 0, 1], [0, 1, 0], [-1, 0, 0]]
        component[:3, 3] = [4, -2, 1]
        desired = build @ component
        shift = np.array([10., 20., 30.]) if recentered else np.zeros(3)
        recenter = np.eye(4); recenter[:3, 3] = -shift
        sliced_v = v + shift
        if collapse:
            sliced_v[2] = sliced_v[0]

        def mesh(identifier, vertices):
            vv = ''.join('<vertex x="%.17g" y="%.17g" z="%.17g"/>' % tuple(q) for q in vertices)
            ff = ''.join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(q) for q in faces)
            return f'<object id="{identifier}" type="model"><mesh><vertices>{vv}</vertices><triangles>{ff}</triangles></mesh></object>'

        def model(assembly, components, inline=''):
            return f'<model xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" unit="millimeter"><resources>{inline}<object id="{assembly}" type="model"><components>{components}</components></object></resources><build><item objectid="{assembly}" transform="{serialize(build)}" printable="1"/></build></model>'

        editable = model(3, f'<component objectid="1" transform="{serialize(component)}"/>', mesh(1, v))
        sliced = model(7, f'<component objectid="11" p:path="/3D/Objects/part.model" transform="{serialize(component @ recenter)}"/>')
        external = '<model unit="millimeter"><resources>' + mesh(11, sliced_v) + '</resources></model>'

        def metadata(assembly, inherited):
            part_extruder = '' if inherited else '<metadata key="extruder" value="1"/>'
            return f'<config><object id="{assembly}"><metadata key="extruder" value="1"/><part id="1" subtype="normal_part">{part_extruder}</part></object><plate><model_instance><metadata key="object_id" value="{assembly}"/><metadata key="instance_id" value="0"/></model_instance></plate></config>'

        ep, sp, gp, ap = [root / n for n in ['editable.3mf', 'sliced.3mf', 'plate_1.gcode', 'audit.json']]
        gp.write_text('M104 S220\nM140 S55\nT0\nG1 X1 Y1 E1\n')
        settings = {'filament_type': ['PLA'], 'nozzle_temperature': ['220'], 'textured_plate_temp': ['55'], 'enable_support': '0'}
        for p, m, assembly in [(ep, editable, 3), (sp, sliced, 7)]:
            with ZipFile(p, 'w', ZIP_DEFLATED) as z:
                z.writestr('3D/3dmodel.model', m)
                z.writestr('Metadata/model_settings.config', metadata(assembly, p == sp))
                z.writestr('Metadata/project_settings.config', json.dumps(settings))
                if p == sp:
                    z.writestr('3D/Objects/part.model', external)
                    z.writestr('Metadata/plate_1.gcode', gp.read_bytes())
        audit = {'project_sha256': digest(ep), 'sliced_sha256': digest(sp), 'gcode_sha256': digest(gp),
                 'embedded_gcode_equal': True, 'roles': {'Outer wall': 1}, 'tools': {'0': 1},
                 'tool_model_z_ranges': {'0': [.2, .2]},
                 'heat_commands': [{'line': 1, 'command': ['M104', 'S220'], 'logical_z': 0, 'role': 'Custom'}],
                 'actual_tool_commands': [{'line': 3, 'tool': 0, 'logical_z': 0}],
                 'settings': {'filament_type': ['PLA'], 'enable_support': '0'}}
        ap.write_text(json.dumps(audit))
        k = {n: bind(p) for n, p in [('editable', ep), ('sliced', sp), ('gcode', gp), ('parse_audit', ap)]}
        k['sliced_coordinate_serialization_abs_limit_mm'] = 1e-6
        k['parts'] = [{'name': 'back', 'metadata_part_id': 1, 'extruder': 1, 'filament_type': 'PLA',
                       'source_mesh': bind(source), 'source_to_native_4x4': desired.tolist(),
                       'editable': {'assembly_object_id': 3, 'component_index': 0, 'object_id': 1, 'resource_member': '3D/3dmodel.model'},
                       'sliced': {'assembly_object_id': 7, 'component_index': 0, 'object_id': 11, 'resource_member': '3D/Objects/part.model'}}]
        cp = root / 'config.json'; cp.write_text(json.dumps(k))
        return cp, k

    def refresh(self, cp, k):
        audit_path = Path(k['parse_audit']['path'])
        a = json.loads(audit_path.read_text())
        for key, name in [('project', 'editable'), ('sliced', 'sliced'), ('gcode', 'gcode')]:
            k[name] = bind(k[name]['path']); a[key + '_sha256'] = k[name]['sha256']
        audit_path.write_text(json.dumps(a)); k['parse_audit'] = bind(audit_path)
        cp.write_text(json.dumps(k))

    def zip_edit(self, cp, k, stage, member, change):
        p = Path(k[stage]['path'])
        with ZipFile(p) as z:
            entries = {n: z.read(n) for n in z.namelist()}
        entries[member] = change(entries.get(member, b''))
        with ZipFile(p, 'w', ZIP_DEFLATED) as z:
            for n, data in entries.items():
                z.writestr(n, data)
        self.refresh(cp, k)

    def test_rotated_recentered_external_member_and_inherited_material(self):
        with tempfile.TemporaryDirectory() as td:
            r = Path(td); cp, k = self.fixture(r, rotated=True, recentered=True)
            out = r / 'readback.json'; readback(cp, out); d = json.loads(out.read_text())
            self.assertEqual(len(d['parts']), 2)
            self.assertTrue(d['embedded_gcode_equal'])
            self.assertEqual(d['parts'][1]['normal_part_metadata']['material_scope'], 'object_inherited_by_single_part')
            self.assertLess(d['parts'][1]['maximum_source_coordinate_delta_mm'], 1e-12)
            self.assertFalse(d['numerical_serialization_contract']['physical_fidelity_approved'])
            self.assertFalse(d['print_authorized'])
            self.assertNotIn('PASS', d['status'])
            with self.assertRaisesRegex(ValueError, 'Preserve'):
                readback(cp, out)

    def test_collapses_inventory_retains_every_face(self):
        with tempfile.TemporaryDirectory() as td:
            r = Path(td); cp, k = self.fixture(r, recentered=True, collapse=True)
            out = r / 'readback.json'; readback(cp, out); row = json.loads(out.read_text())['parts'][1]
            self.assertEqual(row['faces'], 4)
            lost = row['literal_collapses']['positive_source_faces_collapsed']
            self.assertEqual([q['face_index'] for q in lost], [0, 3])
            self.assertTrue(row['all_indexed_source_vertices_and_faces_retained'])
            self.assertTrue(all(q['source_area_mm2'] > 0 and q['actual_area_mm2'] == 0 for q in lost))

    def test_one_schema_empty_external_build_is_not_an_extra_instance(self):
        with tempfile.TemporaryDirectory() as td:
            r = Path(td); cp, k = self.fixture(r, rotated=True, recentered=True)
            self.zip_edit(cp, k, 'sliced', '3D/Objects/part.model',
                          lambda b: b.replace(b'</model>', b'<build/></model>'))
            out = r / 'readback.json'; readback(cp, out)
            row = json.loads(out.read_text())['parts'][1]
            self.assertLess(row['maximum_source_coordinate_delta_mm'], 1e-12)
            self.assertTrue(row['all_indexed_source_vertices_and_faces_retained'])

    def test_external_items_duplicate_builds_and_unknown_build_children_rejected(self):
        for addition in [b'<build><item objectid="11"/></build>', b'<build/><build/>',
                         b'<build><unknown/></build>']:
            with self.subTest(addition=addition), tempfile.TemporaryDirectory() as td:
                r = Path(td); cp, k = self.fixture(r)
                self.zip_edit(cp, k, 'sliced', '3D/Objects/part.model',
                              lambda b: b.replace(b'</model>', addition + b'</model>'))
                with self.assertRaisesRegex(ValueError, 'External mesh resource'):
                    readback(cp, r / 'out.json')

    def test_changed_faces_and_exact_editable_coordinates_rejected(self):
        for mode in ['face', 'vertex']:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as td:
                r = Path(td); cp, k = self.fixture(r)
                if mode == 'face':
                    self.zip_edit(cp, k, 'sliced', '3D/Objects/part.model', lambda b: b.replace(b'v1="0" v2="2" v3="1"', b'v1="0" v2="1" v3="2"'))
                else:
                    self.zip_edit(cp, k, 'editable', '3D/3dmodel.model', lambda b: b.replace(b'<vertex x="1"', b'<vertex x="2"'))
                with self.assertRaises(ValueError): readback(cp, r / 'out.json')

    def test_wrong_material_conflicting_inheritance_and_filament_type_rejected(self):
        for mode in ['part', 'object', 'type']:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as td:
                r = Path(td); cp, k = self.fixture(r)
                if mode == 'type':
                    self.zip_edit(cp, k, 'sliced', 'Metadata/project_settings.config', lambda b: b.replace(b'PLA', b'PETG'))
                else:
                    self.zip_edit(cp, k, 'editable' if mode == 'part' else 'sliced', 'Metadata/model_settings.config', lambda b: b.replace(b'key="extruder" value="1"', b'key="extruder" value="2"', 1))
                with self.assertRaises(ValueError): readback(cp, r / 'out.json')

    def test_wrong_editable_and_sliced_pose_and_scale_rejected(self):
        for mode in ['editable', 'sliced', 'scale']:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as td:
                r = Path(td); cp, k = self.fixture(r)
                stage = 'editable' if mode == 'editable' else 'sliced'
                def change(b):
                    return b.replace(b'128 129 3.6000000000000001', b'129 129 3.6000000000000001') if mode != 'scale' else b.replace(b'transform="1 0 0', b'transform="2 0 0', 1)
                self.zip_edit(cp, k, stage, '3D/3dmodel.model', change)
                with self.assertRaises(ValueError): readback(cp, r / 'out.json')

    def test_zero_or_extra_instances_extra_objects_and_members_rejected(self):
        for mode in ['zero', 'extra_instance', 'extra_root_object', 'extra_external_object', 'extra_member']:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as td:
                r = Path(td); cp, k = self.fixture(r)
                if mode == 'extra_member':
                    member = '3D/unused.model'; change = lambda b: b'<model unit="millimeter"><resources/></model>'
                elif mode == 'extra_external_object':
                    member = '3D/Objects/part.model'; change = lambda b: b.replace(b'</resources>', b'<object id="99" type="model"/></resources>')
                else:
                    member = '3D/3dmodel.model'
                    if mode == 'zero': change = lambda b: b.replace(b'<build>', b'<notbuild>').replace(b'</build>', b'</notbuild>')
                    elif mode == 'extra_instance': change = lambda b: b.replace(b'</build>', b'<item objectid="7"/></build>')
                    else: change = lambda b: b.replace(b'</resources>', b'<object id="99" type="model"/></resources>')
                self.zip_edit(cp, k, 'sliced', member, change)
                with self.assertRaises(ValueError): readback(cp, r / 'out.json')

    def test_paint_modifier_and_zero_mesh_rejected(self):
        for mode in ['paint_triangle', 'paint_object', 'paint_metadata', 'paint_part_attribute', 'modifier', 'zero_mesh']:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as td:
                r = Path(td); cp, k = self.fixture(r)
                if mode in ['paint_metadata', 'paint_part_attribute', 'modifier']:
                    member = 'Metadata/model_settings.config'
                    change = (lambda b: b.replace(b'<part ', b'<part ' + b'painting="1" ')) if mode == 'paint_metadata' else (lambda b: b.replace(b'normal_part', b'modifier_part'))
                    if mode == 'paint_metadata': change = lambda b: b.replace(b'</part>', b'<metadata key="painted_facets" value="1"/></part>')
                    if mode == 'paint_part_attribute': change = lambda b: b.replace(b'<part ', b'<part painting="1" ')
                else:
                    member = '3D/Objects/part.model'
                    if mode == 'paint_triangle': change = lambda b: b.replace(b'<triangle ', b'<triangle p1="1" ', 1)
                    elif mode == 'paint_object': change = lambda b: b.replace(b'<object ', b'<object pid="1" ', 1)
                    else: change = lambda b: b.replace(b'<vertex ', b'<notvertex ').replace(b'<triangle ', b'<nottriangle ')
                self.zip_edit(cp, k, 'sliced', member, change)
                with self.assertRaises(ValueError): readback(cp, r / 'out.json')

    def test_embedded_gcode_mismatch_and_stale_parser_rejected(self):
        for mode in ['embedded', 'stale']:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as td:
                r = Path(td); cp, k = self.fixture(r)
                if mode == 'embedded':
                    self.zip_edit(cp, k, 'sliced', 'Metadata/plate_1.gcode', lambda b: b + b'G1 X2 E2\n')
                else:
                    a = Path(k['parse_audit']['path']); d = json.loads(a.read_text()); d['project_sha256'] = '0' * 64
                    a.write_text(json.dumps(d)); k['parse_audit'] = bind(a); cp.write_text(json.dumps(k))
                with self.assertRaises(ValueError): readback(cp, r / 'out.json')

    def test_zero_model_commands_wrong_tool_and_instance_metadata_rejected(self):
        for mode in ['zero', 'tool', 'instance']:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as td:
                r = Path(td); cp, k = self.fixture(r)
                if mode == 'instance':
                    self.zip_edit(cp, k, 'sliced', 'Metadata/model_settings.config', lambda b: b.replace(b'key="instance_id" value="0"', b'key="instance_id" value="1"'))
                else:
                    a = Path(k['parse_audit']['path']); d = json.loads(a.read_text())
                    if mode == 'zero': d['roles'] = {'Outer wall': 0}; d['tools'] = {'0': 0}
                    else: d['tools'] = {'1': 1}; d['tool_model_z_ranges'] = {'1': [.2, .2]}
                    a.write_text(json.dumps(d)); k['parse_audit'] = bind(a); cp.write_text(json.dumps(k))
                with self.assertRaises(ValueError): readback(cp, r / 'out.json')


if __name__ == '__main__':
    unittest.main()
