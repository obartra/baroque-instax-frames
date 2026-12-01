"""Installed root/retained-branch evidence without modifying any geometry."""
import sys,json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from paths import ROOT
import build_catalog as b
from critic_mesh_renderer import render
from render_utils import plt
VERSION=sys.argv[1] if len(sys.argv)>1 else 'v3'
Q=ROOT/f'build/volumetric-botanical-{VERSION}-2026-11-22';OUT=Q/'review';r=json.loads((Q/'candidate.json').read_text());p=Path(r['project']);sha=hashlib.sha256(p.read_bytes()).hexdigest();mat,art=[b.read_project_mesh(p,i) for i in [1,2]];root=tm.load(Q/'flower-1-swept-root.stl');gray=np.array([.58]*3)
rootbounds=root.bounds;corners=np.array([[x,y,z] for x in rootbounds[:,0] for y in rootbounds[:,1] for z in rootbounds[:,2]])
fig,axs=plt.subplots(2,2,figsize=(14,11),dpi=180)
for ax,e,a,installed in [(axs[0,0],28,-115,True),(axs[0,1],20,-25,True),(axs[1,0],-20,-65,False),(axs[1,1],35,65,False)]:
 items=[(art,gray)]+([(mat,np.array([.74,.74,.72]))] if installed else [])
 buf=render(ax,items,e,a,width=1800,relief_shadows=False,return_buffers=True);xy=corners@buf['camera'][:,:2];low=xy.min(0)-5;high=xy.max(0)+5;ax.set_xlim(low[0],high[0]);ax.set_ylim(low[1],high[1]);ax.set_title(f'Root + retained branch · {e}° / {a}° · '+('mat installed' if installed else 'ornament only'))
fig.suptitle('Actual installed root/retained carving junction · '+VERSION);fig.tight_layout();fig.savefig(OUT/'installed-root-close.png');plt.close(fig)
pixel=np.array([[173,380],[183,350],[209,323],[201,299]],float);d=json.loads((ROOT/'source/designs-current.json').read_text())[4]
from build_floral_rococo import drawing,choose_geometry,aperture_for
rgb,g,so,pix,cx,cy,f0=drawing(d);factor=choose_geometry(d,pix,f0,aperture_for(d))[5];xy=np.c_[(pixel[:,0]-cx)*factor,(cy-pixel[:,1])*factor];C=np.c_[xy,[2.70,3.45,4.05,4.65]]
if (Q/'root-curve.json').exists():C=np.array(json.loads((Q/'root-curve.json').read_text())['world_controls'])
def curve(t):
 data=json.loads((Q/'root-curve.json').read_text()) if (Q/'root-curve.json').exists() else {}
 if 'actual_centerline_samples' in data:
  from scipy.interpolate import PchipInterpolator
  points=np.array(data['actual_centerline_samples']);return PchipInterpolator(np.linspace(0,1,len(points)),points)(t)
 return (1-t)**3*C[0]+3*(1-t)**2*t*C[1]+3*(1-t)*t*t*C[2]+t**3*C[3]
fig,axs=plt.subplots(1,4,figsize=(18,6),dpi=180);planes=[]
for ax,t in zip(axs,[.0,.20,.50,.85]):
 c=curve(t);tangent=(curve(min(t+.005,1))-curve(max(t-.005,0)))[:2];tangent/=np.linalg.norm(tangent);normal=np.array([-tangent[1],tangent[0],0]);origin=np.r_[c[:2],0]
 for mesh,col in [(art,'#222'),(root,'#b44'),(mat,'#999')]:
  section=mesh.section(plane_origin=origin,plane_normal=normal)
  if section is not None:
   for line in section.discrete:ax.plot((line[:,:2]-c[:2])@tangent,line[:,2],color=col,lw=.65)
 ax.axvline(0,color='#68a',ls='--',lw=.6);ax.set_xlim(-4,4);ax.set_ylim(0,10);ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_xlabel('Local tangent offset (mm)');ax.set_ylabel('Z (mm)');ax.set_title(f't={t:.2f}\nXY={c[0]:.2f},{c[1]:.2f} mm');planes.append({'origin':origin.tolist(),'normal':normal.tolist(),'root_center':c.tolist()})
fig.suptitle('Piecewise longitudinal tangent sections along the curved root · union dark / root red / mat gray');fig.tight_layout();fig.savefig(OUT/'installed-root-tangent-sections.png');plt.close(fig)
# Explicit immediate-version comparison, separate from older baseline images.
oldpath=r.get('previous_candidate',r['source']);old=b.read_project_mesh(oldpath,2);fig,axs=plt.subplots(1,2,figsize=(14,7),dpi=160)
for ax,mesh,label in [(axs[0],old,Path(oldpath).stem),(axs[1],art,Path(r['project']).stem)]:
 render(ax,[(mesh,gray),(mat,gray)],90,-90,limits=([-52,17],[-24,48]),width=1000,relief_shadows=False);ax.set_title(label,fontsize=10)
fig.suptitle('Actual upper-left group · immediate-version comparison');fig.tight_layout();fig.savefig(OUT/'immediate-previous-pair-comparison.png');plt.close(fig)
files={name:{'path':str(OUT/name),'sha256':hashlib.sha256((OUT/name).read_bytes()).hexdigest()} for name in ['installed-root-close.png','installed-root-tangent-sections.png','immediate-previous-pair-comparison.png']}
(OUT/'root-diagnostics.json').write_text(json.dumps({'project_sha256':sha,'comparison_source':oldpath,'comparison_sha256':hashlib.sha256(Path(oldpath).read_bytes()).hexdigest(),'planes':planes,'files':files,'caption_note':'Comparison uses the explicitly named, hashbound previous candidate; root section planes use saved current curve controls when supplied.'},indent=2)+'\n');assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
print('ROOT DIAGNOSTICS',OUT,flush=True)
