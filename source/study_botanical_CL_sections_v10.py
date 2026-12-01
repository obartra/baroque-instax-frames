"""AUTHOR CL10: new broad scroll section lofts and whole unequal fan laminae.
UNAPPROVED. No A5/native source-height geometry or scalar residual is imported.
XY/source paths are proposals; XYZ/sections/reverse and ownership are authored.
"""
from pathlib import Path
import json,hashlib,numpy as np,trimesh as tm,triangle,shapely
from scipy.interpolate import PchipInterpolator,RBFInterpolator,CubicSpline
from PIL import Image
from critic_mesh_renderer import render
from render_utils import plt
R=Path(__file__).resolve().parents[1];O=R/'build/botanical-CL-sections-v10-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
S=R/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png';C=R/'quality/author-CL-whole-group-a5-2026-11-23/source-ownership-proposal-v3-labels.json';crit=R/'quality/historical-CL-A5-whole-2026-11-23/report.txt'
# Per station: source x,y; inner/outer width px; crest Zmm; section depth mm;
# cross-face cant mm. Sections vary along the whole body through its involute.
SCROLLS={
'upper-whole-C':[[130,1045,8,9,4.3,.95,.10],[151,1020,16,12,4.9,1.0,-.10],[164,990,21,13,5.15,1.1,-.15],[164,965,22,14,5.1,1.0,-.05],[153,942,28,14,5.0,.9,.10],[132,928,25,12,4.9,.8,.15],[109,928,23,10,4.85,.8,.05],[92,936,13,9,4.8,.8,-.12],[85,948,7,8,4.65,.75,-.16],[87,957,5,6,4.55,.65,-.1],[94,961,4,4.5,4.6,.6,0],[100,958,2.8,3.2,4.65,.5,.10],[99,953,1.7,2.1,4.7,.4,.1],[95,952,1.4,1.4,4.65,.32,0],[93.6,954.5,.85,.85,4.63,.33,0]],
'upper-nested-return':[[129,1045,7,7,4.1,.8,.05],[138,1017,10,10,4.6,.85,-.15],[144,994,12,11,4.85,.85,-.25],[142,978,13,10,4.9,.8,-.20],[132,965,12,8,4.95,.75,-.15],[120,959,9,7,4.9,.65,-.1],[110,959,6,5,4.8,.6,0],[106,963,4,3,4.7,.5,.05],[110,965,2,2,4.75,.4,.1],[114,962,.75,.75,4.72,.32,.05]],
'outer-hooked-return':[[125,1047,8,8,4.1,.85,.1],[111,1025,12,9,4.45,.9,.15],[94,1006,12,12,4.6,.9,.10],[76,996,13,11,4.55,.85,-.05],[61,996,11,9,4.4,.8,-.10],[49,1003,8,8,4.25,.75,-.15],[47,1013,6,7,4.1,.7,0],[52,1020,4,5,4.05,.6,.1],[57,1018,2.5,3,4.1,.4,.1],[55,1014,.85,.8,4.18,.34,0]],
'lower-whole-involute':[[131,1047,17,10,4.35,.95,-.10],[110,1057,22,13,4.5,1.,-.1],[88,1070,14,20,4.6,1.25,-.1],[76,1084,13,19,4.55,1.2,.05],[84,1095,12,16,4.55,1.1,.15],[101,1100,8,8,4.3,.8,0],[114,1096,6,7,4.25,.7,-.1],[120,1088,4.8,4.8,4.3,.6,-.1],[117,1082,3.8,3.8,4.4,.55,0],[111,1082,2.7,2.7,4.5,.45,.1],[109,1086,1.4,1.4,4.5,.3,.1],[112,1088,.85,.85,4.5,.34,.05]]}
meshes=[];records=[]
# Continuous unequal section: a shallow inner returned face flows into one
# broader convex outer shoulder, then a separately curved reverse. The
# section itself changes from rooted leaf to turning C terminal; it is not
# a constant stamped profile or independent front/side strips.
section_s=np.array([-1,-.94,-.74,-.40,0,.40,.72,.94,1,.91,.55,0,-.55,-.91,-1])
section_z=np.array([-.60,-.28,-.36,-.38,-.14,.10,.02,-.26,-.55,-.78,-.93,-.94,-.87,-.75,-.60])
section_u=np.r_[0,np.cumsum(np.sqrt(np.diff(section_s)**2+np.diff(section_z)**2))];section_u/=section_u[-1]
section_theta=np.linspace(0,1,88,endpoint=False)
section_curve=CubicSpline(section_u,np.c_[section_s,section_z],bc_type='periodic')(section_theta)
ss=section_curve[:,0];zz=section_curve[:,1]
for id,data in SCROLLS.items():
 a=np.array(data,float);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a[:,:2],axis=0),axis=1))];k/=k[-1];t=np.linspace(0,1,420);interp=PchipInterpolator(k,a,axis=0);v=interp(t);d=interp(t,1)[:,:2];d/=np.linalg.norm(d,axis=1,keepdims=True);normal=np.c_[-d[:,1],d[:,0]];width=np.where(ss[None,:]<0,v[:,2,None],v[:,3,None]);offset=ss[None,:]*width
 # Authored varying cant and broad-face inflation through whole turns.
 phase={'upper-whole-C':0.,'upper-nested-return':.8,'outer-hooked-return':1.7,'lower-whole-involute':2.4}[id]
 frontface=(section_theta<.58).astype(float)
 curlweight=np.clip((t-.56)/.44,0,1)
 # Broad section stations are smoothly sculpted rather than multiple equal
 # parallel rails: the inside scoop weakens/opens near the terminal, while
 # the outside shoulder changes cant and narrows into the involute.
 profile=zz[None,:]+frontface[None,:]*(.13*np.sin(np.pi*t[:,None]+phase)*(1-ss[None,:]**2)+.13*curlweight[:,None]*(ss[None,:]+.25))
 # Source-observed broad subordinate folds become unequal section changes,
 # not an incised spiral on a common mound or duplicated surface strips.
 section_fold=np.zeros_like(profile)
 for centre,width,amp,ph in [(-.52,.16,.085,.4),(-.05,.14,.065,1.5),(.47,.18,.045,2.4)]:
  shifting=centre+.10*np.sin(np.pi*t+ph)
  section_fold-=amp*np.sin(np.pi*t[:,None])**.7*np.exp(-.5*((ss[None,:]-shifting[:,None])/width)**2)*frontface[None,:]
 profile+=section_fold
 cant=v[:,6]+.13*np.sin(2*np.pi*t+phase)*np.sin(np.pi*t)
 px=v[:,None,:2]+normal[:,None,:]*offset[:,:,None];z=v[:,4,None]+profile*v[:,5,None]+ss[None,:]*cant[:,None];xyz=np.c_[(px.reshape(-1,2)[:,0]-627)*F,(628-px.reshape(-1,2)[:,1])*F,z.ravel()];n=len(ss);ff=[]
 for i in range(len(t)-1):
  for j in range(n):
   u=i*n+j;w=i*n+(j+1)%n;ff.extend([[u,w,w+n],[u,w+n,u+n]])
 # Root caps are within common shoulder. Terminal cap is the actual tapered
 # final body section, not a large planar organ end.
 xyz=np.r_[xyz,xyz[:n].mean(0)[None,:],xyz[-n:].mean(0)[None,:]];ra=len(xyz)-2;rb=len(xyz)-1
 for j in range(n):ff.extend([[ra,(j+1)%n,j],[rb,(len(t)-1)*n+j,(len(t)-1)*n+(j+1)%n]])
 m=tm.Trimesh(xyz,np.array(ff),process=False);m.fix_normals();m.export(O/(id+'.stl'));np.savez_compressed(O/(id+'-exact.npz'),vertices=m.vertices,faces=m.faces,section_grid=xyz[:len(t)*n].reshape(len(t),n,3),source_stations=a,section_normal_s=ss,section_depth_profile=zz,authored_actual_profiles=profile)
 meshes.append(m);records.append({'id':id,'kind':'whole asymmetric broad section loft through source-proposed terminal','stations':data,'watertight':bool(m.is_watertight),'faces':len(m.faces)})
