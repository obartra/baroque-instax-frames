# SPDX-License-Identifier: MIT
"""Audit all source-rim boundaries and outer silhouettes, preserving flowers."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
import shapely
from shapely.affinity import scale
from paths import ROOT
import build_catalog as b
from build_floral_rococo import drawing,aperture_for,choose_geometry,largest
from remove_false_bottom_rails import manifold,native,contour

OUT=ROOT/'build/collection-rail-audit';OUT.mkdir(parents=True,exist_ok=True)
CAT=json.loads((ROOT/'catalog/current.json').read_text())['frames']
DS=json.loads((ROOT/'source/designs-current.json').read_text())
PREV=Path('/Users/os/Downloads/Updated-Frame-Designs/Projects')

def geometry(f,d):
 rgb,gold,solid,pix,cx,cy,f0=drawing(d);a=aperture_for(d)
 outer,pos,_,centers,film,factor,_,join=choose_geometry(d,pix,f0,a)
 raw=scale(pix,factor,factor,origin=(0,0)).buffer(.06).buffer(-.06).simplify(.035)
 hole=contour(largest(solid & ~gold),cx,cy,factor)
 protected=shapely.GeometryCollection()
 paths=[ROOT/'build/organic-petals-v2'/f['slug']/'modified-regions.wkt',Path('/Users/os/Downloads/Frame-Sloped-Petal-Review')/f['slug']/'petals.wkt']
 for p in paths:
  if p.exists():protected=protected.union(shapely.from_wkt(p.read_text()).buffer(.30))
 # A quarter millimetre allowance avoids treating source segmentation noise
 # or a legitimate rim highlight as a new band. Never gate on height fields.
 inner_clear=hole.buffer(-.25).difference(protected)
 allowed_outer=raw.buffer(.20).union(protected)
 return dict(a=a,outer=outer,raw=raw,hole=hole,protected=protected,inner_clear=inner_clear,allowed_outer=allowed_outer,pos=pos,centers=centers,film=film)

def one(f,d):
 q=OUT/f['slug'];q.mkdir(exist_ok=True);source=PREV/(f['slug']+'-Updated-Petals.3mf');g=geometry(f,d)
 old=b.read_project_mesh(source,2);original=manifold(old)
 inside=original^manifold(b.extrude(g['inner_clear'],.679,14))
 visible=original^manifold(b.extrude(g['inner_clear'],1.31,14))
 outside=original-manifold(b.extrude(g['allowed_outer'],-.1,16))
 # Socket roof points cannot be removed as part of an aesthetic correction.
 roofs=[shapely.box(x-(1 if f['orientation']=='portrait' else 1.95),y-(1.95 if f['orientation']=='portrait' else 1),x+(1 if f['orientation']=='portrait' else 1.95),y+(1.95 if f['orientation']=='portrait' else 1)) for x,y in g['pos']]
 roof_out=shapely.union_all(roofs).difference(g['allowed_outer']).area
 r=dict(design=f['name'],slug=f['slug'],source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),inward_material_mm3=float(inside.volume()),inward_material_above_foundation_mm3=float(visible.volume()),outward_material_mm3=float(outside.volume()),socket_roof_area_outside_source_mm2=float(roof_out),inner_edge_allowance_mm=.25,outer_edge_allowance_mm=.20,intentional_flowers_protected=True,print_submitted=False)
 for key in ['inner_clear','allowed_outer','raw','hole','protected']:(q/(key+'.wkt')).write_text(g[key].wkt)
 (q/'audit.json').write_text(json.dumps(r,indent=2)+'\n');print('AUDITED',r,flush=True)
 return r

if __name__=='__main__':
 for f,d in zip(CAT,DS):
  if len(sys.argv)==1 or f['slug'] in sys.argv[1:]:one(f,d)
