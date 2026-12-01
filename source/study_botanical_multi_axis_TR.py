"""Whole TR gathering with explicit source-located broad-face pose networks."""
import json,hashlib,sys
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline,PchipInterpolator,RBFInterpolator
from scipy.spatial import Delaunay,cKDTree
from paths import ROOT
from volumetric_carving_primitives import rounded_height_lamina
from critic_mesh_renderer import render
from render_utils import plt
VERSION=sys.argv[1] if len(sys.argv)>1 else 'v2'
OUT=ROOT/f'build/botanical-multi-axis-TR-{VERSION}-2026-11-23';OUT.mkdir(exist_ok=True)
P=ROOT/'quality/source-acanthus-whole-body-addendum-2026-11-23/frozen-TR-whole-visible-body-proposals.json';raw=P.read_bytes();data=json.loads(raw);(OUT/'source-contract.json').write_bytes(raw)
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
POSES={
'TR1-MAIN-BROAD-TURN':([2.35,2.65,3.0,3.7,4.2,4.45,5.0,4.6,4.1],.85,-.40,.20),
'TR1-FIRST-SHOULDER':([3.0,3.5,4.0,3.75],.60,-.30,.10),
'TR1-SECOND-SHOULDER':([2.6,3.05,3.6,3.4],.52,-.20,.10),
'TR2-MAIN-BLADE':([2.3,2.65,3.2,3.8,4.25,4.85,5.15,4.75,4.2],1.0,-.55,.15),
'TR2-LEFT-FLANGE':([2.8,3.35,4.0,4.65,4.15],.66,-.30,.05),
'TR2-INNER-FLANGE':([3.25,3.85,4.55,4.2],.52,-.30,.10),
'TR2-LOW-SHOULDER':([2.8,3.35,3.8,3.55],.60,-.30,.05)}
if VERSION=='v2':
 POSES.update({
 'TR1-UPPER-ROLL':([4.4,4.8,5.15,4.95,4.5,4.15],.65,.20,-.55),
 'TR1-INNER-TURN':([3.65,3.4,3.15,2.9],.50,-.20,.20),
 'TR2-UPPER-TURN':([4.8,5.2,5.1,4.6,4.3,4.0],.65,.10,-.50),
 'TR2-INNER-SCOOP':([3.45,3.65,4.15,4.5],.85,-.15,.25),
 'TR2-AXIAL-CREASE':([3.9,3.8,3.4,2.9],.22,-.10,.05)})
records=[]
for body in data['bodies']:
 ident=body['id'];outline=world(body['proposed_closed_visible_body_projection_px']);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(outline,axis=0),axis=1))];edge=CubicSpline(d,outline,bc_type='periodic')(np.linspace(0,d[-1],1200,endpoint=False));poly=shapely.Polygon(edge);assert poly.is_valid
 xy,ff=tm.creation.triangulate_polygon(poly,engine='triangle',triangle_args='pq20a.003')
 controls=[];values=[];notes=[]
 for path in body['paths']:
  pid=path['id']
  if pid not in POSES:continue
  line=world(path['source_direction_px']);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))];k/=k[-1];curve=CubicSpline(k,line,bc_type='natural');heights,width,left,right=POSES[pid];height=PchipInterpolator(k,heights);ts=np.linspace(0,1,65);pp=curve(ts);tangent=curve(ts,1);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);normal=np.c_[-tangent[:,1],tangent[:,0]]
  for j,t in enumerate(ts):
   for side in [-1,-.5,0,.5,1]:
    point=pp[j]+normal[j]*width*side
    if not poly.contains(shapely.Point(point)):continue
    controls.append(point);values.append(height(t)+(left if side<0 else right)*abs(side)**1.5*np.sin(np.pi*t)**.7)
  notes.append({'id':pid,'path_px':path['source_direction_px'],'authored_z_mm':heights,'half_width_mm':width,'left_right_section_delta_mm':[left,right]})
 rbf=RBFInterpolator(np.asarray(controls),np.asarray(values),kernel='thin_plate_spline',smoothing=.5);z=rbf(xy);assert z.min()>1.0 and z.max()<6.0,(z.min(),z.max())
 mesh=rounded_height_lamina(np.c_[xy,z],ff,.65);mesh.export(OUT/f'{ident}-whole-gathering.stl');np.savez_compressed(OUT/f'{ident}-authored-middle.npz',vertices=np.c_[xy,z],faces=ff)
 fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
 for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
  render(ax,[(mesh,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
 fig.suptitle(ident+' · whole network of broad authored faces · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/f'{ident}-actual-views.png');plt.close(fig)
 records.append({'id':ident,'pose_controls':notes,'surface_z_range_mm':[float(z.min()),float(z.max())],'mesh_sha256':hashlib.sha256((OUT/f'{ident}-whole-gathering.stl').read_bytes()).hexdigest()});print(ident,flush=True)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED source-specific multi-axis whole-body study','source_sha256':hashlib.sha256(raw).hexdigest(),'bodies':records,'no_texture_or_source_luminance_used':True,'printed':False,'open':['Whole source anatomy/returns and fold/ground/root order need independent visual review','Only bounded authored thin volume; no toolpath or physical validation']},indent=2)+'\n')