# Complete whole-body fan domains are traced here from source, not unions of
# old face masks. Source no-Z; all broad fanning poses below are authored.
UP=[[130,1047],[151,1028],[169,1005],[178,980],[180,958],[181,949],[185,945],[190,947],[194,953],[196,941],[201,934],[207,930],[214,933],[219,938],[222,943],[223,951],[223,955],[228,953],[232,952],[235,955],[236,961],[234,967],[229,971],[232,971],[235,974],[235,979],[231,984],[225,989],[220,993],[226,991],[231,992],[234,997],[234,1002],[231,1007],[225,1010],[219,1012],[223,1014],[225,1017],[223,1021],[219,1024],[210,1026],[212,1028],[210,1030],[203,1032],[176,1037],[151,1044]]
LOW=[[128,1047],[151,1038],[177,1033],[203,1030],[229,1028],[251,1032],[264,1039],[274,1048],[282,1059],[291,1065],[300,1067],[305,1071],[303,1076],[296,1079],[285,1077],[275,1073],[268,1068],[270,1078],[268,1087],[262,1094],[253,1097],[245,1095],[239,1089],[236,1094],[229,1098],[221,1099],[214,1096],[209,1090],[207,1084],[203,1090],[196,1095],[187,1096],[182,1093],[178,1087],[179,1081],[184,1075],[184,1070],[180,1065],[176,1064],[162,1060],[143,1056]]
REAR=[[99,928],[91,941],[84,955],[75,961],[70,963],[64,960],[60,950],[62,942],[69,934],[75,928],[59,925],[53,922],[49,918],[48,914],[51,910],[49,906],[49,900],[52,894],[56,890],[61,891],[67,895],[72,901],[72,894],[75,888],[79,886],[84,889],[86,897],[88,906],[93,914],[101,918]]
# Curved source-specific primary section controls XYZ, fanning faces and unequal
# returned blade tips. Front and reverse are independently posed, no image H.
UC=[[130,1046,4.35],[151,1034,4.75],[173,1018,5.0],[192,995,5.15],[205,972,4.9],[210,950,4.55],[207,932,4.25],[181,951,3.5],[186,970,4.1],[181,995,4.5],[194,1020,4.2],[217,1017,3.6],[231,998,3.7],[231,980,4.2],[232,960,4.65],[218,977,4.3],[214,996,4.2],[206,1017,4.55],[192,1030,4.3],[165,1039,4.6],[146,1044,4.5],[220,944,4.1],[229,966,4.8],[224,987,3.75],[232,1004,4.2],[221,1021,3.95]]
LC=[[131,1047,4.35],[156,1043,4.9],[183,1040,5.15],[208,1035,5.0],[233,1033,4.65],[253,1040,4.25],[269,1053,4.0],[284,1067,3.9],[300,1072,4.35],[276,1070,4.2],[261,1085,3.25],[251,1093,4.15],[247,1070,4.0],[230,1059,4.35],[215,1056,4.6],[222,1094,3.65],[215,1077,3.8],[199,1064,4.65],[191,1090,4.7],[187,1076,4.35],[178,1060,4.9],[161,1054,4.8],[145,1051,4.65],[198,1086,4.2],[231,1093,4.05],[263,1090,3.8],[273,1078,3.65],[286,1075,4.25]]
RC=[[95,928,3.9],[79,918,4.0],[65,903,3.55],[56,893,3.0],[78,889,3.25],[84,907,3.7],[58,917,3.25],[70,929,3.25],[65,945,3.25],[74,954,3.0],[88,939,3.55],[51,914,3.2],[64,959,3.45]]
# Broad source observed fanning crease/shoulder paths. They are true authored
# medium geometry; no fine scratch texture is used to conceal primary failure.
FOLDS={
'upright-whole-fan':[[[142,1041],[172,1017],[194,980],[190,952]],[[158,1035],[186,1012],[216,991],[232,977]],[[173,1026],[195,1019],[219,1019]],[[141,1042],[164,1027],[186,1004],[205,969],[208,938]],[[157,1034],[183,1020],[208,1005],[230,997]],[[173,1024],[194,1000],[215,981],[231,962]]],
'lower-whole-fan':[[[147,1047],[180,1044],[214,1048],[244,1064],[263,1086]],[[154,1045],[185,1042],[221,1045],[254,1054],[280,1067]],[[168,1050],[189,1054],[207,1071],[222,1091]],[[139,1048],[167,1046],[195,1046],[222,1054],[251,1088]],[[151,1051],[178,1053],[196,1064],[192,1087]],[[163,1044],[193,1039],[226,1042],[258,1052],[294,1072]]],
'rear-whole-fan':[[[94,926],[83,919],[78,892]],[[92,929],[76,922],[54,913]],[[95,929],[79,920],[58,895]],[[90,930],[72,924],[55,916]],[[93,933],[80,938],[68,953]]]}
def xy_mesh(poly):
 loop=np.array(poly.exterior.coords[:-1]);vv=[]
 for a,b in zip(loop,np.roll(loop,-1,axis=0)):
  n=max(1,int(np.ceil(np.linalg.norm(b-a)/.7)));vv.extend(a+(b-a)*np.arange(n)[:,None]/n)
 vv=np.array(vv);seg=np.c_[np.arange(len(vv)),np.roll(np.arange(len(vv)),-1)];data={'vertices':vv,'segments':seg}
 z=triangle.triangulate(data,'pq22a4.8');v=z['vertices'];f=z['triangles'];out=v.tolist();edgeids={};newfaces=[]
 # Finite conforming refinement: every old edge gains a midpoint and every
 # face gains an interior centroid. Internal diagonals between boundary
 # vertices therefore have an explicit nonboundary point before closure.
 for face in f:
  mids=[]
  for aa,bb in [(face[0],face[1]),(face[1],face[2]),(face[2],face[0])]:
   key=tuple(sorted([int(aa),int(bb)]))
   if key not in edgeids:edgeids[key]=len(out);out.append(((v[aa]+v[bb])/2).tolist())
   mids.append(edgeids[key])
  cc=len(out);out.append(v[face].mean(0).tolist());cycle=[int(face[0]),mids[0],int(face[1]),mids[1],int(face[2]),mids[2]]
  newfaces.extend([[cc,cycle[i],cycle[(i+1)%6]] for i in range(6)])
 return np.array(out),np.array(newfaces)

