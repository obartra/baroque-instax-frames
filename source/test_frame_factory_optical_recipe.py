"""Real screen through factory: exposure is a retained failure, never a cache hit."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
import trimesh as tm
from shapely.geometry import box

from frame_factory import digest, load, run_stage
from frame_factory_optical_recipe import prepare


class OpticalFactory(unittest.TestCase):
    def test_actual_stage_caches_pass_and_retains_exposure_failure(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            back = tm.creation.box([100, 80, 2.4])
            back.apply_translation([0, 0, -2.4])
            bp = root / 'back.npz'
            np.savez_compressed(bp, vertices=back.vertices, faces=back.faces)
            for label, window in [('mask', [56, 40]), ('exposed', [80, 50])]:
                front = tm.creation.extrude_polygon(box(-50, -40, 50, 40).difference(
                    box(-window[0]/2, -window[1]/2, window[0]/2, window[1]/2)),
                    4, engine='earcut')
                fp = root / (label + '.npz')
                np.savez_compressed(fp, vertices=front.vertices, faces=front.faces)
                config = {'design_id': 'control', 'room_mm': [86.3,54.3,1.2],
                    'sheet_xy_mm': [86,54], 'image_xy_mm': [62,46],
                    'sheet_center_xy': [-4,0], 'image_center_xy': [0,0], 'floor_z': -1.2,
                    'thickness_probes_mm': [1.16,.8], 'poses': [[0,0,0]],
                    'epsilon_floor_controls_mm': [.001,.01],
                    'views': [['Front',90,-90]], 'width_px': 120,
                    'front': {'path': fp.name, 'sha256': digest(fp)},
                    'back': {'path': bp.name, 'sha256': digest(bp)}}
                cp = root / (label + '.json'); cp.write_text(json.dumps(config))
                prepared = prepare(cp, root / (label + '-run'), Path(sys.executable))
                recipe = Path(prepared['recipe'])
                self.assertFalse(load(recipe)['print_authorized'])
                if label == 'mask':
                    self.assertEqual(run_stage(recipe, 'film-border-screen')['status'], 'COMPLETE')
                    self.assertEqual(run_stage(recipe, 'film-border-screen')['status'], 'CACHE_HIT')
                    fp.write_bytes(fp.read_bytes() + b'changed')
                    with self.assertRaisesRegex(ValueError, 'Stale'):
                        run_stage(recipe, 'film-border-screen')
                else:
                    with self.assertRaisesRegex(ValueError, 'Stage failed'):
                        run_stage(recipe, 'film-border-screen')
                    report = load(recipe.parent / 'result/REPORT.json')
                    self.assertEqual(report['decision'], 'REVISE_OR_INSUFFICIENT_EVIDENCE')
                    self.assertTrue(report['exposure_controls_detected'])
                    with self.assertRaisesRegex(ValueError, 'Prior stage failed'):
                        run_stage(recipe, 'film-border-screen')
                with self.assertRaisesRegex(ValueError, 'Preserve existing'):
                    prepare(cp, recipe.parent, Path(sys.executable))


if __name__ == '__main__':
    unittest.main()
