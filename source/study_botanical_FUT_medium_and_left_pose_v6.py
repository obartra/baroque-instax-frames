"""AUTHOR complete medium-bank continuation and non-tracing hidden-left pose.
No art/engineering pass; body5 primary retained, no centroid seedhead included.
"""
from pathlib import Path
import json,hashlib
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline,PchipInterpolator,LinearNDInterpolator
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-FUT-medium-left-pose-v6-2026-11-23';O.mkdir(exist_ok=True)
B=ROOT/'build/botanical-FUT-full-gray-return-v5-2026-11-23';P=B/'body-exact-solid.npz';T=B/'FUT-authored-middle.npz';C=B/'projection-contract.json'
F=.0944206008583691;d=np.load(P);v=d['vertices'].copy();t=np.load(T);q=t['vertices'];px=np.c_[q[:,0]/F+627,628-q[:,1]/F]
quintic=lambda x:(lambda a:a*a*a*(10+a*(-15+6*a)))(np.clip(x,0,1))
# A simple own-flower descending broad face, not a copy of the foreground
# flower's back/crest. Source establishes underlap, not this inferred depth.
left_weight=quintic((272-px[:,0])/15)*quintic((px[:,1]-153)/22)
left_target=3.30-.035*(px[:,1]-160)+.008*(px[:,0]-250)
difference=left_target-q[:,2]
negative=np.minimum(difference,0)*quintic(-difference/.20)
left_delta=left_weight*negative

pieces=[
 {'id':'forward-left-fan','path':[[282,179],[292,192],[303,204],[315,220]],'width':[9,14,13,6],'cross':[-1,-.74,-.35,0,.38,.74,1],'z':[0,-.02,-.105,.03,.18,.07,0],'gain':[0,.8,1,.85]},
 {'id':'forward-middle-fan','path':[[286,177],[304,188],[322,204],[336,224]],'width':[8,13,14,7],'cross':[-1,-.76,-.32,.04,.42,.75,1],'z':[0,-.035,-.12,.015,.21,.065,0],'gain':[0,.9,1,.8]},
 {'id':'right-fold-bank','path':[[298,180],[320,194],[341,214],[355,242]],'width':[8,12,11,5],'cross':[-1,-.75,-.4,0,.36,.74,1],'z':[0,-.025,-.09,.04,.16,.035,0],'gain':[0,.8,1,.7]},
 {'id':'gray-inner-return-face','path':[[332,209],[330,220],[332,232],[339,247]],'width':[5,8,9,4],'cross':[-1,-.72,-.35,.05,.45,.78,1],'z':[0,-.025,-.10,.02,.15,.035,0],'gain':[0,.9,1,.6]},
 {'id':'rear-left-radial-face','path':[[279,164],[259,150],[242,130],[230,108]],'width':[5,10,10,4],'cross':[-1,-.73,-.32,0,.4,.78,1],'z':[0,-.015,-.075,.025,.13,.025,0],'gain':[0,.8,1,.5]},
 {'id':'rear-centre-radial-face','path':[[281,160],[278,139],[270,118],[267,91]],'width':[5,9,10,3],'cross':[-1,-.76,-.34,.02,.42,.75,1],'z':[0,-.025,-.065,.03,.115,.02,0],'gain':[0,.85,1,.6]},
 {'id':'rear-right-radial-face','path':[[289,162],[306,148],[321,128],[328,107]],'width':[4,9,11,4],'cross':[-1,-.73,-.32,0,.37,.78,1],'z':[0,-.015,-.08,.025,.12,.025,0],'gain':[0,.9,1,.5]},
]
edge=np.array(json.loads(C.read_text())['study_visible_body_projection_px']);poly=shapely.Polygon(edge)
boundary_distance=shapely.distance(shapely.points(px),poly.boundary)*F
centre_radius=np.linalg.norm((px-[282,165])*F,axis=1)
pin=quintic((boundary_distance-.07)/.23)*quintic((centre_radius-1.55)/.75)
medium=np.zeros(len(px));operations={}
for piece in pieces:
 path=np.array(piece['path'],float);world=np.c_[(path[:,0]-627)*F,(628-path[:,1])*F];ts=np.r_[0,np.cumsum(np.linalg.norm(np.diff(world,axis=0),axis=1))];ts/=ts[-1]
 curve=CubicSpline(ts,world,bc_type='natural');samples=np.linspace(0,1,1400);closest=cKDTree(curve(samples)).query(q[:,:2])[1];along=samples[closest]
 for _ in range(7):
  err=curve(along)-q[:,:2];first=curve(along,1);second=curve(along,2);den=(first*first+err*second).sum(1);step=(err*first).sum(1)/np.where(abs(den)>1e-12,den,1e-12);along=np.clip(along-np.clip(step,-.02,.02),0,1)
 tangent=curve(along,1);tangent/=np.linalg.norm(tangent,axis=1)[:,None];normal=np.c_[-tangent[:,1],tangent[:,0]];width=PchipInterpolator(ts,np.array(piece['width'])*F)(along);cross=((q[:,:2]-curve(along))*normal).sum(1)/width
 cp=CubicSpline(piece['cross'],piece['z'],bc_type=((1,0.),(1,0.)));gain=PchipInterpolator(ts,piece['gain'])(along);active=(abs(cross)<1)&(along>0)&(along<1)
 delta=np.zeros(len(q));delta[active]=cp(cross[active])*np.maximum(gain[active],0)*pin[active]
 # The inferred left continuation is posed as a whole quiet face, never
 # re-engraved into the old foreground-shaped cuff by these medium banks.
 delta*=1-left_weight;medium+=delta;operations[piece['id']+'_delta']=delta;operations[piece['id']+'_u']=cross;operations[piece['id']+'_t']=along
