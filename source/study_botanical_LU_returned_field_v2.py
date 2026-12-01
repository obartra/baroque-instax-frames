"""LU comparative control: authored finite margin returns on legacy field.

Not an accepted carving. Changes are explicit new sections, rather than
pretending that low background values are already the solid carving edge.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import RegularGridInterpolator
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-LU-returned-field-v2-surface-2026-11-23';OUT.mkdir(exist_ok=True)
B=ROOT/'build/botanical-LU-field-lamina-v1-2026-11-23'
contract=ROOT/'quality/source-LU-whole-body-2026-11-23/frozen-LU-connected-visible-body-proposal.json'
record=json.loads(contract.read_text());edge=np.asarray(record['study_visible_body_projection_px'],float)
poly=shapely.Polygon(edge);f=.0944206008583691
fieldpath=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy'
field=np.load(fieldpath);interp=RegularGridInterpolator((np.arange(1254),np.arange(1254)),field)
d=np.load(B/'raw-integrated-exact-top.npz');v=d['vertices'].copy();ff=d['faces'];xy=np.c_[v[:,0]/f+627,628-v[:,1]/f]
# Densely parameterized original boundary. Its orientation fixes inward normal;
# local width clips each proposed section before it crosses the opposite edge.
boundary=[]
for a,b in zip(edge[:-1],edge[1:]):
 for t in np.linspace(0,1,max(1,int(np.ceil(np.linalg.norm(b-a)*2))),endpoint=False):boundary.append(a+t*(b-a))
boundary=np.asarray(boundary);tangent=np.roll(boundary,-2,axis=0)-np.roll(boundary,2,axis=0);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
normal=np.c_[-tangent[:,1],tangent[:,0]]
if not poly.exterior.is_ccw:normal=-normal
width=np.full(len(boundary),.65/f)
for _ in range(12):
 anchor=boundary+normal*width[:,None]
 inside=shapely.contains_xy(poly,anchor[:,0],anchor[:,1]);width[~inside]*=.72
anchor=boundary+normal*width[:,None]
height=interp(anchor[:,::-1]);height=gaussian_filter1d(height,1.2,mode='wrap')
# Main body/returned margin: edge is .42mm below its inner shoulder, with
# zero derivative at the shoulder. This is a declared artistic proposal.
# Do not alter the inferred root closure or ambiguous feeder-side interface.
distance,index=cKDTree(boundary).query(xy);q=np.clip(distance/width[index],0,1)
w=(1-q)**2*(1+2*q)
protected=((xy[:,1]>612)&(xy[:,0]>129))|((xy[:,0]<100)&(xy[:,0]>81)&(xy[:,1]>484)&(xy[:,1]<563))
w[protected]=0
target=height[index]-.42*(1-q)**2
v[:,2]+=w*(target-v[:,2])
mesh=tm.Trimesh(v,ff,process=False);np.savez_compressed(OUT/'LU-authored-middle.npz',vertices=v,faces=ff)
mesh.export(OUT/'LU-open-middle.ply');display=tm.Trimesh(v,np.vstack([ff,ff[:,::-1]]),process=False)
fig,axs=plt.subplots(2,3,figsize=(12,12),dpi=150)
for ax,(title,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left oblique',25,-120,None),('right oblique',25,-60,None),('reverse rake',90,-90,[.94,0,.342]),('underside OPEN',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(display,np.array([.6]*3))],e,a,width=850,light_direction=l);ax.set_title(title)
fig.suptitle('LU whole interior + authored margin sections · OPEN / UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'OPEN unapproved artistic comparison, no print','field_sha256':hashlib.sha256(fieldpath.read_bytes()).hexdigest(),'projection_contract_sha256':hashlib.sha256(contract.read_bytes()).hexdigest(),'edge_treatment':'Source margin preserved in XY. Interior .65mm shoulder sample, .42mm curved outer descent. Width reduced where section exits patch. Root and uncertain feeder-side protected. This is new artist geometry, not unchanged native or recovered hidden anatomy.','max_delta_mm':float(np.abs(v[:,2]-d['vertices'][:,2]).max()),'changed_vertices':int(np.count_nonzero(w)),'printed':False},indent=2)+'\n')
(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
