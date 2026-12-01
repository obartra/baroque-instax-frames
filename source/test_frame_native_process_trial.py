"""Process experiments must preserve geometry and retain native child failures."""
import json
from pathlib import Path
import tempfile
import unittest
import warnings
from zipfile import ZipFile

from frame_native_process_trial import digest, run


class ProcessTrial(unittest.TestCase):
    def test_duplicate_model_members_fail_before_child_or_output(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); base = root/'duplicate.3mf'
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', UserWarning)
                with ZipFile(base, 'w') as z:
                    z.writestr('Metadata/project_settings.config', json.dumps(
                        {'wall_generator':'classic', 'detect_thin_wall':'0'}))
                    z.writestr('3D/3dmodel.model', 'first model')
                    z.writestr('3D/3dmodel.model', 'second model')
            child = root/'child'; marker = root/'child-ran'
            child.write_text('#!/bin/sh\ntouch "'+str(marker)+'"\nexit 0\n')
            child.chmod(0o755)
            cp = root/'config.json'; cp.write_text(json.dumps({
                'base_project':{'path':str(base),'sha256':digest(base)},
                'slicer':{'path':str(child),'sha256':digest(child)},
                'overrides':{'detect_thin_wall':'1'}}))
            with self.assertRaisesRegex(ValueError, 'Duplicate archive'):
                run(cp, root/'trial')
            self.assertFalse(marker.exists())
            self.assertFalse((root/'trial').exists())

    def test_thin_wall_retains_all_geometry_material_and_heat_resources(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            base = root / 'classic.3mf'
            settings = {'wall_generator': 'classic', 'detect_thin_wall': '0',
                        'sparse_infill_density': '15%',
                        'nozzle_temperature': ['220', '220'],
                        'textured_plate_temp': ['55', '55'],
                        'enable_support': '0', 'enable_prime_tower': '0',
                        'different_settings_to_system': ['wall_generator']}
            preserved = {'3D/3dmodel.model': b'root mesh and pose',
                         '3D/Objects/object_1.model': b'full exact gray/black meshes',
                         'Metadata/model_settings.config': b'unchanged color assignments',
                         'Metadata/custom_gcode_per_layer.xml': b'one color change'}
            with ZipFile(base, 'w') as z:
                z.writestr('Metadata/project_settings.config', json.dumps(settings))
                for name, data in preserved.items():
                    z.writestr(name, data)
            child = root / 'failed-slicer'
            child.write_text('#!/bin/sh\nexit 7\n'); child.chmod(0o755)
            cp = root / 'config.json'
            config = {'base_project': {'path': str(base), 'sha256': digest(base)},
                      'slicer': {'path': str(child), 'sha256': digest(child)},
                      'overrides': {'detect_thin_wall': '1'}}
            cp.write_text(json.dumps(config))
            with self.assertRaisesRegex(ValueError, 'Native child failed: 7'):
                run(cp, root / 'thin-trial')
            report = json.loads((root / 'thin-trial/PROCESS-TRIAL.json').read_text())
            self.assertEqual(report['setting_delta'], {'detect_thin_wall': ['0', '1']})
            with ZipFile(root / 'thin-trial/Process-Trial-Editable-UNAPPROVED.3mf') as z:
                for name, data in preserved.items():
                    self.assertEqual(z.read(name), data)
                actual = json.loads(z.read('Metadata/project_settings.config'))
                for key in settings.keys() - {'detect_thin_wall', 'different_settings_to_system'}:
                    self.assertEqual(actual[key], settings[key])
                self.assertEqual(actual['different_settings_to_system'],
                                 ['detect_thin_wall;wall_generator'])
            # Even a combined request cannot smuggle a thermal change through
            # the newly allowed thin-wall key.
            config['overrides']['nozzle_temperature'] = '300'
            cp.write_text(json.dumps(config))
            with self.assertRaisesRegex(ValueError, 'Only explicit wall-process'):
                run(cp, root / 'forbidden-heat')
            self.assertFalse((root / 'forbidden-heat').exists())

    def test_unchanged_resources_explicit_delta_and_failed_child(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            base = root / 'editable.3mf'
            settings = {'wall_transition_length': '100%', 'min_bead_width': '75%',
                        'nozzle_temperature': ['220', '220'], 'enable_support': '0',
                        'different_settings_to_system': ['min_bead_width']}
            with ZipFile(base, 'w') as z:
                z.writestr('Metadata/project_settings.config', json.dumps(settings))
                z.writestr('3D/3dmodel.model', b'exact source mesh bytes')
                z.writestr('Metadata/model_settings.config', b'exact part assignments')
                z.writestr('Metadata/plate_1.gcode', b'stale toolpath')
            child = root / 'failed-slicer'
            child.write_text('#!/bin/sh\nexit 7\n'); child.chmod(0o755)
            cp = root / 'config.json'
            config = {'base_project': {'path': str(base), 'sha256': digest(base)},
                      'slicer': {'path': str(child), 'sha256': digest(child)},
                      'overrides': {'wall_transition_length': '25%'}}
            cp.write_text(json.dumps(config))
            output = root / 'trial'
            with self.assertRaisesRegex(ValueError, 'Native child failed: 7'):
                run(cp, output)
            report = json.loads((output / 'PROCESS-TRIAL.json').read_text())
            self.assertEqual(report['exit_code'], 7)
            self.assertEqual(report['setting_delta'], {'wall_transition_length': ['100%', '25%']})
            self.assertFalse(report['print_authorized'])
            with ZipFile(output / 'Process-Trial-Editable-UNAPPROVED.3mf') as z:
                self.assertEqual(z.read('3D/3dmodel.model'), b'exact source mesh bytes')
                self.assertEqual(z.read('Metadata/model_settings.config'), b'exact part assignments')
                self.assertNotIn('Metadata/plate_1.gcode', z.namelist())
                actual = json.loads(z.read('Metadata/project_settings.config'))
                self.assertEqual(actual['nozzle_temperature'], ['220', '220'])
                self.assertEqual(actual['enable_support'], '0')
            with self.assertRaisesRegex(ValueError, 'Preserve existing'):
                run(cp, output)
            config['overrides'] = {'nozzle_temperature': '300'}
            cp.write_text(json.dumps(config))
            with self.assertRaisesRegex(ValueError, 'Only explicit wall-process'):
                run(cp, root / 'disallowed')
            self.assertFalse((root / 'disallowed').exists())


if __name__ == '__main__':
    unittest.main()
