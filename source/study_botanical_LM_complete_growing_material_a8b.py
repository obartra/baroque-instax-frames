"""AUTHOR LM8 complete new material, no old mesh/source-height anatomy.
Full whole S/C mother + complete source-owned leaf/gathering branches.
All numeric XYZ/reverse/roots new artistic inference; no author approval.
"""
from pathlib import Path
import sys,json,hashlib,numpy as np,trimesh as tm,manifold3d as md
from scipy.interpolate import CubicSpline,PchipInterpolator
R=Path('/Users/os/repos/baroque-instax-frames');O=R/'build/botanical-LM-complete-growing-material-a8b-2026-11-23';Q=R/'quality/author-LM-complete-growing-material-a8-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
sys.path.insert(0,str(R/'source'));from critic_mesh_renderer import render
from render_utils import plt
sm=lambda a:(lambda t:t*t*t*(10+t*(-15+6*t)))(np.clip(a,0,1));H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def man(m):
 q=md.Manifold(md.Mesh64(vert_properties=np.array(m.vertices,dtype=np.float64,order='C'),tri_verts=np.array(m.faces,dtype=np.uint64,order='C')));assert q.status()==md.Error.NoError,q.status();return q
def native(q):
 a=q.to_mesh64();return tm.Trimesh(np.asarray(a.vert_properties)[:,:3],np.asarray(a.tri_verts),process=False)
def intervals(m,xy):
 a,ii,_=m.ray.intersects_location(np.c_[xy,np.full(len(xy),20.)],np.tile([0,0,-1.],(len(xy),1)),multiple_hits=True);hi=np.full(len(xy),-np.inf);lo=np.full(len(xy),np.inf);np.maximum.at(hi,ii,a[:,2]);np.minimum.at(lo,ii,a[:,2]);return hi,lo
U=np.array([-1,-.78,-.48,-.16,.22,.55,.80,1.])
path=[[100,862],[110,842],[128,820],[150,799],[167,775],[180,748],[185,719],[179,690],[164,668],[143,660],[121,659],[102,662],[87,671],[80,684],[81,699],[91,705],[99,701],[99,696],[96,694]]
minus=[7,8,9,10,10,11,12,13,16,17,14,13,12,10,8,4.8,2.6,1.4,.65];plus=[6,8,10,12,13,13,12,14,16,17,14,15,11,6.5,6,4.8,2.6,1.4,.65]
z=[3.15,3.30,3.55,3.80,3.9,4.,4.,4.10,4.20,4.25,4.30,4.35,4.30,4.15,3.95,3.90,4.00,4.15,4.20]
sections=np.array([
[-.26,-.06,.13,.25,.27,.16,-.02,-.27],[-.40,-.15,.05,.36,.38,.17,-.08,-.35],[-.5,-.26,-.08,.25,.49,.25,-.05,-.4],[-.55,-.35,-.16,.17,.56,.33,-.05,-.45],[-.55,-.40,-.24,.11,.52,.38,.03,-.4],[-.58,-.43,-.20,.14,.58,.40,.05,-.4],[-.60,-.43,-.22,.11,.62,.43,.04,-.4],[-.58,-.36,-.05,.35,.62,.34,-.06,-.4],[-.58,-.32,.10,.48,.54,.16,-.20,-.43],[-.56,-.30,.03,.43,.61,.30,-.10,-.45],[-.60,-.31,.04,.42,.58,.19,-.20,-.43],[-.65,-.30,.11,.47,.54,.05,-.23,-.45],[-.60,-.24,.18,.48,.30,-.05,-.20,-.42],[-.46,-.13,.17,.32,.14,-.13,-.28,-.42],[-.25,-.03,.17,.22,.08,-.15,-.31,-.40],[-.15,.02,.14,.17,.03,-.16,-.25,-.33],[-.15,.04,.16,.12,-.02,-.13,-.19,-.24],[-.10,.04,.11,.06,-.02,-.10,-.14,-.18],[-.08,0,.04,.05,.02,-.02,-.06,-.08]])
specs=[{'id':'whole-S-C-mother','path_source_px':path,'width_minus_px':minus,'width_plus_px':plus,'middle_Z_mm':z,'front_sections_mm':sections.tolist(),'reverse_depth_mm':.88,'nt':721,'nu':101,'role':'One complete lower root→S spine→broad shared shoulder→full C turned face→compact returning terminal. Replaces every old main C/S/mother mesh, not a rib added to retained tube.','root_fit':False}]
# Whole leaf/returned material sections vary across complete face, not capped paths.
hood=[[-.35,-.05,.18,.34,.15,.12,-.1,-.35],[-.45,.0,.36,.28,.55,.29,-.12,-.50],[-.5,.08,.53,.14,.62,.22,-.18,-.56],[-.5,.16,.59,.26,.52,.04,-.26,-.55],[-.34,.18,.48,.41,.22,-.08,-.30,-.48],[-.15,.10,.25,.30,.17,-.05,-.18,-.24]]
lower=[[-.24,-.03,.18,.28,.12,.02,-.1,-.26],[-.42,.04,.48,.16,.49,.22,-.17,-.46],[-.48,.17,.59,.28,.46,.03,-.25,-.55],[-.42,.21,.55,.32,.26,-.1,-.3,-.52],[-.20,.09,.24,.28,.10,-.08,-.24,-.32]]
def branch(name,path,wm,wp,zz,role,profile=None,root=.20,depth=.68):
 n=len(path)
 if profile is None:
  base=np.array([-.40,-.12,.22,.42,.26,.02,-.24,-.42]);end=np.array([-.15,.02,.19,.20,.06,-.12,-.21,-.24]);profile=[(base*(1-t)+end*t).tolist()for t in np.linspace(0,1,n)]
 specs.append({'id':name,'path_source_px':path,'width_minus_px':wm,'width_plus_px':wp,'middle_Z_mm':zz,'front_sections_mm':profile,'reverse_depth_mm':depth,'nt':241,'nu':81,'role':role,'root_fit':True,'root_fit_until_t':root})
