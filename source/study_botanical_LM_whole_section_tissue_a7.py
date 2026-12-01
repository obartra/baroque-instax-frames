"""AUTHOR LM7 full tissue chart proposal. No source-Z or author approval.
No integrated image height is used in new hood/lower fronts or reverse.
"""
from pathlib import Path
import sys,json,hashlib,numpy as np,trimesh as tm,manifold3d as md,shapely,triangle
from scipy.interpolate import CubicSpline
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import spsolve
from scipy.interpolate import RectBivariateSpline,PchipInterpolator
R=Path('/Users/os/repos/baroque-instax-frames');O=R/'build/botanical-LM-whole-section-tissue-a7-2026-11-23';Q=R/'quality/author-LM-whole-section-tissue-a7-2026-11-23';I=R/'quality/author-LM-divided-whole-tissue-a6-2026-11-23';F=.0944206008583691
sys.path.insert(0,str(R/'source'));from critic_mesh_renderer import render
from render_utils import plt
S=lambda a:(lambda t:t*t*t*(10+t*(-15+6*t)))(np.clip(a,0,1));H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
 d=np.load(p);return tm.Trimesh(d['vertices'],d['faces'],process=False)
def man(m):
 q=md.Manifold(md.Mesh64(vert_properties=np.array(m.vertices,dtype=np.float64,order='C'),tri_verts=np.array(m.faces,dtype=np.uint64,order='C')));assert q.status()==md.Error.NoError,q.status();return q
def native(m):
 q=m.to_mesh64();return tm.Trimesh(np.asarray(q.vert_properties)[:,:3],np.asarray(q.tri_verts),process=False)
def world(p):return np.c_[(p[:,0]-627)*F,(628-p[:,1])*F]
def cut(p):
 a=world(np.asarray(p.exterior.coords));q=tm.creation.extrude_polygon(shapely.Polygon(a),30);q.apply_translation([0,0,-10]);return man(q)
def interval(m,xy):
 pts,ids,_=m.ray.intersects_location(np.c_[xy,np.full(len(xy),20.)],np.tile([0,0,-1.],(len(xy),1)),multiple_hits=True);a=np.full(len(xy),-np.inf);b=np.full(len(xy),np.inf);np.maximum.at(a,ids,pts[:,2]);np.minimum.at(b,ids,pts[:,2]);return a,b
