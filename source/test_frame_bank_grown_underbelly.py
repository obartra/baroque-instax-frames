import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import numpy as np
import shapely
from shapely.geometry import box,Point
import frame_bank_grown_underbelly as b

class BankGrowthControls(unittest.TestCase):
 def test_fixed_finite_root_covers_whole_cap_and_stays_in_domain(self):
  D=box(-2,-2,2,2);cap=box(-.3,-.2,.3,.2);raw=[]
  bank,cands,roots,left=b.select_shared_roots(D,shapely.Polygon(),[dict(id=7,cap=cap,floor_z=.4,top_z=.48,root_eligible=True)],diameter=.9,angle_degrees=35,construction_resolution_mm=1e-6,on_geometry=lambda q,*a,**k:raw.append(q)or len(raw)-1)
  self.assertEqual(left,[]);self.assertEqual(len(roots),1);self.assertTrue(D.covers(roots[0]['disk']));self.assertTrue(bank.buffer(.4/np.tan(np.deg2rad(35)),quad_segs=128).covers(cap));self.assertTrue(raw[0].is_empty)
 def test_inadmissibly_narrow_domain_does_not_clip_root(self):
  D=box(-1,-.2,1,.2);cap=box(-.1,-.1,.1,.1)
  _,cs,rs,left=b.select_shared_roots(D,shapely.Polygon(),[dict(id=9,cap=cap,floor_z=.4,top_z=.48,root_eligible=True)],diameter=.9,angle_degrees=35,construction_resolution_mm=1e-6,on_geometry=lambda *a,**k:None)
  self.assertEqual(left,[9]);self.assertEqual(rs,[]);self.assertFalse(cs[0]['certificate']['accepted'])
 def test_disconnected_component_cannot_receive_bank_seed(self):
  D=shapely.union_all([box(-2,-1,-1,1),box(.5,-1,1.5,1)]);cap=box(.7,-.3,1.2,.3)
  g=b.arrival_graph(D,box(-1.9,-.4,-1.1,.4),[dict(poly=cap,floor_z=2.,top_z=2.08)],base_z=0,step=.2,bounds=[-2,-1,1.5,1],angle_degrees=35)
  target=g['node_XY'][:,0]>.5
  self.assertFalse(np.isfinite(g['arrival'][target]).any())
 def test_elevated_bank_field_is_closed_and_raw_mesh_retains_positive_winding(self):
  D=box(-2,-2,2,2);cap=box(-.5,-.5,.5,.5);caps=[dict(poly=cap,floor_z=1.5,top_z=1.7)]
  g=b.arrival_graph(D,Point(0,0).buffer(.5,quad_segs=32),caps,base_z=.8,step=.16,bounds=[-2,-2,2,2],angle_degrees=35)
  q=b.scalar_field(g,D,caps,base_z=.8,top_z=1.7,XY_step_mm=.16,Z_step_mm=.08,angle_degrees=35)
  self.assertEqual(q['nonnegative_boundary_counts'],[0]*6)
  v,f=b.raw_marching_mesh(q['field'],g['x'],g['y'],q['z'],XY_step_mm=.16,Z_step_mm=.08)
  tri=v[f];volume=np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2])).sum()/6
  self.assertGreater(volume,0);self.assertGreaterEqual(v[:,2].min(),.8-1e-6);self.assertLessEqual(v[:,2].max(),1.7+1e-6)
 def test_joint_partial_bank_and_disk_coverage_is_DIRECT_verified(self):
  D=box(-2,-2,2,2);cap=box(-.6,-.1,.6,.1);seen=[]
  bank,_,roots,left=b.select_shared_roots(D,box(-.7,-.3,0,.3),[dict(id=3,cap=cap,floor_z=.21,top_z=.29,root_eligible=True)],diameter=.9,angle_degrees=35,construction_resolution_mm=1e-6,on_geometry=lambda *a,**k:None,on_iteration=seen.append)
  self.assertEqual(left,[]);self.assertEqual(len(roots),1);self.assertEqual(roots[0]['covered_ids'],[3]);self.assertTrue(seen[0]['all_complete_target_checks'][0]['DIRECT_complete_cap_EMPTY'])
 def test_a_finite_uncovered_hole_remains_pending(self):
  D=box(-3,-3,3,3);cap=box(-.3,-.3,.3,.3);bank=box(-2,-2,2,2).difference(box(-.1,-.1,.1,.1));seen=[]
  _,_,roots,left=b.select_shared_roots(D,bank,[dict(id=4,cap=cap,floor_z=.01,top_z=.09,root_eligible=False)],diameter=.9,angle_degrees=35,construction_resolution_mm=1e-6,on_geometry=lambda *a,**k:None,on_iteration=seen.append)
  self.assertEqual(roots,[]);self.assertEqual(left,[4]);self.assertEqual(seen[-1]['status'],'FAST_SCORE_EXHAUSTED_NOT_GEOMETRIC_IMPOSSIBILITY')
 def test_explicit_center_clearance_and_candidate_checkpoint(self):
  D=box(-1,-1,1,1);cap=box(.8,-.1,1.,.1);seen=[];raw=[]
  _,cs,_,_=b.select_shared_roots(D,shapely.Polygon(),[dict(id=8,cap=cap,floor_z=.4,top_z=.48,root_eligible=True)],diameter=.9,angle_degrees=35,construction_resolution_mm=1e-6,on_geometry=lambda q,*a,**k:raw.append(q)or len(raw)-1,candidate_center_clearance_mm=.01,on_candidate=seen.append)
  self.assertEqual(len(seen),1);self.assertEqual(seen[0]['candidate_center_clearance_mm'],.01);self.assertTrue(D.covers(cs[0]['disk']));self.assertGreaterEqual(cs[0]['disk'].distance(D.boundary),.01-1e-14);self.assertTrue(raw[seen[0]['raw_ref']].is_empty);self.assertTrue(raw[seen[0]['disk_ref']].equals(cs[0]['disk']))
 def test_native_aligned_top_has_outside_air_and_saved_zero_plane_closes(self):
  D=box(-2,-2,2,2);caps=[dict(poly=box(-.5,-.5,.5,.5),floor_z=1.2,top_z=1.32)];g=b.arrival_graph(D,Point(0,0).buffer(.5),caps,base_z=0,step=.16,bounds=[-2,-2,2,2],angle_degrees=35);q=b.scalar_field(g,D,caps,base_z=0,top_z=1.32,XY_step_mm=.16,Z_step_mm=.08,angle_degrees=35)
  self.assertGreater(q['z'][-1],1.32);self.assertEqual(q['nonnegative_boundary_counts'],[0]*6)
  old=q['field'][:-1].copy();zs=q['z'][:-1].copy();self.assertEqual(float(old[-1].max()),0.)
  field,z=b.append_negative_top_air_plane(old,zs,top_z=1.32,Z_step_mm=.08);self.assertTrue(np.array_equal(field[:-1],old));self.assertTrue(np.array_equal(z[:-1],zs));self.assertTrue((field[-1]<0).all())
  v,f=b.raw_marching_mesh(field,g['x'],g['y'],z,XY_step_mm=.16,Z_step_mm=.08);edges=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,counts=np.unique(edges,axis=0,return_counts=True);self.assertTrue((counts==2).all())
if __name__=='__main__':unittest.main()