branch('upper-receiving-shoulder',[[174,677],[157,650],[137,635],[119,630],[112,630]],[3,7,8,6,1.0],[3,8,8,5,1.0],[4.1,4.15,4.10,3.85,3.65],'Complete broad upper receiving face behind C, own full gray margins. LU35 remains separate unchanged receiver; poses need actual contact review.',root=.17)
branch('upper-upright-gathering',[[187,689],[189,670],[184,652],[175,638]],[3,6,8,2],[3,8,7,2],[4.05,4.15,4.30,4.20],'Complete broad upright lamina from shared S shoulder into source gray outer lobe, not retained scalar projection.',root=.20)
branch('whole-inward-hood',[[177,695],[165,684],[149,678],[134,680],[128,687],[132,692]],[3,6,9.5,10,8,2.2],[3,7,9,10,7,2.2],[4.15,4.10,4.10,4.05,3.90,3.70],'Complete source hood with broad growing banks, unequal lower face/gray return; no old blank mother or LM7 divided chart retained.',hood,root=.22,depth=.72)
branch('inner-upper-return',[[182,739],[173,725],[157,713],[145,710]],[2.5,6.5,8,1.8],[2.5,7.5,7,1.8],[4.,4.15,4.20,4.10],'Complete broad shorter inward leaf upper return with gray underside from shared S; source terminal not separate tube.',root=.22)
branch('inner-lower-return',[[179,752],[174,739],[163,727],[156,724]],[2.4,5,6.5,1.4],[2.4,6,6,1.4],[3.95,4.15,4.25,4.13],'Complete subordinate inward leaf below upper return, unequal size and flow.',root=.24,depth=.60)
branch('lower-upright-whole-blade',[[143,815],[150,791],[151,770],[143,753]],[3,6,7.5,2.6],[3,6.5,8,2.6],[3.72,3.90,4.20,4.18],'Complete lower upright broad leaf, not old scalar three tips. Root broadens into S receiving shoulder, all outer gray faces present.',root=.21)
branch('lower-upright-side-face',[[149,791],[157,778],[164,761]],[2,4.5,1.5],[2,5.5,1.5],[3.90,4.10,4.12],'Unequal side division of broad upright leaf, concealed root inferred; whole returned body not applied cord.',root=.30,depth=.54)
branch('whole-lower-receiving-fan',[[143,817],[158,804],[176,795],[189,798],[192,806]],[3,7,9.5,8,2.2],[3,7,9.5,8,2.2],[3.75,3.95,4.10,4.12,3.88],'Whole lower receiving fan curves through broad upper shoulder/face into full descended gray edge, source lower quiet cheek not retained.',lower,root=.23,depth=.70)
branch('lower-left-whole-leaf',[[110,850],[100,834],[102,818],[111,807]],[2.5,9,8,1.6],[2.5,8,7,1.6],[3.20,3.50,3.80,3.91],'Whole lower-left leaf sprouts from root common material, source wider gray lobe included.',root=.22)
branch('lower-continuation-return',[[108,851],[128,836],[150,830],[166,832],[173,836]],[2.5,6,7,5,1.8],[2.5,6,7,5,1.8],[3.20,3.50,3.75,3.90,3.83],'Complete lower rightward return above neighboring buds; proposed continuation not installed CL connection.',root=.22,depth=.64)
# All complete bodies generated from XYZ charts; no source-height/old-mother input is read.
# A8b whole-body reconstruction after author self-rejected A8 smooth-strip state.
# Exact A8 remains untouched. All following controls are own authored source-XY/Z,
# not source intensity samples or additive narrow ridge geometry.
a=specs[0]
a['width_minus_px']=[6,7,8,8.5,8.5,8,8,9,12,19,23,17,12,9,7,4.8,2.6,1.4,.65]
a['width_plus_px']=[5,6.5,8,9,9,8,8,10,12,11,13,14,11,6.5,6,4.8,2.6,1.4,.65]
a['reverse_depth_mm']=.62
# Full-bank sections progressively roll from a narrow asymmetric S spine into a
# broad inner-descending C face. Width and face construction BOTH change.
a['front_sections_mm']=[
[-.24,-.02,.18,.29,.19,.05,-.12,-.26],[-.3,-.08,.14,.37,.24,.02,-.13,-.30],
[-.34,-.15,.07,.41,.31,.09,-.1,-.34],[-.40,-.24,-.06,.38,.48,.16,-.08,-.34],
[-.4,-.27,-.14,.24,.53,.20,-.10,-.36],[-.42,-.30,-.15,.12,.56,.22,-.09,-.36],
[-.42,-.28,-.13,.13,.52,.24,-.05,-.34],[-.46,-.24,-.05,.29,.57,.18,-.12,-.38],
[-.44,-.22,.09,.34,.45,.14,-.15,-.38],[-.36,-.20,-.03,.17,.48,.18,-.11,-.40],
[-.28,-.10,.04,-.09,.25,.40,.03,-.38],[-.32,-.07,.13,.0,.26,.37,-.05,-.38],
[-.38,-.02,.23,.34,.16,-.08,-.20,-.38],[-.32,.04,.25,.32,.14,-.13,-.27,-.37],
[-.2,.03,.20,.23,.06,-.15,-.27,-.34],[-.15,.02,.14,.17,.03,-.13,-.23,-.30],
[-.15,.04,.16,.12,-.02,-.13,-.19,-.24],[-.10,.04,.11,.06,-.02,-.10,-.14,-.18],
[-.08,0,.04,.05,.02,-.02,-.06,-.08]]
# Source-observed complete hood has unequal hanging lobes sharing a broad upper
# bank, NOT three separate finger/tube bodies. Width valleys are exterior turns;
# full transverse faces move relative to that shared whole outline.
a=next(q for q in specs if q['id']=='whole-inward-hood')
a.update(path_source_px=[[179,698],[171,688],[163,681],[155,677],[150,676],[143,676],[138,678],[132,681],[127,684],[126,688]],
 width_minus_px=[3,6,8,12,10,16,13,14,8,1.4],
 width_plus_px=[3,6,7,6.5,6,6,5,5,4,1.4],
 middle_Z_mm=[4.1,4.25,4.45,4.50,4.45,4.47,4.42,4.25,4.0,3.8],
 front_sections_mm=[[-.26,-.02,.19,.27,.13,.04,-.12,-.30],[-.36,.07,.40,.18,.38,.13,-.13,-.38],[-.44,.25,.49,.15,.45,.19,-.10,-.4],[-.48,.32,.53,.24,.38,.05,-.16,-.45],[-.42,.25,.48,.25,.33,.03,-.17,-.43],[-.44,.32,.53,.18,.35,.0,-.18,-.46],[-.42,.23,.49,.28,.27,-.05,-.20,-.43],[-.36,.20,.45,.32,.20,-.08,-.21,-.39],[-.22,.10,.24,.25,.12,-.05,-.17,-.29],[-.10,0,.07,.08,.03,-.04,-.10,-.15]],
 reverse_depth_mm=.58)
