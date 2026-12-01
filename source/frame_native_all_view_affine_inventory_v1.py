"""Generic inputs for the exercised all-view affine inventory; math unchanged."""
from pathlib import Path
import sys,json,hashlib,gzip
import numpy as np
import shapely
from shapely.validation import explain_validity
R=Path('/Users/os/repos/baroque-instax-frames');sys.path.insert(0,str(R/'source'))
import frame_native_full_slab_film_mask_cached_v2 as c
import frame_native_oblique_film_mask as m
import argparse
p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--bank',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
config=args.config.resolve();bank=args.bank.resolve();out=args.output.resolve();k=json.loads(config.read_text());j=json.loads(bank.read_text());out.mkdir(exist_ok=False)
rows=[];views=[]
for vi,(name,e,a) in enumerate(k['views']):
 eye,u,v=m.camera(e,a);A=np.array([[u[0],u[1]],[v[0],v[1]]]);assert abs(np.linalg.det(A))>0
 ids=[]
 for r in j['groups']:
  p=c.loadgeom(r['full_footprint']);assert p.is_valid;q=m.project_plane(p,r['bottom_installed_mm'],u,v)
  row=dict(view_index=vi,view=name,group_id=r['group_id'],TOP_native_mm=r['TOP_native_mm'],HEIGHT_actual_mm=r['HEIGHT_actual_mm'],eligible=r['eligible_whole_slab'],source_footprint=r['full_footprint'],original_valid=True,affine_image_valid=bool(q.is_valid),validity=explain_validity(q))
  if not q.is_valid:
   raw=q.wkb;f=out/f'VIEW-{vi}-GROUP-{r["group_id"]}-RAW-INVALID-AFFINE.wkb.gz';f.write_bytes(gzip.compress(raw,mtime=0));row['raw_invalid_affine']={**m.binding(f),'uncompressed_WKB_sha256':hashlib.sha256(raw).hexdigest()}
   if r['eligible_whole_slab']:ids.append(r['group_id'])
  rows.append(row)
 views.append(dict(view_index=vi,name=name,elevation=e,azimuth=a,eye=eye.tolist(),u=u.tolist(),v=v.tolist(),affine_determinant=float(np.linalg.det(A)),all_groups=len(j['groups']),eligible_numerically_unprojectable_group_ids=ids))
 print('AFFINE_VIEW',vi,name,'UNPROJECTABLE',ids,flush=True)
assert len(rows)==len(k['views'])*len(j['groups'])
(out/'REPORT.json').write_text(json.dumps(dict(status='COMPLETE_SAVED_ALL_VIEW_ALL_GROUP_AFFINE_VALIDITY_MAP_NOT_MASK_APPROVAL',producer=m.binding(Path(__file__)),config=m.binding(config),bank=m.binding(bank),views=views,rows=rows,repair_performed=False,geometry_or_native_regenerated=False,scope='All fixed views/groups before any new subset mask. Raw invalid floating-point affine images retained. Nonsingular affine maps preserve validity in exact arithmetic; this does not certify rounded images or physical geometry.',print_authorized=False),indent=2)+'\n')
