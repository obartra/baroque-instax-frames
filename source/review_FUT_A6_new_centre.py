"""Root new-centre critic. Root authored BODY7; no independent body approval."""
from pathlib import Path
import hashlib,json,numpy as np,trimesh as tm
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
P=ROOT/'quality/author-FUT-upper-hierarchy-a6-2026-11-23/frozen-build'
O=ROOT/'quality/root-FUT-A6-new-centre-review-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
models=[]
for n in ['body-exact-solid.npz','centre-exact-solid.npz']:
 d=np.load(P/n);models.append(tm.Trimesh(d['vertices'],d['faces'],process=False))
body,cap=models;fig,axs=plt.subplots(2,3,figsize=(17,11),dpi=160)
for ax,(e,a,title,l)in zip(axs.flat,[(90,-90,'whole front',None),(12,90,'upper-side low',None),(12,0,'opposing side',None),(90,-90,'opposite rake',[.94,0,.342]),(12,-90,'lower-side low',None),(-30,-60,'under',None)]):
 render(ax,[(body,np.array([.35,.56,.72])),(cap,np.array([.77,.55,.28]))],e,a,width=1200,light_direction=l);ax.set_title(title)
fig.suptitle('Root critique of NEW FUT A6 crown/root relationship · BODY7 own authorship disclosed');fig.tight_layout();fig.savefig(O/'own-whole-new-centre-views.png');plt.close(fig)
fig,axs=plt.subplots(2,3,figsize=(16,10),dpi=160);raw=[]
for ax,sy in zip(axs.flat,[142,148,152,158,164,179]):
 rec={'source_Y':sy}
 for m,label,col in [(body,'context body7','#3e83a6'),(cap,'new A6 centre','#b98029')]:
  seg,ids=tm.intersections.mesh_plane(m,[0,1,0],[0,(628-sy)*F,0],return_faces=True);rec[label]={'segments_mm':seg.tolist(),'face_ids':ids.tolist()}
  for line in seg:ax.plot(line[:,0],line[:,2],color=col,lw=.6)
 ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(f'Y {sy}');raw.append(rec)
fig.suptitle('Raw exact new-centre/context sections · equal mm axes');fig.tight_layout();fig.savefig(O/'own-raw-sections.png');plt.close(fig);(O/'raw-sections.json').write_text(json.dumps(raw))
points=[(x,y)for y in [148,152,156]for x in [272,280,288,296]];witnesses=[]
def hits(m):
 t=m.triangles;lo=t[:,:,:2].min(1);hi=t[:,:,:2].max(1);e=t[:,1,:2]-t[:,0,:2];g=t[:,2,:2]-t[:,0,:2];den=e[:,0]*g[:,1]-e[:,1]*g[:,0];out=[]
 for sx,sy in points:
  q=np.array([(sx-627)*F,(628-sy)*F]);sel=(lo<=q).all(1)&(hi>=q).all(1)&(abs(den)>1e-15);ii=np.flatnonzero(sel);qq=q-t[ii,0,:2];u=(qq[:,0]*g[ii,1]-qq[:,1]*g[ii,0])/den[ii];v=(e[ii,0]*qq[:,1]-e[ii,1]*qq[:,0])/den[ii];keep=(u>=-1e-11)&(v>=-1e-11)&(u+v<=1+1e-11);z=t[ii,0,2]+u*(t[ii,1,2]-t[ii,0,2])+v*(t[ii,2,2]-t[ii,0,2]);out.append({'source_XY':[sx,sy],'face_ids':ii[keep].tolist(),'Z_mm':z[keep].tolist()})
 return out
for a,b in zip(hits(body),hits(cap)):
 top=max(a['Z_mm'])if a['Z_mm']else None;bottom=min(b['Z_mm'])if b['Z_mm']else None
 witnesses.append({'body':a,'centre':b,'body_highest_Z_mm':top,'cap_lowest_Z_mm':bottom,'local_vertical_empty_gap_mm':bottom-top if top is not None and bottom is not None and bottom>top else None})
(O/'native-ray-witnesses.json').write_text(json.dumps(witnesses,indent=2)+'\n')
(O/'inputs.json').write_text(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [P/'body-exact-solid.npz',P/'centre-exact-solid.npz',ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png']},indent=2)+'\n');(O/'evidence-generator.py').write_bytes(Path(__file__).read_bytes());print(json.dumps([w for w in witnesses if w['local_vertical_empty_gap_mm']is not None],indent=2),flush=True)
