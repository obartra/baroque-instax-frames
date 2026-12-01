"""Small mechanical adverse controls only; no actual frame/native inputs."""
import unittest,copy
from unittest.mock import patch
import numpy as np
import manifold3d as mf
import frame_native_feature_courses as m

OPT=dict(quadrant_segments=12,centerline_deviation_bound_mm=0.,first_layer_mm=1.,detail_layer_mm=1.,minimum_throat_method='NOT_IMPLEMENTED_EMIT_IE')
def box(lo,size):return mf.Manifold.cube(size).translate(lo)
def vf(s):
 a=s.to_mesh64();return np.array(a.vert_properties)[:,:3],np.array(a.tri_verts)
def paths(lines,tops=None,heights=None,widths=None):
 n=len(lines);p=np.concatenate([np.asarray(q,float)for q in lines]);o=np.r_[0,np.cumsum([len(q)for q in lines])]
 return dict(points=p,offset=o.astype(np.int64),line=np.arange(1,n+1,dtype=np.int64),z=np.array(tops or[1.]*n),height=np.array(heights or[1.]*n),width=np.array(widths or[1.]*n),tool=np.zeros(n,dtype=np.int64),role=np.array(['Outer wall']*n,dtype='<U23'),stroke=np.arange(1,n+1,dtype=np.int64),volume=np.ones(n))
def measure(s,q,a,kind='positive',**kw):return m.measure(vf(s),vf(s),vf(q),a,kind,OPT,**kw)
def signals(r):return[x['signal']for x in r['functional_fault_or_hold_signals']]

