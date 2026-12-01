"""Whole terminal cross-section turns within an existing connected LU body.

Explicit inferred unequal leaf-end bends, not face grooves or extra components.
Changes frontal projection and requires new source/whole comparison.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.integrate import cumulative_trapezoid
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-LU-turned-lobes-v12-2026-11-23';OUT.mkdir(exist_ok=True)
p=ROOT/'build/botanical-LU-tapered-carving-v10-2026-11-23/exact-solid.npz';d=np.load(p);v=d['vertices'].copy();ff=d['faces'];f=.0944206008583691
q=np.load(ROOT/'build/botanical-LU-faired-margins-v10-surface-2026-11-23/LU-authored-middle.npz');tree=cKDTree(q['vertices'][:,:2]);records=[]
for name,start,end,angle,width in [('inward-upper',[114,504],[124,488],55,.66),('inward-middle',[117,519],[127,505],38,.62),('inward-lower',[114,536],[122,524],65,.48),('hanging-upper',[151,446],[159,460],42,.62),('outward-middle',[64,562],[44,556],32,.68),('outward-lower',[83,588],[71,599],48,.62)]:
 a=np.array([(start[0]-627)*f,(628-start[1])*f]);b=np.array([(end[0]-627)*f,(628-end[1])*f]);direction=(b-a)/np.linalg.norm(b-a);normal=np.array([-direction[1],direction[0]]);L=np.linalg.norm(b-a);u=(v[:,:2]-a)@direction;cross=(v[:,:2]-a)@normal
 h0=q['vertices'][tree.query(a)[1],2]-.3
 # Smooth curvature builds through the whole distal lobe section. It rotates
 # front and reverse around a shared moving centreline, with zero inlet turn.
 grid=np.linspace(0,L,2000);s=grid/L;theta=np.deg2rad(angle)*(s*s*(3-2*s));cx=cumulative_trapezoid(np.cos(theta),grid,initial=0);cz=cumulative_trapezoid(-np.sin(theta),grid,initial=0)
 uu=np.clip(u,0,L);th=np.interp(uu,grid,theta);xx=np.interp(uu,grid,cx)+np.maximum(u-L,0)*np.cos(theta[-1]);zz=np.interp(uu,grid,cz)-np.maximum(u-L,0)*np.sin(theta[-1]);height=v[:,2]-h0
 deltaXY=direction[None,:]*(xx+height*np.sin(th)-u)[:,None];deltaZ=zz+height*np.cos(th)-height
 weight=np.exp(-(cross/width)**6);weight[u<=0]=0;weight[u>L+.65]=0
 # Tail support lies outside actual corresponding terminal, but fade rather
 # than a hard geometric step if a neighbour enters that author locator.
 tail=np.clip((L+.65-u)/.25,0,1);tail=tail*tail*(3-2*tail);weight*=tail
 delta=np.c_[deltaXY,deltaZ]*weight[:,None];v+=delta
 records.append({'id':name,'hinge_source_px':start,'tip_source_px':end,'turn_degrees_authored':angle,'whole_cross_section_halfwidth_mm':width,'max_displacement_mm':float(np.linalg.norm(delta,axis=1).max()),'projection_changes_not_hidden':True})
mesh=tm.Trimesh(v,ff,process=False);np.savez_compressed(OUT/'exact-solid.npz',vertices=v,faces=ff);mesh.export(OUT/'LU-unequal-turned-lobes.stl')
fig,axs=plt.subplots(2,3,figsize=(12,12),dpi=150)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(mesh,np.array([.6]*3))],e,a,width=850,light_direction=l);ax.set_title(name)
fig.suptitle('LU V12 unequal whole lobe turns · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED explicit new lobe pose, not source recovered Z','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bends':records,'construction':'Smooth variable-curvature moving cross sections bend whole distal lobe body/front/reverse; transverse localization controls scope. No parts added or deleted. Whole projection/curvature/wall/intersections must be reviewed.','is_volume':bool(mesh.is_volume),'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
