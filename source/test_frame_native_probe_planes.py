"""Catch incorrect caller planes and metadata before geometric diagnosis."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

import numpy as np
from frame_factory import digest, load, save
from frame_native_probe_planes import derive
import test_frame_native_source_probe as controls
import test_frame_native_parse as parser_controls


class ProbePlaneTests(unittest.TestCase):
    def fixture(self, root):
        k, write = controls.NativeSourceProbeTests().fixture(root)
        gcode = Path(k['gcode']['path'])
        gcode.write_text('; total layer number: 3\n; CHANGE_LAYER\n; Z_HEIGHT: 0.2\n'
                         'G1 X16 Y25 E1\n; CHANGE_LAYER\n; Z_HEIGHT: 0.28\n'
                         'G1 X16 Y25 E1\n; CHANGE_LAYER\n; Z_HEIGHT: 0.36\n'
                         'G1 X11.5 Y20.5 E2\nG1 X10.5 Y20.5 E3\n')
        paths = Path(k['paths']['path']); a = dict(np.load(paths))
        a['line'] = np.array([4, 10, 11]); a['z'] = np.array([.2, .36, .36])
        # The middle logical layer has no model command. A positive-Z-array
        # shortcut would incorrectly select .2 as the preceding layer.
        a['height'] = np.array([.2, .0799999, .4]); np.savez_compressed(paths, **a)
        k['targets'] = [{'id': 'ordinary', 'positive_line_range': [10, 10],
                         'source_probe_native_z_mm': [.12, .28]},
                        {'id': 'thick-bridge', 'positive_line_range': [11, 11]}]
        audit = Path(k['parse_audit']['path']); x = load(audit)
        x.update(gcode_sha256=digest(gcode), logical_layers=2,
                 settings={'raft_layers': '0', 'enable_support': '0'},
                 roles={'Outer wall': 3}, tools={'0': 3})
        save(audit, x)
        for name in ('paths', 'parse_audit', 'gcode'):
            k[name]['sha256'] = digest(k[name]['path'])
        record = Path(k['parse_record']['path']); x = load(record)
        x['outputs'] = [k['paths'], k['parse_audit']]; save(record, x)
        k['parse_record']['sha256'] = digest(record)
        evidence = root / 'formula.json'; save(evidence, {'formula': '(lo+hi)/2'})
        k['logical_plane_contract'] = {
            'scope': 'single_nonsequential_object_stack', 'first_native_layer_bottom_mm': 0,
            'geometry_plane_formula_evidence': {'path': str(evidence), 'sha256': digest(evidence)}}
        return k, write

    def mutate_gcode(self, k, text):
        path = Path(k['gcode']['path']); path.write_text(text)
        k['gcode']['sha256'] = digest(path)
        audit = Path(k['parse_audit']['path']); x = load(audit)
        x['gcode_sha256'] = digest(path); save(audit, x); k['parse_audit']['sha256'] = digest(audit)
        record = Path(k['parse_record']['path']); x = load(record)
        x['outputs'] = [k['paths'], k['parse_audit']]; save(record, x)
        k['parse_record']['sha256'] = digest(record)

    def test_empty_logical_layer_and_bridge_height_do_not_change_midplanes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); k, write = self.fixture(root)
            out = root / 'out.json'; derive(write('in.json', k), out); r = load(out)
            for target in r['targets']:
                self.assertIn(.24, target['source_probe_native_z_mm'])
                self.assertIn(.32, target['source_probe_native_z_mm'])
                self.assertEqual(target['derived_logical_planes']['previous']['mid_mm'], '0.24')
                self.assertEqual(target['derived_logical_planes']['current']['mid_mm'], '0.32')
                self.assertFalse(target['derived_logical_planes']['extrusion_height_used_for_midplane'])
            self.assertFalse(r['print_authorized']); self.assertFalse(r['publication_authorized'])
            self.assertNotIn('PASS', r['derived_plane_preflight']['status'])
            with self.assertRaisesRegex(ValueError, 'Preserve'): derive(root / 'in.json', out)

    def test_first_layer_has_no_invented_prior_plane(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); k, write = self.fixture(root)
            k['targets'] = [{'id': 'first', 'positive_line_range': [4, 4]}]
            out = root / 'out.json'; derive(write('in.json', k), out)
            t = load(out)['targets'][0]
            self.assertEqual(t['source_probe_native_z_mm'], [.1])
            self.assertIsNone(t['derived_logical_planes']['previous'])

    def test_additional_material_binding_is_preserved_and_stale_input_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); k, write = self.fixture(root)
            extra = root / 'stock.npz'; extra.write_bytes(b'hash-bound geometry is validated downstream')
            k['additional_source_meshes'] = [{'path': str(extra), 'sha256': digest(extra)}]
            out = root / 'out.json'; derive(write('in.json', k), out)
            self.assertEqual(load(out)['additional_source_meshes'],
                             [{'path': str(extra.resolve()), 'sha256': digest(extra)}])
            extra.write_bytes(b'changed stock')
            with self.assertRaises(ValueError): derive(root / 'in.json', root / 'stale.json')
            self.assertFalse((root / 'stale.json').exists())

    def test_actual_retained_parser_with_empty_logical_model_layer(self):
        code = ('; total layer number: 3\nG90\nM83\nT0\n; FEATURE: Outer wall\n'
                '; CHANGE_LAYER\n; Z_HEIGHT: 0.2\n; LAYER_HEIGHT: 0.2\n; LINE_WIDTH: 0.4\n'
                'G0 X10 Y20 Z0.2\nG1 X11 E0.1\n'
                '; CHANGE_LAYER\n; Z_HEIGHT: 0.28\nG0 Z0.28\n'
                '; CHANGE_LAYER\n; Z_HEIGHT: 0.36\n; LAYER_HEIGHT: 0.08\n'
                'G0 X10 Y20 Z0.36\nG1 X11 E0.1\n')
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); k, write = self.fixture(root)
            argv, directory = parser_controls.NativeEvidence().prepare(root, code)
            project = Path(argv[argv.index('--project') + 1])
            with zipfile.ZipFile(project, 'w') as archive:
                import json
                archive.writestr('Metadata/project_settings.config',
                                 json.dumps({'enable_support': '0', 'raft_layers': '0'}))
            r = subprocess.run(argv, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            bind = lambda p: {'path': str(p), 'sha256': digest(p)}
            for name in ('project', 'sliced', 'gcode'):
                k[name] = bind(Path(argv[argv.index('--' + name) + 1]))
            k['paths'] = bind(directory / 'ACTUAL-PATHS.npz')
            k['parse_audit'] = bind(directory / 'PARSE-AUDIT.json')
            self.assertEqual(load(Path(k['parse_audit']['path']))['logical_layers'], 2)
            record = write('actual-record.json', {'status': 'COMPLETE', 'argv': argv,
                                                  'outputs': [k['paths'], k['parse_audit']]})
            k['parse_record'] = bind(record)
            a = dict(np.load(k['paths']['path'])); number = int(a['line'][-1])
            k['targets'] = [{'id': 'actual-parse-last', 'positive_line_range': [number, number]}]
            out = root / 'actual-planes.json'; derive(write('actual-input.json', k), out)
            target = load(out)['targets'][0]
            self.assertEqual(target['source_probe_native_z_mm'], [.24, .32])
            self.assertEqual(load(out)['derived_plane_preflight']['logical_layer_count'], 3)

    def test_wrong_missing_duplicate_and_reset_native_markers_are_rejected(self):
        for bad in ('count', 'unpaired', 'extra', 'reset'):
            with self.subTest(bad=bad), tempfile.TemporaryDirectory() as td:
                root = Path(td); k, write = self.fixture(root)
                text = Path(k['gcode']['path']).read_text()
                if bad == 'count': text = text.replace('number: 3', 'number: 4')
                elif bad == 'unpaired': text = text.replace('; Z_HEIGHT: 0.28', '; missing')
                elif bad == 'extra': text += '; Z_HEIGHT: 0.44\n'
                else: text = text.replace('; Z_HEIGHT: 0.28', '; Z_HEIGHT: 0.1')
                self.mutate_gcode(k, text)
                with self.assertRaises(ValueError): derive(write('in.json', k), root / 'out.json')
                self.assertFalse((root / 'out.json').exists())

    def test_wrong_positive_z_cross_layer_and_empty_targets_reject(self):
        for bad in ('z', 'cross', 'empty'):
            with self.subTest(bad=bad), tempfile.TemporaryDirectory() as td:
                root = Path(td); k, write = self.fixture(root)
                if bad == 'z':
                    p = Path(k['paths']['path']); a = dict(np.load(p)); a['z'][1] = .28
                    np.savez_compressed(p, **a); k['paths']['sha256'] = digest(p)
                    record = Path(k['parse_record']['path']); x = load(record)
                    x['outputs'] = [k['paths'], k['parse_audit']]; save(record, x)
                    k['parse_record']['sha256'] = digest(record)
                else: k['targets'][0]['positive_line_range'] = [4, 10] if bad == 'cross' else [5, 5]
                with self.assertRaises(ValueError): derive(write('in.json', k), root / 'out.json')

    def test_stale_binding_nonzero_supports_and_undeclared_scope_reject(self):
        for bad in ('stale', 'support', 'scope'):
            with self.subTest(bad=bad), tempfile.TemporaryDirectory() as td:
                root = Path(td); k, write = self.fixture(root)
                if bad == 'stale': Path(k['gcode']['path']).write_text('changed')
                elif bad == 'scope': k['logical_plane_contract']['scope'] = 'sequential'
                else:
                    audit = Path(k['parse_audit']['path']); x = load(audit)
                    x['settings']['enable_support'] = '1'; save(audit, x)
                    k['parse_audit']['sha256'] = digest(audit)
                    record = Path(k['parse_record']['path']); x = load(record)
                    x['outputs'] = [k['paths'], k['parse_audit']]; save(record, x)
                    k['parse_record']['sha256'] = digest(record)
                with self.assertRaises(ValueError): derive(write('in.json', k), root / 'out.json')

    def test_malformed_whole_positive_arrays_and_audit_counts_reject(self):
        for bad in ('duplicate', 'fractional', 'beyond-eof', 'short-z', 'empty-z', 'nan-z',
                    'matrix-z', 'audit-roles', 'audit-tools', 'fractional-target', 'bool-target',
                    'negative-bound', 'beyond-eof-bound', 'metadata-as-motion'):
            with self.subTest(bad=bad), tempfile.TemporaryDirectory() as td:
                root = Path(td); k, write = self.fixture(root)
                path = Path(k['paths']['path']); a = dict(np.load(path))
                if bad == 'duplicate': a['line'][2] = a['line'][1]
                elif bad == 'fractional': a['line'] = a['line'].astype(float) + .1
                elif bad == 'beyond-eof': a['line'][2] = 100
                elif bad == 'short-z': a['z'] = a['z'][:2]
                elif bad == 'empty-z': a['z'] = np.array([])
                elif bad == 'nan-z': a['z'][2] = np.nan
                elif bad == 'matrix-z': a['z'] = a['z'][:, None]
                elif bad == 'fractional-target': k['targets'][0]['positive_line_range'] = [9.5, 10.1]
                elif bad == 'bool-target': k['targets'][0]['positive_line_range'] = [True, 10]
                elif bad == 'negative-bound': k['targets'][0]['positive_line_range'] = [-100, 10]
                elif bad == 'beyond-eof-bound': k['targets'][0]['positive_line_range'] = [10, 999999]
                elif bad == 'metadata-as-motion':
                    a['line'][1] = 9; k['targets'][0]['positive_line_range'] = [9, 9]
                audit = Path(k['parse_audit']['path']); x = load(audit)
                if bad in ('audit-roles', 'audit-tools'): x[bad[6:]] = {'wrong': 200}
                np.savez_compressed(path, **a); k['paths']['sha256'] = digest(path)
                save(audit, x); k['parse_audit']['sha256'] = digest(audit)
                record = Path(k['parse_record']['path']); x = load(record)
                x['outputs'] = [k['paths'], k['parse_audit']]; save(record, x)
                k['parse_record']['sha256'] = digest(record)
                with self.assertRaises(ValueError): derive(write('in.json', k), root / 'out.json')
                self.assertFalse((root / 'out.json').exists())


if __name__ == '__main__': unittest.main()
