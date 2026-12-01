"""Geometry/depth controls for the side-plane HEIGHT premise, not print tests."""
import unittest

import numpy as np
import shapely
from shapely.geometry import Polygon, box
from frame_native_oblique_film_mask import camera, project_plane
from frame_native_forward_face_positive_slab_v1 import project_forward_face_slab


class ForwardSlabControls(unittest.TestCase):
    def test_both_axes_all_camera_signs_and_z_endpoints(self):
        for azimuth in (-145, -35, 35, 145):
            eye, u, v = camera(25, azimuth)
            for axis in (0, 1):
                sign = np.sign(eye[axis])
                center = np.zeros(2); center[axis] = sign * 3
                ink = box(*(center-0.4), *(center+0.4))
                r = project_forward_face_slab(ink, -3.5, -3.3, axis, 0., eye, u, v)
                self.assertEqual(r['disposition'], 'VALID_ACTUAL_HEIGHT_FORWARD_FACE_PRISM')
                self.assertGreater(r['minimum_actual_depth_margin_mm'], 0)
                # Test each actual corner/ray independently of the closed-form
                # simplification used by the producer.
                for xy in shapely.get_coordinates(r['selected']):
                    for z in (-3.5, -3.4, -3.3):
                        p = np.r_[xy, z]; U, V = p@u, p@v
                        depth_at_face = (0-u[axis]*U-v[axis]*V)/eye[axis]
                        self.assertGreater(p@eye-depth_at_face, 0)
                        self.assertLess(r['projected'].distance(shapely.Point(U, V)), 2e-14)

    def test_full_height_adds_material_beyond_mid(self):
        eye,u,v=camera(30, 0)
        ink=box(2,-1,4,1)
        r=project_forward_face_slab(ink,-3,-1,0,1,eye,u,v)
        mid=project_plane(r['selected'],-2,u,v)
        self.assertGreater(r['projected'].area, mid.area)
        self.assertGreater(r['projected'].difference(mid).area, 0)

    def test_behind_stock_never_contributes(self):
        eye,u,v=camera(30,35)
        r=project_forward_face_slab(box(-4,-4,-2,-2),-3,-2,0,0,eye,u,v)
        self.assertEqual(r['disposition'],'EMPTY_FORWARD_FACE_NATIVE_SUBSET')
        self.assertIsNone(r['projected'])

    def test_ineligible_camera_and_height_rejected(self):
        eye,u,v=camera(90,0)
        for bottom,top in [(0,0),(1,0),(float('nan'),1)]:
            with self.assertRaises(ValueError):
                project_forward_face_slab(box(0,0,1,1),bottom,top,0,0,eye,u,v)
        eye,u,v=camera(30,35)
        with self.assertRaises(ValueError):
            project_forward_face_slab(box(0,0,1,1),0,1,0,0,eye,u*2,v)
        with self.assertRaises(ValueError):
            project_forward_face_slab(box(0,0,1,1),0,1,2,0,eye,u,v)

    def test_original_hole_is_not_globally_filled(self):
        eye,u,v=camera(80,35)
        ink=Polygon([(2,2),(8,2),(8,8),(2,8)], [[(4,4),(6,4),(6,6),(4,6)]])
        r=project_forward_face_slab(ink,0,.08,0,0,eye,u,v)
        center=np.array([5,5,.04]);uv=shapely.Point(center@u,center@v)
        self.assertFalse(r['projected'].covers(uv))
        self.assertTrue(ink.symmetric_difference(r['selected']).is_empty)


if __name__=='__main__':unittest.main()
