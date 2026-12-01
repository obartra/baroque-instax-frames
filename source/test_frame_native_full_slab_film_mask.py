"""Analytic set/projection and adverse controls; no collection paths consumed."""
import unittest
import numpy as np
import shapely
from shapely.geometry import box,MultiPoint
from frame_native_full_slab_film_mask import directed_sweep,project_slab
from frame_native_oblique_film_mask import stock_white

class CompletePrismProjectionControls(unittest.TestCase):
    def test_rectangle_axis_sweep_exact(self):
        self.assertTrue(directed_sweep(box(0,0,2,1),[3,0]).equals(box(0,0,5,1)))
    def test_convex_oblique_sweep_matches_eight_vertices(self):
        p=box(0,0,2,1);d=np.array([.25,.5]);c=np.asarray(p.exterior.coords)[:-1]
        expected=MultiPoint(np.concatenate([c,c+d])).convex_hull
        self.assertTrue(directed_sweep(p,d).equals(expected))
    def test_nonconvex_L_keeps_reentrant_bay(self):
        p=box(0,0,1,4).union(box(0,0,4,1))
        expected=box(0,0,3,4).union(box(0,0,6,1))
        result=directed_sweep(p,[2,0]);self.assertTrue(result.equals(expected))
        self.assertFalse(result.covers(box(3.5,2,4,3)))
        self.assertGreater(result.convex_hull.difference(result).area,0)
    def test_hole_sweep_retains_remaining_hole(self):
        p=box(0,0,10,10).difference(box(3,3,7,7))
        expected=box(0,0,12,10).difference(box(5,3,7,7))
        result=directed_sweep(p,[2,0]);self.assertTrue(result.equals(expected))
        self.assertEqual(len(result.interiors),1)
    def test_sweep_can_close_only_the_reachable_hole(self):
        p=box(0,0,10,10).difference(box(3,3,7,7))
        self.assertTrue(directed_sweep(p,[4,0]).equals(box(0,0,14,10)))
    def test_disjoint_components_keep_unreachable_gap(self):
        p=box(0,0,1,1).union(box(0,4,1,5));r=directed_sweep(p,[1,0])
        self.assertTrue(r.equals(box(0,0,2,1).union(box(0,4,2,5))))
        self.assertEqual(len(r.geoms),2)
    def test_zero_sweep_is_identity_with_hole(self):
        p=box(0,0,10,10).difference(box(3,3,7,7));self.assertEqual(directed_sweep(p,[0,0]).wkb,p.wkb)
    def test_negative_sweep_exact(self):
        self.assertTrue(directed_sweep(box(0,0,2,1),[-3,0]).equals(box(-3,0,2,1)))
    def test_below_and_straddling_and_coplanar_slabs_rejected(self):
        u=np.array([1.,0,0]);v=np.array([0,1.,0])
        for bottom,top in [(-2,-1),(-1,1),(0,1)]:
            with self.assertRaises(ValueError):project_slab(box(-2,-2,2,2),bottom,top,u,v,0)
    def test_oblique_prism_includes_between_endcaps(self):
        u=np.array([1.,0,0]);v=np.array([0,.8,.6]);p=box(0,0,1,.25)
        result=project_slab(p,1,3,u,v,0)
        # End projections Y[.6,.8] and[1.8,2.0] are disjoint. The whole
        # slab must retain their intervening continuum without any gap.
        self.assertTrue(result.covers(box(.1,.9,.9,1.7)))
        self.assertEqual(result.geom_type,'Polygon')
    def test_own_height_changes_projection_not_min_group_height(self):
        u=np.array([1.,0,0]);v=np.array([0,.8,.6]);p=box(0,0,1,1)
        tall=project_slab(p,.2,1,u,v,0);short=project_slab(p,.8,1,u,v,0)
        self.assertGreater(tall.difference(short).area,0)
        self.assertTrue(short.difference(tall).is_empty)
    def test_stock_side_stays_white_without_real_slab_coverage(self):
        u=np.array([1.,0,0]);v=np.array([0,.8,.6])
        white,_,_=stock_white([0,0],[10,8],[0,0],[6,4],-1,1,u,v)
        narrow=project_slab(box(-5,-4,5,4),.1,.2,u,v,0)
        self.assertGreater(white.difference(narrow).area,0)
    def test_invalid_sweep_input_rejected(self):
        with self.assertRaises(ValueError):directed_sweep(box(0,0,1,1),[float('nan'),0])

if __name__=='__main__':unittest.main()