from scipy.spatial import cKDTree
for id,outline,controls,root in [('upright-whole-fan',UP,UC,[130,1047]),('lower-whole-fan',LOW,LC,[130,1047]),('rear-whole-fan',REAR,RC,[95,929])]:
 print('fan',id,flush=True);poly=shapely.Polygon(outline);assert poly.is_valid,(id,shapely.is_valid_reason(poly));p,f=xy_mesh(poly);ctrl=np.array(controls,float);macro=RBFInterpolator(ctrl[:,:2]/35,ctrl[:,2],kernel='thin_plate_spline',smoothing=.012)(p/35)
 # Source-rooted medium scoop paths are unlike, tapered and section-changing.
 carve=np.zeros(len(p));broadfold=np.zeros(len(p));ribs=[]
 for k,path in enumerate(FOLDS[id]):
  a=np.array(path,float);ks=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))];ks/=ks[-1];t=np.linspace(0,1,900);c=PchipInterpolator(ks,a,axis=0)(t);dist,ii=cKDTree(c).query(p);u=t[ii];width=(2.5 if k==0 else 2.1)*(1-.35*u);dep=(.16 if k==0 else .12)*np.sin(np.pi*u)**.55;carve+=-dep*np.exp(-.5*(dist/width)**2)
  # Complete unequal broad transversely turned shoulders; they occupy the
  # continuous whole fan and share its reverse, not separate finger masks.
  derivative=np.gradient(c,axis=0);derivative/=np.maximum(np.linalg.norm(derivative,axis=1,keepdims=True),1e-8);normal=np.c_[-derivative[:,1],derivative[:,0]];signed=np.einsum('ij,ij->i',p-c[ii],normal[ii]);ww=(9.0 if k==0 else 6.2)*(1-.32*u);amp=(.34 if k==0 else .23)*np.sin(np.pi*u)**.6
  broadfold+=amp*(np.exp(-.5*((signed+ww*.2)/(ww*.65))**2)-.54*np.exp(-.5*((signed-ww*.65)/(ww*.48))**2))
  ribs.append(path)
 dist=shapely.distance(shapely.points(p),poly.boundary)*F;dist[dist<1e-8]=0;fromroot=np.linalg.norm(p-np.array(root),axis=1)*F;rootweight=np.exp(-(fromroot/2.)**2)
 # Thin unequal terminal sections and broad curved root, no identical finger
 # stump. Reverse has a different root/side warp; no flat common basal plane.
 thick=.36+.72*rootweight+.12*np.sin((p[:,0]-root[0])/23)*np.sin((p[:,1]-root[1])/29)
 front=macro+broadfold+carve*np.clip(dist/.18,0,1);back=macro+.62*broadfold-thick+.10*np.sin((p[:,0]-root[0])/17)*np.sin((p[:,1]-root[1])/24);mid=(front+back)/2;half=(front-back)/2;w=.27+.12*(1-rootweight);zfac=np.sqrt(np.maximum(0,2*np.clip(dist/w,0,1)-np.clip(dist/w,0,1)**2));zfront=mid+half*zfac;zback=mid-half*zfac;xy=np.c_[(p[:,0]-627)*F,(628-p[:,1])*F];v=np.r_[np.c_[xy,zfront],np.c_[xy,zback]];ff=np.r_[f[:,::-1],f+len(p)];m=tm.Trimesh(v,ff,process=False);m.merge_vertices(digits_vertex=7);m.update_faces(m.nondegenerate_faces(height=1e-10));m.remove_unreferenced_vertices();m.fix_normals();m.export(O/(id+'.stl'));np.savez_compressed(O/(id+'-exact.npz'),vertices=m.vertices,faces=m.faces,source_px=p,front_Z=zfront,reverse_Z=zback,primary_Z=macro,medium_carve_Z=carve,broad_authored_turn_Z=broadfold,source_outline=np.array(outline),controls=ctrl)
 meshes.append(m);records.append({'id':id,'kind':'complete source-owned unequal fanning lamina, new authored front/reverse','outline':outline,'XYZ_controls':controls,'source_fold_paths':ribs,'watertight':bool(m.is_watertight),'faces':len(m.faces)})
