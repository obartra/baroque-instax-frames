"""AUTHOR: complete companion forward fan, crest and downturned outside.
Explicit new curved section stations, not a late-height hem from raw shading.
"""
from pathlib import Path
import json,hashlib,numpy as np,trimesh as tm,shapely
from scipy.interpolate import RBFInterpolator,CloughTocher2DInterpolator,LinearNDInterpolator,RegularGridInterpolator
from scipy.ndimage import gaussian_filter
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-FUT-forward-fold-v3-2026-11-23';O.mkdir(exist_ok=True)
P=ROOT/'build/botanical-FUT-whole-carving-v1-2026-11-23/body-exact-solid.npz';T=ROOT/'build/botanical-FUT-whole-carving-v1-surface-2026-11-23/FUT-authored-middle.npz';H=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy';d=np.load(P);top=np.load(T);F=.0944206008583691
q=top['vertices'];px=np.c_[q[:,0]/F+627,628-q[:,1]/F]
# Observed source roles are approximate front crest to full gray face, not
# measured heights. These unequal manual whole-face section depths are art.
stations=np.array([[274,180,3.4],[274,185,4.05],[274,197,3.3],[277,207,2.7],
 [288,175,3.25],[288,183,3.65],[288,189,4.30],[289,199,3.8],[289,208,3.1],[290,219,2.5],
 [303,178,3.05],[303,186,3.7],[303,194,4.50],[303,204,4.0],[303,215,3.1],[303,223,2.6],
 [319,180,3.05],[319,190,3.8],[319,199,4.8],[319,208,4.25],[319,218,3.25],
 [327,184,3.1],[327,198,4.0],[327,210,4.45],[330,217,3.9],[333,226,3.1],[340,238,2.5],
 [343,182,3.05],[343,198,3.4],[343,211,4.05],[343,221,3.7],[349,234,2.75],
 [357,188,3.0],[357,203,3.6],[357,216,4.05],[357,228,3.05],[357,237,2.25],
 [370,191,2.9],[371,203,3.35],[371,215,3.25],[366,225,2.6]],float)
target=RBFInterpolator(stations[:,:2],stations[:,2],kernel='thin_plate_spline',smoothing=.08)(px)
region=shapely.Polygon([[265,178],[282,172],[316,173],[342,176],[375,187],[383,205],[378,228],[365,246],[344,246],[329,232],[311,231],[286,226],[269,212],[265,178]])
# Only the shared inner transition is blended. The COMPLETE actual free
# outside face/edge receives the proposed new section; a closed regional fade
# at the free margin in rejected V2 left a high old hem/curtain.
def smooth(x):
 a=np.clip(x,0,1);return a*a*(3-2*a)
w=smooth((px[:,1]-168)/17)*smooth((px[:,0]-260)/15)

h=np.load(H);g2=gaussian_filter(h,2);g6=gaussian_filter(h,6);sample=lambda a:RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),a)(px[:,::-1]);target+=.35*np.clip(sample(g2-g6),-.5,.5)+.35*np.clip(sample(h-g2),-.25,.25)
new_z=q[:,2]+w*(target-q[:,2]);v=d['vertices'].copy();delta=LinearNDInterpolator(q[:,:2],new_z-q[:,2],fill_value=np.nan)(v[:,:2]);missing=~np.isfinite(delta)
if missing.any():
 from scipy.spatial import cKDTree
 ni=cKDTree(q[:,:2]).query(v[missing,:2])[1];delta[missing]=(new_z-q[:,2])[ni]
v[:,2]+=delta
m=tm.Trimesh(v,d['faces'],process=False);np.savez_compressed(O/'body-exact-solid.npz',vertices=v,faces=d['faces']);m.export(O/'FUT-forward-fold-v3.stl');np.savez_compressed(O/'forward-fold-operation.npz',station_source_xy_and_artist_z=stations,coarse_new_z=new_z,coarse_weight=w,native_delta_z=delta)
np.savez_compressed(O/'FUT-authored-middle.npz',vertices=np.c_[q[:,:2],new_z],faces=top['faces'])
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=160)
for ax,(title,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('FUT3 · complete forward fan/crest/outside pose · UNAPPROVED');fig.tight_layout();fig.savefig(O/'actual-views.png');plt.close(fig)
(O/'study.json').write_text(json.dumps({'status':'UNAPPROVED author new complete forward fold','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in[P,T,H]],'construction':'Full forward fan/body target from unequal manual whole-face XYZ stations across basin, approximate sourcecrest and complete graydownturnedoutside. ArtistdepthnotrecoveredimageZ. Whole target sharedinnertransition smoothstep y168..185/x260..275, with fullnewsection throughcompletefreeoutsideedge. V2 closedregionalfade is rejected becauseitpinned the oldhighhem; this version never fades newpose tooldZatfreeedge, bounded source medium/fine subordinate. Exact same delta appliedallclosednativebranches; XY/triangles unchanged. Rearbody and originalsourcecentreplaceholder unaffected outside smoothregion; owncentre/fine/root/composition/engineering stillpending. Not a clipped outerface or thicker latehem.','coarse_station_proposals':stations.tolist(),'native_delta_z_range_mm':[float(delta.min()),float(delta.max())],'printed':False},indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes());print(delta.min(),delta.max(),flush=True)
