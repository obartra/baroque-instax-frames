"""Exercise exact-file binding, failed archive handling and native dependency reuse."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

from frame_factory import digest, load, run_stage
from frame_factory_native_recipe import prepare, prepare_trial


class NativeFactory(unittest.TestCase):
    def test_prepared_engine_keeps_early_start_and_bridge_evidence(self):
        # A later stroke connects the entire course, but cannot anchor an earlier
        # start retroactively. The next Bridge has both endpoints on prior ink.
        code = '''G90
M83
T0
; FEATURE: Outer wall
; Z_HEIGHT: 0.2
; LAYER_HEIGHT: 0.2
; LINE_WIDTH: 0.4
G0 X0 Y0 Z0.2
G1 X10 E1
; Z_HEIGHT: 0.28
; LAYER_HEIGHT: 0.08
G0 X20 Y0 Z0.28
G1 X21 E1
G0 X0 Y0
G1 X20 E1
; FEATURE: Bridge
; Z_HEIGHT: 0.36
G0 X0 Y0 Z0.36
G1 X20 E1
'''
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project = root / 'editable.3mf'
            sliced = root / 'sliced.3mf'
            with zipfile.ZipFile(project, 'w') as z:
                z.writestr('Metadata/project_settings.config', '{"enable_support":"0"}')
            with zipfile.ZipFile(sliced, 'w') as z:
                z.writestr('Metadata/plate_1.gcode', code)
            gcode = root / 'plate_1.gcode'; gcode.write_text(code)
            config = root / 'config.json'
            config.write_text(json.dumps({'design_id': 'prepared-order-control', **{
                key: {'path': p.name, 'sha256': digest(p)} for key, p in
                [('project', project), ('sliced', sliced), ('gcode', gcode)]}}))
            reports = []
            for engine, suffix in [('original', ''), ('prepared', '-PREPARED')]:
                recipe = Path(prepare(config, root / engine, Path(sys.executable), engine)['recipe'])
                run_stage(recipe, 'parse-native')
                self.assertEqual(run_stage(recipe, 'ordered-screen')['status'], 'COMPLETE')
                self.assertEqual(run_stage(recipe, 'ordered-screen')['status'], 'CACHE_HIT')
                d = load(recipe.parent / ('paths/ALL-LAYER-SCREEN' + suffix + '.json'))
                self.assertEqual(d['whole_layer_no_prior_overlap_component_count'], 0)
                self.assertEqual(d['stroke_start_flag_count'], 1)
                self.assertEqual(d['all_stroke_start_flags'][0]['xy'], [20, 0])
                self.assertEqual(len(d['all_bridge_group_checks']), 1)
                self.assertTrue(d['all_bridge_group_checks'][0]['group_start_prior_overlap'])
                self.assertTrue(d['all_bridge_group_checks'][0]['group_end_prior_overlap'])
                reports.append({k: v for k, v in d.items() if k != 'seconds'})
            self.assertEqual(*reports)

    def test_failed_process_cannot_feed_native_screen(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); project = root / 'base.3mf'
            with zipfile.ZipFile(project, 'w') as z:
                z.writestr('Metadata/project_settings.config', json.dumps({
                    'wall_generator': 'arachne', 'different_settings_to_system': ['']}))
                z.writestr('3D/3dmodel.model', b'fixed mesh bytes')
            child = root / 'failed-native'; child.write_text('#!/bin/sh\nexit 9\n')
            child.chmod(0o755)
            config = root / 'process.json'; config.write_text(json.dumps({
                'design_id': 'process-control',
                'base_project': {'path': project.name, 'sha256': digest(project)},
                'slicer': {'path': str(child), 'sha256': digest(child)},
                'overrides': {'wall_generator': 'classic'}}))
            recipe = Path(prepare_trial(config, root / 'run', Path(sys.executable))['recipe'])
            self.assertEqual([x['id'] for x in load(recipe)['stages']],
                             ['native-process', 'parse-native', 'ordered-screen'])
            with self.assertRaisesRegex(ValueError, 'Stage failed'):
                run_stage(recipe, 'native-process')
            with self.assertRaisesRegex(ValueError, 'Dependency incomplete'):
                run_stage(recipe, 'parse-native')
            self.assertFalse((recipe.parent / 'paths/ALL-LAYER-SCREEN.json').exists())
            with self.assertRaisesRegex(ValueError, 'Preserve existing'):
                prepare_trial(config, recipe.parent, Path(sys.executable))

    def test_real_ordered_evidence_and_invalid_archive_remain_distinct(self):
        code = '''G90
M83
T0
; FEATURE: Outer wall
; Z_HEIGHT: 0.2
; LAYER_HEIGHT: 0.2
; LINE_WIDTH: 0.4
G0 X0 Y0 Z0.2
G1 X10 E1
; Z_HEIGHT: 0.28
; LAYER_HEIGHT: 0.08
G0 X20 Y0 Z0.28
G1 X21 E1
'''
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project = root / 'editable.3mf'
            with zipfile.ZipFile(project, 'w') as z:
                z.writestr('Metadata/project_settings.config', '{"enable_support":"0"}')
            gcode = root / 'plate_1.gcode'; gcode.write_text(code)
            for name, embedded in [('exact', code), ('mismatched', 'wrong bytes')]:
                sliced = root / (name + '.3mf')
                with zipfile.ZipFile(sliced, 'w') as z:
                    z.writestr('Metadata/plate_1.gcode', embedded)
                config = root / (name + '.json')
                config.write_text(json.dumps({'design_id': 'native-control', **{
                    key: {'path': p.name, 'sha256': digest(p)} for key, p in
                    [('project', project), ('sliced', sliced), ('gcode', gcode)]}}))
                recipe = Path(prepare(config, root / (name + '-run'), Path(sys.executable))['recipe'])
                self.assertFalse(load(recipe)['print_authorized'])
                if name == 'exact':
                    self.assertEqual(run_stage(recipe, 'parse-native')['status'], 'COMPLETE')
                    self.assertEqual(run_stage(recipe, 'ordered-screen')['status'], 'COMPLETE')
                    self.assertEqual(run_stage(recipe, 'ordered-screen')['status'], 'CACHE_HIT')
                    d = load(recipe.parent / 'paths/ALL-LAYER-SCREEN.json')
                    self.assertEqual(d['whole_layer_no_prior_overlap_component_count'], 1)
                    self.assertEqual(d['all_stroke_start_flags'][0]['xy'], [20, 0])
                    # Downstream cache must recheck the original native input too.
                    project.write_bytes(project.read_bytes() + b'changed')
                    with self.assertRaisesRegex(ValueError, 'Stale'):
                        run_stage(recipe, 'ordered-screen')
                else:
                    with self.assertRaisesRegex(ValueError, 'Stage failed'):
                        run_stage(recipe, 'parse-native')
                    with self.assertRaisesRegex(ValueError, 'Dependency incomplete'):
                        run_stage(recipe, 'ordered-screen')
                with self.assertRaisesRegex(ValueError, 'Preserve existing'):
                    prepare(config, recipe.parent, Path(sys.executable))


if __name__ == '__main__':
    unittest.main()
