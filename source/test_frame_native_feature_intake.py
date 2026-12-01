"""Changed-source gate controls; synthetic data do not establish printability."""
from pathlib import Path
import json, tempfile, unittest
import numpy as np
from test_frame_native_source_readback import ReadbackTests
from frame_native_source_readback import readback, bind
from frame_native_feature_intake import binding, local_starts


class FeatureBindingTests(unittest.TestCase):
    def fixture(self, root):
        rc, r = ReadbackTests().fixture(root)
        report = root/'readback.json'; readback(rc, report)
        dummy = root/'paths.npz'; np.savez(dummy, example=np.array([1]))
        evidence = root/'reference-evidence.json'; evidence.write_text('{}')
        # A separate fixed reference is expressly allowed, not rebound to new source.
        reference = root/'old-source.npz'; np.savez(reference, vertices=np.zeros((3, 3)), faces=np.array([[0, 1, 2]]))
        k = {n: r[n] for n in ('editable', 'sliced', 'gcode', 'parse_audit')}
        k.update(source_readback=bind(report), candidate_paths=bind(dummy), baseline_paths=bind(dummy),
                 source_mesh=r['parts'][1]['source_mesh'], reference_source_mesh=bind(reference),
                 candidate_material_part='black', native_xy_translation_mm=[128, 128],
                 targets=[{'evidence': bind(evidence)}])
        config=root/'features.json'; config.write_text(json.dumps(k))
        return config, k, rc, r

    def test_separate_frozen_reference_and_exact_changed_source_binding(self):
        with tempfile.TemporaryDirectory() as td:
            config,k,_,_=self.fixture(Path(td)); _,inputs,_=binding(config)
            self.assertNotEqual(inputs['source_mesh'], inputs['reference_source_mesh'])

    def test_wrong_candidate_source_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            config,k,_,_=self.fixture(Path(td)); k['source_mesh']=k['reference_source_mesh'];config.write_text(json.dumps(k))
            with self.assertRaisesRegex(ValueError,'candidate material source'):binding(config)

    def test_changed_actual_payload_or_pose_rejected(self):
        for what in ('payload','pose'):
            with tempfile.TemporaryDirectory() as td:
                config,k,_,_=self.fixture(Path(td))
                if what=='payload':
                    p=Path(td)/'other.gcode';p.write_text('different');k['gcode']=bind(p)
                else:k['native_xy_translation_mm']=[127,128]
                config.write_text(json.dumps(k))
                with self.assertRaises(ValueError):binding(config)

    def test_local_start_excludes_future_anchors(self):
        # Current free first path crosses only a future current-layer path.
        a={'points':np.array([[0.,0.],[1.,0.],[3.,0.],[4.,0.],[0.,0.],[4.,0.]]),
           'offset':np.array([0,2,4,6]),'line':np.array([1,2,3]),'z':np.array([.2,.28,.28]),
           'width':np.array([.4,.4,.4]),'stroke':np.array([1,2,3]),'role':np.array(['Outer wall']*3)}
        r=local_starts(a,.28)
        self.assertEqual([p['stroke'] for p in r['strict_start_flags']],[2])
        self.assertFalse(r['all_parent_starts'][0]['strictly_earlier_contact'])


if __name__=='__main__': unittest.main()
