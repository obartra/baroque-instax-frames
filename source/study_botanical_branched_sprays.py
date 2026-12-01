"""Source-specific branched macro-sculpture studies, no floor or print approval."""
import json,hashlib,sys,traceback
import numpy as np,trimesh as tm,shapely,manifold3d as md
from scipy.interpolate import PchipInterpolator,CubicSpline
from scipy.spatial import cKDTree
from paths import ROOT
from volumetric_carving_primitives import carved_lamina,swept_branch
from remove_false_bottom_rails import manifold,native
from critic_mesh_renderer import render
from render_utils import plt
VERSION=sys.argv[1] if len(sys.argv)>1 else 'v1'
OUT=ROOT/f'build/botanical-branched-sprays-{VERSION}-2026-11-22';OUT.mkdir(exist_ok=True)
SOURCE=ROOT/'quality/body-unit-contract-v2/proposed-body-units.json';raw=SOURCE.read_bytes();(OUT/'source-contract.json').write_bytes(raw);data=json.loads(raw)
FAN_SOURCE=ROOT/'quality/body-unit-contract-v2/upright-fanning-addendum/upright-fanning-paths.json'
fan_raw=FAN_SOURCE.read_bytes();fan_data=json.loads(fan_raw)
CORRECTIONS=ROOT/'quality/body-unit-contract-v2/source-route-conflict-addendum/proposed-upright-fanning-corrections.json'
correction_raw=CORRECTIONS.read_bytes();(OUT/'source-fanning-corrections.json').write_bytes(correction_raw)
if int(VERSION[1:])>=6:
 fixes={x['id']:x for x in json.loads(correction_raw)['paths']}
 for unit in fan_data['units']:
  for path in unit['secondary_fanning_paths']:
   if path['id'] in fixes:
    path['visible_directional_run_px']=fixes[path['id']]['proposed_rechecked_directional_run_px'];path['closed_study_projection_contains_entire_polyline']=True;path['source_recheck_applied']=True
(OUT/'source-fanning-contract.json').write_bytes(fan_raw)
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
# Each profile is an explicit proposed carving pose, not brightness-derived Z.
POSES={
 'LU-B1':([0,.6,1.55,2.35,2.75,2.20,1.7,1.05],[-.05,-.25,-.75,-.45,.1,.4,.3,.0],[.10,.25,.45,.7,.4,-.1,-.3,.1]),
 'LU-B2':([0,.6,1.20,1.10,.65],[0,-.2,-.45,-.10,.1],[0,.2,.5,.25,-.05]),
 'LU-B3':([0,.65,1.5,1.25],[.1,.35,.65,.0],[0,-.15,-.35,.05]),
 'LU-B4':([0,.4,1.1,1.9,1.45],[0,-.2,-.45,-.2,.0],[0,.3,.5,.15,-.1]),
 'LL-B1':([0,.7,1.5,2.3,2.7,2.1,1.7,1.2],[0,-.3,-.65,-.75,-.15,.15,.3,.05],[0,.15,.45,.7,.65,.1,-.2,.0]),
 'LL-B2':([0,.45,.95,.6],[0,-.2,-.35,.05],[0,.25,.45,.0]),
 'LL-B3':([0,.65,1.25,1.0],[0,-.15,-.35,0],[.05,.3,.55,.1]),
 'LL-B4':([0,.6,1.35,1.8,1.3],[0,-.25,-.55,-.1,.05],[0,.2,.5,.2,-.05]),
 'LL-B5':([0,.5,1.15,1.55,1.1],[0,-.10,-.4,-.15,.05],[0,.25,.55,.35,0]),
 'LL-B6':([0,.5,1.05,.9],[0,-.1,-.35,0],[0,.15,.4,.05]),
 'RU-B1':([0,.6,1.65,2.2,1.7,1.2,.85],[0,.1,.4,.6,.15,-.1,0],[0,-.3,-.65,-.5,-.1,.2,.0]),
 'RU-B2':([0,.5,.9],[0,-.2,0],[0,.35,.05]),
 'RU-B3':([0,.5,1.2,1.6,1.05],[0,.25,.5,.2,0],[0,-.2,-.4,-.1,0]),
 'RL-B1':([0,.4,.9,.65],[0,.2,.4,0],[0,-.15,-.35,0]),
 'RL-B2':([0,.5,1.1,.8],[0,-.15,-.3,0],[0,.25,.4,0]),
 'RL-B3':([0,.7,1.65,2.3,2.65,2.10,1.5],[0,.25,.6,.7,.2,-.15,0],[0,-.2,-.6,-.7,-.25,.10,0]),
 'RL-B4':([0,.55,1.25,.95],[0,.25,.5,0],[0,-.15,-.4,.05]),
 'RL-B5':([0,.5,1.15,.8],[0,-.1,-.4,0],[0,.25,.45,0]),
 'RL-B6':([0,.45,1.05,.85],[0,.2,.4,0],[0,-.15,-.35,0])}
