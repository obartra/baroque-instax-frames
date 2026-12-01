"""Actual saved-triangle AUTHOR evidence only; no art/manufacturing verdict."""
from pathlib import Path
import sys,json,numpy as np,trimesh as tm
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'source'));from critic_mesh_renderer import render
from render_utils import plt
O=R/'build/botanical-FUT-source-grains-a1-2026-11-23';F=.0944206008583691

def load(p):
 a=np.load(p);return tm.Trimesh(a['vertices'],a['faces'],process=False)
body=load(O/'FUT-body-centre-root-exact.npz');centre=load(O/'FUT-centre-exact.npz');old=load(R/'build/botanical-FUT-hidden-continuation-v4-2026-11-23/body-exact-solid.npz');ful=load(R/'build/botanical-FUL-preserved-margin-back-v52-2026-11-23/body-exact-solid.npz');ful.vertices[:,2]-=1.5
views=[('front',90,-90,None),('left',28,-125,None),('right',28,-55,None),('rake-left',90,-90,[-.94,0,.342]),('rake-right',90,-90,[.94,0,.342]),('under',-28,-65,None),('low',10,-90,None),('reverse',-90,-90,None)]
for label,items in [('whole',[(body,np.array([.6]*3)),(centre,np.array([.6]*3))]),('centre',[(centre,np.array([.6]*3))]),('paired',[(body,np.array([.6]*3)),(centre,np.array([.6]*3)),(ful,np.array([.6]*3))])]:
 fig,axs=plt.subplots(2,4,figsize=(20,11),dpi=165)
 for ax,(n,e,a,l) in zip(axs.flat,views):render(ax,items,e,a,width=1400,light_direction=l,relief_shadows=False);ax.set_title('Exact '+label+' '+n)
 fig.suptitle('AUTHOR FUT A1 own grain/body root proposal · UNAPPROVED');fig.tight_layout();fig.savefig(O/(label+'-eight-actual-views.png'));plt.close(fig)
S=Image.open(R/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png').convert('RGB');fig,axs=plt.subplots(2,2,figsize=(14,12),dpi=180)
for row,box,title in [(0,(190,81,390,256),'Whole FUT'),(1,(250,136,314,191),'Own FUT centre/roots')]:
 lim=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F));axs[row,0].imshow(S.crop(box),extent=(lim[0][0],lim[1][0],lim[0][1],lim[1][1]));axs[row,0].set_aspect('equal');axs[row,0].axis('off');axs[row,0].set_title(title+' original · source depth unknown');render(axs[row,1],[(body,np.array([.6]*3)),(centre,np.array([.6]*3))],90,-90,width=1500,limits=lim,relief_shadows=False);axs[row,1].set_title(title+' exact A1 proposal · same XY')
fig.tight_layout();fig.savefig(O/'source-whole-centre-actual-comparison.png');plt.close(fig)
fig,axs=plt.subplots(2,2,figsize=(15,11),dpi=175)
for ax,e,a in zip(axs.flat,[12,12,12,18],[0,90,-90,180]):render(ax,[(body,np.array([.35,.55,.70])),(centre,np.array([.72,.48,.21]))],e,a,width=1450,relief_shadows=False);ax.set_title(f'Exact full FUT root junction e{e} a{a} · diagnostic colours only')
fig.tight_layout();fig.savefig(O/'junction-four-opposing-low.png');plt.close(fig)
fig,axs=plt.subplots(2,3,figsize=(19,10),dpi=175);runs={}
for ax,(axis,pos) in zip(axs.flat,[(1,148),(1,164),(1,179),(0,262),(0,281),(0,300)]):
 orig=np.zeros(3);orig[axis]=(628-pos)*F if axis==1 else (pos-627)*F;rr={}
 for m,label,color in [(old,'original FUT4','#999999'),(body,'new body/root','#2b84b8'),(centre,'new centre','#c48b2c')]:
  seg=tm.intersections.mesh_plane(m,plane_normal=np.eye(3)[axis],plane_origin=orig);rr[label]=seg.tolist()
  for p in seg:ax.plot(p[:,0]/F+627 if axis==1 else 628-p[:,1]/F,p[:,2],color=color,lw=.65)
 ax.set_aspect(1/F);ax.grid(alpha=.2);ax.set_title(('source y='if axis==1 else'source x=')+str(pos));ax.set_xlabel('source px');ax.set_ylabel('native mm Z');runs[f'{axis}-{pos}']=rr
fig.suptitle('Actual raw triangle-plane segments · equal physical axes · gray old / blue body / ochre centre');fig.tight_layout();fig.savefig(O/'whole-root-exact-physical-sections.png');plt.close(fig);(O/'whole-root-section-segments.json').write_text(json.dumps(runs))
S.crop((250,136,314,191)).resize((1024,880)).save(O/'FUT-centre-source-clean.png');S.crop((190,81,390,256)).resize((1000,875)).save(O/'FUT-source-whole-clean.png');(O/'evidence-producer.py').write_bytes(Path(__file__).read_bytes());print('render complete')
