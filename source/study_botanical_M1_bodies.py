"""Whole source-owned M1 rear acanthus bodies; all sections authored, no image Z."""
import json,hashlib
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline,PchipInterpolator,RBFInterpolator
from paths import ROOT
from volumetric_carving_primitives import rounded_height_lamina
from harmonic_carving_fem_barycentric import harmonic_blade
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-M1-whole-bodies-v1-2026-11-23';OUT.mkdir(exist_ok=True)
P=ROOT/'quality/source-M1-rear-acanthus-2026-11-23/frozen-M1-whole-visible-body-proposals.json';raw=P.read_bytes();data=json.loads(raw);(OUT/'source-contract.json').write_bytes(raw)
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
POSES={
'B-P1':([4.4,4.8,5.2,5.7,6.2,6.5,6.4,6.0,5.7],1.0,-.4,.15),
'B-P2':([3.4,4.4,5.1,5.8,6.6,7.0,6.7,6.2,5.5],1.2,-.5,.15),
'B-S1':([4.5,4.9,5.5,5.2],.85,-.35,.10),
'B-S2':([4.7,5.3,5.8,6.2,6.4,5.9],.85,-.35,.15),
'B-F1':([4.6,5.2,5.8,6.2,6.6,6.2],.85,.20,-.45),
'B-F2':([4.7,5.1,5.65,6.0,5.8],.70,.10,-.35),
'C-P1':([4.5,4.7,5.0,5.7,5.9,5.6],1.15,-.40,.15),
'C-P2':([3.8,4.4,4.9,5.6,6.0,6.3,6.0,5.6],1.05,-.45,.20),
'C-S1':([4.7,5.4,6.2,6.0],.85,-.35,.10),
'C-S2':([4.65,5.1,5.4,5.1],.80,-.35,.15),
'C-F1':([4.0,4.5,4.9,5.5,6.1,6.2,5.8],.75,.25,-.40),
'C-F2':([4.2,4.6,4.9,4.5,3.8],.85,-.10,.15)}
records=[]
for body in data['units']:
 ident=body['id'];edge=world(body['study_visible_body_projection_px']);poly=shapely.Polygon(edge);assert poly.is_valid
 notes=[]
 if ident=='M1-A':
  main=next(p for p in body['paths'] if p['id']=='A-P1');z=[4.6,4.9,5.5,6.0,6.7,7.0,7.2,6.8,6.2,5.9];left=[0,.15,.4,.8,.5,.2,-.2,-.4,-.25,0];right=[0,-.15,-.4,-.7,-.5,-.1,.4,.5,.35,0]
  mesh,note,chart=harmonic_blade(poly,np.c_[world(main['path_px']),z],left,right,skin=.8);np.savez_compressed(OUT/f'{ident}-authored-chart.npz',xy=chart[0],faces=chart[1],u=chart[2],v=chart[3],z=chart[4]);notes=[note]
 else:
  d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(edge,axis=0),axis=1))];edge=CubicSpline(d,edge,bc_type='periodic')(np.linspace(0,d[-1],1600,endpoint=False));poly=shapely.Polygon(edge);assert poly.is_valid
  xy,ff=tm.creation.triangulate_polygon(poly,engine='triangle',triangle_args='pq20a.003');controls=[];values=[]
  for path in body['paths']:
   pid=path['id'];line=world(path['path_px']);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))];k/=k[-1];curve=CubicSpline(k,line,bc_type='natural');heights,width,left,right=POSES[pid];height=PchipInterpolator(k,heights);ts=np.linspace(0,1,65);pp=curve(ts);tangent=curve(ts,1);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);normal=np.c_[-tangent[:,1],tangent[:,0]]
   for j,t in enumerate(ts):
    for side in [-1,-.5,0,.5,1]:
     p=pp[j]+normal[j]*width*side
     if not poly.contains(shapely.Point(p)):continue
     controls.append(p);values.append(height(t)+(left if side<0 else right)*abs(side)**1.5*np.sin(np.pi*t)**.7)
   notes.append({'id':pid,'source_classification':path['classification'],'source_path_px':path['path_px'],'author_z_mm':heights,'half_section_width_mm':width,'unequal_side_z_mm':[left,right]})
  field=RBFInterpolator(np.asarray(controls),np.asarray(values),kernel='thin_plate_spline',smoothing=1.0);z=field(xy);assert z.min()>2.0 and z.max()<8.0,(ident,z.min(),z.max());mesh=rounded_height_lamina(np.c_[xy,z],ff,.8);np.savez_compressed(OUT/f'{ident}-authored-middle.npz',vertices=np.c_[xy,z],faces=ff)
 mesh.export(OUT/f'{ident}-whole-body.stl')
 fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
 for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
  render(ax,[(mesh,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
 fig.suptitle(ident+' · complete visible-body sculptural proposal · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/f'{ident}-actual-views.png');plt.close(fig)
 records.append({'id':ident,'author_poses':notes,'mesh_sha256':hashlib.sha256((OUT/f'{ident}-whole-body.stl').read_bytes()).hexdigest(),'source_complete_hidden_outline_is_null':True});print(ident,flush=True)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED M1 whole visible-body studies replacing source-route-as-tube error','source_sha256':hashlib.sha256(raw).hexdigest(),'bodies':records,'no_image_luminance':True,'printed':False,'open':['Full anatomy/3D returns/continuous faces and no inflated or panel forms need independent review','Source contact margins are visible study projections, not measured concealed backs','Installed FUL/FUT/ground/root relationships and manufacture unproved']},indent=2)+'\n')