report=[]
for group in ['LU','LL','RU','RL']:
 folder=OUT/group;folder.mkdir(exist_ok=True);branch=next(f for f in data['units'] if f['id']==group+'-ST1');route=world(branch['visible_directional_route_px']);n=len(route);k=np.linspace(0,1,n)
 base={'LU':[3.05,3.3,3.5,3.6,3.55,3.8,4.0,4.05],'LL':[3.1,3.2,3.45,3.6,3.75,3.9,3.7,3.4,3.5,3.75,4.0],'RU':[3.1,3.25,3.5,3.65,3.9,4.0],'RL':[3.1,3.3,3.55,3.7,3.8,3.9]}
 z=np.interp(k,np.linspace(0,1,len(base[group])),base[group]);controls=np.c_[route,z];width=.92-.30*k+.08*np.sin(np.pi*k);height=.58-.17*k;stem=swept_branch(controls,width,height,profile='ellipse' if VERSION=='v1' else 'carved');stem.export(folder/'shared-branch.stl');parts=[stem];records=[]
 sample=PchipInterpolator(k,controls,axis=0)(np.linspace(0,1,1200));tree=cKDTree(sample[:,:2])
 for ident,(offset,left,right) in POSES.items():
  if not ident.startswith(group):continue
  f=next(x for x in data['units'] if x['id']==ident);xy=world(f['spine_root_to_tip_px']);root_distance,root_idx=tree.query(xy[0]);root=sample[root_idx];root_z=root[2]+.20
  if VERSION not in ['v1','v2'] and ident=='LU-B1':xy[-2:]=world([[185,471],[174,487]])
  xyz=np.c_[xy,root_z+np.array(offset)];poly=shapely.Polygon(world(f['proposed_closed_projection_px']))
  pose={'left':left,'right':right,'spine_rise':.24 if len(xy)>5 else .16,'blade_shoulder':.45 if len(xy)>5 else .30,'closure':'height','edge_section_sampling':VERSION not in ['v1','v2','v3','v4'],'primary_fanning':VERSION not in ['v1','v2','v3']}
  secondary=[];fanning_notes=[]
  if pose['primary_fanning']:
   for path in next(x for x in fan_data['units'] if x['unit_id']==ident)['secondary_fanning_paths']:
    line=world(path['visible_directional_run_px']);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]
    continuous=CubicSpline(k,line,bc_type='natural')(np.linspace(0,k[-1],1500))
    contained=poly.covers(shapely.LineString(continuous))
    use=path['closed_study_projection_contains_entire_polyline'] and contained
    fanning_notes.append({'source_path':path['id'],'used':bool(use),'natural_cubic_entire_curve_contained':bool(contained),'unresolved_source_outline_conflict':not path['closed_study_projection_contains_entire_polyline']})
    if use:secondary.append(line)
  try:
   mesh,notes=carved_lamina(poly,xyz,pose,secondary,skin=.62,continuous_spine=not(VERSION!='v1' and ident=='LU-B1'),authored_surface=True)
   mesh.export(folder/(ident+'.stl'));parts.append(mesh)
   # Source-shared anatomical gathering, explicitly proposed where concealed.
   next_point=xyz[0]+.25*(xyz[1]-xyz[0]);join=swept_branch(np.vstack([root,xyz[0],next_point]),[.60,.48,.30],[.48,.38,.24],samples=65,sides=48,profile='ellipse' if VERSION=='v1' else 'carved');join.export(folder/(ident+'-root.stl'));parts.append(join)
   records.append({'id':ident,'status':'PROPOSED_UNAPPROVED','source_unit':f,'authored_spine_xyz_mm':xyz.tolist(),'side_pose':pose,'source_fanning_paths':fanning_notes,'root_branch_distance_mm':float(root_distance),'root_gathering_inferred':True,'mesh_sha256':hashlib.sha256((folder/(ident+'.stl')).read_bytes()).hexdigest(),'construction':notes})
   print('BUILT',ident,flush=True)
  except Exception as e:
   records.append({'id':ident,'status':'CONSTRUCTION_FAILED_NOT_INCLUDED','error':repr(e),'authored_spine_xyz_mm':xyz.tolist()});print('FAILED',ident,repr(e),flush=True)
 fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=160)
 for ax,(label,e,a,light) in zip(axs.flat,[('front',90,-90,None),('left oblique',25,-120,None),('right oblique',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low true side',5,-90,None)]):
  render(ax,[(p,np.array([.6]*3)) for p in parts],e,a,width=1100,light_direction=light,relief_shadows=False);ax.set_title(label)
 fig.suptitle(group+' · source-located branching carving study · no ground/floor · UNAPPROVED');fig.tight_layout();fig.savefig(folder/'actual-volume-views.png');plt.close(fig)
 (folder/'study.json').write_text(json.dumps({'status':'UNAPPROVED_PARTIAL_MACRO_SCULPTURE; not a whole frame or print','source_contract_sha256':hashlib.sha256(raw).hexdigest(),'branch_source':branch,'authored_branch_xyz_mm':controls.tolist(),'units':records,'ground_omitted_not_declared_empty':'Source ground and separate buds/feeders intentionally not yet built','physical_thickness_uncalibrated':True},indent=2)+'\n');report.extend(records)
(OUT/'status.json').write_text(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'studies':report,'full_master_ready':False,'printed':False},indent=2)+'\n')
