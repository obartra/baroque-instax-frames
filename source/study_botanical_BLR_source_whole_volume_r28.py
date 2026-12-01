"""AUTHOR source-preserving whole-body study. Not approved anatomy or print."""
from pathlib import Path
import sys,json,hashlib,numpy as np,trimesh as tm,shapely
from scipy import sparse
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
I=ROOT/'build/botanical-BLR-source-front-open-r26-2026-11-23';O=ROOT/'build/botanical-BLR-source-whole-volume-r28-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
d=np.load(I/'whole-source-front-open-exact.npz');top=d['vertices'];ff=d['faces'];N=len(top);s=tm.Trimesh(top,ff,process=False);c=np.bincount(s.edges_unique_inverse);ee=s.edges[np.isin(s.edges_unique_inverse,np.flatnonzero(c==1))];assert np.median(s.face_normals[:,2])>0
j=json.loads((ROOT/'quality/source-full-organ-botanical-2026-11-23/frozen-full-organ-contract.json').read_text());co=next(x for x in j['organs']if x['id']=='BLR');edge=np.array(co['proposed_closed_visible_body_study_projection_px']);poly=shapely.Polygon(np.c_[(edge[:,0]-627)*F,(628-edge[:,1])*F]);distance=shapely.distance(shapely.points(top[:,:2]),poly.boundary);q=np.clip(distance/.8,0,1);q=q**3*(10+q*(-15+6*q));px=d['source_xy'];envelope=2.6+.30*((px[:,0]-1014)/64)**2+.20*((px[:,1]-952)/65)**2
# Explicit new rounded carved reverse: shallow continuous edge -> compound
# whole-body reverse, inferred hidden form, never a new visible base/pad.
reverse=top.copy();desired=np.minimum(top[:,2]-.24,envelope);reverse[:,2]=top[:,2]-.24+q*(desired-(top[:,2]-.24))
side=np.vstack([np.c_[ee[:,1],ee[:,0],ee[:,0]+N],np.c_[ee[:,1],ee[:,0]+N,ee[:,1]+N]]);v=np.vstack([top,reverse]);f=np.vstack([ff,ff[:,::-1]+N,side]);m=tm.Trimesh(v,f,process=False);assert m.is_watertight and m.is_winding_consistent and (m.area_faces>0).all()
tf=np.r_[np.ones(len(ff),bool),np.zeros(len(ff)+len(side),bool)];v,f=tm.remesh.subdivide(v,f);tf=np.repeat(tf,4);isfront=np.zeros(len(v),bool);isfront[np.unique(f[tf])]=True;dist=shapely.distance(shapely.points(v[:,:2]),poly.boundary);pinned=(isfront&(dist>.12))|((~isfront)&(dist>1.0));initial=v.copy();m=tm.Trimesh(v,f,process=False)
# Own explicitly row-normalized adjacency; pinned coordinates copied exactly.
e=m.edges_unique;A=sparse.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(v),len(v))).tocsr();L=sparse.diags(1/np.asarray(A.sum(1)).ravel())@A;assert np.max(abs(np.asarray(L.sum(1)).ravel()-1))<1e-12
for _ in range(32):
 new=v+.24*(L@v-v);new[pinned]=initial[pinned];bad=~shapely.covers(poly,shapely.points(new[:,:2]));new[bad,:2]=v[bad,:2];v=new
assert np.array_equal(v[pinned],initial[pinned]);m=tm.Trimesh(v,f,process=False);assert m.is_watertight and m.is_winding_consistent
np.savez_compressed(O/'whole-exact-solid.npz',vertices=v,faces=f);np.savez_compressed(O/'construction-classification.npz',front_triangle=tf,pinned_vertices=pinned,initial_vertices=initial);m.export(O/'BLR-source-whole-volume-r28.stl')
fig,axs=plt.subplots(2,4,figsize=(20,11),dpi=145)
for ax,(name,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-125,None),('right',25,-55,None),('low',8,-90,None),('opposite low',8,90,None),('under',-30,-65,None),('rakeL',90,-90,[.94,0,.342]),('rakeR',90,-90,[-.94,0,.342])]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('BLR28 source-informed front substrate + new whole edge/reverse; UNAPPROVED');fig.tight_layout();fig.savefig(O/'whole-eight-actual.png');plt.close(fig)
from PIL import Image
box=(950,868,1086,1000);lim=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F));fig,axs=plt.subplots(1,3,figsize=(19,7),dpi=160);axs[0].imshow(Image.open(ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png').crop(box),extent=[lim[0][0],lim[1][0],lim[0][1],lim[1][1]]);axs[0].axis('off')
for ax,l in [(axs[1],None),(axs[2],[.94,0,.342])]:render(ax,[(m,np.array([.6]*3))],90,-90,width=1350,limits=lim,light_direction=l)
fig.suptitle('BLR28 full source / new actual / opposite rake; no image-derived Z authentication');fig.tight_layout();fig.savefig(O/'source-whole-actual.png');plt.close(fig)
(O/'study.json').write_text(json.dumps({'status':'AUTHOR UNAPPROVED whole new source-informed body, no original height/sculpture approval','input_front':hashlib.sha256((I/'whole-source-front-open-exact.npz').read_bytes()).hexdigest(),'construction':'All source-informed front interior beyond.12mm native source boundary preserved, one subdivision exact PL except explicit outer edge rounding. Compound analytic curved whole-body reverse meets curved front by.24edge-gap increasing over.8mm transition to min(front-.24,analytic). Actual contour within original proposed boundary. Full edge rounded32lambda.24 steps with frontinterior/reverseinterior explicitly pinned; no inherited FUL49 art or engineering, no sidefanplate/bedfloor/pad, no facet/component deletion. Hiddenform/section thickness artist inference. Original AI-integrated field remains unapproved substrate and may fail full anatomy; not claim recovered real3D.','native':{'vertices':len(v),'faces':len(f),'zeros':int((m.area_faces==0).sum()),'closed':bool(m.is_watertight)},'printed':False},indent=2));(O/'generator.py').write_bytes(Path(__file__).read_bytes());print('BLR28 complete',flush=True)
