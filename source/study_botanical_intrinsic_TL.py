"""Whole TL blade with intrinsic continuous authored cross-sections."""
import json,hashlib
import numpy as np,trimesh as tm,shapely
from paths import ROOT
from harmonic_carving import harmonic_blade
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-intrinsic-TL-v1-2026-11-23';OUT.mkdir(exist_ok=True)
P=ROOT/'quality/source-acanthus-anatomy-2026-11-23/TL-gathering-source-target-v2.json';raw=P.read_bytes();data=json.loads(raw);(OUT/'source-contract.json').write_bytes(raw)
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
poly=shapely.Polygon(world(data['whole_visible_body']['proposed_closed_visible_gathering_projection_px']));spine_px=[[455,260],[470,247],[483,226],[491,204],[497,185],[500,174],[502,166],[500,158],[500,152]];z=[2.50,2.95,3.45,3.80,4.20,4.65,5.20,4.55,4.05];xyz=np.c_[world(spine_px),z];left=[0,.2,.55,.85,.9,.7,.3,.1,0];right=[0,-.1,-.25,-.4,-.45,-.4,-.25,-.1,0]
mesh,notes,chart=harmonic_blade(poly,xyz,left,right);mesh.export(OUT/'TL-intrinsic-gathering.stl');np.savez_compressed(OUT/'authored-chart.npz',xy=chart[0],faces=chart[1],u=chart[2],v=chart[3],z=chart[4])
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):render(ax,[(mesh,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle('TL intrinsic whole-lamina sections · no overlay panels, texture or RBF · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-volume-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED whole connected body method study','source_sha256':hashlib.sha256(raw).hexdigest(),'mesh_sha256':hashlib.sha256((OUT/'TL-intrinsic-gathering.stl').read_bytes()).hexdigest(),'construction':notes,'printed':False,'open_issues':['Source-specific subordinate blade hierarchy/left return/terminal review required','Installed root/neighbor and physical calibration not proved']},indent=2)+'\n')
