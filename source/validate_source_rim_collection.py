# SPDX-License-Identifier: MIT
"""Independent checks on the exact exported projects, not only build objects."""
import sys,json,hashlib
from pathlib import Path
from zipfile import ZipFile
import numpy as np
import shapely
from shapely.affinity import scale
from paths import ROOT
import build_catalog as b
from audit_frame_rail_extensions import CAT,DS,geometry
from remove_false_bottom_rails import manifold

OUT=ROOT/'build/source-rim-collection'
def one(f,d):
 q=OUT/f['slug'];r=json.loads((q/'checks.json').read_text());p=Path(r['project']);sha=hashlib.sha256(p.read_bytes()).hexdigest();assert sha==r['project_sha256']==r['slice_input_sha256']
 assert len(r['plates'])==2 and all(not x['warnings'] for x in r['plates'])
 g=geometry(f,d);s=r['natural_carving_scale'];raw=scale(g['raw'],s,s,origin=(0,0));protected=scale(g['protected'],s,s,origin=(0,0));hole=scale(g['hole'],s,s,origin=(0,0))
 inner=hole.buffer(-.25).difference(protected);outer=raw.buffer(.20).union(protected)
 mat,art,back=[b.read_project_mesh(p,i) for i in [1,2,4]];body=manifold(art);envelope=manifold(b.extrude(outer,-.1,17))
 inward=float(abs((body^manifold(b.extrude(inner,.679,17))).volume()));outward=float(abs((body-envelope).volume()))
 mat_out=float(abs((manifold(mat)-envelope).volume()));back_out=float(abs((manifold(back)-envelope).volume()))
 # Tiny residuals are bounded in aggregate, below nozzle-scale feature size.
 limit=.005 if r['changed'] else .15
 assert inward<limit and outward<limit and mat_out<limit and back_out<limit,(f['name'],inward,outward,mat_out,back_out)
 assert art.is_volume and art.is_watertight and back.is_volume and back.is_watertight and mat.is_volume and mat.is_watertight
 if r['matching_back_bytes_unchanged']:
  with ZipFile(r['source']) as z,ZipFile(p) as nz:assert z.read('3D/Objects/object_4.model')==nz.read('3D/Objects/object_4.model')
 if not r['existing_back_compatible']:
  pos=r['socket_positions_mm'];basepos=[(y,-x) for x,y in pos] if f['orientation']=='portrait' else pos
  rebuilt,loaded=b.back_geometry(f['orientation']=='portrait',raw,g['centers'],basepos)
  # Validate seating, the four retaining clips, the loaded spring carrier,
  # full film insertion, photo overlap and concealment of this changed back.
  from build_floral_rococo import finalize_and_validate
  finalize_and_validate(d,raw,g['a'],mat,art,back,loaded,pos,g['centers'],g['film'])
  r['revised_back_fit_tests']='seating, four snap retention contacts, loaded film channel,28 insertion positions, magnet cavities and source-outline concealment passed'
 r['exported_contour_audit']=dict(inward_mm3=inward,outward_mm3=outward,mat_outside_mm3=mat_out,back_outside_mm3=back_out,tolerance_mm3=limit,project_sha256=sha)
 (q/'checks.json').write_text(json.dumps(r,indent=2)+'\n');print('VERIFIED',f['name'],r['exported_contour_audit'],flush=True)

if __name__=='__main__':
 for f,d in zip(CAT,DS):
  if len(sys.argv)==1 or f['slug'] in sys.argv[1:]:one(f,d)
