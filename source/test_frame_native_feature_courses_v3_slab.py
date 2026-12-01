import unittest,ast
from pathlib import Path
import manifold3d as mf
import frame_native_feature_courses_v3 as m
class SlabCompatibility(unittest.TestCase):
 def setUp(self):m.SLAB_KERNEL_STATE_LINEAGE.clear()
 def test_valid_empty_input_never_trimmed(self):
  out=m.slab(mf.Manifold(),7.96,8.);self.assertEqual(out.status(),mf.Error.NoError);self.assertTrue(out.is_empty())
  self.assertEqual([s['stage']for s in m.SLAB_KERNEL_STATE_LINEAGE[0]['states']],['INPUT','VALID_EMPTY_OUTPUT_WITHOUT_TRIM'])
 def test_lower_trim_becomes_valid_empty_skips_upper(self):
  out=m.slab(mf.Manifold.cube([1,1,1]),2.,3.);self.assertEqual(out.status(),mf.Error.NoError);self.assertTrue(out.is_empty())
  self.assertEqual([s['stage']for s in m.SLAB_KERNEL_STATE_LINEAGE[0]['states']],['INPUT','AFTER_LOWER_TRIM','VALID_EMPTY_OUTPUT_WITHOUT_UPPER_TRIM'])
 def test_normal_positive_full_slab_retains_volume(self):
  out=m.slab(mf.Manifold.cube([1,1,1]),.2,.8);self.assertEqual(out.status(),mf.Error.NoError);self.assertFalse(out.is_empty());self.assertAlmostEqual(out.volume(),.6)
  self.assertEqual([s['stage']for s in m.SLAB_KERNEL_STATE_LINEAGE[0]['states']],['INPUT','AFTER_LOWER_TRIM','AFTER_UPPER_TRIM'])
 def test_preexisting_error_empty_must_hold(self):
  bad=mf.Manifold().trim_by_plane([0,0,1],7.96);self.assertEqual(bad.status(),mf.Error.NonFiniteVertex);self.assertTrue(bad.is_empty())
  with self.assertRaises(m.MeasurementError):m.slab(bad,7.96,8.)
  self.assertEqual(m.SLAB_KERNEL_STATE_LINEAGE[0]['outcome'],'HELD_NON_NOERROR_KERNEL_STATE');self.assertEqual(m.SLAB_KERNEL_STATE_LINEAGE[0]['states'][0]['status'],'Error.NonFiniteVertex')
 def test_only_slab_and_kernel_status_and_writer_lineage_changes(self):
  R=Path(__file__).resolve().parent
  f=lambda name:{n.name:ast.dump(n,include_attributes=False)for n in ast.parse((R/name).read_text()).body if isinstance(n,ast.FunctionDef)}
  a,b=f('frame_native_feature_courses_v2.py'),f('frame_native_feature_courses_v3.py');self.assertEqual(set(b)-set(a),{'slab_kernel_state'})
  for name in a:
   if name not in {'slab','components','describe','run'}:self.assertEqual(a[name],b[name],name)
if __name__=='__main__':unittest.main()
