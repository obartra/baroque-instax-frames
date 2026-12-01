"""Whole outward subsidiary branch plus revised source-owned fine terminations.
A new complete LU body, not a patch approval or source depth reconstruction.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline,PchipInterpolator,LinearNDInterpolator
from scipy.spatial import cKDTree
from scipy import sparse
from scipy.sparse.linalg import spsolve
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
out=ROOT/'build/botanical-LU-complete-branch-v28-2026-11-23';out.mkdir(exist_ok=True)
bp=ROOT/'build/botanical-LU-fan-bodies-v23-2026-11-23/body-exact-solid.npz';tp=ROOT/'build/botanical-LU-fan-bodies-v23-surface-2026-11-23/LU-authored-middle.npz';mp=ROOT/'build/botanical-LU-nested-lines-v25-2026-11-23/body-exact-solid.npz';lp=ROOT/'build/botanical-LU-nested-lines-v24-surface-2026-11-23/study.json';cp=ROOT/'quality/source-LU-whole-body-2026-11-23/frozen-LU-connected-visible-body-proposal.json'
body=np.load(bp);top=np.load(tp);classification=np.load(mp);front=classification['front_face_mask'];assert np.array_equal(body['faces'],classification['faces']);ff=top['faces'];xy=top['vertices'][:,:2];f=.0944206008583691;px=np.c_[xy[:,0]/f+627,628-xy[:,1]/f];old=.68+.75*(top['vertices'][:,2]-.68)
flows=[('main upright full blade',[[90,552],[74,537],[62,524],[55,509]],[.45,.75,.90,.65],[2.8,2.9,2.95,2.6],.45,.10),('short outward face',[[88,550],[71,536],[56,529],[46,523]],[.4,.6,.7,.45],[2.8,2.7,2.45,2.2],.35,-.05),('lower returned body',[[89,551],[74,543],[62,540],[55,540]],[.45,.6,.55,.35],[2.8,2.8,2.75,2.3],.4,.10)]
fields=[];logw=[];records=[]
for name,path,width,height,depth,cant in flows:
 a=np.asarray(path,float);q=np.c_[(a[:,0]-627)*f,(628-a[:,1])*f];k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];k/=k[-1];curve=CubicSpline(k,q,bc_type='natural');ts=np.linspace(0,1,2000);q=curve(ts);dist,ids=cKDTree(q).query(xy);u=ts[ids];tangent=curve(u,1);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);normal=np.c_[-tangent[:,1],tangent[:,0]];cross=((xy-q[ids])*normal).sum(1);w=np.interp(u,k,width);ratio=cross/w;fields.append(PchipInterpolator(k,height)(u)-depth*ratio*ratio/(1+ratio*ratio)+cant*np.tanh(ratio));logw.append(-(dist/(w*1.1))**2);records.append({'id':name,'path_px':path,'halfwidth_mm':width,'crest_mm':height,'convexdepth_mm':depth,'cant_mm':cant})
logw=np.asarray(logw);weights=np.exp(logw-logw.max(0));target=(np.asarray(fields)*weights).sum(0)/weights.sum(0)
region=shapely.Polygon([[48,502],[57,504],[64,509],[67,518],[72,517],[77,534],[89,548],[94,556],[81,553],[66,548],[53,543],[50,534],[43,528],[41,522],[46,518],[44,511],[48,502]])
inside=shapely.covers(region,shapely.points(px));near=shapely.distance(shapely.points(px),region)*f<1.0;rows=[];cols=[];values=[]
for aa,bb,cc in [(0,1,2),(1,2,0),(2,0,1)]:
 e=xy[ff[:,aa]]-xy[ff[:,cc]];g=xy[ff[:,bb]]-xy[ff[:,cc]];cr=e[:,0]*g[:,1]-e[:,1]*g[:,0];cw=(e*g).sum(1)/np.maximum(abs(cr),1e-12)*.5;ia,ib=ff[:,aa],ff[:,bb]
 for a,b,w in [(ia,ib,-cw),(ib,ia,-cw),(ia,ia,cw),(ib,ib,cw)]:rows.extend(a);cols.extend(b);values.extend(w)
L=sparse.coo_matrix((values,(rows,cols)),shape=(len(xy),len(xy))).tocsr();area=np.zeros(len(xy));a=xy[ff[:,1]]-xy[ff[:,0]];bb=xy[ff[:,2]]-xy[ff[:,0]];ta=abs(a[:,0]*bb[:,1]-a[:,1]*bb[:,0])*.5
for j in range(3):np.add.at(area,ff[:,j],ta/3)
H=L.T@sparse.diags(1/np.maximum(area,1e-8))@L;ii=np.flatnonzero(near);conf=np.where(inside,30.,12.);wanted=np.where(inside,target-old,0);delta=np.zeros(len(xy));delta[ii]=spsolve(H[ii][:,ii]+sparse.diags(conf[ii]),conf[ii]*wanted[ii]);interpolate=LinearNDInterpolator(xy,delta,fill_value=0)
v=body['vertices'].copy();v[:,2]=.68+.75*(v[:,2]-.68);dv=interpolate(v[:,:2]);v[:,2]+=dv
# Fine subsidiary lines are evaluated on dense final front; revise two
# source-inappropriate endpoints instead of trimming any whole organ.
front_ids=np.unique(body['faces'][front]);seam=np.intersect1d(front_ids,np.unique(body['faces'][~front]));coords=v[front_ids,:2];cuts=np.zeros(len(front_ids));paths=json.loads(lp.read_text())['source_paths']
for rec in paths:
 if rec['id']=='lower short return line':rec.update(source_path_px=[[124,604],[109,594],[98,591],[92,591.8]],halfwidth_mm=[.09,.13,.12,.03],depth_mm=[.03,.11,.10,.01])
 if rec['id']=='fork upper subsidiary':rec.update(source_path_px=[[98,543],[104,524],[113,505],[120,495],[122,491]],halfwidth_mm=[.08,.11,.11,.08,.03],depth_mm=[.02,.08,.08,.05,.01])
 a=np.asarray(rec['source_path_px']);q=np.c_[(a[:,0]-627)*f,(628-a[:,1])*f];k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];k/=k[-1];curve=CubicSpline(k,q,bc_type='natural');ts=np.linspace(0,1,2500);q=curve(ts);dist,ids=cKDTree(q).query(coords);u=ts[ids];w=np.interp(u,k,rec['halfwidth_mm']);dep=.75*np.interp(u,k,rec['depth_mm']);cuts=np.minimum(cuts,-dep*np.exp(-2*(dist/w)**2)*np.sin(np.pi*u)**.45)
edge=np.asarray(json.loads(cp.read_text())['study_visible_body_projection_px']);poly=shapely.Polygon(np.c_[(edge[:,0]-627)*f,(628-edge[:,1])*f]);edge_dist=shapely.distance(shapely.points(coords),poly.boundary);fade=np.clip(edge_dist/.15,0,1);fade=fade*fade*(3-2*fade);cuts*=fade;cuts[np.isin(front_ids,seam)]=0;v[front_ids,2]+=cuts
m=tm.Trimesh(v,body['faces'],process=False);np.savez_compressed(out/'body-exact-solid.npz',vertices=v,faces=body['faces'],front_face_mask=front);np.savez_compressed(out/'whole-branch-displacement.npz',coarse_xy_mm=xy,coarse_delta_mm=delta,all_native_delta_mm=dv);m.export(out/'LU-complete-branch-v28.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(title,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('Complete LU / outward branch re-authored · UNAPPROVED');fig.tight_layout();fig.savefig(out/'actual-views.png');plt.close(fig)
(out/'study.json').write_text(json.dumps({'status':'UNAPPROVED whole new body, no inherited art/manufacturing pass','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [bp,tp,mp,lp,cp]],'construction':'Groundanchoredwholebodypose. Threeunequalconvex/cantedwholebodyflowfields over completeoutwardbranch, fullbranchsourcefacingdomain notoldinternalfacemasks, smoothbiharmonicbodydisplacement extending1mm sharedshoulder, appliedsameXYtofront/back/side. OriginalcompleteXYandtopologyretained. Remainingdensefrontsourcefinepaths revised twoendpoints, noorgantrim. Explicit newcarving/pose notsourceknownZ. Allprimary/medium/fine/sourceownershipthickness stillfreshreview. Possibleincompleteforkgrayoutsidereturnprojectionnotresolvedbyterminatingfinepath; sourcecontract remainsproposalnotclippingauthority.','branch_whole_bodies':records,'max_branch_displacement_mm':float(abs(dv).max()),'source_paths':paths,'printed':False},indent=2)+'\n');(out/'generator.py').write_bytes(Path(__file__).read_bytes())
