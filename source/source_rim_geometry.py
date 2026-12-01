# SPDX-License-Identifier: MIT
"""Continuous source-aligned architectural rims, excluding flower crossings."""
import numpy as np
import shapely
import trimesh as tm
from scipy.optimize import least_squares
from shapely.affinity import scale,translate
from paths import ROOT
import build_catalog as b
from build_floral_rococo import drawing,choose_geometry
from remove_false_bottom_rails import height_cap,manifold

PROFILE=np.array([[0,1.65],[.25,1.65],[.50,2.0],[.80,2.35],[1.10,2.0],[1.40,1.60],[1.80,1.301]])

def architectural_hole(g,d):
 # The architectural rim runs behind flowers. Never sweep a rim around a
 # petal's irregular silhouette, which would create an outlined petal/apron.
 hole=(shapely.box(*g['hole'].bounds) if d['shape']=='rectangle' else g['hole'].convex_hull).simplify(.05,preserve_topology=True)
 if d['shape']=='oval':
  xy=np.asarray(g['hole'].convex_hull.exterior.coords);x0,y0,x1,y1=hole.bounds
  fit=least_squares(lambda v:((xy[:,0]-v[0])/v[2])**2+((xy[:,1]-v[1])/v[3])**2-1,[(x0+x1)/2,(y0+y1)/2,(x1-x0)/2,(y1-y0)/2]).x
  cx0,cy0,rx,ry=fit;enclose=np.sqrt(np.max(((xy[:,0]-cx0)/rx)**2+((xy[:,1]-cy0)/ry)**2))
  hole=translate(scale(shapely.Point(0,0).buffer(1,quad_segs=192),rx*enclose+.03,ry*enclose+.03),cx0,cy0)
 return hole

def source_rim(g,d):
 hole=architectural_hole(g,d)
 protected=g['protected'].buffer(1.0)
 band=hole.buffer(1.8).difference(hole).intersection(g['raw']).difference(protected)
 x0,y0,x1,y1=band.bounds;xx,yy=np.meshgrid(np.arange(x0-.2,x1+.4,.15),np.arange(y0-.2,y1+.4,.15));xy=np.c_[xx.ravel(),yy.ravel()];distance=shapely.distance(shapely.points(xy),hole.boundary)
 z=np.interp(distance,PROFILE[:,0],PROFILE[:,1]);ids=np.arange(len(xy)).reshape(xx.shape);a,c,e,f=[q.ravel() for q in [ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]]];faces=np.vstack([np.c_[a,c,e],np.c_[a,e,f]]);n=len(xy)
 rim=list(ids[0])+list(ids[1:,-1])+list(ids[-1,-2::-1])+list(ids[-2:0:-1,0]);walls=np.vstack([[[a,c,c+n],[a,c+n,a+n]] for a,c in zip(rim,rim[1:]+rim[:1])])
 solid=tm.Trimesh(np.vstack([np.c_[xy,z],np.c_[xy,np.full(n,.680000007)]]),np.vstack([faces,faces[:,::-1]+n,walls]));solid.fix_normals();assert solid.is_volume
 genuine=b.inter(solid,b.extrude(band,.679,3))
 # Remove only the old CAD moulding that stands ABOVE the authored carving.
 # Unlike a global height cap, this cannot erase genuine taller sculpture.
 wrong=b.moulding(g['a'],2 if d['shape'] in ['rectangle','octagon'] else 1,profile=d.get('moulding_profile'))
 footprint=g['a'].buffer(6.5+max(np.array(d['moulding_profile'])[:,0]),join_style=2 if d['shape'] in ['rectangle','octagon'] else 1).difference(g['a'].buffer(6.5,join_style=2 if d['shape'] in ['rectangle','octagon'] else 1)).difference(protected)
 rgb,gold,solidmask,pix,cx,cy,f0=drawing(d);factor=choose_geometry(d,pix,f0,g['a'])[5];h=np.load(ROOT/d['final_surface_file']).astype(float)
 wrong=b.inter(wrong,b.extrude(footprint,1.29,3));cap=height_cap(footprint,h,cx,cy,factor)
 excess=b.diff(wrong,cap)
 # The former CAD reserve also erased a little genuine carved ground beside
 # some rims. Restore that source-footprint material, never blank photo space,
 # so the correct rim joins the carving without a gray gap or stepped corner.
 join=2 if d['shape'] in ['rectangle','octagon'] else 1
 missing=g['a'].buffer(6.6,join_style=join).difference(hole).intersection(g['raw']).difference(protected)
 missing=missing.difference(band)
 if not missing.is_empty:
  ground=b.inter(height_cap(missing,h,cx,cy,factor),b.extrude(missing,.680000007,14))
  genuine=b.union([genuine,ground])
 return genuine,excess,b.extrude(band,.6800000069,16)