# Complete transverse rails are source-owned full bodies, not prior internal-face masks.
vctrl=np.array([0,.14,.29,.43,.57,.71,.84,.94,1.])
hood_top=np.array([[176,690],[170,682],[160,675],[149,669],[136,670],[126,673],[121,678],[120,682]],float)
hood_bottom=np.array([[174,700],[166,694],[159,689],[147,687],[140,694],[134,697],[126,694],[124,693]],float)
lower_top=np.array([[146,811],[155,802],[162,793],[170,786],[180,786],[189,791],[195,797],[197,802]],float)
lower_bottom=np.array([[145,819],[154,812],[164,810],[170,811],[174,807],[184,811],[193,811],[196,807]],float)
hood_z=np.array([
[3.10,3.35,3.55,3.50,3.65,3.68,3.45,3.15,2.95],
[3.15,3.65,3.95,3.70,4.12,4.22,3.90,3.35,2.95],
[3.20,3.90,4.25,3.85,4.45,4.52,4.12,3.48,2.90],
[3.15,4.05,4.32,3.89,4.62,4.58,4.04,3.30,2.80],
[3.10,4.18,4.45,3.91,4.62,4.35,3.60,3.04,2.70],
[3.05,4.18,4.38,3.96,4.42,4.03,3.25,2.80,2.65],
[3.00,3.82,4.02,3.90,4.04,3.54,2.98,2.71,2.64],
[2.95,3.25,3.42,3.40,3.39,3.16,2.88,2.72,2.65]])
lower_z=np.array([
[2.75,3.10,3.35,3.55,3.54,3.36,3.08,2.85,2.65],
[2.92,3.56,3.95,3.75,4.22,4.25,3.85,3.23,2.78],
[3.02,3.86,4.24,3.87,4.46,4.34,3.74,3.12,2.75],
[3.05,4.00,4.28,3.88,4.55,4.41,3.70,3.02,2.72],
[3.02,3.94,4.12,3.82,4.53,4.42,3.76,3.06,2.77],
[2.96,3.72,3.95,3.78,4.38,4.30,3.69,3.10,2.84],
[2.90,3.35,3.70,3.61,3.96,3.88,3.43,3.05,2.87],
[2.88,3.02,3.18,3.22,3.25,3.19,3.06,2.96,2.88]])
# Transverse XYZ sections: broad convex faces, unequal trough widths, full gray downward sides.
# All Z values are explicit modern artistic inference. No copied or residual source height.
hood_z=np.array([
[3.10,3.35,3.55,3.50,3.65,3.68,3.45,3.15,2.95],
[3.42,3.80,3.96,3.90,4.00,3.93,3.60,3.30,3.15],
[3.35,4.00,3.82,4.18,3.84,4.22,3.82,3.35,3.18],
[3.30,4.15,3.87,4.27,3.90,4.28,3.86,3.30,3.12],
[3.29,4.12,3.80,4.30,3.94,4.20,3.72,3.22,3.10],
[3.30,3.94,3.72,4.22,3.95,4.08,3.48,3.14,3.10],
[3.35,3.75,3.68,4.00,4.05,3.85,3.40,3.12,3.10],
[3.25,3.45,3.58,3.70,3.75,3.65,3.40,3.20,3.10]])
lower_z=np.array([
[2.75,3.10,3.35,3.55,3.54,3.36,3.08,2.85,2.65],
[3.30,3.65,3.95,3.78,4.10,4.17,3.78,3.30,3.13],
[3.32,3.99,3.76,4.14,3.82,4.25,3.81,3.30,3.10],
[3.33,4.11,3.80,4.25,3.86,4.31,3.86,3.30,3.08],
[3.33,4.00,3.78,4.23,3.85,4.32,3.89,3.34,3.12],
[3.35,3.80,3.72,4.06,3.81,4.25,3.82,3.35,3.16],
[3.38,3.62,3.69,3.83,3.80,4.02,3.70,3.35,3.20],
[3.30,3.43,3.56,3.61,3.65,3.67,3.55,3.35,3.22]])
section_v_positions=np.array([
[0,.14,.29,.43,.57,.71,.84,.94,1],
[0,.20,.35,.48,.62,.75,.85,.94,1],
[0,.12,.24,.40,.57,.74,.86,.95,1],
[0,.10,.25,.42,.60,.79,.89,.95,1],
[0,.18,.32,.49,.67,.83,.91,.96,1],
[0,.30,.42,.57,.70,.83,.91,.96,1],
[0,.38,.50,.61,.74,.84,.91,.97,1],
[0,.25,.40,.57,.70,.82,.90,.96,1]])
lower_z[4,1]=3.78;lower_z[5,1]=3.66;lower_z[6,1]=3.54
specs=[]
for name,top,bottom,z in [('whole-hood',hood_top,hood_bottom,hood_z),('whole-lower-fan',lower_top,lower_bottom,lower_z)]:
 xy=top[:,None,:]*(1-vctrl)[None,:,None]+bottom[:,None,:]*vctrl[None,:,None]
 # The full descending free face bows outward rather than ending at an interior crest.
 if name=='whole-hood':
  bow=np.array([0,-.3,-.7,-1.3,-2.3,-3.2,-3.3,-3.4]);xy[:,:,0]+=bow[:,None]*np.sin(np.pi*vctrl)[None,:]
 else:
  bow=np.array([0,.2,.6,1.0,1.2,1.1,.5,0]);xy[:,:,0]+=bow[:,None]*np.sin(np.pi*vctrl)[None,:]
 specs.append({'id':name,'station_u':np.linspace(0,1,8).tolist(),'transverse_v':vctrl.tolist(),'whole_source_XY_control_cage':xy.tolist(),'whole_front_Z_control_cage_mm':z.tolist(),'each_station_transverse_control_v':section_v_positions.tolist(),'vertical_body_gap_mm':.30 if name=='whole-hood' else .28,'root_until_u':.22,'edge_roll_mm':.16,'numeric_source_Z':None,'source_role':'full broad divided turning face with irregularly changing shoulders and gray descending continuation; count/back inferred'})
