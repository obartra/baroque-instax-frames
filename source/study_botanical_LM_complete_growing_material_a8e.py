"""AUTHOR LM8e full connected source laminae, whole intrinsic fanning charts.
No self acceptance. A8/A8b/A8c remain immutable self-rejected actual controls.
"""
from pathlib import Path
import ast,sys,json,numpy as np,trimesh as tm,triangle,manifold3d as md
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import spsolve
from scipy.interpolate import PchipInterpolator
from shapely.geometry import Polygon,Point
R=Path('/Users/os/repos/baroque-instax-frames');O=R/'build/botanical-LM-complete-growing-material-a8e-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
sys.path.insert(0,str(R/'source'));from critic_mesh_renderer import render
from render_utils import plt
# Reuses only author's complete source-XY organ proposals, not rejected geometry
# or RBF Z fields. Full growing material chart and all numeric3D rebuilt here.
a=ast.parse((R/'source/study_botanical_LM_complete_growing_material_a8c.py').read_text());P=ast.literal_eval(next(q.value for q in a.body if isinstance(q,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='P'for t in q.targets)))
ends={'main-C-S':([99,698],[96,694]),'upper-receiving':([112,639],[117,629]),'upper-upright':([174,649],[195,660]),'whole-hood':([150,686],[138,673]),'upper-inward-leaf':([145,715],[148,707]),'lower-inward-leaf':([154,730],[159,723]),'whole-lower-upright':([137,769],[165,765]),'whole-lower-fan':([165,790],[189,810]),'whole-lower-left-leaf':([96,822],[115,805]),'whole-lower-continuation':([158,826],[167,842])}
U=np.array([0,.14,.32,.51,.70,.86,1]);T=np.array([0,.18,.42,.68,.86,1])
# Whole full-face transverse bank sequences in mm, differ by full organ role.
# These are NOT narrow applied rib strips and NOT source brightness samples.
banks={
'main-C-S':[[0,.14,.38,.31,.04,-.17,-.30],[-.32,-.14,.28,.56,.19,-.16,-.34],[-.43,-.21,.08,.49,.33,-.13,-.36],[-.35,-.08,.29,.13,.48,.04,-.38],[-.32,.10,.40,.13,.29,-.10,-.35],[-.08,.03,.09,.05,-.02,-.08,-.12]],
'whole-hood':[[-.15,.05,.15,.13,.02,-.1,-.2],[-.3,.06,.41,.16,.35,.02,-.31],[-.35,.31,.55,.13,.49,.28,-.4],[-.25,.45,.22,.45,.14,.35,-.4],[-.20,.25,.34,.11,.39,.10,-.3],[-.22,.08,.14,-.02,.15,.0,-.27]],
'whole-lower-fan':[[-.18,0,.16,.19,.05,-.1,-.2],[-.3,.12,.35,.12,.43,.06,-.3],[-.4,.29,.51,.15,.45,.22,-.4],[-.33,.40,.14,.44,.21,.26,-.38],[-.2,.14,.24,.12,.32,.11,-.28],[-.19,.01,.13,.08,.02,-.1,-.25]],
'whole-lower-upright':[[-.16,0,.21,.26,.11,-.10,-.24],[-.31,-.06,.34,.51,.13,-.12,-.3],[-.34,.04,.42,.25,.43,.09,-.35],[-.3,.24,.45,.16,.34,.07,-.35],[-.24,.13,.29,.12,.31,.04,-.26],[-.18,.07,.17,.04,.15,-.04,-.22]],
'upper-upright':[[-.15,.05,.17,.18,.02,-.10,-.2],[-.28,.05,.35,.29,.18,-.08,-.30],[-.33,.18,.46,.15,.43,.07,-.35],[-.27,.35,.12,.39,.20,.18,-.32],[-.24,.20,.31,.12,.24,.03,-.27],[-.20,.01,.13,.08,.14,-.02,-.22]]}
other=[[-.2,-.03,.22,.34,.17,-.08,-.26],[-.3,-.07,.27,.46,.21,-.09,-.31],[-.34,.05,.39,.26,.41,.04,-.34],[-.30,.18,.38,.14,.28,-.04,-.32],[-.22,.13,.27,.10,.18,-.07,-.26],[-.15,.03,.12,.05,.04,-.06,-.18]]
zbase={'main-C-S':[3.1,3.6,4.05,4.15,4.1,4.1],'whole-hood':[4.05,4.20,4.40,4.5,4.25,3.95],'whole-lower-fan':[3.7,3.95,4.25,4.4,4.22,3.95],'whole-lower-upright':[3.65,3.9,4.15,4.35,4.3,4.1],'upper-upright':[4.0,4.15,4.3,4.45,4.3,4.1],'upper-receiving':[4.0,4.1,4.1,4.05,3.9,3.65],'upper-inward-leaf':[3.9,4.1,4.3,4.35,4.2,3.95],'lower-inward-leaf':[3.9,4.05,4.25,4.3,4.15,3.95],'whole-lower-left-leaf':[3.25,3.5,3.7,3.95,4.,3.8],'whole-lower-continuation':[3.2,3.5,3.8,4.,4.1,3.9]}
def man(m):
 q=md.Manifold(md.Mesh64(vert_properties=np.array(m.vertices,dtype=np.float64,order='C'),tri_verts=np.array(m.faces,dtype=np.uint64,order='C')));assert q.status()==md.Error.NoError;return q
