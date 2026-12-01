"""Authored source-located companion flowers, explicit hidden attachment studies."""
import json,hashlib,sys
import numpy as np,trimesh as tm,shapely,manifold3d as md
from paths import ROOT
from volumetric_carving_primitives import carved_lamina,swept_branch
from remove_false_bottom_rails import manifold,native
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-companion-flowers-v3-2026-11-22';OUT.mkdir(exist_ok=True)
P=ROOT/'quality/body-unit-contract-v2/rail-corner-extension/proposed-extension-units.json';raw=P.read_bytes();data=json.loads(raw);(OUT/'source-contract.json').write_bytes(raw)
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
# Authored root, mid-cup, convex shoulder and returned terminal heights.
POSES={
'FUT-P1':([4.95,5.10,6.55,6.95],[0,-.25,-.60,-.1],[0,.20,.65,.15]),
'FUT-P2':([5.05,5.25,6.85,7.10],[0,.25,.55,.2],[0,-.25,-.50,-.05]),
'FUT-P3':([5.05,5.40,6.45],[0,-.35,-.15],[0,.50,.1]),
'FUT-P4':([4.95,5.15,6.30,5.85],[0,.25,.55,.1],[0,-.20,-.45,-.15]),
'FTR-P1':([4.70,5.20,6.25],[0,-.25,-.10],[0,.40,.15]),
'FTR-P2':([4.75,5.40,6.65],[0,.30,.10],[0,-.30,-.10]),
'FTR-P3':([4.80,5.15,5.95],[0,-.25,0],[0,.30,.10]),
'FTR-P4':([4.75,5.05,6.05],[0,.30,.15],[0,-.30,0]),
'FTR-P5':([4.65,4.95,5.75],[0,-.20,0],[0,.40,.15]),
'FTR-P6':([4.70,5.15,6.05],[0,.25,0],[0,-.35,-.10]),
'FTR-P7':([4.75,5.10,5.90],[0,-.25,-.05],[0,.30,.15]),
'FBS-P1':([4.55,4.90,6.15],[0,-.25,0],[0,.35,.15]),
'FBS-P2':([4.65,5.10,6.30],[0,.30,.05],[0,-.30,-.05]),
'FBS-P3':([4.60,5.05,5.80],[0,-.25,0],[0,.30,.1]),
'FBS-P4':([4.55,4.90,5.75],[0,.30,.10],[0,-.25,0]),
'FBS-P5':([4.50,4.85,5.85],[0,-.30,-.05],[0,.35,.1]),
'FBS-P6':([4.55,5.0,5.95],[0,.25,0],[0,-.30,-.10]),
'BLR-P1':([4.50,5.25,6.70],[0,.20,0],[0,-.25,.10]),
'BLR-P2':([4.55,5.50,7.00],[0,-.35,.1],[0,.30,0]),
'BLR-P3':([4.60,5.70,7.20],[0,.30,.1],[0,-.35,0]),
'BLR-P4':([4.55,5.60,6.90],[0,-.30,0],[0,.25,.1]),
'BLR-P5':([4.50,5.25,6.40],[0,.30,.1],[0,-.25,0]),
'BLR-P6':([4.45,5.00,6.30],[0,-.25,0],[0,.30,.1]),
'BLR-P7':([4.50,5.15,6.55],[0,.25,.1],[0,-.30,0])}
records=[]
for group in ['FUT','FTR','FBS','BLR']:
 folder=OUT/group;folder.mkdir(exist_ok=True);parts=[]
 for unit in data['units']:
  ident=unit['id']
  if ident not in POSES or not ident.startswith(group):continue
  try:
   spine=unit['spine_root_to_tip_px']
   if ident=='FTR-P3':spine=[[1082,269],[1105,267],[1123,267]]
   xy=world(spine);z,left,right=POSES[ident];t=np.linspace(0,1,len(xy));z=np.interp(t,np.linspace(0,1,len(z)),z);left=np.interp(t,np.linspace(0,1,len(left)),left);right=np.interp(t,np.linspace(0,1,len(right)),right);xyz=np.c_[xy,z];poly=shapely.Polygon(world(unit['proposed_closed_study_projection_px']));secondary=[world(p) for p in unit.get('internal_fold_paths_px',[])]
   pose={'left':left.tolist(),'right':right.tolist(),'spine_rise':.12,'blade_shoulder':.23,'closure':'height','occluded_root_anchor_outside_visible_face':True,'spine_parameterization':'chord','edge_section_sampling':True,'primary_fanning':False}
   mesh,notes=carved_lamina(poly,xyz,pose,secondary,skin=.62,continuous_spine=False,authored_surface=True);mesh.export(folder/f'{ident}.stl');parts.append(mesh);records.append({'id':ident,'status':'UNAPPROVED_BUILT','pose':notes,'hidden_root_inferred':True});print('BUILT',ident,flush=True)
  except Exception as e:records.append({'id':ident,'status':'FAILED_NOT_INCLUDED','error':repr(e)});print('FAILED',ident,repr(e),flush=True)
 if parts:
  fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=160)
  for ax,(label,e,a,light) in zip(axs.flat,[('front',90,-90,None),('left oblique',25,-120,None),('right oblique',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):render(ax,[(p,np.array([.6]*3)) for p in parts],e,a,width=1000,light_direction=light,relief_shadows=False);ax.set_title(label)
  fig.suptitle(group+' petal studies · centres/roots not yet installed · UNAPPROVED');fig.tight_layout();fig.savefig(folder/'actual-volume-views.png');plt.close(fig)
(OUT/'status.json').write_text(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'units':records,'whole_frame_ready':False,'printed':False},indent=2)+'\n')