raw=tm.util.concatenate(meshes);np.savez_compressed(O/'raw-components-exact.npz',vertices=raw.vertices,faces=raw.faces)
try:
 whole=tm.boolean.union(meshes,engine='manifold');union='manifold union of complete new authored volumes, no post smoothing/repair';
except Exception as e:
 whole=raw;union='FAILED '+repr(e)
whole.export(O/'CL10-whole.stl');whole.export(O/'CL10-whole.ply');np.savez_compressed(O/'whole-exact.npz',vertices=whole.vertices,faces=whole.faces)
# Source-visible quiet ground context, OPEN separate patch, not an invented
# full ornament floor or a through-hole. Old source pixels used only as XY.
cs=json.loads(C.read_text());gms=[]
for g in cs['ground_interstices']:
 poly=shapely.Polygon(g['visible_projection_px']);p,f=xy_mesh(poly);x=(p[:,0]-120)*F;y=(p[:,1]-1010)*F;z=1.72+.12*np.cos(x/4)*np.cos(y/7);gms.append(tm.Trimesh(np.c_[(p[:,0]-627)*F,(628-p[:,1])*F,z],f[:,::-1],process=False))
ground=tm.util.concatenate(gms);np.savez_compressed(O/'quiet-ground-open.npz',vertices=ground.vertices,faces=ground.faces)
items=[(whole,np.array([.6]*3)),(ground,np.array([.4]*3))];views=[('front',90,-90,None),('left-oblique',30,-125,None),('right-oblique',30,-55,None),('low',10,-90,None),('rake-left',90,-90,[-.94,0,.342]),('rake-right',90,-90,[.94,0,.342]),('reverse',-90,-90,None)]
for name,e,a,l in views:
 fig,ax=plt.subplots(figsize=(8,7),dpi=145);render(ax,items,e,a,width=1250,light_direction=l);ax.set_title('CL10 authored whole section/lamina study · UNAPPROVED');fig.tight_layout();fig.savefig(O/(name+'.png'));plt.close(fig)