def native(q):
 a=q.to_mesh64();return tm.Trimesh(np.asarray(a.vert_properties)[:,:3],np.asarray(a.tri_verts),process=False)
def intervals(m,xy):
 a,ii,_=m.ray.intersects_location(np.c_[xy,np.full(len(xy),20.)],np.tile([0,0,-1.],(len(xy),1)),multiple_hits=True);hi=np.full(len(xy),-np.inf);lo=np.full(len(xy),np.inf);np.maximum.at(hi,ii,a[:,2]);np.minimum.at(lo,ii,a[:,2]);return hi,lo
smooth=lambda a:(lambda t:t*t*(3-2*t))(np.clip(a,0,1));base=None;raw=[];rec={}
for name,p0 in P.items():
 p=np.array(p0,float);poly=Polygon(p);n=len(p);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[p,p[:1]],axis=0),axis=1))];aa=p0.index(ends[name][0]);bb=p0.index(ends[name][1]);assert 0<aa<bb<n-1
 tri=triangle.triangulate({'vertices':p,'segments':np.c_[np.arange(n),np.roll(np.arange(n),-1)]},'pqa.12');xy=tri['vertices'];faces=tri['triangles'];boundary=np.zeros(len(xy),bool);boundary[np.unique(tri['segments'])]=True
 # Split interior chart chords between two boundary nodes BEFORE 3D evaluation.
 ee=np.sort(np.r_[faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]],axis=1);ue,ec=np.unique(ee,axis=0,return_counts=True);bad=ue[(ec==2)&boundary[ue].all(1)];xy=list(xy);mids={}
 for e in bad:mids[tuple(e)]=len(xy);xy.append((np.array(xy[e[0]])+np.array(xy[e[1]]))/2)
 new=[]
 for f in faces:
  ring=[];changed=False
  for i in range(3):
   a=int(f[i]);b=int(f[(i+1)%3]);ring.append(a);key=tuple(sorted((a,b)))
   if key in mids:ring.append(mids[key]);changed=True
  if changed:
   c=len(xy);xy.append(np.mean(np.array(xy)[f],axis=0));new.extend([[ring[i],ring[(i+1)%len(ring)],c]for i in range(len(ring))])
  else:new.append(f.tolist())
 xy=np.array(xy);faces=np.array(new);boundary=np.r_[boundary,np.zeros(len(xy)-len(boundary),bool)];bi=np.flatnonzero(boundary);arc=np.empty(len(bi))
 # Exact source boundary arclength assigns four sides to a convex rectangle.
 for k,idx in enumerate(bi):
  ds=[];loc=[]
  for i in range(n):
   d=p[(i+1)%n]-p[i];tt=np.clip(np.dot(xy[idx]-p[i],d)/np.dot(d,d),0,1);ds.append(np.linalg.norm(xy[idx]-p[i]-tt*d));loc.append(s[i]+tt*(s[i+1]-s[i]))
  arc[k]=loc[np.argmin(ds)]
 tuv=np.zeros((len(xy),2));bval=np.zeros((len(bi),2));a0=s[aa];b0=s[bb];c0=s[n-1];end=s[-1]
 q=arc<=a0;bval[q,0]=arc[q]/a0
 q=(arc>a0)&(arc<=b0);bval[q,0]=1;bval[q,1]=(arc[q]-a0)/(b0-a0)
 q=(arc>b0)&(arc<=c0);bval[q,0]=1-(arc[q]-b0)/(c0-b0);bval[q,1]=1
 q=arc>c0;bval[q,1]=1-(arc[q]-c0)/(end-c0)
 tuv[bi]=bval
 # Geometric cotangent whole-domain harmonic coordinates replace8d's
 # valence-weighted graph coordinates, which left actual gradient chatter.
 # SourceXY is unchanged; this is a new complete front/reverse deformation,
 # not cosmetic rendering or a smoothing of exported triangles.
 qxy=xy[faces];av=qxy[:,1]-qxy[:,0];bv=qxy[:,2]-qxy[:,0];area2=np.abs(av[:,0]*bv[:,1]-av[:,1]*bv[:,0]);ee=[];ww=[]
 for kk in range(3):
  aa=qxy[:,(kk+1)%3]-qxy[:,kk];bb=qxy[:,(kk+2)%3]-qxy[:,kk];cot=np.einsum('ij,ij->i',aa,bb)/area2;ee.append(faces[:,[(kk+1)%3,(kk+2)%3]]);ww.append(cot*.5)
 ee=np.concatenate(ee);ww=np.concatenate(ww);adj=coo_matrix((np.r_[ww,ww],(np.r_[ee[:,0],ee[:,1]],np.r_[ee[:,1],ee[:,0]])),shape=(len(xy),len(xy))).tocsr();lap=diags(np.asarray(adj.sum(1)).ravel())-adj;ii=np.flatnonzero(~boundary);tuv[ii]=spsolve(lap[ii][:,ii],-lap[ii][:,bi]@bval);t,u=tuv.T
 assert t.min()>-1e-8 and t.max()<1+1e-8 and u.min()>-1e-8 and u.max()<1+1e-8,name
 t=np.clip(t,0,1);u=np.clip(u,0,1)
 # Full source-owned fan/bank heights use intrinsic whole-domain coordinates.
 rows=PchipInterpolator(T,np.array(banks.get(name,other)),axis=0)(t);front=PchipInterpolator(T,zbase[name])(t)+np.array([PchipInterpolator(U,row)(v)for row,v in zip(rows,u)])
 # Own complete curved reverse, unequal axial/side pose. Not a common backing
 # plane or front minus fixed normal offset; no minimum-wall inference.
 zz=PchipInterpolator(T,np.array(zbase[name])-.72)(t);back=zz+.12*np.sin(np.pi*u)+.08*np.sin(np.pi*t)*(u-.5)
 assert (front>back).all(),name
 dist=np.array([poly.boundary.distance(Point(q))for q in xy])*F;roundwidth=.34 if name in ['main-C-S','whole-hood','whole-lower-fan']else .24;rho=np.clip(dist/roundwidth,0,1);roll=np.sqrt(np.maximum(0,2*rho-rho*rho));mid=(front+back)/2;gap=(front-back)*roll;fz=mid+gap/2;rz=mid-gap/2;world=np.c_[(xy[:,0]-627)*F,(628-xy[:,1])*F];rootinfo={}
 if base is not None:
  w=1-smooth((t-.015)/.22);ri=np.flatnonzero(w>0);top,bot=intervals(base,world[ri]);valid=np.isfinite(top)&(top>bot+.04);ki=ri[valid];wv=w[ki];ft=np.where(boundary[ki],(top[valid]+bot[valid])/2,top[valid]-.02);bt=np.where(boundary[ki],(top[valid]+bot[valid])/2,bot[valid]+.02);fz[ki]=(1-wv)*fz[ki]+wv*ft;rz[ki]=(1-wv)*rz[ki]+wv*bt;rootinfo={'finite_root_queries':len(ri),'actual_interval_hits':int(valid.sum()),'missing_queries':int((~valid).sum())}
 fv=np.c_[world,fz];rv=np.c_[world,rz];fv[boundary]=rv[boundary]=(fv[boundary]+rv[boundary])/2
 if np.median(tm.Trimesh(fv,faces,process=False).face_normals[:,2])<0:faces=faces[:,::-1]
 rev=np.empty(len(xy),int);rev[boundary]=bi;rev[~boundary]=len(xy)+np.arange((~boundary).sum());v=np.r_[fv,rv[~boundary]];ff=np.r_[faces,rev[faces[:,::-1]]];m=tm.Trimesh(v,ff,process=False);assert m.is_watertight and m.is_winding_consistent and (m.area_faces>0).all(),name
 np.savez_compressed(O/(name+'-exact.npz'),vertices=v,faces=ff);np.savez_compressed(O/(name+'-raw-construction.npz'),source_XY=xy,intrinsic_tu=tuv,front_faces=faces,boundary=boundary,authored_front_before_round_root=front,authored_reverse_before_round_root=back,distance_to_source_boundary_mm=dist,actual_front_XYZ=fv,actual_reverse_XYZ=rv);raw.append(m);base=m if base is None else native(man(base)+man(m));rec[name]={'source_whole_domain':p0,'source_corners':[p0[0],ends[name][0],ends[name][1],p0[-1]],'front_transverse_u':U.tolist(),'front_axial_t':T.tolist(),'front_whole_banks_mm':banks.get(name,other),'axial_middle_Z_mm':zbase[name],'reverse_axial_delta_mm':-.72,'roll_width_mm':roundwidth,'root_pose':rootinfo,'vertices':len(v),'faces':len(ff)};print(name,len(v),len(ff),rootinfo,flush=True)
