"""Independent analytic set identities for the XY-first operation order."""
import unittest
import numpy as np
from shapely.geometry import box,MultiPoint
from frame_native_xy_first_slab_projection import project_slab_xy_first,xy_sweep_parameters
from frame_native_full_slab_film_mask import project_slab

class XYFirstControls(unittest.TestCase):
    def axes(self):return np.array([1.,0,0]),np.array([0,.5,.5])
    def check_both(self,p):
        u,v=self.axes();new=project_slab_xy_first(p,1,3,u,v,0);old=project_slab(p,1,3,u,v,0)
        # Exact topological equality is intentionally not assumed for arbitrary
        # floating Boolean order. These rational fixtures have a whole expected
        # geometry with an independently analytic directed Y sweep.
        self.assertTrue(new.is_valid);self.assertTrue(old.is_valid)
        return new,old
    def test_convex_rectangle_analytic(self):
        p=box(0,0,2,1);new,old=self.check_both(p)
        self.assertTrue(new.equals(box(0,.5,2,2)))
    def test_normal_zero_translation_keeps_hole(self):
        p=box(0,0,10,10).difference(box(3,3,7,7));u=np.array([1.,0,0]);v=np.array([0,1.,0])
        self.assertTrue(project_slab_xy_first(p,1,3,u,v,0).equals(p))
    def test_nonconvex_bay_preserved(self):
        p=box(0,0,1,4).union(box(0,0,4,1));new,_=self.check_both(p)
        expected=box(0,.5,1,3.5).union(box(0,.5,4,2))
        self.assertTrue(new.equals(expected))
        self.assertGreater(new.convex_hull.difference(new).area,0)
    def test_hole_preserved_by_sweep(self):
        p=box(0,0,10,10).difference(box(3,3,7,7));new,_=self.check_both(p)
        expected=box(0,.5,10,6.5).difference(box(3,3,7,4))
        self.assertTrue(new.equals(expected));self.assertEqual(len(new.interiors),1)
    def test_disconnected_components_not_hulled(self):
        p=box(0,0,1,1).union(box(4,0,5,1));new,_=self.check_both(p)
        self.assertEqual(len(new.geoms),2)
    def test_height_and_depth_reject(self):
        u,v=self.axes()
        for bottom,top in [(0,1),(-1,1),(2,1)]:
            with self.assertRaises(ValueError):project_slab_xy_first(box(0,0,1,1),bottom,top,u,v,0)
    def test_inverse_translation_exact_rational_axes(self):
        u,v=self.axes();delta,n=xy_sweep_parameters(1,3,u,v,0)
        np.testing.assert_array_equal(delta,[0,2.])
        self.assertEqual(n['determinant'],.5)

if __name__=='__main__':unittest.main()
