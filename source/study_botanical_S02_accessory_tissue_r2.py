"""AUTHOR full source-owned shell accessories; all XYZ are modern inference.
Not approved sculpture, not the missing complete frame, no printer action.
"""
from pathlib import Path
import json,hashlib,numpy as np,trimesh as tm,shapely,triangle
from scipy.interpolate import CubicSpline,RBFInterpolator
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from PIL import Image
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
F=.0944206008583691;O=ROOT/'build/botanical-S02-accessory-tissue-r2-2026-11-23';O.mkdir(exist_ok=True)
C=ROOT/'quality/body-unit-contract-v2/S02-incremental-contract.json';S=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png';c=json.loads(C.read_text());U={q['id']:q for q in c['units']}
def w(p):
 p=np.asarray(p,dtype=float);return np.c_[(p[:,0]-627)*F,(628-p[:,1])*F]
def spline(p,n=150,periodic=False):
 p=np.asarray(p,float);ds=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];return CubicSpline(ds/ds[-1],p,bc_type='periodic'if periodic else'natural')(np.linspace(0,1,n,endpoint=not periodic))
# Each group has complete observed outer lobes and a distinct source-owned
# crest/valley/inner-return network. These numerical Z do not come from tone.
recipes={
'S02-LSC':dict(edgeZ=[4.0,4.2,4.5,4.8,4.85,4.7,4.5,4.45,4.8,4.7,4.7,4.55,4.45,4.1,3.85,3.75,3.9,4.0],curves=[([(618,1041),(608,1041),(598,1043),(592,1047)],[4.1,4.55,5.1,5.25]),([(619,1047),(614,1061),(602,1071),(588,1070),(583,1064)],[4.1,4.6,5.15,5.3,5.15]),([(608,1048),(607,1058),(597,1066),(588,1065)],[4.0,4.25,4.45,4.75])]),
'S02-RSC':dict(edgeZ=[3.9,4.0,4.1,4.3,4.6,4.8,4.85,4.7,4.65,4.6,4.5,4.2,4.0,3.95,3.9,3.85,3.9,3.9],curves=[([(655,1043),(661,1052),(662,1063),(649,1073),(635,1077)],[4.05,4.75,5.25,5.4,5.0]),([(663,1058),(674,1059),(680,1052)],[4.8,5.15,5.1]),([(655,1054),(654,1064),(642,1071)],[4.0,4.35,4.5])]),
'S02-LV1':dict(edgeZ=[4,4.1,4.25,4.35,4.6,4.8,4.95,5.05,5.1,5.0,5.05,5.2,5.1,5.0,4.8,4.75,4.6,4.65,4.8,4.9,4.85,4.9,4.75,4.7,4.65,4.6,4.45,4.3,4.15,4,4,4],curves=[([(532,1022),(516,1027),(501,1024),(487,1016),(488,1006),(500,998)],[3.9,4.35,4.85,5.3,5.45,5.35]),([(524,1021),(511,1022),(501,1019),(495,1012)],[4.2,4.65,4.9,5.0]),([(487,1028),(477,1023),(473,1017)],[4.85,5.2,5.25]),([(495,1027),(489,1023),(483,1018),(485,1010)],[4.45,4.7,4.85,5.1])])}

def close(middle,name,skin=.38,pitch=.035):
 sv,sf=tm.remesh.subdivide_to_size(middle.vertices,middle.faces,max_edge=.032,max_iter=12);sm=tm.Trimesh(sv,sf,process=False);assert sm.edges_unique_length.max()<=.032001
 np.savez_compressed(O/(name+'-sampled-middle.npz'),vertices=sv,faces=sf)
 tree=cKDTree(sv);lo=sv.min(0)-skin;hi=sv.max(0)+skin;axes=[np.arange(a,b+pitch,pitch)for a,b in zip(lo,hi)];yz=np.stack(np.meshgrid(axes[1],axes[2],indexing='ij'),-1).reshape(-1,2);field=np.empty(tuple(map(len,axes)),dtype='f4')
 for k,x in enumerate(axes[0]):field[k]=tree.query(np.c_[np.full(len(yz),x),yz],workers=4)[0].reshape(len(axes[1]),len(axes[2]))-skin/2
 raw=field.copy();g=1e-5;near=abs(field)<g;field[near]=np.where(field[near]<0,-g,g);assert np.array_equal(raw<0,field<0)
 v,f,_,_=marching_cubes(field,0,spacing=(pitch,)*3,allow_degenerate=False);v=v.astype('f8')+lo;m=tm.Trimesh(v,f,process=False)
 if m.volume<0:m.invert()
 np.savez_compressed(O/(name+'-raw-field.npz'),field=raw,origin=lo,pitch=pitch,guard=g);np.savez_compressed(O/(name+'-exact.npz'),vertices=m.vertices,faces=m.faces);m.export(O/(name+'.stl'));return m
