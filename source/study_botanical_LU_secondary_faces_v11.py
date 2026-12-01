"""Explicit broad scooped secondary faces within a retained whole LU body.

Source XY flows guide intentionally authored, unequal transverse sections;
these are not observed Z, added tubes, detached blades or texture as anatomy.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-LU-secondary-faces-v11-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-LU-tapered-carving-v10-2026-11-23/exact-solid.npz';d=np.load(p);v=d['vertices'].copy();ff=d['faces'];f=.0944206008583691
flows=[('fork-upper',[[108,548],[104,534],[109,516],[117,501],[124,490]],[.52,.55,.46,.34,.15],.25,.16),('fork-middle',[[105,538],[111,525],[120,514],[126,505]],[.40,.42,.32,.13],.21,-.11),('fork-lower',[[109,548],[113,539],[119,531],[123,524]],[.36,.34,.25,.10],.16,.08),('upper-fan',[[110,462],[126,441],[146,423],[165,418],[174,419]],[.50,.65,.60,.43,.18],.20,-.10),('upper-hanging',[[118,449],[138,436],[155,437],[164,447],[161,459]],[.45,.65,.68,.55,.19],.23,.09),('outward-upper',[[109,570],[89,549],[68,532],[51,514]],[.45,.65,.55,.20],.24,.10),('outward-middle',[[125,601],[107,582],[87,572],[65,561],[43,556]],[.30,.65,.70,.65,.15],.20,-.10),('outward-lower',[[130,605],[111,588],[94,583],[81,589],[74,597]],[.30,.55,.60,.42,.14],.23,.12)]
change=np.zeros(len(v));records=[]
for name,px,width,amp,twist in flows:
 a=np.asarray(px,float);xy=np.c_[(a[:,0]-627)*f,(628-a[:,1])*f];k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))];k/=k[-1];curve=CubicSpline(k,xy,bc_type='natural');u=np.linspace(0,1,1800);points=curve(u);dist,ix=cKDTree(points).query(v[:,:2]);s=u[ix];tangent=curve(s,1);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);normal=np.c_[-tangent[:,1],tangent[:,0]];cross=np.sum((v[:,:2]-points[ix])*normal,axis=1);w=np.interp(s,k,width);q=cross/w
 # A broad concave face with asymmetric turning shoulders. The finite flow
 # fades into the shared parent body, not a line engraved through it.
 longitudinal=np.sin(np.pi*s)**.65
 delta=longitudinal*(amp*(q*q-.45)+twist*q)*np.exp(-q**4)
 delta[dist>1.7*w]=0;change+=delta
 records.append({'id':name,'source_flow_px':px,'half_width_mm':width,'concave_section_amplitude_mm':amp,'asymmetric_turn_mm':twist,'all_depth_author_inferred':True})
v[:,2]+=change;mesh=tm.Trimesh(v,ff,process=False);np.savez_compressed(OUT/'exact-solid.npz',vertices=v,faces=ff);mesh.export(OUT/'LU-secondary-carved-faces.stl')
fig,axs=plt.subplots(2,3,figsize=(12,12),dpi=150)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(mesh,np.array([.6]*3))],e,a,width=850,light_direction=l);ax.set_title(name)
fig.suptitle('LU V11 whole-body broad scooped face study · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED new sculptural face geometry','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'flows':records,'construction':'Whole body receives same continuous deltaZ(XY) on front/reverse. No new components or cut partitions. Numerical amplitudes/sections explicitly authored; source flows do not automatically authorize grooves. Inspect whole surface/sections as actual carving.','max_delta_z_mm':float(abs(change).max()),'is_volume':bool(mesh.is_volume),'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
