"""Meaningful controls, including a retained positive case this filter misses."""
import tempfile
from pathlib import Path
import unittest

import numpy as np
from frame_mesh_intersections import select, run


class IntersectionControls(unittest.TestCase):
    def triangles(self, z):
        return np.array([[0,0,0],[2,0,0],[0,2,0],[.5,.5,z],[2.5,.5,z],[.5,2.5,z]], float), np.array([[0,1,2],[3,4,5]])

    def test_transverse_intersection_and_disjoint(self):
        v,f=self.triangles(1)
        self.assertEqual(select(v,f)[0].tolist(),[])
        v[3:]=[[.5,.5,-1],[.5,.5,1],[1.5,.5,0]]
        self.assertEqual(select(v,f)[0].tolist(),[0,1])

    def test_coplanar_overlap_is_a_known_missed_positive_not_a_clean_mesh(self):
        v,f=self.triangles(0)
        self.assertEqual(select(v,f)[0].tolist(),[])
        with tempfile.TemporaryDirectory()as td:
            p=Path(td)/'overlap.npz';np.savez_compressed(p,vertices=v,faces=f)
            report=run(p,Path(td)/'diagnostic')
            self.assertIn('NOT selected',' '.join(report['limits']))
            self.assertNotIn('PASS',report['status'])

    def test_shared_edge_is_not_reported_as_transverse_intersection(self):
        v=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1]],float)
        selected,zero=select(v,np.array([[0,1,2],[1,0,3]]))
        self.assertEqual(selected.tolist(),[]);self.assertEqual(zero.tolist(),[])

    def test_degenerate_face_retained_and_source_immutable(self):
        v=np.array([[0,0,0],[1,0,0],[2,0,0]],float);f=np.array([[0,1,2]])
        beforev,beforef=v.copy(),f.copy();_,zero=select(v,f)
        self.assertEqual(zero.tolist(),[0])
        self.assertTrue(np.array_equal(v,beforev));self.assertTrue(np.array_equal(f,beforef))

    def test_malformed_input_rejects(self):
        v,f=self.triangles(1)
        for vv,ff in [(v.astype(complex)+.125j,f),(v.astype(str),f),(v,f.astype(float)+.25),(v,np.array([[0,1,99]])),(v*np.nan,f)]:
            with self.subTest(dtype=str(vv.dtype)),self.assertRaises(ValueError):select(vv,ff)


if __name__=='__main__':unittest.main()