parts=[];contracts=[]
for ident,r in recipes.items():
 u=U[ident];edge=np.array(u['proposed_closed_projection_px'],float)
 if np.array_equal(edge[0],edge[-1]):edge=edge[:-1]
 # Preserve complete source lobes, but smooth actual source-space polygon
 # within a disclosed new artist interpretation; not an approved mask/cutter.
 closed=np.vstack([edge,edge[0]]);outline=spline(closed,320,True);poly=shapely.Polygon(w(outline));assert poly.is_valid,(ident,shapely.is_valid_reason(poly))
 ez=np.array(r['edgeZ'],float);ez=np.interp(np.linspace(0,1,len(edge)),np.linspace(0,1,len(ez)),ez);ep=np.vstack([w(edge),w(edge[:1])]);ds=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ep,axis=0),axis=1))];bz=CubicSpline(ds/ds[-1],np.r_[ez,ez[0]],bc_type='periodic')(np.linspace(0,1,320,endpoint=False))
 control=[w(outline)];cz=[bz]
 for path,z in r['curves']:
  p=np.array(path,float);ds=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];t=np.linspace(0,1,120);pp=CubicSpline(ds/ds[-1],w(p),bc_type='natural')(t);zz=CubicSpline(ds/ds[-1],z,bc_type='natural')(t);good=shapely.covers(poly,shapely.points(pp));control.append(pp[good]);cz.append(zz[good])
 control=np.vstack(control);cz=np.concatenate(cz);field=RBFInterpolator(control,cz,kernel='thin_plate_spline',smoothing=.012)
 xmin,ymin,xmax,ymax=poly.bounds;xx,yy=np.meshgrid(np.arange(xmin,xmax,.065),np.arange(ymin,ymax,.065));inside=shapely.contains_xy(poly,xx,yy);grid=np.c_[xx[inside],yy[inside]];xy=np.vstack([w(outline),grid]);n=len(outline);d=triangle.triangulate(dict(vertices=xy,segments=np.c_[np.arange(n),np.roll(np.arange(n),-1)]),'pYqa.003Q');xy=d['vertices'];z=field(xy);m=tm.Trimesh(np.c_[xy,z],d['triangles'],process=False);assert(m.area_faces>0).all();np.savez_compressed(O/(ident+'-whole-middle.npz'),vertices=m.vertices,faces=m.faces,controlXY=control,controlZ=cz);parts.append(close(m,ident));contracts.append(dict(id=ident,source_unit=u,artist_curve_controls=r,construction='Whole broad source-owned lobed projection; explicit full crest/valley/inner return curves and changing edgeXYZ. Source darkness notZ. Paired rounded solid via sampled constant neighborhood, allboundaries kept.',source_depth_unknown=True))
 print('built',ident,flush=True)
