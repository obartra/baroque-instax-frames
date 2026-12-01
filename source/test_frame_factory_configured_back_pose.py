import unittest,copy,json
from pathlib import Path
from unittest.mock import patch
import numpy as np
import frame_factory_configured_back_pose as m
import frame_factory_configured_assembly as a
R=Path(__file__).resolve().parents[1];FIXTURE=R/'workflows/frame-factory/configured-back-portrait-tail-fixture-r01/PORTRAIT-WHOLE-RIGID-INSTALL-FIXTURE-r01.json'
class PortraitTail(unittest.TestCase):
 def setUp(self):self.k=json.loads(FIXTURE.read_text())
 def test_preflight_complete_whole_rotation_and_real_tail_without_build(self):
  with patch.object(m.back,'build',side_effect=AssertionError('No full body authorized')):r=m.preflight(self.k)
  self.assertTrue(r['canonical_necessary_invariants']['pass']);self.assertEqual(r['installed_room_mm'],[54.3,86.3,1.2]);self.assertEqual(r['installed_datums']['room_center_xy'],[0.,4.]);self.assertEqual(r['installed_datums']['image_center_xy'],[0.,0.]);self.assertEqual(r['original_hardware']['installed_height_mm'],8.);self.assertTrue(r['original_hardware']['inverse_vertex_array_exact']);self.assertTrue(all(x['full_plan_inverse_exact']for x in r['complete_plan_transport']));self.assertEqual(r['tail_patches'][0]['operation'],'room_cut_restore_full_springs');self.assertEqual(r['tail_patches'][0]['sidewall_allowance_mm'],.03);self.assertFalse(r['construction_or_native_executed'])
 def test_scaled_or_tilted_install_rejected(self):
  for t in [[[0,2,0,0],[-2,0,0,0],[0,0,1,0],[0,0,0,1]],[[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]]]:
   k=copy.deepcopy(self.k);k['canonical_to_installed_4x4']=t
   with self.assertRaises(a.ContractError):m.preflight(k)
 def test_room_redefinition_rejected(self):
  k=copy.deepcopy(self.k);k['installed_room_mm']=[86.3,54.3,1.2]
  with self.assertRaises(a.ContractError):m.preflight(k)
 def test_canonical_adapter_identity_guard_not_bypassed(self):
  c=json.loads(Path(self.k['canonical_config']['path']).read_text());c['platform']['to_installed_4x4']=self.k['canonical_to_installed_4x4']
  with self.assertRaises(a.ContractError):m.back.validate(c)
if __name__=='__main__':unittest.main()
