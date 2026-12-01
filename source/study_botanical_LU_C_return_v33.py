"""AUTHOR complete upper C reverse/return section, not support padding.

The source gives the frontal carved curl, not its reverse. This new declared
adaptation is a rounded continuous carved section inside the existing body,
with unchanged entire front/outline, not a detached fin or extra joining pad.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline,LinearNDInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-LU-C-return-v33-2026-11-23';O.mkdir(exist_ok=True)
P=ROOT/'build/botanical-LU-whole-tip-turns-v32-2026-11-23/body-exact-solid.npz';C=ROOT/'build/botanical-LU-gray-returns-v29-2026-11-23/new-visible-return-proposal.json';d=np.load(P);v=d['vertices'].copy();old=v.copy();ff=d['faces'];front=d['front_face_mask'];F=.0944206008583691;px=np.c_[v[:,0]/F+627,628-v[:,1]/F]
frontids=np.unique(ff[front]);others=np.setdiff1d(np.arange(len(v)),frontids)
local=frontids[(px[frontids,0]>150)&(px[frontids,0]<210)&(px[frontids,1]>425)&(px[frontids,1]<500)];u,ii=np.unique(px[local],axis=0,return_index=True);reference=LinearNDInterpolator(u,v[local[ii],2])
path=np.array([[174,436],[185,443],[193,455],[193,470],[189,481],[181,486],[171,484],[170,479],[174,480]],float);arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))];arc/=arc[-1];curve=CubicSpline(arc,path,bc_type='natural');ts=np.linspace(0,1,3000);line=curve(ts);dist,near=cKDTree(line).query(px[others]);t=ts[near]
gap=np.interp(t,arc,[.60,.70,.85,.85,.75,.65,.60,.55,.50]);flowweight=np.exp(-(dist/12)**4);start=np.clip(t/.12,0,1);flowweight*=start*start*(3-2*start)
poly=shapely.Polygon(np.asarray(json.loads(C.read_text())['study_visible_body_projection_px']));boundarydistance=shapely.distance(shapely.points(px[others]),poly.boundary)*F;weight=np.clip((boundarydistance-.05)/.40,0,1);weight=weight*weight*(3-2*weight)*flowweight
top=reference(px[others]);valid=np.isfinite(top)&(px[others,1]>428)&(px[others,1]<497)&(px[others,0]>153)
delta=np.zeros(len(others));delta[valid]=-weight[valid]*np.maximum(gap[valid]-(top[valid]-v[others[valid],2]),0);v[others,2]+=delta
assert np.array_equal(v[frontids],old[frontids]);assert np.array_equal(v[:,:2],old[:,:2]);m=tm.Trimesh(v,ff,process=False)
np.savez_compressed(O/'body-exact-solid.npz',vertices=v,faces=ff,front_face_mask=front);np.savez_compressed(O/'whole-C-reverse-operation.npz',reverse_ids=others,delta_z_mm=delta,front_reference_z=top,source_axis_px=path,proposed_gap_mm=gap,weight=weight);m.export(O/'LU-C-return-v33.stl')
contract={'status':'NEW AUTHOR WHOLE UPPER-C SECTION TARGET; no selfapproval','observed':'Source complete rounded frontal C shape/nested carved faces/actual outergrayreturns; current exact front not changed. Source has no measured hidden side, thickness or reverse.','inferred_adaptation':'Continuous rounded carved C-spine and coiled terminal, quiet convex reverse turning into existing tapered free edge. Full depth varies from root through rounded shoulder into small end; no bed-directed support, material outside existingXY or separatevisiblepad. This is an authored modern miniature carved-solid hypothesis, not an antique3Dreconstruction.','axis_px':path.tolist(),'target_vertical_depth_along_axis_mm':[.60,.70,.85,.85,.75,.65,.60,.55,.50],'taper':'Preserve original fullfront and original outer .05mm boundary region, then C1 transition through .40mm to curved deeperreverse interior. Local sampled front interpolation is an artist reference, not global graph/normalwall proof.','visual_tests_required':'Wholefront/upperCfront/opposingobliques/under/low show anatomy, no exterior platform or blunt back block; raw same-scale sections assess smoothcompleteC turn. Full source/gathering/mat/rim/neighborinstall and engineering independent.','not_claimed':['normalminimum','sourceknownhiddenback','printthicknesscalibration','sourceanatomicalcount','historicalauthenticity','independentapproval']}
(O/'upper-C-section-target.json').write_text(json.dumps(contract,indent=2)+'\n')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=160)
for ax,(title,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('LU33 · complete upper C section hypothesis · UNAPPROVED');fig.tight_layout();fig.savefig(O/'actual-views.png');plt.close(fig)
source=px[ff];keep=np.all((source[:,:,0]>103)&(source[:,:,0]<206)&(source[:,:,1]>401)&(source[:,:,1]<499),axis=1);roi=tm.Trimesh(v,ff[keep],process=False)
fig,axs=plt.subplots(1,3,figsize=(15,7),dpi=165)
for ax,(title,e,a)in zip(axs,[('front',90,-90),('left',30,-125),('under',-30,-65)]):render(ax,[(roi,np.array([.6]*3))],e,a,width=1100);ax.set_title(title)
fig.suptitle('Actual upper C · artificial detail cut edges are not anatomy · UNAPPROVED');fig.tight_layout();fig.savefig(O/'C-actual-detail.png');plt.close(fig)
(O/'study.json').write_text(json.dumps({'status':'UNAPPROVED new complete C reverse/return adaptation; fullfront andXYretained','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in[P,C]],'changed_reverse_vertices':int(np.count_nonzero(delta)),'delta_z_range_mm':[float(delta.min()),float(delta.max())],'entire_front_bitwise_unchanged':True,'entire_XY_bitwise_unchanged':True,'section_target':'upper-C-section-target.json','printed':False},indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes());print(delta.min(),np.count_nonzero(delta),flush=True)
