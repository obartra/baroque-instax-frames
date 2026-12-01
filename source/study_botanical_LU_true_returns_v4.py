"""LU complete-body control with explicit 3D outside-lobe returns.

Visible-body coverage/interior detail retained from the declared field study;
the source exterior margin is a shoulder, not a vertical cut-through boundary.
The terminal sheet turns inward below it. All new sections are artist inference.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import PchipInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-LU-true-returns-v4-surface-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-LU-faired-margins-v3-surface-2026-11-23/LU-authored-middle.npz';d=np.load(p);v=d['vertices'].copy();ff=d['faces'];xy=v[:,:2];f=.0944206008583691
c=ROOT/'quality/source-LU-whole-body-2026-11-23/frozen-LU-connected-visible-body-proposal.json';contract=json.loads(c.read_text())
world=lambda a:np.c_[(np.asarray(a)[:,0]-627)*f,(628-np.asarray(a)[:,1])*f]
poly=shapely.Polygon(world(contract['study_visible_body_projection_px']))
run=next(x for x in contract['boundary_segments'] if x['id']=='LU-outward-lobes')
line=shapely.LineString(world(run['path_px']));points=shapely.points(xy);s=shapely.line_locate_point(line,points);closest=shapely.get_coordinates(shapely.line_interpolate_point(line,s));delta=xy-closest;distance=np.linalg.norm(delta,axis=1);full=shapely.distance(points,poly.boundary)
tangent=shapely.get_coordinates(shapely.line_interpolate_point(line,np.minimum(s+.03,line.length)))-shapely.get_coordinates(shapely.line_interpolate_point(line,np.maximum(s-.03,0)))
tangent/=np.maximum(np.linalg.norm(tangent,axis=1,keepdims=True),1e-12);normal=np.c_[-tangent[:,1],tangent[:,0]]
test=closest+normal*.01;inside=shapely.contains_xy(poly,test[:,0],test[:,1]);normal[~inside]*=-1
normal=np.where((distance>1e-7)[:,None],delta/np.maximum(distance[:,None],1e-12),normal)
def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
width=.40+.15*np.sin(np.pi*s/line.length)
q=np.clip(distance/width,0,1)
weight=smooth(s/.6)*smooth((line.length-s)/.6)*(abs(distance-full)<1e-7)
weight*=smooth((1-q)/.05)
# The actual furthest projection now occurs at q=.25 and follows the same
# original visible source contour. The terminal edge q=0 folds inside/down.
new_distance=width*PchipInterpolator([0,.25,.60,1],[.30,0,.48,1])(q)
v[:,:2]+=normal*((new_distance-distance)*weight)[:,None]
v[:,2]+=weight*PchipInterpolator([0,.25,.60,1],[-.52,-.10,.10,0])(q)
mesh=tm.Trimesh(v,ff,process=False);np.savez_compressed(OUT/'LU-authored-middle.npz',vertices=v,faces=ff);mesh.export(OUT/'LU-open-middle.ply');display=tm.Trimesh(v,np.vstack([ff,ff[:,::-1]]),process=False)
fig,axs=plt.subplots(2,3,figsize=(12,12),dpi=150)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside OPEN',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(display,np.array([.6]*3))],e,a,width=850,light_direction=l);ax.set_title(name)
fig.suptitle('LU V4 outside lobes turn around source contour · OPEN / UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'OPEN new artist 3D lobe-return proposal; no inherited approval','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source_contract_sha256':hashlib.sha256(c.read_bytes()).hexdigest(),'selected_source_run':'LU-outward-lobes only, with continuous attenuation at the feeder and root ends. Other boundary runs/upper gray return unchanged.','sections':'Variable .40–.55mm whole return region, q=d/W; XY normal position q→[.30,0,.48,1] at q[0,.25,.60,1], Z offset[-.52,-.10,.10,0]mm. This is new intentional 3D margin geometry, not recovered source depth.','changed_vertices':int(np.count_nonzero(weight)),'max_delta_Z_mm':float(abs(v[:,2]-d['vertices'][:,2]).max()),'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
