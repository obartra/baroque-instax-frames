"""Previously omitted source fragments, with explicitly authored hidden joins."""
import json,hashlib
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline
from paths import ROOT
from volumetric_carving_primitives import carved_lamina,swept_branch
from model_clustered_seedhead import triangulated_volume
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-junction-completions-v1-2026-11-23';OUT.mkdir(exist_ok=True)
PATHS=[ROOT/'quality/body-unit-contract-v2/rail-corner-extension/proposed-extension-units.json',ROOT/'quality/historical-body-trace-botanical-2026-11-22/single-unit-traces.json',ROOT/'quality/body-unit-contract-v2/proposed-body-units.json'];sources=[json.loads(p.read_text()) for p in PATHS]
for i,p in enumerate(PATHS):(OUT/f'source-contract-{i}.json').write_bytes(p.read_bytes())
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
parts=[];records=[]
# In assembly coordinates, not isolated high staging coordinates.
z_controls={'FUT-ROOT':[[3.8,3.0,2.5],[3.8,3.2,2.9]],'FTR-ROOT':[[3.2,2.8,2.4,2.1],[3.0,2.65,2.35]],'FBS-ROOT':[[2.6,2.3,2.0]],'LL-BUD-FEEDER':[[2.3,2.45,2.7],[2.4,2.6],[2.3,2.6]]}
for unit in sources[0]['units']:
 ident=unit['id']
 if ident not in z_controls:continue
 for j,line in enumerate(unit['visible_directional_runs_px']):
  xy=world(line);t=np.linspace(0,1,len(xy));z=z_controls[ident][j];w=.34-.09*t;h=.27-.06*t;mesh=swept_branch(np.c_[xy,z],w,h,profile='carved');path=OUT/f'{ident}-{j+1}.stl';mesh.export(path);parts.append(mesh);records.append({'id':f'{ident}-{j+1}','source_route_px':line,'author_z_mm':z,'hidden_route_completion':False})
leaf=next(u for u in sources[1]['units'] if u['id']=='FUL-BEHIND');runs=leaf['observed_boundary_runs_px'];outline=runs[0]+[[190,387]]+runs[1]+leaf['proposed_hidden_completion_px'][1:];poly=shapely.Polygon(world(outline));assert poly.is_valid
spine=world(leaf['spine_root_to_tip_px']);xyz=np.c_[spine,[2.2,2.55,2.85,2.6]];pose={'left':[0,-.20,-.35,-.05],'right':[0,.25,.35,.05],'spine_rise':.16,'blade_shoulder':.22,'closure':'height','edge_section_sampling':True,'spine_parameterization':'chord','occluded_root_anchor_outside_visible_face':True,'primary_fanning':True}
# Unequal authored fanning locators inside the observed partial blade. Their
# flow is a proposal, not recovered hidden leaf anatomy.
secondary=[world([[154,404],[168,397],[184,400],[199,404]]),world([[158,399],[168,390],[177,383]])]
mesh,notes=carved_lamina(poly,xyz,pose,secondary,skin=.55,authored_surface=True);mesh.export(OUT/'FUL-BEHIND.stl');parts.append(mesh);records.append({'id':'FUL-BEHIND','visible_source_runs_px':runs,'author_occluded_connector_px':[[187,384],[190,387],[194,391]],'source_proposed_hidden_completion_px':leaf['proposed_hidden_completion_px'],'construction':notes,'hidden_completion_not_observed':True})
boss=next(u for u in sources[2]['units'] if u['id']=='S02-CENTRE');outline=np.array(boss['observed_outline_run_px'],float);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(outline,axis=0),axis=1))];p=world(CubicSpline(d,outline,bc_type='periodic')(np.linspace(0,d[-1],500,endpoint=False)));poly=shapely.Polygon(p);center=np.array(poly.centroid.coords[0]);scale=(np.array(poly.bounds[2:])-poly.bounds[:2])/2
def rho(xy):return np.clip(np.linalg.norm((xy-center)/scale,axis=1),0,1)
def upper(xy):
 r=rho(xy);z=3.35+.85*np.maximum(1-r*r,0)**.7
 # Actual shallow longitudinal throat crease, identity intentionally uncertain.
 z-=.10*np.exp(-((xy[:,0]-center[0])/.16)**2)*np.maximum(1-r,0)
 return z
mesh=triangulated_volume(poly,upper,lambda p:np.full(len(p),3.0),.055);mesh.export(OUT/'S02-CENTRE.stl');parts.append(mesh)
root=world(boss['spine_root_to_tip_px']);mesh=swept_branch(np.c_[root,[2.25,2.9,3.3]],[.24,.30,.23],[.20,.24,.18],profile='carved');mesh.export(OUT/'S02-CENTRE-throat.stl');parts.append(mesh);records.append({'id':'S02-CENTRE','identity':'source small ovoid/boss, not species identified','hidden_throat_depth_inferred':True})
fig,axs=plt.subplots(1,3,figsize=(14,6),dpi=170)
for ax,e,a in zip(axs,[90,25,-25],[-90,-120,-60]):render(ax,[(p,np.array([.6]*3)) for p in parts],e,a,width=1200,relief_shadows=False)
fig.suptitle('Previously omitted junction proposals · spatially separated, no whole approval');fig.tight_layout();fig.savefig(OUT/'actual-volume-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED source-visible fragment completion study','source_sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in PATHS},'units':records,'printed':False,'open_issues':['Installed roots/occlusions must be checked with whole master','No support/skin calibration or union/fit approval']},indent=2)+'\n')
