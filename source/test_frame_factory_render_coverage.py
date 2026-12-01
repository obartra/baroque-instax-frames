"""Adverse binding/camera metadata controls; no geometry/render execution."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from frame_factory_pair_evidence import binding
from frame_factory_render_coverage import prepare


class BindingControls(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        self.root = Path(__file__).resolve().parents[1]
        self.actual = self.root / 'quality/pair-evidence-actual-execution-2026-11-28'
        # Exercise real saved record contracts using copies of small metadata;
        # the immutable meshes/images and original construction records stay put.
        if not (self.actual / 'COVERAGE-BIND-INPUT.json').is_file():
            self.skipTest('Saved actual pair exercise is not available')
        self.config = json.loads((self.actual / 'COVERAGE-BIND-INPUT.json').read_text())
        self.prep = json.loads(Path(self.config['preparation']['path']).read_text())
        self.raw = json.loads(Path(self.config['rendered_manifest']['path']).read_text())

    def write(self, name, obj):
        p = self.d / name
        p.write_text(json.dumps(obj, indent=2) + '\n')
        return p

    def execute(self):
        self.config['preparation'] = binding(self.write('PREPARATION.json', self.prep))
        self.config['rendered_manifest'] = binding(self.write('RENDERED.json', self.raw))
        return prepare(self.write('CONFIG.json', self.config), self.d / 'result')

    def test_saved_actual_pair_records_pass(self):
        self.assertEqual(self.execute()['coverage_status'], 'PASS')

    def test_stale_image_is_rejected(self):
        self.raw['views'][0]['image']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'Stale binding'):
            self.execute()

    def test_replaced_back_cannot_reuse_current_inventory(self):
        self.raw['literal_subject_compositions'][0]['parts'][1] = copy.deepcopy(
            self.raw['literal_subject_compositions'][0]['parts'][0])
        with self.assertRaisesRegex(ValueError, 'Each panel'):
            self.execute()

    def test_split_front_back_panels_are_rejected(self):
        c = copy.deepcopy(self.raw['literal_subject_compositions'][0])
        self.raw['literal_subject_compositions'] = [
            {**c, 'parts': [c['parts'][0]]}, {**c, 'parts': [c['parts'][1]]}]
        with self.assertRaisesRegex(ValueError, 'compositions'):
            self.execute()

    def test_camera_rename_cannot_change_recorded_direction(self):
        self.raw['views'][1]['elevation'] = 90
        with self.assertRaisesRegex(ValueError, 'camera declarations differ'):
            self.execute()

    def test_observed_back_translation_cannot_be_normalized_to_identity(self):
        self.raw['literal_subject_compositions'][0]['parts'][1]['transform'] = 'translation Z=-0.04; nonidentity'
        with self.assertRaisesRegex(ValueError, 'identity/no-edits pose'):
            self.execute()

    def test_nonliteral_source_arrays_cannot_reuse_mesh_identity(self):
        self.raw['literal_subject_compositions'][0]['parts'][1]['source_arrays_exact'] = False
        with self.assertRaisesRegex(ValueError, 'exact arrays'):
            self.execute()


if __name__ == '__main__':
    unittest.main()
