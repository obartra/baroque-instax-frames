import unittest
import numpy as np
from frame_local_rooted_ramp import make_ramp
from frame_local_tapered_rooted_ramp import make_tapered_ramp


class TaperControls(unittest.TestCase):
    def parameters(self):
        return dict(root_xy=[-58,-24.2],target_xy=[-61.3,-24.2],bed_z_mm=0,
                    target_top_z_mm=7.6,thickness_mm=1,width_mm=1.2,
                    angle_above_bed_deg=30,minimum_bed_run_mm=0,attachment_mode='EXISTING_ROOT')
    def test_constant_limit_matches_original_geometry_and_volume(self):
        k=self.parameters();a,_=make_ramp(**k);b,r=make_tapered_ramp(**k,target_thickness_mm=1,target_width_mm=1.2)
        rows=lambda v:v[np.lexsort(v.T[::-1])]
        np.testing.assert_allclose(rows(a.vertices),rows(b.vertices),rtol=0,atol=0)
        self.assertAlmostEqual(a.volume,b.volume,places=12)
        self.assertAlmostEqual(r['volume_mm3'],r['analytic_volume_mm3'],places=12)
    def test_taper_has_embeddable_full_cap_and_steeper_lower_face(self):
        m,r=make_tapered_ramp(**self.parameters(),target_thickness_mm=.08,target_width_mm=.6)
        self.assertTrue(m.is_watertight and m.is_winding_consistent)
        self.assertAlmostEqual(m.volume,r['analytic_volume_mm3'],places=11)
        self.assertEqual(r['bed_contact_area_mm2'],0)
        self.assertGreater(r['lower_ramp_angle_above_bed_deg'],30)
        cap=np.array(r['terminal_rectangle_vertices'])
        self.assertTrue(np.all(cap[:,0]==-61.3))
        self.assertAlmostEqual(np.ptp(cap[:,1]),.6,places=12)
        self.assertAlmostEqual(np.ptp(cap[:,2]),.08,places=12)
    def test_bed_web_reports_actual_trapezoidal_contact(self):
        k=self.parameters();k.update(root_xy=[0,0],target_xy=[12,0],target_top_z_mm=4,
                                    thickness_mm=.8,width_mm=2,minimum_bed_run_mm=.4,attachment_mode='BED_WEB')
        m,r=make_tapered_ramp(**k,target_thickness_mm=.2,target_width_mm=1)
        self.assertAlmostEqual(m.volume,r['analytic_volume_mm3'],places=11)
        self.assertGreater(r['bed_contact_area_mm2'],0)
    def test_growing_degenerate_or_nonreal_caps_refused(self):
        for t,w in [(2,.6),(.08,2),(0,.6),(.08,0),(True,.6),(.08,'0.6'),(1e-308,.6),(.08,1e-308)]:
            with self.subTest(t=t,w=w):
                with self.assertRaises(ValueError):make_tapered_ramp(**self.parameters(),target_thickness_mm=t,target_width_mm=w)

    def test_small_but_representable_cap_does_not_cancel_to_zero(self):
        k=self.parameters();k.update(root_xy=[0,0],target_xy=[12,0],target_top_z_mm=4,
                                    thickness_mm=.8,width_mm=2,minimum_bed_run_mm=.4,attachment_mode='BED_WEB')
        m,r=make_tapered_ramp(**k,target_thickness_mm=.2,target_width_mm=1e-16)
        cap=m.vertices[m.vertices[:,0]==12]
        self.assertEqual(np.ptp(cap[:,1]),1e-16)
        cross=np.cross(m.triangles[:,1]-m.triangles[:,0],m.triangles[:,2]-m.triangles[:,0])
        self.assertTrue(np.all(np.hypot.reduce(cross,axis=1)>0))


if __name__=='__main__':unittest.main()
