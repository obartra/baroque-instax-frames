"""Whole-body conservation alternative; not an inherited or new approval.

Compare integrated legacy medium carving at reduced relief depth with selected
new volumetric blades/flowers. It tests a different composition strategy after
the all-new sparse assembly failed. It is not ready for printing/publication.
"""
import json,hashlib
import numpy as np,trimesh as tm,shapely,manifold3d as md
from scipy.interpolate import splprep,splev
from paths import ROOT
from build_catalog import extrude
from remove_false_bottom_rails import manifold,native
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-conserved-body-v1-2026-11-23';OUT.mkdir(exist_ok=True);B=ROOT/'build';SOURCE=B/'continuous-rim-2026-11-22/botanical-garland/front-ornament.stl';old=tm.load(SOURCE);old.vertices[:,2]=.68+(old.vertices[:,2]-.68)*.55;body=manifold(old);boundary=json.loads((B/'volumetric-botanical-v15-2026-11-22/source-flower-boundaries.json').read_text())
H=shapely.box(-39.137339055794,-27.145922746781,39.137339055794,27.523605150215);regions=[]
for f in boundary['flowers']:
 p=np.array(f['outline_px']);sp,_=splprep(p.T,s=.15,per=True);p=np.array(splev(np.linspace(0,1,2000,endpoint=False),sp)).T;xy=np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691];regions.append(shapely.Polygon(xy).buffer(.35))
# Reuse only a declared low-ground hypothesis within the principal flower
# ownership zone. Never leave a full flower-shaped low floor over the gray mat.
G=tm.load(B/'botanical-recarved-whole-study-v2-2026-11-23/proposed-low-ground.stl');ground=manifold(G)
for region in regions:
 cut=manifold(extrude(region,.67,15));oldground=(body^cut)^ground;body=(body-cut)+oldground
# The source-aligned profile is an independent separate architecture component.
rim=tm.load(B/'continuous-rim-2026-11-22/botanical-garland/reference-rim.stl');body=body+manifold(rim);base=native(body);base.export(OUT/'conserved-medium-carving-body.stl');parts=[base];records=[]
for group in ['LU','LL','RU','RL']:
 for p in sorted((B/'botanical-branched-sprays-v6-2026-11-22'/group).glob('*.stl')):
  m=tm.load(p);m.apply_translation([0,0,-1.45]);parts.append(m);records.append({'path':str(p),'z_translation':-1.45})
p=B/'botanical-body-blade-studies-v7-2026-11-22/CL-E1/isolated-master.stl';m=tm.load(p);m.apply_translation([0,0,-1.4]);parts.append(m);records.append({'path':str(p),'z_translation':-1.4})
for i in [1,2]:
 for p in [B/f'volumetric-botanical-v15-2026-11-22/flower-{i}-continuous-corolla.stl',B/f'botanical-carved-centres-v3-2026-11-22/flower-{i}-seedhead.stl',B/f'botanical-recarved-whole-study-v2-2026-11-23/flower-{i}-proposed-calyx.stl']:
  parts.append(tm.load(p));records.append({'path':str(p),'z_translation':0})
mat=tm.load(B/'botanical-recarved-whole-study-v2-2026-11-23/gray-mat-reserve-only.stl');assembly=tm.util.concatenate(parts);assembly.export(OUT/'raw-alternative-assembly.ply')
for name,e,a,l in [('front-clay',90,-90,None),('front-material',90,-90,None),('left-oblique',25,-120,None),('right-oblique',25,-60,None),('bottom-oblique',15,-90,None),('reverse-rake',90,-90,[.94,0,.342]),('underside',-30,-60,None)]:
 color=np.array([.075,.073,.070]) if name=='front-material' else np.array([.6]*3);scene=[(m,color) for m in parts]+[(mat,np.array([.47]*3) if name=='front-material' else np.array([.68]*3))];fig,ax=plt.subplots(figsize=(10,9),dpi=160);render(ax,scene,e,a,width=1500,light_direction=l,relief_shadows=False);ax.set_title('Botanical conservation alternative · UNAPPROVED · '+name);fig.tight_layout();fig.savefig(OUT/f'{name}.png');plt.close(fig);print(name,flush=True)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED alternative after sparse whole assembly failed; no geometry/physical approval','legacy_source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'legacy_z_scale':.55,'legacy_min_z_pivot':.68,'legacy_relieved_medium_carving_not_a_source_of_historical_depth_truth':True,'new_components':records,'principle':'Conserve connected fine/medium carving while testing explicit separate primary blades; compare actual source/whole views, reject duplicate/flat/columnar forms','known_open':['Source ownership/remnants at major flower junctions','Existing small bloom/bud native primary form not newly approved','Possible duplicated blade/root layers and retained contour columns','No connectivity, interference, toolpath or physical validation'],'printed':False},indent=2)+'\n')
