"""Adverse nonvacuity controls; no frame data or mask run."""
import unittest
from shapely.geometry import box,GeometryCollection,LineString
from frame_native_target_mask import validate_nominal_contract,require_nominal_target

class NonVacuousNominalControls(unittest.TestCase):
    def config(self):return {'nominal_thickness_mm':1.16,'thickness_probes_mm':[1.16,.8,.0001],'poses':[[0,0,0]]*10,'views':[['Front',90,-90]]*10,'expected_nominal_case_count':100}
    def test_valid_current_count(self):self.assertEqual(validate_nominal_contract(self.config()),100)
    def test_nearby_but_absent_nominal_rejected(self):
        k=self.config();k['nominal_thickness_mm']=1.16000000000001
        with self.assertRaises(ValueError):validate_nominal_contract(k)
    def test_nan_nominal_and_probe_rejected(self):
        for field in ('nominal_thickness_mm','thickness_probes_mm'):
            k=self.config();k[field]=float('nan') if field=='nominal_thickness_mm' else [1.16,float('nan')]
            with self.assertRaises(ValueError):validate_nominal_contract(k)
    def test_duplicate_nominal_or_stress_probe_rejected(self):
        for probes in ([1.16,1.16,.8],[1.16,.8,.8]):
            k=self.config();k['thickness_probes_mm']=probes
            with self.assertRaises(ValueError):validate_nominal_contract(k)
    def test_empty_pose_and_view_rejected(self):
        for field in ('poses','views'):
            k=self.config();k[field]=[]
            with self.assertRaises(ValueError):validate_nominal_contract(k)
    def test_wrong_or_zero_expected_count_rejected(self):
        for value in (0,99,True,100.):
            k=self.config();k['expected_nominal_case_count']=value
            with self.assertRaises(ValueError):validate_nominal_contract(k)
    def test_empty_or_missing_white_case_rejected(self):
        for whites,expected in (([],1),([GeometryCollection()],1),([box(0,0,1,1),GeometryCollection()],2),([box(0,0,1,1)],2)):
            with self.assertRaises(ValueError):require_nominal_target(whites,expected)
    def test_zero_area_white_is_not_a_target(self):
        with self.assertRaises(ValueError):require_nominal_target([LineString([(0,0),(1,1)])],1)
    def test_positive_white_union_accepted(self):
        self.assertTrue(require_nominal_target([box(0,0,1,1),box(1,0,2,1)],2).equals(box(0,0,2,1)))

if __name__=='__main__':unittest.main()