# Whole source upright gather, unequal contour lobes along connected broad face.
a=next(q for q in specs if q['id']=='upper-upright-gathering')
a.update(path_source_px=[[187,689],[188,679],[188,670],[185,663],[184,657],[178,651],[175,643],[175,638]],
 width_minus_px=[3,4,6,5,8,6,5,1.2],width_plus_px=[3,6,9,6,10,5,4,1.2],middle_Z_mm=[4.05,4.15,4.25,4.35,4.40,4.35,4.25,4.1])
# A whole three-ended source leaf; subordinate width lobes belong to one shared
# full lamina, rather than quiet spear plus narrow isolated side ribbon.
a=next(q for q in specs if q['id']=='lower-upright-whole-blade')
a.update(path_source_px=[[143,815],[148,797],[151,784],[153,774],[151,768],[150,762],[147,754],[145,749]],
 width_minus_px=[3,5,5.5,6,9,5,6,1.8],width_plus_px=[3,6,8,11,7,5,5,1.8],middle_Z_mm=[3.72,3.85,4.0,4.12,4.18,4.25,4.27,4.2])
# Separate old side-face study was a generic blade. Its territory is now part of
# this complete leaf outline; no face deletion from an already built candidate.
specs=[q for q in specs if q['id']!='lower-upright-side-face']
# New whole lower fan with changing unequal exterior scallops and whole broad
# face banks, not parallel ribs on a retained quiet cheek.
a=next(q for q in specs if q['id']=='whole-lower-receiving-fan')
a.update(path_source_px=[[143,817],[153,806],[164,799],[174,794],[180,794],[187,797],[193,801],[194,807]],
 width_minus_px=[3,5,6,7,5,6,5,1.6],width_plus_px=[3,7,10,11,8,12,9,1.6],middle_Z_mm=[3.75,3.95,4.2,4.40,4.42,4.37,4.19,3.92],
 front_sections_mm=[[-.23,-.02,.16,.24,.10,.0,-.12,-.26],[-.37,.08,.40,.21,.36,.15,-.11,-.38],[-.42,.22,.51,.27,.38,.03,-.2,-.46],[-.44,.31,.57,.31,.21,-.10,-.28,-.5],[-.40,.22,.51,.32,.22,-.08,-.23,-.46],[-.40,.25,.50,.23,.17,-.11,-.27,-.48],[-.27,.17,.38,.29,.10,-.10,-.22,-.35],[-.12,.03,.13,.14,.04,-.06,-.13,-.20]],reverse_depth_mm=.56)
