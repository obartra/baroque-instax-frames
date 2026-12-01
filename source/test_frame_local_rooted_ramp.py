"""Analytic geometry/guard controls, not manufacturing or appearance approval."""
import math
import unittest
import numpy as np
from frame_local_rooted_ramp import make_ramp


class RampControls(unittest.TestCase):
    def parameters(self):
        return dict(root_xy=[0,0], target_xy=[12,0], bed_z_mm=0,
                    target_top_z_mm=4, thickness_mm=.8, width_mm=2,
                    angle_above_bed_deg=30, minimum_bed_run_mm=.4,
                    attachment_mode='BED_WEB')

    def test_rigid_covariance_and_positive_closed_volume(self):
        k=self.parameters(); a, ra=make_ramp(**k)
        q=.73; rotation=np.array([[math.cos(q),-math.sin(q)],[math.sin(q),math.cos(q)]])
        shift=np.array([17.4,-22.8]); k['root_xy']=shift.tolist()
        k['target_xy']=(np.array([12,0])@rotation.T+shift).tolist()
        b, rb=make_ramp(**k)
        np.testing.assert_allclose(b.vertices[:,:2],a.vertices[:,:2]@rotation.T+shift,atol=2e-14,rtol=0)
        np.testing.assert_array_equal(b.faces,a.faces)
        self.assertTrue(a.is_watertight and b.is_watertight)
        self.assertAlmostEqual(ra['volume_mm3'],12*.8*2,places=12)
        self.assertAlmostEqual(rb['volume_mm3'],ra['volume_mm3'],places=11)
        self.assertGreater(ra['bed_contact_area_mm2'],0)

    def test_unreachable_root_fails_without_flattening_angle(self):
        k=self.parameters(); k['target_xy']=[2,0]
        with self.assertRaisesRegex(ValueError,'required bed run'): make_ramp(**k)

    def test_short_ramp_requires_explicit_existing_root_without_bed_claim(self):
        k=self.parameters();k.update(root_xy=[-58,-24.2],target_xy=[-61.3,-24.2],
                    target_top_z_mm=5,thickness_mm=1,width_mm=1.2,
                    minimum_bed_run_mm=0,attachment_mode='EXISTING_ROOT')
        m,r=make_ramp(**k)
        self.assertTrue(m.is_watertight and m.volume>0)
        self.assertEqual(r['bed_contact_area_mm2'],0)
        self.assertGreater(r['root_bottom_mm'],2)
        self.assertEqual(r['root_target_weld_and_exclusion_checks'],'REQUIRED_ON_COMPLETE_ASSEMBLY')

    def test_top_bed_and_parameter_failures(self):
        for change in [dict(angle_above_bed_deg=0),dict(width_mm=-1),
                       dict(target_top_z_mm=.7),dict(root_xy=[float('nan'),0]),
                       dict(minimum_bed_run_mm=0)]:
            with self.subTest(change=change):
                with self.assertRaises(ValueError):make_ramp(**{**self.parameters(),**change})

    def test_finite_but_impossible_inputs_fail_before_native_geometry(self):
        for change in [dict(width_mm=1e308),dict(thickness_mm=1e308),
                       dict(target_xy=[1e308,1e308]),dict(target_top_z_mm=1e308),
                       dict(root_xy=[1e308,0],target_xy=[-1e308,0]),
                       dict(root_xy=[1e308,0],target_xy=[1e308,12])]:
            with self.subTest(change=change):
                with self.assertRaises(ValueError):make_ramp(**{**self.parameters(),**change})

    def test_unrepresentable_kink_and_underflow_angle_fail_explicitly(self):
        k=self.parameters();k.update(target_xy=[100,0],angle_above_bed_deg=np.nextafter(90.,0.))
        with self.assertRaisesRegex(ValueError,'not representable'):make_ramp(**k)
        k=self.parameters();k['angle_above_bed_deg']=np.nextafter(0.,1.)
        with self.assertRaisesRegex(ValueError,'not representable'):make_ramp(**k)

    def test_boolean_and_string_schema_inputs_are_rejected(self):
        for change in [dict(width_mm=True),dict(thickness_mm=np.bool_(True)),
                       dict(root_xy=[True,False]),dict(target_xy=['12','0']),
                       dict(root_xy=[False,0]),dict(target_xy=[12,False]),
                       dict(angle_above_bed_deg='30')]:
            with self.subTest(change=change):
                with self.assertRaises(ValueError):make_ramp(**{**self.parameters(),**change})


if __name__=='__main__':unittest.main()
