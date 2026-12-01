"""AUTHOR full source-assisted foliate bodies, not approved anatomy."""
from pathlib import Path
import json,ast,numpy as np,trimesh as tm,shapely,triangle,hashlib
from scipy.ndimage import map_coordinates
from scipy import sparse
from scipy.sparse.linalg import spsolve
from PIL import Image
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-S02-source-carved-lower-r5-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691;S=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png';HP=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy';H=np.load(HP)
j=json.loads((ROOT/'quality/body-unit-contract-v2/S02-incremental-contract.json').read_text());u={x['id']:x for x in j['units']};old=json.loads((ROOT/'build/botanical-S02-shared-lower-r3-2026-11-23/study.json').read_text());outlines={'shared-lower':old['source_outline_px'],'LV1':u['S02-LV1']['proposed_closed_projection_px'],'CENTRE':u['S02-CENTRE']['observed_outline_run_px']}
def build(name,edge):
 e=np.array(edge);poly=shapely.Polygon(np.c_[(e[:,0]-627)*F,(628-e[:,1])*F]);assert poly.is_valid;allp=[];seg=[]
 for q in [poly]+[g for z in [.006,.025,.06,.12,.22,.35]for g in ([poly.buffer(-z)]if poly.buffer(-z).geom_type=='Polygon'else list(poly.buffer(-z).geoms))]:
  if q.is_empty:continue
  line=q.exterior;pp=np.array([line.interpolate(t).coords[0]for t in np.arange(0,line.length,.035)]);off=len(allp);allp.extend(pp);seg.extend(np.c_[np.arange(len(pp))+off,np.roll(np.arange(len(pp)),-1)+off])
 xmin,ymin,xmax,ymax=poly.bounds;xx,yy=np.meshgrid(np.arange(xmin,xmax,.05),np.arange(ymin,ymax,.05));ok=shapely.contains_xy(poly,xx,yy);allp.extend(np.c_[xx[ok],yy[ok]]);d=triangle.triangulate({'vertices':np.array(allp),'segments':np.array(seg)},'pQ');xy=d['vertices'];f=d['triangles'];s=tm.Trimesh(np.c_[xy,np.zeros(len(xy))],f,process=False)
 if np.median(s.face_normals[:,2])<0:f=f[:,::-1];s=tm.Trimesh(np.c_[xy,np.zeros(len(xy))],f,process=False)
 cnt=np.bincount(s.edges_unique_inverse);bid=np.unique(s.edges_unique[cnt==1]);bm=np.zeros(len(xy),bool);bm[bid]=True;mid={};points=list(xy)
 for eid in np.flatnonzero((cnt>1)&bm[s.edges_unique].all(1)):
  a,b=s.edges_unique[eid];mid[int(eid)]=len(points);points.append((xy[a]+xy[b])/2)
 ff=[]
 for face,eids in zip(f,s.faces_unique_edges):
  if not any(int(k)in mid for k in eids)and not bm[face].all():ff.append(face);continue
  ci=len(points);points.append(xy[face].mean(0));ring=[]
  for k in range(3):
   a,b=int(face[k]),int(face[(k+1)%3]);ring.append(a);ei=next(int(i)for i in eids if set(s.edges_unique[i])=={a,b})
   if ei in mid:ring.append(mid[ei])
  ff.extend([[ci,a,b]for a,b in zip(ring,np.roll(ring,-1))])
 xy=np.array(points);f=np.array(ff);dist=shapely.distance(shapely.points(xy),poly.boundary);dist[bid]=0.;px=np.c_[xy[:,0]/F+627,628-xy[:,1]/F];original=map_coordinates(H,[px[:,1],px[:,0]],order=1);z=original.copy()
 # Complete margin continuation from interior avoids inheriting field drops
 # into dark-background tone. It is new author geometry, not source Z truth.
 # Positive-weight harmonic complete-margin continuation. Discrete maximum
 # principle forbids prior4's catastrophic cotan illconditioning without
 # clamping/filtering actual vertices or treating a crop as global evidence.
 sm=tm.Trimesh(np.c_[xy,np.zeros(len(xy))],f,process=False);edges=sm.edges_unique
 A=sparse.coo_matrix((np.ones(2*len(edges)),(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(len(xy),len(xy))).tocsr();L=sparse.diags(np.asarray(A.sum(1)).ravel())-A;ii=np.flatnonzero(dist<.30);kk=np.flatnonzero(dist>=.30)
 assert len(kk)>0;z[ii]=spsolve(L[ii][:,ii]+sparse.eye(len(ii))*.08,-L[ii][:,kk]@z[kk]+.08*z[ii]);assert np.isfinite(z).all();assert z.min()>=original.min()-1e-8 and z.max()<=original.max()+1e-8
 # Whole curved paired reverse and a single shared projected free edge,
 # finite interior skin .6mm, no flat wall/fieldfloor/supportpad.
 skin=.6 if name!='CENTRE'else .8;t=np.clip(dist/.3,0,1);w=np.sqrt(np.maximum(0,1-(1-t)**2));edge_z=z-skin/2;topz=edge_z+w*skin/2;backz=edge_z-w*skin/2;interior=np.setdiff1d(np.arange(len(xy)),bid);lower=np.arange(len(xy));lower[interior]=len(xy)+np.arange(len(interior));m=tm.Trimesh(np.vstack([np.c_[xy,topz],np.c_[xy[interior],backz[interior]]]),np.vstack([f,lower[f[:,::-1]]]),process=False);assert m.is_watertight and m.is_winding_consistent and(m.area_faces>0).all()
 np.savez_compressed(O/(name+'-exact.npz'),vertices=m.vertices,faces=m.faces);np.savez_compressed(O/(name+'-section-controls.npz'),source_xy=px,original_source_substrate=original,reauthored_whole_margin_z=z,front_z=topz,back_z=backz,source_distance_mm=dist,shared_boundary=bid,front_faces=f);m.export(O/(name+'.stl'));return m
parts=[build(n,e)for n,e in outlines.items()];names=list(outlines)
# Context neck is unchanged authored2 full stalk, not approval; no Boolean or
# source-owned removal pretended. New local fan4 fixed exact geometry.
P=ROOT/'build/botanical-S02-accessory-tissue-r2-2026-11-23/S02-CENTRE-neck-exact.npz';d=np.load(P);parts.append(tm.Trimesh(d['vertices'],d['faces'],process=False));names.append('unchanged2-centre-neck')
P=ROOT/'build/botanical-S02-whole-fan-r4-2026-11-23/fan-exact-solid.npz';d=np.load(P);parts.append(tm.Trimesh(d['vertices'],d['faces'],process=False));names.append('fan4');m=tm.util.concatenate(parts);np.savez_compressed(O/'whole-group-assembly-exact.npz',vertices=m.vertices,faces=m.faces)
box=(450,910,760,1095);lim=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F));fig,axs=plt.subplots(1,3,figsize=(19,8),dpi=150);axs[0].imshow(Image.open(S).crop(box),extent=[lim[0][0],lim[1][0],lim[0][1],lim[1][1]]);axs[0].axis('off')
for ax,l in [(axs[1],None),(axs[2],[.94,0,.342])]:render(ax,[(m,np.array([.6]*3))],90,-90,width=1300,limits=lim,light_direction=l)
fig.suptitle('S02 source-assisted new5 full lower carving + new4fan + unchanged2neck; UNJOINED/UNAPPROVED');fig.tight_layout();fig.savefig(O/'source-whole-actual.png');plt.close(fig)
fig,axs=plt.subplots(2,4,figsize=(20,11),dpi=140)
for ax,(label,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-125,None),('right',25,-55,None),('low',8,-90,None),('opposite low',8,90,None),('under',-30,-65,None),('rakeL',90,-90,[.94,0,.342]),('rakeR',90,-90,[-.94,0,.342])]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(label)
fig.tight_layout();fig.savefig(O/'whole-eight-actual.png');plt.close(fig)
(O/'study.json').write_text(json.dumps({'status':'AUTHOR unapproved new full source-assisted lower carving, open/unjoined assembly no master','source_boundaries':outlines,'source_height_sha256':hashlib.sha256(HP.read_bytes()).hexdigest(),'construction':'Original screened-Poisson front substrate retained beyond.30mm whole margins, never accepted anatomy/source Z. Full gray-margin positive-weight graph harmonic continuations .08prior, maximum principle checked; prior4 cotan extreme-Z failure explicitly rejected and whole elliptical reverse/edge sections authored. No noise, arbitrary grooved plate, constant wall/extrudedfloor/newpad or actualface deletion. Existing source-only domains proposals not hard cutter/approval. Complete independent whole source/primary/medium/root/negative-space review required. Fan4/neck2 separate context, no approved installed overlaps.','parts':[{'name':n,'vertices':len(p.vertices),'faces':len(p.faces),'closed':bool(p.is_watertight),'zeros':int((p.area_faces==0).sum())}for n,p in zip(names,parts)],'printed':False},indent=2));(O/'generator.py').write_bytes(Path(__file__).read_bytes());print('S02 lower5 done',flush=True)
