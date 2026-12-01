import unittest
from fractions import Fraction
import shapely
from shapely.geometry import Polygon,box
from frame_route_containment import certify,coordinate_envelope

class TestContainment(unittest.TestCase):
 def test_boundary_touch(self):
  r,raw=certify(box(0,0,.5,1),box(0,0,1,1),midpoint_depth=8);self.assertTrue(r['accepted'])
 def test_real_crossing(self):
  d=Polygon([(0,0),(1,0),(1,1),(.6,1),(.6,.3),(.4,.3),(.4,1),(0,1)])
  r,_=certify(box(.2,.4,.8,.8),d,midpoint_depth=8);self.assertFalse(r['accepted']);self.assertTrue(r['unqualified_outside_cells'])
 def test_roundoff_strip_and_real_notch(self):
  d=box(0,0,64,64);tol,meta=coordinate_envelope([d],8);e=float(tol)
  r,raw=certify(box(1,1,64+e/4,2),d,midpoint_depth=8);self.assertTrue(r['accepted']);self.assertFalse(raw.is_empty)
  r,_=certify(box(1,1,64+16*e,2),d,midpoint_depth=8);self.assertFalse(r['accepted'])
 def test_tiny_real_notch(self):
  tol,_=coordinate_envelope([box(0,0,64,64)],8);e=float(tol)
  d=Polygon([(0,0),(64,0),(64,64),(33,64),(33,64-16*e),(31,64-16*e),(31,64),(0,64)])
  r,_=certify(box(30,63,34,64),d,midpoint_depth=8);self.assertFalse(r['accepted'])
 def test_interior_hole(self):
  d=Polygon([(0,0),(4,0),(4,4),(0,4)],holes=[[(1,1),(1,3),(3,3),(3,1)]])
  r,_=certify(box(.5,.5,3.5,3.5),d,midpoint_depth=3);self.assertFalse(r['accepted'])
 def test_fragmented_raw_and_vertical_line(self):
  from shapely.geometry import MultiPolygon,LineString
  d=MultiPolygon([box(0,0,1,1),box(2,0,3,1)])
  r,raw=certify(box(-.1,.2,3.1,.8),d,midpoint_depth=3);self.assertFalse(r['accepted']);self.assertEqual(raw.geom_type,'MultiPolygon')
  d=box(0,0,64,64);tol,_=coordinate_envelope([d],3);e=float(tol)
  r,_=certify(LineString([(64+e/4,1),(64+e/4,2)]),d,midpoint_depth=3);self.assertTrue(r['accepted'])
  r,_=certify(LineString([(64+16*e,1),(64+16*e,2)]),d,midpoint_depth=3);self.assertFalse(r['accepted'])
 def test_contradictory_library_covers_does_not_fastpass(self):
  from unittest.mock import patch
  d=box(0,0,1,1)
  with patch.object(Polygon,'covers',return_value=True):
   r,raw=certify(box(.5,.5,2,2),d,midpoint_depth=2)
  self.assertFalse(raw.is_empty);self.assertFalse(r['accepted'])
 def test_explicit_engineering_resolution_bound(self):
  d=box(0,0,64,64);kw=dict(midpoint_depth=0,mode='engineering_resolution_bounded',construction_resolution_mm=1e-6)
  r,_=certify(box(1,1,64+.5e-6,2),d,**kw);self.assertTrue(r['accepted']);self.assertEqual(r['containment_mode'],'engineering_resolution_bounded')
  strict,_=certify(box(1,1,64+.5e-6,2),d,midpoint_depth=0);self.assertFalse(strict['accepted'])
  r,_=certify(box(1,1,64+2e-6,2),d,**kw);self.assertFalse(r['accepted'])
  notch=Polygon([(0,0),(64,0),(64,64),(33,64),(33,64-4e-6),(31,64-4e-6),(31,64),(0,64)])
  r,_=certify(box(30,63,34,64),notch,**kw);self.assertFalse(r['accepted'])
 def test_scale_precision(self):
  _,a=coordinate_envelope([box(0,0,64,64)],8);_,b=coordinate_envelope([box(0,0,128,128)],8)
  self.assertEqual(b['roundoff_envelope_mm'],2*a['roundoff_envelope_mm'])
if __name__=='__main__':unittest.main()
