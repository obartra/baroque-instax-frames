"""AUTHOR CL21 actual native evidence only, no selfapproval."""
from pathlib import Path
import json,numpy as np,trimesh as tm
from PIL import Image
from critic_mesh_renderer import render,camera
from render_utils import plt
R=Path(__file__).resolve().parents[1];O=R/'build/botanical-CL-whole-ends-v21-2026-11-23';F=.0944206008583691
load=lambda p:tm.Trimesh(np.load(p)['vertices'],np.load(p)['faces'],process=False)
m=load(O/'body-exact-solid.npz');old=load(R/'quality/author-CL-complete-faces-v19-2026-11-23/frozen-build/body-exact-solid.npz');S=Image.open(R/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png').convert('RGB');box=(25,875,315,1120);lim=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F));fig,axs=plt.subplots(1,3,figsize=(20,8),dpi=160);axs[0].imshow(S.crop(box),extent=(lim[0][0],lim[1][0],lim[0][1],lim[1][1]));axs[0].axis('off');axs[0].set_title('Original complete source; numericZunknown')
for ax,mesh,label in[(axs[1],old,'CL19 unapproved'),(axs[2],m,'CL21 author new whole-end proposal')]:render(ax,[(mesh,np.array([.6]*3))],90,-90,width=1300,limits=lim,relief_shadows=False);ax.set_title(label)
fig.tight_layout();fig.savefig(O/'source-parent-new-whole.png');plt.close(fig)
fig,axs=plt.subplots(2,4,figsize=(20,12),dpi=160)
for ax,(name,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-125,None),('right',25,-55,None),('under',-28,-65,None),('rakeleft',90,-90,[-.94,0,.342]),('rakeright',90,-90,[.94,0,.342]),('lowfront',7,-90,None),('lowrear',7,90,None)]):render(ax,[(m,np.array([.6]*3))],e,a,width=1300,light_direction=l,relief_shadows=False);ax.set_title('Exact whole CL21 '+name)
fig.suptitle('AUTHOR new complete primary end bodies/hiddenroots, no selfapproval');fig.tight_layout();fig.savefig(O/'whole-eight-actual.png');plt.close(fig)
fig,axs=plt.subplots(2,4,figsize=(20,11),dpi=160);specs=json.loads((O/'study.json').read_text())['specifications']
for col,sp in enumerate(specs):
 part=load(O/(sp['id']+'-raw-exact.npz'))
 for row,e,a in[(0,90,-90),(1,24,-125)]:render(axs[row,col],[(part,np.array([.6]*3))],e,a,width=1100,relief_shadows=False);axs[row,col].set_title(sp['id']+' raw whole '+('front'if row==0 else'oblique'))
fig.tight_layout();fig.savefig(O/'all-new-raw-whole-bodies.png');plt.close(fig)
fig,axs=plt.subplots(3,4,figsize=(20,15),dpi=170);raw={}
for ax,(axis,pos)in zip(axs.flat,[(1,945),(1,955),(1,964),(0,99),(1,996),(1,1080),(1,1094),(0,235),(1,1057),(1,1068),(1,1085),(1,1104)]):
 orig=np.zeros(3);orig[axis]=(628-pos)*F if axis==1 else(pos-627)*F
 for mesh,label,color in[(old,'CL19','#aaaaaa'),(m,'CL21','#277dad')]:
  seg,ids=tm.intersections.mesh_plane(mesh,np.eye(3)[axis],orig,return_faces=True);raw[f'{label}-{axis}-{pos}-segments']=seg;raw[f'{label}-{axis}-{pos}-native_face_ids']=ids
  for p in seg:ax.plot(p[:,0]/F+627 if axis==1 else 628-p[:,1]/F,p[:,2],color=color,lw=.7)
 if axis==1 and pos<970:ax.set_xlim(65,145)
 if axis==0 and pos==99:ax.set_xlim(919,987)
 ax.set_aspect(1/F);ax.grid(alpha=.2);ax.set_title(('source y='if axis==1 else'source x=')+str(pos));ax.set_xlabel('source px');ax.set_ylabel('native Z mm')
fig.suptitle('Actual raw triangle-plane segments, equal physicalaxes;grayparent/bluenew');fig.tight_layout();fig.savefig(O/'whole-eight-physical-sections.png');plt.close(fig);np.savez_compressed(O/'raw-section-segments.npz',**raw);(O/'evidence-producer.py').write_bytes(Path(__file__).read_bytes());print('actual renders complete',flush=True)