# The source central ornament is an oval boss of uncertain botanical identity,
# with a narrow articulated neck. Not asserted as a particular flower species.
m=tm.creation.icosphere(subdivisions=5);v=m.vertices.copy();q=v[:,1];a=v[:,0];z=v[:,2];v[:,0]=a*.88*(1-.12*q);v[:,1]=q*1.09;v[:,2]=z*.63
# Complete changing crown/side sections, not engraved image shading.
v[:,2]-=.095*np.exp(-((a+.18*q-.10)/.20)**2)*(np.maximum(z,0)**.45)*(1-q*q)
v+=np.array([(638-627)*F,(628-1025)*F,4.85]);m.vertices=v;np.savez_compressed(O/'S02-CENTRE-exact.npz',vertices=v,faces=m.faces);m.export(O/'S02-CENTRE.stl');parts.append(m)
# Full narrow curved receiving neck, modern hidden construction.
pts=np.array([[637,1044,3.85],[637,1038,4.05],[637.5,1031,4.50]],float);from scipy.interpolate import PchipInterpolator
st=np.linspace(0,1,90);axis=np.c_[PchipInterpolator([0,.5,1],w(pts[:,:2]))(st),PchipInterpolator([0,.5,1],pts[:,2])(st)];rad=np.interp(st,[0,.4,1],[.26,.29,.32]);vv=[];ff=[];N=40
for c0,r0 in zip(axis,rad):
 ph=np.linspace(0,2*np.pi,N,endpoint=False);vv.extend(c0+np.c_[r0*np.cos(ph),np.zeros(N),r0*np.sin(ph)])
for k in range(len(axis)-1):
 for j in range(N):aa=k*N+j;bb=k*N+(j+1)%N;cc=(k+1)*N+(j+1)%N;dd=(k+1)*N+j;ff.extend([[aa,bb,cc],[aa,cc,dd]])
for k,ring in [(0,np.arange(N)),(len(axis)-1,np.arange(N)+(len(axis)-1)*N)]:
 centre=len(vv);vv.append(axis[k]);
 for j in range(N):ff.append([centre,int(ring[j]),int(ring[(j+1)%N])])
neck=tm.Trimesh(vv,ff,process=False);neck.fix_normals();np.savez_compressed(O/'S02-CENTRE-neck-exact.npz',vertices=neck.vertices,faces=neck.faces);parts.append(neck)
d=np.load(ROOT/'build/botanical-S02-whole-fan-r1-2026-11-23/fan-exact-solid.npz');fan=tm.Trimesh(d['vertices'],d['faces'],process=False)
# Raw separate whole study, no overlay against a silently clipped sourcefield.
whole=tm.util.concatenate([fan]+parts);np.savez_compressed(O/'whole-assembly-exact.npz',vertices=whole.vertices,faces=whole.faces)
box=(450,910,760,1095);lim=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F));fig,axs=plt.subplots(1,3,figsize=(19,8),dpi=160);axs[0].imshow(Image.open(S).crop(box),extent=[lim[0][0],lim[1][0],lim[0][1],lim[1][1]]);axs[0].axis('off');axs[0].set_title('Complete source shell and accessories')
for ax,l in [(axs[1],None),(axs[2],[.94,0,.342])]:render(ax,[(whole,np.array([.6]*3))],90,-90,width=1400,limits=lim,light_direction=l);ax.set_title('Actual whole proposed group, separate solids')
fig.tight_layout();fig.savefig(O/'source-whole-actual.png');plt.close(fig)
fig,axs=plt.subplots(2,4,figsize=(20,12),dpi=145)
for ax,(n,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',20,-130,None),('right',20,-50,None),('low',8,-90,None),('rear low',8,90,None),('under',-27,-60,None),('rake L',90,-90,[.94,0,.342]),('rake R',90,-90,[-.94,0,.342])]):render(ax,[(whole,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(n)
fig.suptitle('S02 new complete accessory tissue + unchangedR1fan; UNAPPROVED');fig.tight_layout();fig.savefig(O/'whole-eight-actual.png');plt.close(fig)
(O/'contracts.json').write_text(json.dumps(contracts,indent=2));(O/'study.json').write_text(json.dumps(dict(status='AUTHOR UNAPPROVED whole accessory proposal; source field/roots/longlowerarch/twig still pending',construction='Complete source-owned broad crest/valley/edge face organization; no brightnessZ, texture noise, circle horseshoe copies, common pad, wide root or lowerapron. Fan1 byte retained, accessories new source-located modern geometry. Full group remains separate solids, no union/contact/engineering certificate.',source_sha256=hashlib.sha256(S.read_bytes()).hexdigest(),limits=['Full shell source context must be reviewed beyond recent edits','No true minimumwall/embedding/structuralroot/join/export/toolpath/fidelity approval','Neighbour smalltwig and longlowerarch are not relabeled as part of this group'],printed=False),indent=2));(O/'generator.py').write_bytes(Path(__file__).read_bytes());print('S02 accessory2 complete',flush=True)
