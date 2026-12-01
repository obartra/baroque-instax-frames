from pathlib import Path
import json
import tempfile
import unittest
import numpy as np
from test_frame_native_reverse_prospect import CompleteParentReversalTests
from frame_native_reverse_prospect_r02 import build, binding


class ExplicitLineageSchemaTests(unittest.TestCase):
    def test_declared_extra_metadata_survives_reverse_and_inverse(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, source, config = CompleteParentReversalTests().fixture(root)
            a['baseline_input_index'] = np.array([9, 8, -1])
            a['added_command'] = np.array([False, False, True])
            np.savez_compressed(source, **a)
            c = json.loads(config.read_text())
            c['paths'] = binding(source)
            c['expected_array_fields'] = sorted(a)
            config.write_text(json.dumps(c))
            out = root / 'output'
            build(config, out)
            with np.load(out / 'ACTUAL-PATHS.npz') as b:
                self.assertEqual(set(b.files), set(a))
                np.testing.assert_array_equal(b['baseline_input_index'], [8, 9, -1])
                np.testing.assert_array_equal(b['added_command'], [False, False, True])

    def test_undeclared_extra_field_is_not_silently_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, source, config = CompleteParentReversalTests().fixture(root)
            a['unexpected'] = np.zeros(3)
            np.savez_compressed(source, **a)
            c = json.loads(config.read_text())
            c['paths'] = binding(source)
            config.write_text(json.dumps(c))
            with self.assertRaises(ValueError):
                build(config, root / 'output')
            self.assertFalse((root / 'output').exists())


if __name__ == '__main__':
    unittest.main()