new_z=q[:,2]+left_delta+medium;delta=LinearNDInterpolator(q[:,:2],left_delta+medium,fill_value=np.nan)(v[:,:2]);missing=~np.isfinite(delta)
if missing.any():delta[missing]=(left_delta+medium)[cKDTree(q[:,:2]).query(v[missing,:2])[1]]
v[:,2]+=delta;m=tm.Trimesh(v,d['faces'],process=False)
np.savez_compressed(O/'body-exact-solid.npz',vertices=v,faces=d['faces']);np.savez_compressed(O/'FUT-authored-middle.npz',vertices=np.c_[q[:,:2],new_z],faces=t['faces'])
np.savez_compressed(O/'whole-medium-left-operation.npz',left_weight=left_weight,left_target_z=left_target,left_delta_z=left_delta,medium_delta_z=medium,native_delta_z=delta,**operations)
(O/'projection-contract.json').write_bytes(C.read_bytes());m.export(O/'FUT-medium-left-v6.stl')
U=ROOT/'build/botanical-FUL-preserved-margin-back-v52-2026-11-23/body-exact-solid.npz';ud=np.load(U);uv=ud['vertices'].copy();uv[:,2]-=1.5;ful=tm.Trimesh(uv,ud['faces'],process=False)
for mode in ['isolated','paired']:
 fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=160)
 for ax,(title,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):
  items=[(m,np.array([.6]*3))]+([(ful,np.array([.6]*3))]if mode=='paired'else[]);render(ax,items,e,a,width=1100,light_direction=l);ax.set_title(title)
 fig.suptitle('FUT6 whole medium faces/own hidden-left pose · UNAPPROVED');fig.tight_layout();fig.savefig(O/(mode+'-actual-views.png'));plt.close(fig)
(O/'study.json').write_text(json.dumps({'status':'UNAPPROVED new nativebody; no inheritedfullart/embedding/printpass','construction':'FUT5 wholegrayreturn/XY/faces retained. Seven ownFUT source-located broadchangingfullface banksections pluswholelowerleft plane-guided descent; allnumericaldepth/hiddenposeauthorednotrecovered. No FULback/cresttracking, no source-distancecuff, no outlinecrop/raisedcomponent/latehem. SamecontinuousnodalXYZdelta on allclosednativebranches, sourcefullgraydomainretained. Centre/forwardsharedrootradius1.55mm pinned for medium, butnewleftposeexplicitindependentandmayrequirefullcentrecontactreassessment. Actualside/intersection/normalwalls/sourcefine/wholeassembly remainunapproved.','pieces':pieces,'new_hidden_left_face':{'plane_Z_mm':'3.30−.035*(sourcey−160)+.008*(sourcex−250)','support':'Quintic((272−sourcex)/15)*quintic((sourcey−153)/22)','method':'Only downward delta withsmoothnegativepart, allwholematerialmoves. Sourceunknownhiddenanatomy. Not forcedcontact toFUL; actualsource-stalk/root/unionneedsreview.'},'inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in[P,T,C,U]],'native_delta_range_mm':[float(delta.min()),float(delta.max())],'printed':False},indent=2)+'\n')
(O/'generator.py').write_bytes(Path(__file__).read_bytes());print('FUT6',delta.min(),delta.max(),flush=True)
