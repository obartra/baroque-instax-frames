"""Independent root critic of another author's CL18, no geometry changes."""
from pathlib import Path
import hashlib,json,numpy as np,trimesh as tm
from PIL import Image
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
P=ROOT/'quality/author-CL-seven-rail-returns-a18-2026-11-23'
O=ROOT/'quality/independent-CL18-whole-sculpture-2026-11-23';O.mkdir(exist_ok=True)
S=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png';F=.0944206008583691
d=np.load(P/'CL18-whole-exact.npz');m=tm.Trimesh(d['vertices'],d['faces'],process=False)
views=[('front',90,-90,None),('left',25,-125,None),('right',25,-55,None),('low front',8,-90,None),('low rear',8,90,None),('reverse',-90,-90,None),('rake left',90,-90,[-.94,0,.342]),('rake right',90,-90,[.94,0,.342])]
fig,axs=plt.subplots(2,4,figsize=(20,10),dpi=145)
for ax,(name,e,a,l)in zip(axs.flat,views):
 render(ax,[(m,np.array([.60]*3))],e,a,width=1000,light_direction=l);ax.set_title(name)
fig.suptitle('Independent CL18 whole native carving, no contextual ground, no geometry change');fig.tight_layout();fig.savefig(O/'independent-eight-native-views.png');plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(15,8),dpi=155);box=(25,875,315,1120);limits=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F))
axs[0].imshow(Image.open(S).crop(box),extent=(*[limits[0][0],limits[1][0]],limits[0][1],limits[1][1]));axs[0].set_aspect('equal');axs[0].axis('off');axs[0].set_title('Own source concept, not source-known depth')
render(axs[1],[(m,np.array([.60]*3))],90,-90,width=1300,limits=limits);axs[1].set_title('Full CL18 same XY, no ground');fig.tight_layout();fig.savefig(O/'source-whole-native.png');plt.close(fig)
raw=[];fig,axs=plt.subplots(2,3,figsize=(15,9),dpi=145)
for ax,sy in zip(axs.flat,[940,954,970,1038,1070,1090]):
 seg,ids=tm.intersections.mesh_plane(m,[0,1,0],[0,(628-sy)*F,0],return_faces=True)
 for line in seg:ax.plot(line[:,0],line[:,2],lw=.65,color='#52788b')
 ax.set_aspect('equal');ax.set_title(f'Source Y {sy}');ax.grid(alpha=.25);raw.append({'source_Y':sy,'segments_mm':seg.tolist(),'face_ids':ids.tolist()})
fig.suptitle('Independent exact triangle sections, equal physical axes');fig.tight_layout();fig.savefig(O/'independent-sections.png');plt.close(fig)
(O/'raw-sections.json').write_text(json.dumps(raw))
(O/'inputs.json').write_text(json.dumps([{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [P/'CL18-whole-exact.npz',P/'CL18-whole.stl',S,P/'AUTHOR-HANDOFF.md',P/'CONTINUATION.md']],indent=2)+'\n')
(O/'evidence-generator.py').write_bytes(Path(__file__).read_bytes())
print('independent CL18 evidence complete',flush=True)
