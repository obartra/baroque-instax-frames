"""Fixed targets distinguish restored middle layers from deleted top features."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from frame_factory import digest
from frame_native_compare import compare


class NativeComparison(unittest.TestCase):
    def test_restored_underlay_and_disappearing_cap_are_both_recorded(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            def paths(name, z, xy):
                p = root / name
                np.savez(p, points=np.array(xy, dtype=float), offset=np.arange(len(z)+1)*2,
                         z=np.array(z), width=np.full(len(z), .4),
                         line=np.arange(len(z))+10, role=np.array(['Outer wall']*len(z)))
                return {'path': str(p), 'sha256': digest(p)}
            baseline = paths('base.npz', [.28, .36], [[0,0],[1,0],[10,0],[11,0]])
            trial = paths('trial.npz', [.20,.28], [[0,0],[1,0],[0,0],[1,0]])
            k = {'baseline': baseline, 'candidate': trial, 'layer_offsets_mm': [-.08,0],
                 'targets': [{'id': 'restored', 'z': .28, 'baseline_parent_lines': [10,10]},
                             {'id': 'deleted', 'z': .36, 'baseline_parent_lines': [11,11]}]}
            config = root / 'config.json'; config.write_text(json.dumps(k))
            output = root / 'comparison.json'; report = compare(config, output)
            self.assertEqual(report['status'], 'DIAGNOSTIC_ONLY_NO_APPROVAL')
            a, b = report['cases']
            self.assertGreater(a['candidate_layers'][0]['target_overlap_mm2'], .4)
            self.assertTrue(all(row['target_overlap_mm2'] == 0 for row in b['candidate_layers']))
            self.assertNotIn('PASS', json.dumps(report))
            with self.assertRaisesRegex(ValueError, 'Preserve existing'):
                compare(config, output)
            k['targets'][0]['baseline_parent_lines'] = [99,99]
            config.write_text(json.dumps(k))
            with self.assertRaisesRegex(ValueError, 'no actual baseline'):
                compare(config, root / 'invalid.json')
            self.assertFalse((root / 'invalid.json').exists())


if __name__ == '__main__':
    unittest.main()