# Retain common material as substrate, but remove ENTIRE new free-body territories, not old face caps.
raw=load(I/'frozen-inputs/mother-authored-root-pose-before-reownership-exact.npz');outside=load(I/'frozen-inputs/retained-mother-exact.npz');domain=shapely.box(40,651,220,832);base=(man(outside)-cut(domain))+(man(raw)^cut(domain));middles=[];footprints={}
oldcontract=json.loads((I/'whole-source-face-contract.json').read_text())
for j,old in zip(specs,oldcontract['new_bodies']):
 a=np.array(old['contour_px']);a=np.r_[a,a[:1]];ss=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))];ss/=ss[-1];curve=CubicSpline(ss,a,bc_type='periodic');bd=curve(np.linspace(0,1,800,endpoint=False));p=shapely.Polygon(bd);assert p.is_valid
 x0,y0,x1,y1=p.bounds;xx,yy=np.meshgrid(np.arange(x0,x1,.40),np.arange(y0,y1,.40));xy=np.c_[xx.ravel(),yy.ravel()];xy=xy[shapely.contains_xy(p,xy[:,0],xy[:,1])];xy=np.r_[bd,xy];seg=np.c_[np.arange(len(bd)),np.roll(np.arange(len(bd)),-1)];z=triangle.triangulate({'vertices':xy,'segments':seg},'pq28a.10');xy=z['vertices'];ff=z['triangles'];boundary=shapely.distance(shapely.points(xy),p.boundary)<1e-8
 for _ in range(3):
  bad=boundary[ff].all(1)
  if not bad.any():break
  af=ff[bad];nv=xy[af].mean(1);ii=np.arange(len(xy),len(xy)+len(nv));xy=np.r_[xy,nv];ff=np.r_[ff[~bad],np.c_[af[:,0],af[:,1],ii],np.c_[af[:,1],af[:,2],ii],np.c_[af[:,2],af[:,0],ii]];boundary=shapely.distance(shapely.points(xy),p.boundary)<1e-8
 assert not boundary[ff].all(1).any()
 rr=[];cc=[];ww=[]
 for k in range(3):
  ia=ff[:,(k+1)%3];ib=ff[:,(k+2)%3];ic=ff[:,k];aa=xy[ia]-xy[ic];bb=xy[ib]-xy[ic];cot=(aa*bb).sum(1)/np.abs(aa[:,0]*bb[:,1]-aa[:,1]*bb[:,0]);rr.extend([ia,ib]);cc.extend([ib,ia]);ww.extend([cot/2,cot/2])
 adj=coo_matrix((np.concatenate(ww),(np.concatenate(rr),np.concatenate(cc))),shape=(len(xy),len(xy))).tocsr();lap=diags(np.asarray(adj.sum(1)).ravel())-adj
 line=shapely.LineString(np.r_[bd,bd[:1]]);arc=shapely.line_locate_point(line,shapely.points(xy[boundary]),normalized=True)
 if j['id']=='whole-hood':corners=[0,9,12,20];U=[0,1,1,0,0];V=[1,1,0,0,1]
 else:corners=[0,10,13,22];U=[0,1,1,0,0];V=[0,0,1,1,0]
 fr=shapely.line_locate_point(line,shapely.points(a[corners]),normalized=True);fr[0]=0;fr=np.r_[fr,1.];known=np.flatnonzero(boundary);free=np.flatnonzero(~boundary);uv=np.zeros((len(xy),2));uv[known]=np.c_[np.interp(arc,fr,U),np.interp(arc,fr,V)];uv[free]=spsolve(lap[free][:,free],-lap[free][:,known]@uv[known]);finev=np.linspace(0,1,141);rows=np.array([PchipInterpolator(vp,z)(finev)for vp,z in zip(j['each_station_transverse_control_v'],j['whole_front_Z_control_cage_mm'])]);front=RectBivariateSpline(j['station_u'],finev,rows,kx=3,ky=3).ev(uv[:,0],uv[:,1]);footprints[j['id']]=p;own=p.intersection(shapely.box(0,667,160,900))if j['id']=='whole-hood' else p.intersection(shapely.box(161,782,240,832));base=base-cut(own)
 j['complete_projection_source_WKT']=p.wkt;j['new_free_body_reownership_source_WKT']=own.wkt;j['actual_XY_mapping']='Positive full source polygon triangulation, cotangent harmonic full-boundary growth map. The sourceXY control cage is anatomical direction guide only, not actual vertex cage. No source height values used.';middles.append((j,xy,front,ff,uv))
