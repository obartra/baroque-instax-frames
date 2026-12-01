"""Local shell scroll, throat and foliate attachment poses. Unapproved."""
import sys,json,hashlib
import numpy as np,trimesh as tm,shapely
from paths import ROOT
from volumetric_carving_primitives import carved_lamina,swept_branch
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-shell-accessories-v1-2026-11-22';OUT.mkdir(exist_ok=True)
A=ROOT/'quality/body-unit-contract-v2/S01-incremental-contract-corrected.json';B=ROOT/'quality/body-unit-contract-v2/proposed-body-units.json';units=json.loads(A.read_text())['units']+json.loads(B.read_text())['units'];(OUT/'source-S01.json').write_bytes(A.read_bytes());(OUT/'source-S02.json').write_bytes(B.read_bytes())
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
POSES={'S01-LSC':([3.8,4.4,5.15,5.65,5.2],[0,-.25,-.50,-.2,0],[0,.25,.50,.15,0]),'S01-RSC':([3.8,4.4,5.2,5.6,5.25,4.9],[0,.2,.50,.25,-.1,0],[0,-.25,-.45,-.2,.1,0]),'S01-ROOT':([3.8,4.35,4.65],[0,-.20,0],[0,.25,.10]),'S02-LSC':([3.8,4.25,4.9,5.4,5.0],[0,.25,.45,.1,0],[0,-.2,-.5,-.15,0]),'S02-RSC':([3.8,4.55,5.3,4.95],[0,-.25,-.5,0],[0,.25,.5,.1]),'S02-LV1':([4.0,4.35,4.85,5.4,5.75,5.35],[0,.2,.55,.35,-.1,0],[0,-.25,-.5,-.2,.15,0])}
records=[];groups={}
for unit in units:
 ident=unit['id']
 if ident not in POSES:continue
 try:
  xyz=world(unit['spine_root_to_tip_px']);z,left,right=POSES[ident];t=np.linspace(0,1,len(xyz));xyz=np.c_[xyz,np.interp(t,np.linspace(0,1,len(z)),z)];left=np.interp(t,np.linspace(0,1,len(left)),left);right=np.interp(t,np.linspace(0,1,len(right)),right);poly=shapely.Polygon(world(unit['proposed_closed_projection_px']));pose={'left':left.tolist(),'right':right.tolist(),'spine_rise':.20,'blade_shoulder':.40,'closure':'height','edge_section_sampling':True,'spine_parameterization':'chord','occluded_root_anchor_outside_visible_face':True};mesh,notes=carved_lamina(poly,xyz,pose,skin=.65,authored_surface=True);mesh.export(OUT/f'{ident}.stl');records.append({'id':ident,'pose':notes,'status':'UNAPPROVED_BUILT'});groups.setdefault(ident[:3],[]).append(mesh);print('BUILT',ident,flush=True)
 except Exception as e:records.append({'id':ident,'status':'FAILED_NOT_INCLUDED','error':repr(e)});print('FAILED',ident,repr(e),flush=True)
for group,parts in groups.items():
 fig,axs=plt.subplots(1,3,figsize=(13,5),dpi=160)
 for ax,e,a in zip(axs,[90,25,-25],[-90,-120,-60]):render(ax,[(p,np.array([.6]*3)) for p in parts],e,a,width=1000,relief_shadows=False)
 fig.suptitle(group+' separate scroll/root master studies · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/f'{group}-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'source_hashes':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [A,B]},'units':records,'whole_frame_ready':False,'printed':False},indent=2)+'\n')