m=base;rr=tm.util.concatenate(raw);np.savez_compressed(O/'LM8-whole-exact.npz',vertices=m.vertices,faces=m.faces);m.export(O/'LM8-whole.stl');np.savez_compressed(O/'LM8-raw-parts-exact.npz',vertices=rr.vertices,faces=rr.faces);(O/'whole-source-and-depth-controls.json').write_text(json.dumps({'role':'AUTHOR LM8e, new unapproved complete candidate, no self pass','construction':'Every whole source body receives a new intrinsic full root/free-edge chart from geometric cotangent whole-domain harmonic coordinates (new complete actual deformation from8d). Authored unequal full transverse bank sections grow through chart, including broad concave/convex faces and broad rounded gray margins. Independently shaped curved reverse, actual finite shared-root interval pose, then exact manifold union. No old actual body or source-height/normal/brightness read.','geometry_inheritance':'No old vertices or faces inherited. Source whole-body polygons authored for rejected8c are re-used as still-proposed XY domains, not approvals. All t/u, front, reverse, rounded margins, root pose and full triangulation new.','parts':rec,'source_unknowns':'Single source pixels do not prove back, depth, hidden count or roots. Full XY domain/edge choices and numeric depths are artist-authored adaptation. Source-owned body proposals need independent review.','method_risks':'Each body is still two XY graphs before union; actual overhanging front return not represented. Whole fanning medium control may still read grooves/flutes or broad quiet material; source projections can contain errors. Finite root queries do not prove all root contact or union engineering.','no_mandatory_process_depth_width':'All section/rounding dimensions are chosen sculpture, not historical or print minima.'},indent=2)+'\n')
fig,axs=plt.subplots(2,4,figsize=(19,14),dpi=155)
for ax,(lab,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',24,-135,None),('right',24,-45,None),('low',6,-90,None),('reverse',-90,-90,None),('opposite low',10,90,None),('rake left',90,-90,[.94,0,.342]),('rake right',90,-90,[-.94,0,.342])]):render(ax,[(m,np.array([.6]*3))],e,a,width=1400,light_direction=l,relief_shadows=False);ax.set_title(lab)
fig.suptitle('AUTHOR LM8e whole growing intrinsic lamina charts · inferred full sections/reverse/roots · UNAPPROVED');fig.tight_layout();fig.savefig(O/'actual-eight-whole.png');plt.close(fig);print('WHOLE',len(m.vertices),len(m.faces),flush=True)