fig,axs=plt.subplots(2,3,figsize=(17,11),dpi=150)
for ax,(name,*_) in zip(axs.flat,views):ax.imshow(Image.open(O/(name+'.png')));ax.axis('off');ax.set_title(name)
fig.tight_layout();fig.savefig(O/'actual-six-views.png');plt.close(fig)
box=(25,875,315,1120);limits=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F));im=Image.open(S);fig,axs=plt.subplots(1,2,figsize=(15,7),dpi=170);axs[0].imshow(im.crop(box),extent=(limits[0][0],limits[1][0],limits[0][1],limits[1][1]));axs[0].set_aspect('equal');axs[0].axis('off');axs[0].set_title('Original source · hidden depth unknown');render(axs[1],items,90,-90,width=1400,limits=limits);axs[1].set_title('Exact CL10 triangles · same XY crop');fig.tight_layout();fig.savefig(O/'source-versus-actual.png');plt.close(fig)
fig,axs=plt.subplots(2,4,figsize=(19,9),dpi=160);sections={}
for ax,(axis,pos) in zip(axs.flat,[(1,940),(1,959),(1,990),(1,1038),(1,1063),(1,1087),(0,105),(0,155)]):
 n=np.eye(3)[axis];origin=np.zeros(3);origin[axis]=(628-pos)*F if axis==1 else (pos-627)*F;s=whole.section(plane_normal=n,plane_origin=origin);runs=[]
 if s is not None:
  for e in s.entities:
   q=e.discrete(s.vertices);runs.append(q);ax.plot(q[:,0]/F+627 if axis==1 else 628-q[:,1]/F,q[:,2],lw=.7)
 sections[f'{axis}-{pos}']=[q.tolist() for q in runs];ax.set_title(('source y=' if axis==1 else 'source x=')+str(pos));ax.set_aspect(1/F);ax.grid(alpha=.25);ax.set_xlabel('source px');ax.set_ylabel('authored mm Z')
