import unittest
import numpy as np
from frame_native_parent_contacts import measure
from frame_native_parent_contacts_first import measure_contacts

def fixture():
 items=[(.2,1,'Outer wall',[[0,0],[4,0]]),(.2,2,'Outer wall',[[0,5],[4,5]]),(.28,3,'Outer wall',[[0,0],[4,0]]),(.28,4,'Outer wall',[[20,20],[22,20]]),(.28,5,'Bridge',[[-.5,0],[4.5,0]]),(.28,6,'Outer wall',[[21,20],[23,20]]),(.36,7,'Bridge',[[0,0],[4,0]]),(.36,7,'Internal solid infill',[[4,0],[4,1]])]
 points=[];off=[0]
 for z,st,role,co in items:points.extend(co);off.append(len(points))
 return dict(points=np.array(points,float),offset=np.array(off),line=np.arange(1,len(items)+1,dtype=int),z=np.array([x[0]for x in items]),width=np.full(len(items),.4),stroke=np.array([x[1]for x in items],int),role=np.array([x[2]for x in items]))
class Controls(unittest.TestCase):
 def test_exact_legacy_comparison_contacts_areas_endpoints(self):
  a=fixture();old=measure(a,[3,4,5,6,7]);new=measure_contacts(a,[3,4,5,6,7])
  for x,y in zip(old,new):
   for key in ['stroke','top','previous_top','lines','commands','roles','bounds_XY','bead_area_mm2','previous_contact','strictly_earlier_contact','previous_overlap_mm2','strictly_earlier_overlap_mm2']:self.assertEqual(x[key],y[key],key)
   for support in ['previous','previous_or_earlier']:
    for end in ['start_contact','end_contact']:self.assertEqual(x['coverage'][support][end],y['coverage'][support][end])
 def test_no_contact_and_late_earlier_contact_are_distinct(self):
  rows={r['stroke']:r for r in measure_contacts(fixture(),[4,6])};self.assertFalse(rows[4]['previous_contact']);self.assertFalse(rows[4]['strictly_earlier_contact']);self.assertFalse(rows[6]['previous_contact']);self.assertTrue(rows[6]['strictly_earlier_contact'])
 def test_future_command_cannot_anchor_earlier_parent(self):
  row=measure_contacts(fixture(),[4])[0];self.assertFalse(row['strictly_earlier_contact'])
 def test_checkpoint_is_complete_unique_parent(self):
  rows=[];measure_contacts(fixture(),[7,3,7],lambda row,foot:rows.append((row['stroke'],row['commands'],foot.is_valid)));self.assertEqual(rows,[(3,1,True),(7,2,True)])
 def test_nonintegral_parent_fails(self):
  with self.assertRaises(ValueError):measure_contacts(fixture(),[True])
  with self.assertRaises(ValueError):measure_contacts(fixture(),[3.5])
 def test_absent_parent_fails(self):
  with self.assertRaises(ValueError):measure_contacts(fixture(),[99])
if __name__=='__main__':unittest.main()
