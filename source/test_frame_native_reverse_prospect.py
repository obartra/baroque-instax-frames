import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
from frame_native_reverse_prospect import binding, build


class CompleteParentReversalTests(unittest.TestCase):
    def fixture(self, root, disconnected=False, closed=False):
        points = np.array([[0., 0.], [.5, .2], [1., 0.],
                           [1., 0.], [1.5, .4], [2., 0.], [4., 0.], [5., 0.]])
        if disconnected:
            points[3, 0] += .01
        if closed:
            points[5] = points[0]
        a = {'points': points, 'offset': np.array([0, 3, 6, 8]),
             'z': np.array([.2, .2, .2]), 'width': np.array([.4, .6, .5]),
             'height': np.array([.2, .2, .2]), 'volume': np.array([.2, .3, .4]),
             'role': np.array(['Outer wall', 'Floating vertical shell', 'Sparse infill']),
             'tool': np.array([0, 0, 0]), 'line': np.array([19, 14, 21]), 'stroke': np.array([7, 7, 8])}
        source = root / 'source.npz'
        np.savez_compressed(source, **a)
        config = root / 'config.json'
        config.write_text(json.dumps({'scope': 'ARRAY_ONLY_COMPLETE_OPEN_PARENT_REVERSAL',
                                      'paths': binding(source), 'eligibility_evidence': [],
                                      'reverse_complete_parent_ids': [7]}))
        return a, source, config

    def test_complete_multi_point_commands_reverse_with_attached_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, source, config = self.fixture(root)
            out = root / 'output'
            report = build(config, out)
            with np.load(out / 'ACTUAL-PATHS.npz') as b:
                np.testing.assert_array_equal(b['points'][:6], a['points'][[5, 4, 3, 2, 1, 0]])
                np.testing.assert_array_equal(b['points'][6:], a['points'][6:])
                for key in set(a) - {'points', 'offset'}:
                    np.testing.assert_array_equal(b[key], a[key][[1, 0, 2]])
            self.assertEqual(report['added_or_deleted_extrusion_commands'], 0)
            self.assertEqual(report['reversed_commands'], 2)
            self.assertFalse(list(out.glob('*.gcode')))

    def test_closed_disconnected_and_stale_inputs_refused_before_output(self):
        for variant in ('closed', 'disconnected', 'stale'):
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                a, source, config = self.fixture(root, disconnected=variant == 'disconnected', closed=variant == 'closed')
                if variant == 'stale':
                    source.write_bytes(source.read_bytes() + b'extra')
                out = root / 'output'
                with self.assertRaises(ValueError):
                    build(config, out)
                self.assertFalse(out.exists())


if __name__ == '__main__':
    unittest.main()
