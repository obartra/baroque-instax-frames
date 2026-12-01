"""Adversarial in-memory commanded-state checks; no frame files or machine use."""
import copy, unittest
from decimal import Decimal as D
from frame_underlay_state_plan import State,eligibility
from frame_underlay_inmemory import make_block,audit_block,same_exit

class UnderlayStateTests(unittest.TestCase):
 def setUp(self):
  self.s=State()
  for line in ['G90','M83','G21','G17','T1','; Z_HEIGHT: 1.00','; LAYER_HEIGHT: 0.08','; LINE_WIDTH: 0.42','; FEATURE: Outer wall','M204 S2000','G1 X10 Y10 Z1.0 F3600','G1 X11 Y10 E.003']:
   self.s.apply(line)
  self.row={'terminal_TOP':'1.08','target_TOP':'1.00','snapshot':{'XYZ':{'X':'11','Y':'10','Z':'1.0'},'F':'3600','acceleration':{'text':'M204 S2000'},'role':'Outer wall','width':'0.42','layer_height':'0.08'}}
  self.donor={'snapshot_before_first':{'XYZ':{'X':'12','Y':'10','Z':'1.08'},'F':'3600','acceleration':{'text':'M204 S2000'},'role':'Outer wall','width':'0.32','layer_height':'0.08'},'commands':['G1 X12.1 Y10 E.001\n']}
  self.block=make_block(self.row,self.donor)
 def audit(self,b):return audit_block(self.s,b,self.row,self.donor)
 def test_balanced_return_and_decimal_identity(self):
  result=self.audit(self.block);self.assertEqual(result['added_relative_E_mm'],'0.001');self.assertEqual(result['exit_state_differences'],{})
 def test_wrong_start_not_fixed_by_right_final_endpoint(self):
  with self.assertRaises(ValueError):self.audit(self.block.replace(b'G1 X12 Y10 F60000',b'G1 X12.01 Y10 F60000'))
 def test_missing_unretract(self):
  with self.assertRaises(ValueError):self.audit(self.block.replace(b'G1 E0.8 F1800\n',b'',1))
 def test_changed_donor_extrusion(self):
  with self.assertRaises(ValueError):self.audit(self.block.replace(b'E.001\n',b'E.00101\n'))
 def test_shifted_one_layer(self):
  with self.assertRaises(ValueError):self.audit(self.block.replace(b'G1 Z1.00 F60000',b'G1 Z1.08 F60000'))
 def test_unrestored_feed_before_native_repairs(self):
  needle=b'M204 S2000\nG1 F3600\n; FEATURE: Outer wall'
  with self.assertRaises(ValueError):self.audit(self.block.replace(needle,b'M204 S2000\nG1 F1800\n; FEATURE: Outer wall'))
 def test_changed_width_metadata(self):
  with self.assertRaises(ValueError):self.audit(self.block.replace(b'; LINE_WIDTH: 0.32',b'; LINE_WIDTH: 0.31'))
 def test_unhopped_traverse(self):
  with self.assertRaises(ValueError):self.audit(self.block.replace(b'G1 Z1.40 F60000\n',b'',1))
 def test_taller_prior_model_stock(self):
  self.s.max_model_top=D('1.00001')
  with self.assertRaisesRegex(ValueError,'Prior model stock'):eligibility(self.s,D('1.00'))
 def test_unrelated_opaque_original_event_not_blanket_veto(self):
  self.s.apply('M999.123 S1 ; original unknown symbolic event')
  eligibility(self.s,D('1.00'));self.audit(self.block)
 def test_balanced_but_wrong_retraction_amount(self):
  with self.assertRaises(ValueError):self.audit(self.block.replace(b'E-0.8 F1800',b'E-0.4 F1800').replace(b'E0.8 F1800',b'E0.4 F1800'))
 def test_nonfinite_and_malformed_motion_parameters_fail(self):
  for value in ['Xnan','XInf','X1X2','Z1e999','E.','X1 X2']:
   with self.assertRaises(ValueError,msg=value):self.s.apply('G1 '+value)
 def test_donor_feed_and_acceleration_drift(self):
  variants=[self.block.replace(b'G1 F3600\n',b'G1 F7200\n',1),self.block.replace(b'M204 S2000\n',b'M204 S250\n',1)]
  for b in variants:
   with self.assertRaisesRegex(ValueError,'FIXED_RECIPE'):self.audit(b)
 def test_traverse_speed_and_extra_vertical_excursion(self):
  variants=[self.block.replace(b'G1 X12 Y10 F60000',b'G1 X12 Y10 F600'),self.block.replace(b'G1 X12 Y10 F60000',b'G1 Z1.50 F60000\nG1 Z1.40 F60000\nG1 X12 Y10 F60000')]
  for b in variants:
   with self.assertRaisesRegex(ValueError,'FIXED_RECIPE'):self.audit(b)
 def test_scope_and_modes_fail(self):
  for command in ['G91','M82','G18','M622 J1','M624 S1']:
   s=copy.deepcopy(self.s);s.apply(command)
   with self.assertRaises(ValueError,msg=command):eligibility(s,D('1.00'))
 def test_exact_decimal_comparison_no_tolerance(self):
  a=self.s.snapshot();b=copy.deepcopy(a);b['XYZ']['Z']='1.0000';self.assertFalse(same_exit(a,b));b['XYZ']['Z']='1.000000000001';self.assertIn('XYZ',same_exit(a,b))

if __name__=='__main__':unittest.main()
