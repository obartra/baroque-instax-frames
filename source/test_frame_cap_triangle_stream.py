import json,tempfile,unittest
from pathlib import Path
import numpy as np
from shapely.geometry import box
from frame_cap_triangle_stream import triangulate_complete,CapTriangleLimit

class TestStream(unittest.TestCase):
 def test_actual_interruption_resume(self):
  with tempfile.TemporaryDirectory()as root:
   a=Path(root)/'a';b=Path(root)/'b';base,depth=triangulate_complete(box(0,0,2,2),.2,10000,a)
   def stop(m):
    if m['steps']>0:raise InterruptedError('real checkpoint interruption')
   with self.assertRaises(InterruptedError):triangulate_complete(box(0,0,2,2),.2,10000,b,checkpoint_every=13,_after_checkpoint=stop)
   got,d=triangulate_complete(box(0,0,2,2),.2,10000,b,resume=True)
   np.testing.assert_array_equal(base,got);np.testing.assert_array_equal(depth,d)
 def test_limit_saves_everything_and_stale_fails(self):
  with tempfile.TemporaryDirectory()as root:
   with self.assertRaises(CapTriangleLimit):triangulate_complete(box(0,0,2,2),.1,4,root)
   q=np.load(Path(root)/'COMPLETE-AND-PENDING.npz');m=json.loads(q['metadata_UTF8'].tobytes());self.assertGreater(len(q['pending_triangles']),0);self.assertEqual(m['complete_count']+m['pending_count'],len(q['complete_triangles'])+len(q['pending_triangles']))
   with self.assertRaises(AssertionError):triangulate_complete(box(0,0,3,2),.1,4,root,resume=True)
if __name__=='__main__':unittest.main()
