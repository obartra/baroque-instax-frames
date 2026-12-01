"""AUTHOR actual saved-native-triangle evidence, no art/manufacturing verdict."""
from pathlib import Path
import json,numpy as np,trimesh as tm
from PIL import Image
from critic_mesh_renderer import render
from render_utils import plt
R=Path(__file__).resolve().parents[1];O=R/'build/botanical-FUR-selective-whole-grains-r13-2026-11-23';F=.0944206008583691
load=lambda p:tm.Trimesh(**dict(np.load(p)),process=False)
body=load(O/'body-exact-solid.npz');centre=load(O/'centre-exact-solid.npz');old=load(R/'build/botanical-FUR-selective-whole-grains-r12-2026-11-23/centre-exact-solid.npz')
views=[('front',90,-90,None),('left',25,-125,None),('right',25,-55,None),('rake-left',90,-90,[-.94,0,.342]),('rake-right',90,-90,[.94,0,.342]),('under',-28,-65,None),('low',8,-90,None),('reverse',-90,-90,None)]
for label,items in [('whole',[(body,np.array([.6]*3)),(centre,np.array([.6]*3))]),('centre',[(centre,np.array([.6]*3))]),('ownership',[(body,np.array([.35,.57,.72])),(centre,np.array([.75,.54,.28]))])]:
 fig,axs=plt.subplots(2,4,figsize=(20,11),dpi=165)
 for ax,(n,e,a,l) in zip(axs.flat,views):render(ax,items,e,a,width=1400,light_direction=l,relief_shadows=False);ax.set_title('Actual '+label+' '+n)
 fig.suptitle('FUR R13 AUTHOR unapproved · body bytes retained R11 · complete new centre');fig.tight_layout();fig.savefig(O/(label+'-eight-actual-views.png'));plt.close(fig)
S=Image.open(R/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png').convert('RGB');fig,axs=plt.subplots(2,3,figsize=(19,12),dpi=180)
for row,box,title in [(0,(993,207,1131,334),'Whole FUR'),(1,(1038,244,1091,297),'Own granular crown')]:
 lim=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F));axs[row,0].imshow(S.crop(box),extent=(lim[0][0],lim[1][0],lim[0][1],lim[1][1]));axs[row,0].axis('off');axs[row,0].set_title(title+' source · hidden depth unknown')
 for col,cap,name in [(1,old,'R12'),(2,centre,'R13')]:render(axs[row,col],[(body,np.array([.6]*3)),(cap,np.array([.6]*3))],90,-90,width=1500,limits=lim,relief_shadows=False);axs[row,col].set_title(title+' exact '+name+' same XY')
fig.tight_layout();fig.savefig(O/'source-R12-R13-whole-centre-comparison.png');plt.close(fig)
fig,axs=plt.subplots(2,2,figsize=(15,11),dpi=175)
for ax,e,a in zip(axs.flat,[8,8,8,15],[0,90,-90,180]):render(ax,[(body,np.array([.35,.57,.72])),(centre,np.array([.75,.54,.28]))],e,a,width=1450,relief_shadows=False);ax.set_title(f'Exact whole root e{e} a{a} · ownership diagnostic colours')
fig.tight_layout();fig.savefig(O/'four-opposing-root-lows.png');plt.close(fig)
fig,axs=plt.subplots(2,4,figsize=(20,10),dpi=175);runs={}
for ax,(axis,pos) in zip(axs.flat,[(1,256),(1,263),(1,270),(1,281),(0,1052),(0,1062),(0,1067),(0,1078)]):
 orig=np.zeros(3);orig[axis]=(628-pos)*F if axis==1 else (pos-627)*F;rr={}
 for m,label,col in [(body,'retained R11 body','#2b7daf'),(old,'R12 centre','#aaaaaa'),(centre,'R13 centre','#bc862c')]:
  seg=tm.intersections.mesh_plane(m,plane_normal=np.eye(3)[axis],plane_origin=orig);rr[label]=seg.tolist()
  for p in seg:ax.plot(p[:,0]/F+627 if axis==1 else 628-p[:,1]/F,p[:,2],color=col,lw=.65)
 ax.set_aspect(1/F);ax.grid(alpha=.2);ax.set_title(('source y='if axis==1 else'source x=')+str(pos));ax.set_xlabel('source px');ax.set_ylabel('native Z mm');runs[f'{axis}-{pos}']=rr
fig.suptitle('Actual raw native triangle-plane segments · equal physical axes · blue unchanged body / gray R12 / ochre R13');fig.tight_layout();fig.savefig(O/'whole-root-eight-physical-sections.png');plt.close(fig);(O/'whole-root-raw-section-segments.json').write_text(json.dumps(runs))
S.crop((1038,244,1091,297)).resize((1060,1060)).save(O/'FUR-centre-source-clean.png');S.crop((993,207,1131,334)).resize((1104,1016)).save(O/'FUR-whole-source-clean.png');(O/'evidence-producer.py').write_bytes(Path(__file__).read_bytes());print('render complete',flush=True)
