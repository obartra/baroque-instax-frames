"""Explicit source-led rail/corner carving poses; no whole-frame approval."""
import json,hashlib,sys
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.spatial import cKDTree
from paths import ROOT
from volumetric_carving_primitives import carved_lamina,swept_branch
from critic_mesh_renderer import render
from render_utils import plt
VERSION=sys.argv[1] if len(sys.argv)>1 else 'v1'
OUT=ROOT/f'build/botanical-rail-carving-{VERSION}-2026-11-22';OUT.mkdir(exist_ok=True)
P=ROOT/'quality/body-unit-contract-v2/rail-corner-extension/proposed-extension-units.json';raw=P.read_bytes();data=json.loads(raw);(OUT/'source-contract.json').write_bytes(raw)
CORRECTION=ROOT/'quality/body-unit-contract-v2/source-route-conflict-addendum/proposed-source-route-corrections.json'
correction_bytes=CORRECTION.read_bytes();(OUT/'source-route-corrections.json').write_bytes(correction_bytes)
corrections={x['id']:x for x in json.loads(correction_bytes)['units']}
if VERSION not in ['v1','v2']:
 for unit in data['units']:
  if unit['id'] in corrections:
   note=corrections[unit['id']];unit['spine_root_to_tip_px']=note['proposed_corrected_spine_px']
   if isinstance(note.get('proposed_corrected_closed_study_projection_px'),list):unit['proposed_closed_study_projection_px']=note['proposed_corrected_closed_study_projection_px']
   unit['internal_fold_paths_px']=note['proposed_corrected_secondary_fan_paths_px']
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
# Root Z, longitudinal heights above root, unequal left/right edge sections.
# Controls are authored physical carving proposals, not inferred image heights.
POSES={
'TL-U1':(4.15,[0,.5,1.25,2.3,1.65],[0,-.25,-.65,-.35,0],[0,.25,.60,.30,-.05]),
'TL-U2':(4.25,[0,.7,1.7,2.05,1.5],[0,.25,.70,.35,0],[0,-.2,-.6,-.25,.05]),
'TL-U3':(4.3,[0,.6,1.15,.75],[0,-.2,-.4,0],[0,.2,.35,.1]),
'TL-D1':(4.4,[0,.45,1.25,1.75,2.15,1.9,1.25,.9],[0,-.2,-.55,-.7,-.4,.15,.25,0],[0,.15,.4,.65,.6,.15,-.1,0]),
'TL-D2':(4.05,[0,.5,1.2,1.65,1.1],[0,-.15,-.45,-.1,0],[0,.3,.60,.2,-.1]),
'TL-LINK1':(3.6,[0,.3,.65,.40],[0,-.1,-.2,0],[0,.15,.25,0]),
'TR-U1':(4.1,[0,.6,1.3,1.85,1.4,.9],[0,.2,.45,.6,.15,0],[0,-.2,-.5,-.35,.10,0]),
'TR-D1':(4.2,[0,.4,1.05,1.65,1.8,1.25],[0,-.2,-.55,-.6,-.2,0],[0,.2,.45,.6,.25,0]),
'TR-U2':(4.05,[0,.5,1.45,2.,2.25,1.6],[0,.2,.5,.65,.2,0],[0,-.15,-.5,-.55,-.1,0]),
'TR-U3':(4.35,[0,.4,.85,.6],[0,.15,.30,0],[0,-.15,-.25,0]),
'TR-D2':(4.2,[0,.45,1.05,1.5,1.9,1.65,1.05],[0,-.2,-.5,-.6,-.25,.15,0],[0,.15,.4,.55,.35,-.1,0]),
'TR-BACK1':(3.65,[0,.5,1.1,1.35,.9],[0,.15,.35,.2,0],[0,-.2,-.45,-.2,0]),
'TR-LINK1':(3.7,[0,.35,.75,.5],[0,.2,.3,0],[0,-.1,-.25,0]),
'BL-U1':(4.1,[0,.6,1.25,1.8,1.25],[0,.2,.55,.25,0],[0,-.2,-.5,-.15,0]),
'BL-D1':(4.25,[0,.6,1.4,1.9,2.2,1.6],[0,-.2,-.5,-.65,-.2,0],[0,.25,.6,.4,.15,0]),
'BL-U2':(4.0,[0,.5,1.1,1.65,1.2],[0,-.2,-.45,-.2,0],[0,.2,.55,.3,0]),
'BL-LINK1':(3.65,[0,.25,.65,.45],[0,.15,.25,0],[0,-.1,-.25,0]),
'BR-U1':(4.15,[0,.55,1.3,1.85,1.45],[0,-.25,-.6,-.3,0],[0,.2,.5,.3,0]),
'BR-U2':(4.25,[0,.5,1.1,1.5,1.05],[0,.25,.5,.2,0],[0,-.2,-.4,-.2,0]),
'BR-M1':(4.1,[0,.65,1.5,2.,1.4,.95],[0,.15,.45,.6,.2,0],[0,-.25,-.55,-.4,-.1,0]),
'BR-D1':(4.15,[0,.5,1.25,1.8,1.6,1.05],[0,-.2,-.5,-.6,-.2,0],[0,.2,.5,.4,.15,0]),
'CL-UP1':(4.0,[0,.5,1.2,1.7,1.05],[0,.15,.45,.25,0],[0,-.2,-.5,-.2,0]),
'CL-LOW1':(4.2,[0,.6,1.4,1.85,1.3],[0,-.25,-.55,-.25,0],[0,.2,.5,.2,0]),
'CTR-IN1':(4.25,[0,.45,1.15,1.55,1.0],[0,.25,.5,.2,0],[0,-.2,-.4,-.15,0]),
'CTR-L1':(4.15,[0,.55,1.25,1.8,1.15],[0,-.2,-.5,-.25,0],[0,.2,.45,.2,0]),
'CBR-L1':(4.2,[0,.5,1.25,1.75,1.25],[0,.2,.55,.2,0],[0,-.2,-.5,-.2,0]),
'CBR-L2':(4.15,[0,.45,1.1,1.55,1.0],[0,-.2,-.45,-.2,0],[0,.2,.5,.25,0])}
records=[]
for region in ['TL','TR','BL','BR','CL','CTR','CBR','CTL']:
 folder=OUT/region;folder.mkdir(exist_ok=True);parts=[]
 branch_samples=[]
 for branch in data['units']:
  if branch.get('region','').replace('CR-top','CTR').replace('CR-bottom','CBR').replace('CL-top','CTL')!=region or branch['kind']!='BRANCHED_ROUTE':continue
  for route in branch['visible_directional_runs_px']:
   route=world(route);k=np.linspace(0,1,len(route));z=3.65+.40*np.sin(np.pi*k)+.20*k;branch_samples.extend(PchipInterpolator(k,np.c_[route,z],axis=0)(np.linspace(0,1,700)))
 branch_samples=np.array(branch_samples);branch_tree=cKDTree(branch_samples[:,:2]) if len(branch_samples) else None
 for unit in data['units']:
  if unit.get('region', '').replace('CR-top','CTR').replace('CR-bottom','CBR').replace('CL-top','CTL')!=region:continue
  ident=unit['id']
  try:
   if ident in POSES:
    if not unit.get('proposed_closed_study_projection_px'):
     if ident!='TL-D2':
      records.append({'id':ident,'status':'OPEN_FRAGMENT_REQUIRES_AUTHORED_HIDDEN_ROOT_NOT_AUTOCLOSED'});continue
     # Local proposed concealed root only, not a source-observed silhouette.
     # It lies behind the principal flower; installed views must verify that.
     unit=dict(unit);unit['proposed_closed_study_projection_px']=unit['visible_margin_runs_px'][0]+[[328,300],[328,291],[332,290]];unit['maker_concealed_root_hypothesis_px']=[[328,300],[328,291]]
    root,heights,left,right=POSES[ident];spine=unit['spine_root_to_tip_px']
    if ident=='TL-LINK1':spine=[[470,271],[490,270],[514,270],[533,269]]
    if ident=='TL-D2':spine=[[331,293],[342,290],[353,290],[361,294],[364,297],[361,299],[356,301],[355,306],[351,312],[347,313]]
    if ident=='CTR-IN1':spine=[[1133,298],[1134,272],[1140,252],[1147,231],[1147,222],[1143,215],[1136,214]]
    xy=world(spine);t=np.linspace(0,1,len(xy));xyz=np.c_[xy,root+np.interp(t,np.linspace(0,1,len(heights)),heights)];poly=shapely.Polygon(world(unit['proposed_closed_study_projection_px']));secondary=[];notes=[]
    for j,path in enumerate(unit.get('internal_fold_paths_px',[])):
     line=world(path);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))];samples=CubicSpline(k,line,bc_type='natural')(np.linspace(0,k[-1],1500));contained=poly.covers(shapely.LineString(samples));notes.append({'fold_index':j,'continuous_curve_contained':bool(contained),'used':bool(contained)})
     if contained:secondary.append(line)
    left=np.interp(t,np.linspace(0,1,len(left)),left).tolist();right=np.interp(t,np.linspace(0,1,len(right)),right).tolist()
    pose={'left':left,'right':right,'spine_rise':.22,'blade_shoulder':.43,'closure':'height','spine_parameterization':'chord','edge_section_sampling':VERSION not in ['v1','v2'],'primary_fanning':True}
    mesh,construction=carved_lamina(poly,xyz,pose,secondary,skin=.58,continuous_spine=False,authored_surface=True);mesh.export(folder/f'{ident}.stl');parts.append(mesh)
    if int(VERSION[1:])>=7 and branch_tree is not None:
     distance,index=branch_tree.query(xyz[0,:2]);branch_root=branch_samples[index].copy()
     if distance<3.0:
      if distance<.025:branch_root=branch_samples[min(index+4,len(branch_samples)-1)].copy()
      inside=xyz[0]+.22*(xyz[1]-xyz[0]);join=swept_branch(np.vstack([branch_root,xyz[0],inside]),[.58,.50,.30],[.40,.38,.24],samples=70,profile='carved');join.export(folder/f'{ident}-anatomical-root-join.stl');parts.append(join)
      construction['proposed_shared_root_join']={'branch_xyz_mm':branch_root.tolist(),'leaf_root_xyz_mm':xyz[0].tolist(),'source_xy_distance_mm':float(distance),'hidden_section_inferred':True}
     else:construction['shared_root_join_unresolved_distance_mm']=float(distance)
    records.append({'id':ident,'status':'UNAPPROVED_BUILT','authored_spine_xyz':xyz.tolist(),'pose':pose,'source_fold_checks':notes,'construction':construction});print('BUILT',ident,flush=True)
   elif unit['kind']=='BRANCHED_ROUTE':
    routes=unit['visible_directional_runs_px']
    for j,path in enumerate(routes):
     xy=world(path);t=np.linspace(0,1,len(xy));z=3.65+.40*np.sin(np.pi*t)+.20*t
     mesh=swept_branch(np.c_[xy,z],.78-.30*t,.50-.16*t,profile='carved');mesh.export(folder/f'{ident}-run-{j+1}.stl');parts.append(mesh)
    records.append({'id':ident,'status':'UNAPPROVED_BRANCH','hidden_joins_not_invented':True,'z_profile_proposed':'3.65+.40*sin(pi*t)+.20*t'})
  except Exception as e:records.append({'id':ident,'status':'FAILED_NOT_INCLUDED','error':repr(e)});print('FAILED',ident,repr(e),flush=True)
 if parts:
  fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=160)
  for ax,(label,e,a,light) in zip(axs.flat,[('front',90,-90,None),('left oblique',25,-120,None),('right oblique',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):render(ax,[(p,np.array([.6]*3)) for p in parts],e,a,width=1000,light_direction=light,relief_shadows=False);ax.set_title(label)
  fig.suptitle(region+' partial rail carving · no ground, flowers or print approval');fig.tight_layout();fig.savefig(folder/'actual-volume-views.png');plt.close(fig)
(OUT/'status.json').write_text(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'units':records,'whole_frame_ready':False,'printed':False},indent=2)+'\n')
