"""Parser controls for coordinates, exact archives, arcs and ordered islands."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile

import numpy as np

SOURCE = Path(__file__).resolve().parent


class NativeEvidence(unittest.TestCase):
    def prepare(self, root, code, embedded=None):
        project = root / 'input.3mf'; sliced = root / 'slice.3mf'; gcode = root / 'plate_1.gcode'
        gcode.write_text(code)
        with zipfile.ZipFile(project, 'w') as z:
            z.writestr('Metadata/project_settings.config', json.dumps({'enable_support':'0'}))
        with zipfile.ZipFile(sliced, 'w') as z:
            z.writestr('Metadata/plate_1.gcode', code if embedded is None else embedded)
        output = root / 'paths'
        argv = [sys.executable, str(SOURCE/'frame_native_parse.py'), '--project', str(project),
                '--sliced', str(sliced), '--gcode', str(gcode), '--output', str(output)]
        return argv, output

    def test_modes_and_real_ordered_island_are_preserved(self):
        code = '''G90
M83
T0
M104 S220
; FEATURE: Outer wall
; Z_HEIGHT: 0.2
; LAYER_HEIGHT: 0.2
; LINE_WIDTH: 0.4
G0 X0 Y0 Z0.2
G1 X10 E1
; Z_HEIGHT: 0.28
; LAYER_HEIGHT: 0.08
G0 X0 Y0 Z0.28
M82
G92 E0
G91
G1 X10 E0.5
G90
G0 X20 Y0
G1 X21 E1
'''
        with tempfile.TemporaryDirectory() as td:
            argv, out = self.prepare(Path(td), code)
            p = subprocess.run(argv, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            a = np.load(out/'ACTUAL-PATHS.npz')
            np.testing.assert_allclose(a['points'], [[0,0],[10,0],[0,0],[10,0],[20,0],[21,0]])
            np.testing.assert_allclose(a['volume'], np.array([1,.5,.5])*np.pi*1.75**2/4)
            p = subprocess.run([sys.executable, str(SOURCE/'frame_native_layers.py'),
                '--paths-directory', str(out)], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            d = json.loads((out/'ALL-LAYER-SCREEN.json').read_text())
            self.assertEqual(d['whole_layer_no_prior_overlap_component_count'], 1)
            self.assertEqual(d['stroke_start_flag_count'], 1)
            self.assertEqual(d['all_stroke_start_flags'][0]['xy'], [20,0])

    def test_mismatched_archive_and_unsupported_arc_do_not_succeed(self):
        basic = 'G90\nM83\nT0\n; FEATURE: Outer wall\n; Z_HEIGHT: 0.2\nG1 X1 E1\n'
        for code, embedded in [(basic, 'different'), (basic+'G2 X3 R1 E1\n', None),
                (basic+'G18\nG2 X3 I1 J0 E1\n', None),
                (basic+'G90.1\nG2 X3 I1 J0 E1\n', None),
                (basic+'G20\nG1 X2 E1\n', None)]:
            with self.subTest(code=code), tempfile.TemporaryDirectory() as td:
                argv, _ = self.prepare(Path(td), code, embedded)
                p = subprocess.run(argv, capture_output=True, text=True)
                self.assertNotEqual(p.returncode, 0)

    def test_ij_arc_is_sampled_with_exact_endpoints(self):
        code = 'G90\nM83\nT0\n; FEATURE: Outer wall\n; Z_HEIGHT: 0.2\nG0 X1 Y0\nG3 X0 Y1 I-1 J0 E1\n'
        with tempfile.TemporaryDirectory() as td:
            argv, out = self.prepare(Path(td), code)
            p = subprocess.run(argv, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            a = np.load(out/'ACTUAL-PATHS.npz')
            self.assertGreater(len(a['points']), 50)
            np.testing.assert_allclose(a['points'][[0,-1]], [[1,0],[0,1]])
            np.testing.assert_allclose(np.linalg.norm(a['points'],axis=1), 1)

    def test_unknown_model_motion_and_invalid_radius_fail_closed(self):
        prefix = 'G90\nM83\nT0\n; FEATURE: Outer wall\n; Z_HEIGHT: 0.2\nG0 X1 Y0\n'
        for tail in ['G5 X2 Y1 I0 J1 E1\nG1 X3 E1\n',
                     'G5 X2 Y1 I0 J1\nG1 X3 E1\n',
                     'G53\nG1 X3 E1\n',
                     'G3 X0 Y2 I-1 J0 E1\n',
                     'G3 X0 Y1 I0 J0 E1\n']:
            with self.subTest(tail=tail), tempfile.TemporaryDirectory() as td:
                argv, out = self.prepare(Path(td), prefix+tail)
                p = subprocess.run(argv, capture_output=True, text=True)
                self.assertNotEqual(p.returncode, 0)
                self.assertFalse((out/'ACTUAL-PATHS.npz').exists())

    def test_duplicate_project_and_sliced_members_rejected_before_output(self):
        code = 'G90\nM83\nT0\n; FEATURE: Outer wall\n; Z_HEIGHT: 0.2\nG1 X1 E1\n'
        for archive, member in [('input.3mf', '3D/3dmodel.model'),
                                ('slice.3mf', 'Metadata/plate_1.gcode')]:
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as td:
                root = Path(td); argv, out = self.prepare(root, code)
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore', UserWarning)
                    with zipfile.ZipFile(root/archive, 'a') as z:
                        if archive == 'input.3mf':
                            z.writestr(member, 'first model')
                        z.writestr(member, 'ambiguous duplicate')
                p = subprocess.run(argv, capture_output=True, text=True)
                self.assertNotEqual(p.returncode, 0)
                self.assertIn('Duplicate archive', p.stderr)
                self.assertFalse(out.exists())

    def test_arc_coordinate_rounding_bound_is_not_an_arbitrary_endpoint_jump(self):
        prefix = 'G90\nM83\nT0\n; FEATURE: Outer wall\n; Z_HEIGHT: 0.2\nG0 X1 Y0\n'
        for end_y, succeeds in [(1.002, True), (1.003, False)]:
            with self.subTest(end_y=end_y), tempfile.TemporaryDirectory() as td:
                argv, out = self.prepare(Path(td), prefix+f'G3 X0 Y{end_y} I-1 J0 E1\n')
                p = subprocess.run(argv, capture_output=True, text=True)
                self.assertEqual(p.returncode == 0, succeeds, p.stderr)
                if succeeds:
                    audit = json.loads((out/'PARSE-AUDIT.json').read_text())
                    self.assertEqual(audit['parser_contract']['arc_radius_coordinate_rounding_bound_mm'], .0025)
                    self.assertFalse(audit['parser_contract']['physical_tolerance'])


if __name__ == '__main__':
    unittest.main()