# Recompute complete unequal front section rows for changed source station count,
# only when that body did not receive explicit new whole-bank sections above.
for a in specs:
 if len(a['front_sections_mm'])!=len(a['path_source_px']):
  old=np.array(a['front_sections_mm']);a['front_sections_mm']=PchipInterpolator(np.linspace(0,1,len(old)),old,axis=0)(np.linspace(0,1,len(a['path_source_px']))).tolist()
parts=[];records={};base=None
for j in specs:
 p=np.array(j['path_source_px'],float);ss=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];ss/=ss[-1];t=np.linspace(0,1,j['nt']);u=np.linspace(-1,1,j['nu']);cur=CubicSpline(ss,p,bc_type='natural');xy=cur(t);dv=cur(t,1);dv/=np.linalg.norm(dv,axis=1)[:,None];nn=np.c_[-dv[:,1],dv[:,0]];wm=PchipInterpolator(ss,j['width_minus_px'])(t);wp=PchipInterpolator(ss,j['width_plus_px'])(t);width=np.where(u[None,:]<0,wm[:,None],wp[:,None]);proj=xy[:,None,:]+nn[:,None,:]*width[:,:,None]*u[None,:,None];m0=PchipInterpolator(ss,j['middle_Z_mm'])(t);rows=PchipInterpolator(ss,np.array(j['front_sections_mm']),axis=0)(t);offset=np.array([PchipInterpolator(U,row)(u)for row in rows]);front=m0[:,None]+offset
 # Independent broad reverse changes through the root, shoulder and free descent.
 reverse=m0[:,None]-j['reverse_depth_mm']+.10*np.cos(np.pi*u)[None,:]+.08*np.sin(np.pi*t)[:,None]*u[None,:]
 assert(front>reverse).all(),j['id']
 length=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]*F;dist=np.minimum(np.minimum(length,length[-1]-length)[:,None],width*F*(1-abs(u)[None,:]));rho=np.clip(dist/.12,0,1);roll=np.sqrt(np.maximum(0,2*rho-rho*rho));mid=(front+reverse)/2;gap=(front-reverse)*roll;fz=mid+gap/2;bz=mid-gap/2;wxy=np.c_[(proj.reshape(-1,2)[:,0]-627)*F,(628-proj.reshape(-1,2)[:,1])*F];boundary=dist.ravel()<1e-10
 ids=np.arange(len(wxy)).reshape(len(t),len(u));faces=np.stack([np.stack([ids[:-1,:-1],ids[1:,:-1],ids[1:,1:]],-1),np.stack([ids[:-1,:-1],ids[1:,1:],ids[:-1,1:]],-1)],-2).reshape(-1,3)
 # At rectangle corners choose the diagonal containing an actual interior node.
 for aa,bb in [(0,len(u)-2),(len(t)-2,0)]:
  k=(aa*(len(u)-1)+bb)*2;faces[k:k+2]=[[ids[aa,bb],ids[aa+1,bb],ids[aa,bb+1]],[ids[aa+1,bb],ids[aa+1,bb+1],ids[aa,bb+1]]]
 rootinfo={}
 if j['root_fit']:
  weight=1-sm((t-.015)/j['root_fit_until_t']);weight=np.repeat(weight,len(u));ri=np.flatnonzero(weight>0);top,bot=intervals(base,wxy[ri]);valid=np.isfinite(top)&np.isfinite(bot)&(top>bot+.04);qi=ri[valid];w=weight[qi];a=fz.ravel();b=bz.ravel();ft=np.where(boundary[qi],(top[valid]+bot[valid])/2,top[valid]-.015);bt=np.where(boundary[qi],(top[valid]+bot[valid])/2,bot[valid]+.015);a[qi]=(1-w)*a[qi]+w*ft;b[qi]=(1-w)*b[qi]+w*bt;rootinfo={'query_vertices':len(ri),'actual_interval_hits':int(valid.sum()),'missing_intervals':int((~valid).sum()),'scope':'Finite actual root pose; new source-hidden attachment artist inferred, not source depth/contact/strength certificate.'}
 else:weight=np.zeros(len(wxy))
 fv=np.c_[wxy,fz.ravel()];bv=np.c_[wxy,bz.ravel()];assert np.all(fv[:,2]>=bv[:,2]);fv[boundary]=bv[boundary]=(fv[boundary]+bv[boundary])/2
 if np.median(tm.Trimesh(fv,faces,process=False).face_normals[:,2])<0:faces=faces[:,::-1]
 rev=np.empty(len(wxy),int);rev[boundary]=np.flatnonzero(boundary);rev[~boundary]=len(wxy)+np.arange((~boundary).sum());v=np.r_[fv,bv[~boundary]];ff=np.r_[faces,rev[faces[:,::-1]]];m=tm.Trimesh(v,ff,process=False);assert m.is_watertight and m.is_winding_consistent,(j['id'],'closure');assert (m.area_faces>0).all(),(j['id'],'zero');parts.append(m);np.savez_compressed(O/(j['id']+'-exact.npz'),vertices=v,faces=ff);np.savez_compressed(O/(j['id']+'-raw-chart.npz'),source_XY=proj,station_t=t,transverse_u=u,authored_front_before_root=front,authored_reverse_before_root=reverse,actual_front_XYZ=fv,actual_reverse_XYZ=bv,front_faces=faces,root_weight=weight,closure_boundary=boundary);m.export(O/(j['id']+'.stl'));records[j['id']]={'role':j['role'],'native_vertices':len(v),'native_faces':len(ff),'native_zeros':0,'source_chart_bounds_px':[proj.reshape(-1,2).min(0).tolist(),proj.reshape(-1,2).max(0).tolist()],'root_pose':rootinfo,'dimension_mm':np.ptp(v,axis=0).tolist()};print(j['id'],records[j['id']],flush=True)
 # Pose each new root against actual accumulated whole material, not an abstract fixed plane.
 base=m if base is None else native(man(base)+man(m))
