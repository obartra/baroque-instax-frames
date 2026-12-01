"""Broader turning face study on V21 whole corollas, not thicker edge beads.

Freeze source-specific XY and unrelated lower FUL return. Change the entire
longitudinal section of a named broad blade, permitting the shoulder to rise
and its broad outer face to fall/flare. No clipping, hidden support apron or
image-height field. OPEN two-sided artist diagnostic only.
"""
import json,hashlib,ast
import numpy as np,trimesh as tm
from scipy.interpolate import PchipInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-broad-petal-turns-v23-surface-2026-11-23';OUT.mkdir(exist_ok=True)
ns={}
for node in ast.parse((ROOT/'source/sculpt_botanical_petals.py').read_text()).body:
 if isinstance(node,ast.Assign) and any(isinstance(a,ast.Name) and a.id=='FLOWERS' for a in node.targets):exec(compile(ast.Module(body=[node],type_ignores=[]),'<literal>','exec'),{'np':np},ns)
records=[]
for i in [0,1]:
 p=ROOT/f'build/botanical-principal-turns-v21-2026-11-23/flower-{i+1}-authored-middle.npz';raw=p.read_bytes();d=np.load(p);v=d['vertices'].copy().reshape(420,110,3);ff=d['faces'];seams=ns['FLOWERS'][i]['seams'];theta,t=np.meshgrid(np.linspace(seams[0],seams[0]+2*np.pi,420,endpoint=False),np.linspace(0,1,110),indexing='ij')
 angle=.48 if i==0 else 2.50;width=.52 if i==0 else .40;delta=np.arctan2(np.sin(theta-angle),np.cos(theta-angle));w=np.exp(-(delta/width)**4)
 stations=[0,.36,.58,.73,.84,.93,1]
 change=[0,0,.18,.85,.50,-.55,-1.15] if i==0 else [0,0,.14,.65,.45,-.10,-.45]
 dz=w*PchipInterpolator(stations,change)(t)
 v[:,:,2]+=dz;surface=tm.Trimesh(v.reshape(-1,3),ff,process=False);np.savez_compressed(OUT/f'flower-{i+1}-authored-middle.npz',vertices=surface.vertices,faces=surface.faces)
 display=tm.Trimesh(surface.vertices,np.vstack([surface.faces,surface.faces[:,::-1]]),process=False);cap=tm.load(ROOT/f'build/botanical-carved-centres-v4-2026-11-23/flower-{i+1}-seedhead.stl')
 fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
 for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
  render(ax,[(display,np.array([.6]*3)),(cap,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
 fig.suptitle(f'Principal{i+1} · broad turned blade V23 OPEN artist control · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/f'flower-{i+1}-actual-views.png');plt.close(fig)
 records.append({'flower':i+1,'input_middle_sha256':hashlib.sha256(raw).hexdigest(),'XY_changed':False,'named_broad_blade_angle_rad':angle,'angular_half_width_rad':width,'whole_longitudinal_stations':stations,'z_change_mm':change,'max_z_change_mm':float(abs(dz).max()),'source_note':'Broad right/lower-right turned blade in FUL; broad lower-left face feeding return in FLR. Hidden depths authored.'})
(OUT/'study.json').write_text(json.dumps({'status':'OPEN two-sided actual triangle study only','records':records,'not_printable':True,'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(__import__('pathlib').Path(__file__).read_bytes())
