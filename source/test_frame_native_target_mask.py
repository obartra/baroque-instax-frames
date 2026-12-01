"""Adverse controls for conservative target subset selection, no frame data."""
import unittest
import numpy as np
from shapely.geometry import box
from frame_native_target_mask import proof_box
from frame_native_xy_first_slab_projection import project_slab_xy_first

class TargetSubsetControls(unittest.TestCase):
    def axes(self):return np.array([1.,0,0]),np.array([0,.5,.5])
    def test_inverse_target_box_exact_binary_fixture(self):
        u,v=self.axes();self.assertTrue(proof_box(box(0,0,2,2),1,3,u,v).equals(box(0,-3,2,3)))
    def test_subset_projection_never_adds_nominal_occluder(self):
        u,v=self.axes();p=box(-5,-5,5,5).difference(box(-2,-2,2,2))
        subset=p.intersection(box(-5,-5,0,5));a=project_slab_xy_first(subset,1,3,u,v,0);full=project_slab_xy_first(p,1,3,u,v,0)
        self.assertTrue(a.difference(full).is_empty)
        self.assertGreater(full.difference(a).area,0)
    def test_clipping_cannot_turn_missing_white_into_success(self):
        u=np.array([1.,0,0]);v=np.array([0,1.,0]);white=box(-5,-4,5,4).difference(box(-3,-2,3,2));p=box(-6,-5,6,5)
        partial=p.intersection(box(-6,-5,0,5));occ=project_slab_xy_first(partial,1,2,u,v,0)
        self.assertFalse(white.difference(occ).is_empty)
    def test_remaining_hole_not_opaque_from_target_intersection(self):
        u=np.array([1.,0,0]);v=np.array([0,1.,0]);p=box(-5,-5,5,5).difference(box(-1,-1,1,1));target=box(-2,-2,2,2)
        occ=project_slab_xy_first(p.intersection(proof_box(target,1,2,u,v)),1,2,u,v,0).intersection(target)
        self.assertTrue(target.difference(occ).equals(box(-1,-1,1,1)))
    def test_omitting_all_material_is_incomplete(self):
        white=box(0,0,10,10);omitted=box(0,0,0,0)
        self.assertFalse(white.difference(omitted).is_empty)

if __name__=='__main__':unittest.main()
