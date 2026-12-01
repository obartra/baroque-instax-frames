from pathlib import Path
import sys,json,numpy as np,trimesh as tm
from PIL import Image
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path('/Users/os/repos/baroque-instax-frames');O=R/'build/botanical-FLR-upper-whole-grains-r16-2026-11-23';B=O;P=R/'build/botanical-FLR-radial-root-r14-2026-11-23';F=.0944206008583691;sys.path.insert(0,str(R/'source'));from critic_mesh_renderer import render,camera
def load(p):
 d=np.load(p);return tm.Trimesh(d['vertices'],d['faces'],process=False)
body=load(B/'FLR-body-r16-unchanged-exact.npz');cap=load(B/'FLR-centre-r16-exact.npz');old=load(R/'quality/author-FLR-middle-whole-grains-r15-2026-11-23/frozen-build/FLR-centre-r15-exact.npz');S=Image.open(P/'original-full-source.png');col=np.array([.6]*3)
fig,axs=plt.subplots(3,3,figsize=(18,17),dpi=170)
for row,(box,lab)in enumerate([((996,732,1243,939),'Whole FLR'),((1076,812,1161,883),'Complete centre'),((1095,817,1148,843),'Upper completegrain face hierarchy')]):
 lo=np.array([(box[0]-627)*F,(628-box[3])*F]);hi=np.array([(box[2]-627)*F,(628-box[1])*F]);axs[row,0].imshow(S.crop(box),extent=[lo[0],hi[0],lo[1],hi[1]]);axs[row,0].set_aspect('equal');axs[row,0].set_title(lab+' / original source, Z unknown')
 for ax,c,tag in [(axs[row,1],old,'R15 frozen control'),(axs[row,2],cap,'R16 new author proposal')]:render(ax,[(body,col),(c,col)],90,-90,limits=(lo,hi),width=1400,relief_shadows=False);ax.set_title(lab+' / '+tag)
 for ax in axs[row]:
  ax.axis('on');tick=20 if row==0 else(10 if row==1 else 5);xx=np.arange(np.ceil(box[0]/tick)*tick,box[2],tick);yy=np.arange(np.ceil(box[1]/tick)*tick,box[3],tick);ax.set_xticks((xx-627)*F,xx);ax.set_yticks((628-yy)*F,yy);ax.grid(alpha=.15)
fig.suptitle('AUTHOR FLR16 · exact original → R15 → R16 common XY/world/output scale\nComplete body14 bytes unchanged, new complete uppergrain face/side sections; no Z exaggeration or art acceptance');fig.tight_layout();fig.savefig(B/'source-R15-R16-whole-centre-upper.png');plt.close(fig);print('comparison complete',flush=True)
views=[('front',90,-90,None),('left',24,-130,None),('right',24,-50,None),('low',7,-90,None),('rake-left',90,-90,[.94,0,.342]),('rake-right',90,-90,[-.94,0,.342]),('under',-28,-65,None),('reverse',-90,-90,None)]
for label,items in [('whole',[(body,col),(cap,col)]),('centre',[(cap,col)])]:
 fig,axs=plt.subplots(2,4,figsize=(20,12),dpi=165)
 for ax,(n,e,a,l)in zip(axs.flat,views):render(ax,items,e,a,width=1300,light_direction=l,relief_shadows=False);ax.set_title(label+' '+n)
 fig.suptitle('AUTHOR FLR16 complete actual saved triangles · UNAPPROVED\nNo implicit-body recipe, native inventory or retained body approves the new whole arrangement');fig.tight_layout();fig.savefig(B/(label+'-eight-actual-views.png'));plt.close(fig)
fig,axs=plt.subplots(2,2,figsize=(16,12),dpi=170)
for ax,(e,a)in zip(axs.flat,[(12,0),(12,90),(12,-90),(18,180)]):render(ax,[(body,np.array([.35,.55,.70])),(cap,np.array([.72,.48,.21]))],e,a,width=1450,relief_shadows=False);ax.set_title(f'Exact whole emergence e{e}/az{a} · ownership diagnostic')
fig.suptitle('AUTHOR FLR16 four complete opposing root lows · all body14 branches retained\nNo hidden back/sourceZ or independent engineering/whole art approval');fig.tight_layout();fig.savefig(B/'junction-four-opposing-low.png');plt.close(fig)
fig,axs=plt.subplots(2,4,figsize=(19,11),dpi=170);runs=[]
for ax,(axis,pos)in zip(axs.flat,[(1,823),(1,830),(1,837),(1,847),(1,860),(0,1105),(0,1110),(0,1133)]):
 n=np.eye(3)[axis];ori=np.zeros(3);ori[axis]=(pos-627)*F if axis==0 else(628-pos)*F;rec={'axis':axis,'source_position':pos,'origin_mm':ori.tolist(),'normal':n.tolist(),'bodies':{}}
 for m,lab,cc in [(body,'BODY14 exact','#3a81a0'),(old,'R15 centre','#aaa39c'),(cap,'R16 centre','#b77937')]:
  ss,ids=tm.intersections.mesh_plane(m,n,ori,return_faces=True);rec['bodies'][lab]={'raw_segments':ss.tolist(),'native_face_ids':ids.tolist()}
  for q in ss:ax.plot(q[:,1-axis],q[:,2],color=cc,lw=.75)
 ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(('sourceY'if axis else'sourceX')+str(pos));ax.set_xlabel('native mm');ax.set_ylabel('Z mm');runs.append(rec)
fig.suptitle('AUTHOR native exact triangle-plane unstitched sections · equal mm axes\nBODY14 blue / R15 gray / R16 brown; no global intersections/normal-wall/print proof');fig.tight_layout();fig.savefig(B/'whole-middle-root-eight-physical-sections.png');plt.close(fig);(B/'whole-middle-root-raw-segments.json').write_text(json.dumps(runs)+'\n');print('all R16 actuals complete',flush=True)
