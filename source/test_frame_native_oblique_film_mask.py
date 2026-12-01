"""Small adversarial controls; no collection/native data are consumed."""
import unittest
import numpy as np
from shapely.geometry import box
from frame_native_oblique_film_mask import stock_white,project_plane,cover,camera

class AnalyticPlaneControls(unittest.TestCase):
    def setUp(self):
        self.u=np.array([1.,0,0]);self.v=np.array([0,1.,0])
    def stock(self,u=None,v=None,center=(0,0),t=1):
        return stock_white(center,[10,8],center,[6,4],-1,t,self.u if u is None else u,self.v if v is None else v)
    def test_normal_box_and_image_exact(self):
        white,image,sil=self.stock()
        self.assertTrue(sil.equals(box(-5,-4,5,4)))
        self.assertTrue(image.equals(box(-3,-2,3,2)))
        self.assertTrue(white.equals(box(-5,-4,5,4).difference(box(-3,-2,3,2))))
    def test_oblique_prism_has_real_side_strip(self):
        # eye=(0,-.6,.8), u=X, v=(0,.8,.6). Stock top=0,
        # bottom=-1: full projected Y is[-3.8,3.2], not onlytop[-3.2,3.2].
        v=np.array([0,.8,.6]);white,image,sil=self.stock(v=v)
        self.assertEqual(sil.bounds,(-5.,-3.8000000000000003,5.,3.2))
        top=project_plane(box(-5,-4,5,4),0,self.u,v)
        self.assertGreater(white.difference(top).area,0)
        self.assertTrue(image.equals(project_plane(box(-3,-2,3,2),0,self.u,v)))
    def test_normal_opaque_ring_covers_white(self):
        white,_,_=self.stock();ring=box(-6,-5,6,5).difference(box(-2,-1,2,1))
        self.assertTrue(white.difference(cover([(.1,ring)],0,self.u,self.v)).is_empty)
    def test_oblique_front_plane_can_cover_side(self):
        v=np.array([0,.8,.6]);white,_,_=self.stock(v=v)
        ring=box(-7,-7,7,7).difference(box(-1,-.5,1,.5))
        self.assertTrue(white.difference(cover([(.5,ring)],0,self.u,v)).is_empty)
    def test_below_or_coplanar_plane_rejected(self):
        for z in (-.1,0):
            with self.assertRaises(ValueError): cover([(z,box(-99,-99,99,99))],0,self.u,self.v)
    def test_wrong_stock_pose_detected(self):
        white,_,_=self.stock(center=(2,0));ring=box(-5.1,-4.1,5.1,4.1).difference(box(-2,-1,2,1))
        self.assertFalse(white.difference(cover([(.1,ring)],0,self.u,self.v)).is_empty)
    def test_removed_enclosure_detected(self):
        white,_,_=self.stock();self.assertFalse(white.difference(cover([],0,self.u,self.v)).is_empty)
    def test_layer_gaps_not_interior_filled(self):
        white,_,_=self.stock();ring=box(-6,-5,6,5).difference(box(-2,-1,2,1))
        gap=box(4.5,-9,4.6,9);broken=ring.difference(gap)
        missing=white.difference(cover([(.1,broken),(.2,broken)],0,self.u,self.v))
        self.assertFalse(missing.is_empty)
        self.assertGreater(missing.area,0)
    def test_image_is_reported_occluded_by_bad_solid(self):
        white,image,_=self.stock();opaque=cover([(.1,box(-6,-5,6,5))],0,self.u,self.v)
        self.assertTrue(white.difference(opaque).is_empty)
        self.assertGreater(image.intersection(opaque).area,0)
        self.assertTrue(image.difference(opaque).is_empty)
    def test_positive_eye_z_and_camera_axes(self):
        for elevation in (15,20,35,90):
            eye,u,v=camera(elevation,-90)
            self.assertGreater(eye[2],0);np.testing.assert_allclose(np.cross(u,v),eye)
        with self.assertRaises(ValueError): camera(0,0)
    def test_image_outside_sheet_rejected(self):
        with self.assertRaises(ValueError): stock_white([0,0],[10,8],[4,0],[6,4],-1,1,self.u,self.v)
    def test_disjoint_plane_union_keeps_gap(self):
        white,_,_=self.stock();ink=cover([(.1,box(-6,-5,-.1,5)),(.2,box(.1,-5,6,5))],0,self.u,self.v)
        self.assertFalse(white.difference(ink).is_empty)

if __name__=='__main__':unittest.main()