base=native(base);np.savez_compressed(O/'retained-mother-exact.npz',vertices=base.vertices,faces=base.faces);parts=[];operations={}
for j,xy,f,ff,uv in middles:
 p=footprints[j['id']];q=world(xy);d=shapely.distance(shapely.points(xy),p.boundary)*F;boundary=d<1e-8;front=f.ravel();gap=j['vertical_body_gap_mm'];rho=np.clip(d/j['edge_roll_mm'],0,1);rounded=np.sqrt(np.maximum(0,2*rho-rho*rho));middle=front-gap/2;M=np.c_[q,middle];fm=ff.copy()
 if np.median(tm.Trimesh(M,fm,process=False).face_normals[:,2])<0:fm=fm[:,::-1]
 # Full artist-paired vertical reverse instead of a normal offset through tight curvature.
 # Not a normal-thickness minimum or source-known reverse. Gray return is in full section itself.
 frontv=np.c_[q,middle+gap*rounded/2];backv=np.c_[q,middle-gap*rounded/2];fr=frontv[:,2].copy();back=backv[:,2].copy()
 root_weight=1-S((uv[:,0]-.015)/j['root_until_u']);rids=np.flatnonzero(root_weight>0);top,bot=interval(base,frontv[rids,:2]);valid=np.isfinite(top)&np.isfinite(bot)&(top-bot>.05);qi=rids[valid];w=root_weight[qi];fr[qi]=(1-w)*fr[qi]+w*np.where(boundary[qi],(top[valid]+bot[valid])/2,top[valid]-.02);back[qi]=(1-w)*back[qi]+w*np.where(boundary[qi],(top[valid]+bot[valid])/2,bot[valid]+.02);assert(fr>=back).all();fr[boundary]=back[boundary]=(fr[boundary]+back[boundary])/2
 frontv[:,2]=fr;backv[:,2]=back;ff=ff.copy()
 if np.median(tm.Trimesh(frontv,ff,process=False).face_normals[:,2])<0:ff=ff[:,::-1]
 rev=np.empty(len(q),int);rev[boundary]=np.flatnonzero(boundary);rev[~boundary]=len(q)+np.arange((~boundary).sum());vertices=np.r_[frontv,backv[~boundary]];faces=np.r_[ff,rev[ff[:,::-1]]];m=tm.Trimesh(vertices,faces,process=False);assert m.is_watertight and m.is_winding_consistent;parts.append(m);np.savez_compressed(O/(j['id']+'-exact.npz'),vertices=vertices,faces=faces);np.savez_compressed(O/(j['id']+'-full-raw-construction.npz'),sourceXY=xy,actual_growth_uv=uv,authored_front_cage=np.array(j['whole_front_Z_control_cage_mm']),unblended_front=f,actual_front_XYZ=frontv,actual_reverse_XYZ=backv,actual_front=fr,actual_reverse=back,root_weight=root_weight,root_ray_valid_indices=qi,root_reference_top=top[valid],root_reference_bottom=bot[valid],faces_front=ff);m.export(O/(j['id']+'.stl'));operations[j['id']]={'root_queries':len(rids),'finite_valid_root_queries':len(qi),'native_vertices':len(vertices),'native_faces':len(faces),'native_zeros':int((m.area_faces==0).sum()),'actual_CSG_overlap_mother_mm3':float((man(m)^man(base)).volume()),'dimension_mm':np.ptp(vertices,axis=0).tolist(),'source_depth_claim':None};print(j['id'],operations[j['id']],flush=True)
retained=[]
for n in ['outside-C','C-gray-under-return','inner-upper-return','inner-lower-return']:
 p=I/(n+'-exact.npz');retained.append(load(p));operations[n]={'input_absolute_path':str(p),'sha256':H(p),'operation':'Retained exact native bytes; no new approval inherited.'}
whole=native(md.Manifold.batch_boolean([man(base)]+[man(m)for m in retained+parts],md.OpType.Add));np.savez_compressed(O/'LM7-whole-exact.npz',vertices=whole.vertices,faces=whole.faces);whole.export(O/'LM7-whole.stl');rawassembly=tm.util.concatenate([base]+retained+parts);np.savez_compressed(O/'LM7-raw-parts-exact.npz',vertices=rawassembly.vertices,faces=rawassembly.faces)
(O/'whole-body-controls.json').write_text(json.dumps({'role':'AUTHOR new whole connected material sections. Not approved.','new_complete_bodies':specs,'numerical_controls':'All numerical Z/skin/reverse/root values artist-inferred; none recovered from brightness/normalmap/imageheight. Source paths/full outlines proposals, not antique/count proofs.','whole_mother':'Exact old actual substrate used outside new body projection. Original field retained on other material, therefore still a held risk; new hood/lower front uses no source scalar residual.','operations':operations,'independent_review_required':True},indent=2)+'\n')
print('WHOLE',len(whole.vertices),len(whole.faces),str(O),flush=True)
fig,axs=plt.subplots(2,4,figsize=(18,13),dpi=155)
for ax,(lab,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',24,-135,None),('right',24,-45,None),('low',6,-90,None),('reverse',-90,-90,None),('opposite low',10,90,None),('rake left',90,-90,[.94,0,.342]),('rake right',90,-90,[-.94,0,.342])]):render(ax,[(whole,np.array([.6]*3))],e,a,width=1300,light_direction=l,relief_shadows=False);ax.set_title(lab)
fig.suptitle('AUTHOR LM7 complete section-grown tissue / unapproved');fig.tight_layout();fig.savefig(O/'actual-eight-whole.png');plt.close(fig)
