"""Actual native evidence for unapproved whole feeding-end pose."""
from pathlib import Path
import numpy as np,trimesh as tm,json,hashlib
from matplotlib.tri import Triangulation,LinearTriInterpolator
from PIL import Image
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt,camera
O=ROOT/'build/botanical-LU-feeding-pose-v35-2026-11-23';F=.0944206008583691
S=ROOT/'build/botanical-whole-context-v7-2026-11-23/surroundings-open-exact.npz'
d=np.load(O/'body-exact-solid.npz');v=d['vertices'];ff=d['faces'];m=tm.Trimesh(v,ff,process=False)
s=np.load(S);sv=s['vertices'];sf=s['faces'];sur=tm.Trimesh(sv,np.vstack([sf,sf[:,::-1]]),process=False)
target=LinearTriInterpolator(Triangulation(sv[:,0],sv[:,1],sf),sv[:,2])
op=np.load(O/'feeding-pose-operation.npz');oldpx=op['source_xy_before'];cap=oldpx[:,1]>628
sp=np.c_[v[cap,0]/F+627,628-v[cap,1]/F];z=target(v[cap,0],v[cap,1]);valid=~z.mask if np.ndim(z.mask)else np.full(len(z),not z.mask)
gap=np.asarray(z)-v[cap,2]
np.savez_compressed(O/'actual-end-coverage.npz',old_native_vertex_ids=np.flatnonzero(cap),source_xy_after=sp,actual_surrounding_front_z=np.asarray(z),actual_field_domain_valid=valid,field_above_LU_vertex_mm=gap)
coverage={'old_cap_region_source_y_gt':628,'vertex_count':int(cap.sum()),'actual_field_domain_covered_vertices':int(valid.sum()),'all_vertices_below_field_at_ownXY':bool(np.all(gap[valid]>=0)),'minimum_field_above_native_vertex_mm':float(gap[valid].min()),'maximum_field_above_native_vertex_mm':float(gap[valid].max()),'disclosure':'Vertex coverage on exact existing background triangles only, not all triangle coverage/closedrootcertificate/art judgment. This is the existing source-owned lowerleaf field, unclosed surroundingsterrain, not an approved master.'}
(O/'actual-end-coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
# Full bodies are rendered; projected crops are cameras, not artificial cuts.
corners=np.array([[(x-627)*F,(628-y)*F,z]for x in[125,180]for y in[609,653]for z in[1.2,4.]])
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=160)
for ax,(title,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-25,-65,None),('low',7,-90,None)]):
 T=camera(e,a)[3];pr=corners@T;limits=(pr[:,:2].min(0),pr[:,:2].max(0));render(ax,[(sur,np.array([.6]*3)),(m,np.array([.6]*3))],e,a,limits=limits,width=1000,light_direction=l);ax.set_title(title)
fig.suptitle('LU35 actual whole bodies at feeding contact · UNAPPROVED');fig.tight_layout();fig.savefig(O/'actual-contact-six-cameras.png');plt.close(fig)
fig,axs=plt.subplots(2,4,figsize=(17,8),dpi=150);raw={}
for ax,(axis,coord)in zip(axs.flat,[(1,625),(1,629),(1,632),(1,635),(1,638),(1,641),(0,148),(0,154)]):
 origin=np.zeros(3);origin[axis]=(628-coord)*F if axis==1 else(coord-627)*F
 for name,mesh,color in [('LU35',m,'#397291'),('existinglowerleaf',tm.Trimesh(sv,sf,process=False),'#9b7230')]:
  lines=tm.intersections.mesh_plane(mesh,np.eye(3)[axis],origin);raw[f'{axis}-{coord}-{name}']=lines.tolist()
  for line in lines:
   sourcex=line[:,0]/F+627 if axis==1 else 628-line[:,1]/F
   ax.plot(sourcex,line[:,2],c=color,lw=.6)
 ax.set_xlim((125,180)if axis==1 else(609,653));ax.set_ylim(1,4.5);ax.set_aspect(1/F);ax.set_title(('source y='if axis==1 else'source x=')+str(coord));ax.grid(alpha=.2)
fig.suptitle('LU35/contact exact triangle sections · equal mm axes · no stitched chords');fig.tight_layout();fig.savefig(O/'actual-contact-sections-equal-mm.png');plt.close(fig)
(O/'actual-contact-raw-sections.json').write_text(json.dumps(raw)+'\n')
source=Image.open(ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png');source.crop((115,595,191,666)).resize((608,568)).save(O/'source-contact-full-next-leaf-crop.png')
(O/'evidence-generator.py').write_bytes(Path(__file__).read_bytes());print(coverage,flush=True)
