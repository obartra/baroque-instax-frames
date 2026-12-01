import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studies/frame-renewal/author-toolkit-r06'))
from continuous3d_medial_ball_body_r01 import bvh
from frame_mesh_front_owner import VerticalFrontIndex, downward_closed_mask


class FrontOwnerControls(unittest.TestCase):
    def test_stacked_curved_proxy_reversed_winding_vertical_and_degenerate(self):
        # Lower plane, tilted upper surface, vertical wall, zero-area face: all retained.
        v = np.array([[0,0,0],[2,0,0],[0,2,0], [0,0,2],[2,0,4],[0,2,3],
                      [0,0,0],[0,0,4],[0,2,2],[1,1,7]], float)
        f = np.array([[0,1,2],[3,5,4],[6,7,8],[9,9,9]])
        index = VerticalFrontIndex(v, f, bvh_factory=bvh)
        self.assertEqual(len(index.triangles), 4)
        hit = index.query_xy([[.5,.5],[2,0],[3,3]])
        np.testing.assert_array_equal(hit['first_face_id'], [1,1,-1])
        np.testing.assert_allclose(hit['first_Z'][:2], [2.75,4])
        self.assertTrue(np.isneginf(hit['first_Z'][2]))
        np.testing.assert_allclose(hit['barycentric'][:2].sum(1), 1)
        probes = index.face_probes([0,1])
        self.assertTrue(np.all(probes['first_Z'][0] > probes['points'][0,:,2]))
        np.testing.assert_allclose(probes['first_Z'][1], probes['points'][1,:,2])

    def test_hole_tie_and_invalid(self):
        v=np.array([[0,0,1],[1,0,1],[0,1,1],[2,0,5],[3,0,5],[3,1,5]],float)
        index=VerticalFrontIndex(v, [[0,1,2],[0,2,1],[3,4,5]], bvh_factory=bvh)
        out=index.query_xy([[.25,.25],[1.5,.5],[2.75,.25]])
        np.testing.assert_array_equal(out['first_face_id'], [0,-1,2])
        with self.assertRaises(ValueError): index.query_xy([[np.nan,0]])
        with self.assertRaises(ValueError): index.face_probes([3])

    def test_whole_column_prefix_keeps_empty_and_straddling_rows(self):
        q=np.zeros((8,3));ids=np.array([0,0,0,0,1,1,1,1]);iz=np.tile(np.arange(4),2)
        proposed=np.array([1,1,1,1,1,1,0,1],bool)
        reserve=np.array([0,1,0,0,0,0,0,0],bool)
        np.testing.assert_array_equal(downward_closed_mask(q,ids,iz,proposed,reserve),[1,0,0,0,1,1,0,1])
        # It prevents guard pockets only. A non-prefix target remains explicit,
        # and caller must reject it rather than silently repair its target.
        self.assertEqual(len(downward_closed_mask(q,ids,iz,proposed,reserve)),8)


if __name__=='__main__': unittest.main()