class FeatureCourses(unittest.TestCase):
 def test_whole_arm_missing_is_retained(self):
  left=box([-3,-.3,0],[2,.6,1]);right=box([1,-.3,0],[2,.6,1]);s=left+right
  good=measure(s,s,paths([[[-3,0],[-1,0]],[[1,0],[3,0]]]))
  bad=measure(s,s,paths([[[-3,0],[-1,0]]]))
  self.assertNotIn('WHOLE_SOURCE_STOCK_COMPONENT_WITHOUT_NATIVE_OUTER',signals(good));self.assertIn('WHOLE_SOURCE_STOCK_COMPONENT_WITHOUT_NATIVE_OUTER',signals(bad))
 def test_missing_entire_terminal_course_not_hidden(self):
  s=box([-1,-.3,0],[2,.6,2]);r=measure(s,s,paths([[[-1,0],[1,0]]]))
  self.assertIn('WHOLE_EXPECTED_COURSE_STOCK_ABSENT',signals(r));self.assertEqual(r['all_course_rows'][-1]['top'],2.)
 def test_filled_whole_fork_slot(self):
  q=box([-1,-.2,0],[2,.4,1]);s=box([-2,-1,0],[4,2,1])-q
  r=measure(s,q,paths([[[-2,0],[2,0]]],widths=[2.]),'negative')
  self.assertIn('COMPLETE_DECLARED_VOID_SLAB_FILLED_BY_NATIVE_INNER',signals(r))
 def test_moat_septum_splits_full_passage(self):
  q=box([-2,-.4,0],[4,.8,1]);s=box([-3,-1,0],[6,2,1])-q
  r=measure(s,q,paths([[[0,-.8],[0,.8]]],widths=[.4]),'negative')
  self.assertIn('COMPLETE_VOID_TOPOLOGY_SPLIT_BY_NATIVE_INNER',signals(r));self.assertFalse(r['full_feature']['free_void_outer_envelope']['empty'])
 def test_severed_declared_connected_root(self):
  q=box([-3,-.3,0],[6,.6,1]);r=measure(q,q,paths([[[-3,0],[-.5,0]],[[.5,0],[3,0]]],widths=[.5,.5]),require_connected_stock=True)
  self.assertIn('SEVERED_DECLARED_CONNECTED_STOCK_IN_NOMINAL_OUTER',signals(r))
 def test_missing_complete_roof(self):
  s=box([-1,-.3,0],[2,.6,2]);roof=box([-1,-.3,1],[2,.6,1]);r=measure(s,roof,paths([[[-1,0],[1,0]]]))
  self.assertIn('WHOLE_EXPECTED_COURSE_STOCK_ABSENT',signals(r))
 def test_only_metadata_change_does_not_invent_stock_loss(self):
  s=box([-1,-.3,0],[2,.6,1]);a=paths([[[-1,0],[1,0]]]);b=copy.deepcopy(a);b['line']+=99;b['stroke']+=50
  x=measure(s,s,a);y=measure(s,s,b)
  self.assertEqual(x['full_feature'],y['full_feature']);self.assertEqual(signals(x),signals(y));self.assertFalse(y['approval'])
 def test_subcourse_source_events_full_volume_not_midpoint(self):
  s=box([0,0,.1],[.2,.2,.1]);r=measure(s,s,paths([[[10,0],[11,0]]]))
  self.assertEqual(r['all_course_rows'][0]['source_events'],[.1,.2]);self.assertGreater(r['all_course_rows'][0]['raw']['original_stock_outside_native_outer']['volume_mm3'],0)
 def test_tiny_whole_residue_not_area_deleted(self):
  s=box([0,0,0],[.0001,.0001,.0001]);seen=[]
  def sink(name,v,f):seen.append((name,len(v),len(f)));return dict(test_only=True)
  r=measure(s,s,paths([[[10,0],[11,0]]]),residual_sink=sink)
  self.assertTrue(seen);self.assertGreater(r['all_course_rows'][0]['raw']['original_stock_outside_native_outer']['volume_mm3'],0)
 def test_continuous_minimum_is_explicit_IE(self):
  s=box([-1,-.3,0],[2,.6,1]);r=measure(s,s,paths([[[-1,0],[1,0]]]))
  self.assertEqual(r['continuous_minimum_stock_opening_and_throat']['status'],'INSUFFICIENT_EVIDENCE')
  self.assertTrue(all(x['continuous_minimum_throat_mm']['status']=='INSUFFICIENT_EVIDENCE'for x in r['all_course_rows']))
 def test_error_budgets_are_separate_and_no_pass(self):
  s=box([-1,-.3,0],[2,.6,1]);r=measure(s,s,paths([[[-1,0],[1,0]]]))
  b=r['nominal_approximation'];self.assertFalse(b['physical_accuracy_or_strength_bound']);self.assertFalse(b['GEOS_and_3D_kernel_floating_error_certified']);self.assertGreater(b['per_command_radial_bounds'][0]['outer_max_radial_inflation_mm'],0)
 def test_invalid_numerics_and_unimplemented_minimum_reject(self):
  s=box([-1,-.3,0],[2,.6,1]);a=paths([[[-1,0],[1,0]]]);a['points'][0,0]=np.nan
  with self.assertRaises(m.MeasurementError):measure(s,s,a)
  with self.assertRaises(m.MeasurementError):m.rigid(np.diag([2,2,2,1]))
  bad={**OPT,'minimum_throat_method':'sample_midplane'}
  with self.assertRaises(m.MeasurementError):m.options_checked(bad)
 def test_no_empty_inner_radius_is_silently_accepted(self):
  a=paths([[[-1,0],[1,0]]]);o={**OPT,'centerline_deviation_bound_mm':.5}
  with self.assertRaises(m.MeasurementError):m.native_course(a,np.array([0]),o)
 def test_whole_command_straddles_expected_course_without_midpoint_loss(self):
  s=box([-1,-.3,0],[2,.6,2]);a=paths([[[-1,0],[1,0]]],tops=[2.],heights=[2.]);r=measure(s,s,a)
  self.assertEqual([x['intersecting_complete_command_indices']for x in r['all_course_rows']],[[0],[0]])
  self.assertEqual([x['emitted_at_top_command_indices']for x in r['all_course_rows']],[[],[0]])
  self.assertNotIn('WHOLE_EXPECTED_COURSE_STOCK_ABSENT',signals(r))
  self.assertTrue(any(x['exact_numeric_delta_mm']==1.for x in r['actual_vs_declared_height_deltas']))
 def test_serialized_height_overlap_is_clipped_not_duplicated_or_dropped(self):
  a=paths([[[-1,0],[1,0]],[[-1,0],[1,0]]],tops=[1.,2.],heights=[1.,1.0000001]);s=box([-1,-.3,0],[2,.6,2]);r=measure(s,s,a)
  self.assertEqual([(x['bottom'],x['top'])for x in r['all_course_rows']],[(0.,1.),(1.,2.)])
  self.assertEqual(r['all_course_rows'][0]['intersecting_complete_command_indices'],[0,1])
  self.assertTrue(any(x['actual_height_mm']==1.0000001 for x in r['actual_vs_declared_height_deltas']))
 def test_invalid_typed_positive_provenance_rejects(self):
  for field,value in [('volume',0.),('volume',-1.),('tool',-1),('stroke',0),('line',0)]:
   a=paths([[[-1,0],[1,0]]]);a[field][0]=value
   with self.subTest(field=field,value=value),self.assertRaises(m.MeasurementError):m.validate_paths(a)
  a=paths([[[-1,0],[1,0]]]);a['tool']=np.array([.5])
  with self.assertRaises(m.MeasurementError):m.validate_paths(a)
 def test_batch_identical_whole_queries_reuse_each_complete_course(self):
  s=box([-1,-.3,0],[2,.6,2]);a=paths([[[-1,0],[1,0]],[[-1,0],[1,0]]],tops=[1.,2.]);expected=measure(s,s,a)
  queries=[dict(vf=vf(s),kind='positive')for _ in range(3)]
  progress=[]
  with patch.object(m,'native_course',wraps=m.native_course)as call:
   rows,shared=m.measure_batch(vf(s),vf(s),queries,a,OPT,progress_callback=progress.append)
  self.assertEqual(call.call_count,2);self.assertEqual(len(shared['whole_course_inputs']),2)
  self.assertEqual([x['stage']for x in progress],['COURSE_STARTED','COURSE_COMPLETE']*2)
  for row in rows:
   self.assertEqual(row['full_feature'],expected['full_feature']);self.assertEqual(row['all_course_rows'],expected['all_course_rows'])
 def test_batch_missing_arm_stays_specific_to_complete_owner(self):
  left=box([-3,-.3,0],[2,.6,1]);right=box([1,-.3,0],[2,.6,1]);s=left+right;a=paths([[[-3,0],[-1,0]]])
  with patch.object(m,'native_course',wraps=m.native_course)as call:
   rows,shared=m.measure_batch(vf(s),vf(s),[dict(vf=vf(left),kind='positive'),dict(vf=vf(right),kind='positive')],a,OPT,compact_shared=True)
  self.assertEqual(call.call_count,1);self.assertNotIn('WHOLE_SOURCE_STOCK_COMPONENT_WITHOUT_NATIVE_OUTER',signals(rows[0]));self.assertIn('WHOLE_SOURCE_STOCK_COMPONENT_WITHOUT_NATIVE_OUTER',signals(rows[1]))
  self.assertNotIn('intersecting_complete_command_indices',rows[0]['all_course_rows'][0]);self.assertEqual(shared['whole_course_inputs'][0]['intersecting_complete_command_indices'],[0])

if __name__=='__main__':unittest.main()