fig.tight_layout();fig.savefig(O/'actual-sections-equal-mm.png');plt.close(fig);(O/'section-polylines.json').write_text(json.dumps(sections))
meta={'status':'AUTHOR CL10 UNAPPROVED local checkpoint; author cannot approve','construction':'Complete shared upperC gray crown restored as broad section territory rather than two separated strips; lowerC root/grayarch shares full fan shoulder. No source field depth copied. Continuous curved section profiles with varying unequal cant/shoulder through full terminals, and broad source-specific fan turns. Fresh asymmetric broad section lofts through four whole source-specific scroll bodies and nested terminals, plus three complete unequal fan laminae with authored section controls, root/side/reverse poses. No A5/source scalar H geometry, residual or brightness-Z. No spiral incision on a common lump. Source ownership and hidden bodies remain proposals.','union':union,'components':records,'inputs':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [S,C,crit,Path(__file__)]],'whole':{'vertices':len(whole.vertices),'faces':len(whole.faces),'watertight':bool(whole.is_watertight),'winding':bool(whole.is_winding_consistent),'components':len(whole.split(only_watertight=False)),'volume_mm3':float(whole.volume),'bounds_mm':whole.bounds.tolist()},'not_claimed':['completed medium/fine density','independent review','whole source footprint perfected','complete density/finish','hidden depth/ownership','installation','manufacturing/print/master pass']};(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes());print(json.dumps(meta['whole'],indent=2))
