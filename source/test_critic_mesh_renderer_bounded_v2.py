"""Numerical comparisons to the untouched legacy renderer, not image similarity."""
import hashlib,json,sys,time,unittest
from pathlib import Path
import numpy as np
import trimesh as tm
import critic_mesh_renderer as legacy
import critic_mesh_renderer_bounded_v2 as bounded

class Axis:
 def imshow(self,*a,**k):pass
 def set_aspect(self,*a,**k):pass
 def axis(self,*a,**k):pass

def mesh(triangles):
 a=np.array(triangles,float)
 return tm.Trimesh(a.reshape(-1,3),np.arange(a.size//3).reshape(-1,3),process=False)

def compare(items,**kw):
 a=legacy.render(Axis(),items,return_buffers=True,**kw)
 b=bounded.render(Axis(),items,return_buffers=True,**kw)
 for name in ['rgb','depth','lo','hi','camera']:
  np.testing.assert_array_equal(a[name],b[name],err_msg=name)
 return a

class Parity(unittest.TestCase):
 def test_overlap_near_ties_batch_boundary(self):
  # Later epsilon-tied samples must win only after the full 350-face maximum.
  # The near sample then lies outside the final epsilon window of the last max.
  tri=np.array([[-1,-1,0],[1,-1,0],[0,1,0]],float)
  depths=[0,6e-9,12e-9,12e-9,3e-9]
  items=[(mesh([tri+[0,0,d]]),np.array(col))for d,col in zip(depths,[[.6,.1,.1],[.1,.6,.1],[.1,.1,.6],[.6,.6,.1],[.1,.6,.6]])]
  filler=np.repeat((tri+[10,10,0])[None],347,axis=0)
  items.insert(1,(mesh(filler),np.array([.7,.3,.2])))
  for chunk in [160000,113,17]:
   bounded.RASTER_SAMPLE_CHUNK=chunk
   compare(items,width=43,limits=[[-1.2,-1.2],[1.2,1.2]])

 def test_large_viewport_clipped_triangles(self):
  # Every triangle covers the viewport; old bbox expansion grows with facecount.
  a=np.array([[-1000,-1000,0],[1000,-1000,0],[0,1000,0]],float)
  items=[(mesh([a+[0,0,i*.01] for i in range(20)]),np.array([.65,.65,.63]))]
  bounded.RASTER_SAMPLE_CHUNK=160000
  compare(items,width=96,limits=[[-.1,-.1],[.1,.1]])

 def test_camera_roll_perspective_and_normals(self):
  rng=np.random.default_rng(27)
  v=rng.normal(size=(170,3,3));v[:,:,2]*=.15
  items=[(mesh(v[:90]),np.array([.85,.4,.1])),(mesh(v[90:]),np.array([.16,.17,.18]))]
  bounded.RASTER_SAMPLE_CHUNK=113
  compare(items,width=77,elev=35,azim=123,camera_roll=21,perspective_distance=12,light_direction=[.2,.5,.8],limits=[[-2,-2],[2,2]])

 def tearDown(self):bounded.RASTER_SAMPLE_CHUNK=160000

if __name__=='__main__':unittest.main()