whole=base;raw=tm.util.concatenate(parts);np.savez_compressed(O/'LM8-raw-parts-exact.npz',vertices=raw.vertices,faces=raw.faces);np.savez_compressed(O/'LM8-whole-exact.npz',vertices=whole.vertices,faces=whole.faces);whole.export(O/'LM8-whole.stl');(O/'whole-source-and-depth-controls.json').write_text(json.dumps({'role':'AUTHOR complete new LM8 material, no selfapproval','all_new_complete_bodies':specs,'actual_parts':records,'no_inherited_geometry_loaded':True,'no_source_height_brightness_normalmap_loaded':True,'source_and_unknowns':'Original source visible outlines/relative broad anatomy guide own full-body projection and part growth. NumericalZ/back/hiddenroot/count artist inferred. These source projections are proposals, not measured cutting authority.','negative_space':'No generic whole envelope/floor/ground/bay filling; only explicit new material bodies unioned. Visible source gray rail ground between branches is context, not body geometry.','LU35':'Exact unchanged separate context to be examined; no whole-unit installed fit approval.','new_reverse':'Complete artist reverse stations follow whole sculpture differently from front; closure rolls .12mm across full margin. Vertical graph gaps are not normal-wall/process limits.','old_failures':'No LM1–7 vertices, faces, frontfield, C or mother geometry loaded into this construction. Prior failures immutable; referenced only for review/source comparison.'},indent=2)+'\n');print('WHOLE',len(whole.vertices),len(whole.faces),flush=True)
fig,axs=plt.subplots(2,4,figsize=(19,14),dpi=155)
for ax,(lab,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',24,-135,None),('right',24,-45,None),('low',6,-90,None),('reverse',-90,-90,None),('opposite low',10,90,None),('rake left',90,-90,[.94,0,.342]),('rake right',90,-90,[-.94,0,.342])]):render(ax,[(whole,np.array([.6]*3))],e,a,width=1400,light_direction=l,relief_shadows=False);ax.set_title(lab)
fig.suptitle('AUTHOR LM8b complete growing unequal source material · new artist depth/reverse, UNAPPROVED');fig.tight_layout();fig.savefig(O/'actual-eight-whole.png');plt.close(fig)
