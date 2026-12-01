from pathlib import Path
import sys,json,hashlib,shutil,numpy as np,trimesh as tm
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path.cwd();O=R/'build/botanical-FLR-radial-root-r14-2026-11-23';B=O;F=.0944206008583691;sys.path.insert(0,str(R/'source'));from critic_mesh_renderer import render
from render_utils import camera
models=[]
for n in ['FLR-body-root-r14-exact.npz','FLR-centre-r14-exact.npz']:
 d=np.load(B/n);models.append(tm.Trimesh(d['vertices'],d['faces'],process=False))
b,c=models;items=[(m,np.array([.6]*3))for m in models];src=plt.imread(B/'original-full-source.png')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(lab,e,a,light)in zip(axs.flat,[('Front',90,-90,None),('Left',25,-120,None),('Right',25,-60,None),('Opposite rake',90,-90,[.94,0,.342]),('Reverse',-30,-65,None),('Low',5,-90,None)]):render(ax,[(c,np.array([.6]*3))],e,a,width=1100,relief_shadows=False,light_direction=light);ax.set_title(lab)
fig.suptitle('AUTHOR FLR R14 exact new whole centre · UNAPPROVED');fig.tight_layout();fig.savefig(B/'centre-six-actual-views.png');plt.close(fig)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=175)
for ax,(lab,e,a,light)in zip(axs.flat,[('Front',90,-90,None),('Left',25,-120,None),('Right',25,-60,None),('Opposite rake',90,-90,[.94,0,.342]),('Reverse',-30,-65,None),('Low',5,-90,None)]):render(ax,items,e,a,width=1200,relief_shadows=False,light_direction=light);ax.set_title(lab)
fig.suptitle('AUTHOR R14 exact whole flower proposal · new whole-root body + new whole centre\nSeparate overlapping closed meshes; independent source/art/manufacturing review pending');fig.tight_layout();fig.savefig(B/'whole-flower-six-actual-views.png');plt.close(fig)
fig,axs=plt.subplots(2,2,figsize=(14,11),dpi=175)
for ax,(el,az)in zip(axs.flat,[(12,0),(12,90),(12,-90),(18,180)]):render(ax,[(b,np.array([.39,.53,.69])),(c,np.array([.75,.49,.21]))],el,az,width=1300,relief_shadows=False);ax.set_title(f'elevation{el} / azimuth{az}')
fig.suptitle('AUTHOR R14 exact opposing junction views · blue new whole-root body/receptacle / ochre whole centre-root\nNo cosmetic depth change, union or contact certification');fig.tight_layout();fig.savefig(B/'junction-four-opposing-low.png');plt.close(fig)
fig,axs=plt.subplots(2,2,figsize=(13,12),dpi=180)
for row,(bb,lab)in enumerate([((994,733,1245,939),'Whole FLR'),((1077,813,1159,881),'Centre / root source region')]):
 lo=np.array([(bb[0]-627)*F,(628-bb[3])*F]);hi=np.array([(bb[2]-627)*F,(628-bb[1])*F]);ax=axs[row,0];ax.imshow(src,extent=[-627*F,627*F,-626*F,628*F]);ax.set_xlim(lo[0],hi[0]);ax.set_ylim(lo[1],hi[1]);ax.set_aspect('equal');ax.set_title(lab+' / ORIGINAL SOURCE');render(axs[row,1],items,90,-90,width=1300,limits=(lo,hi),relief_shadows=False);axs[row,1].set_title(lab+' / EXACT R14 AUTHOR PROPOSAL')
 for ax in axs[row]:
  ax.axis('on');xx=np.arange((bb[0]//20+1)*20,bb[2],20);yy=np.arange((bb[1]//20+1)*20,bb[3],20);ax.set_xticks((xx-627)*F,xx);ax.set_yticks((628-yy)*F,yy);ax.grid(alpha=.15)
fig.suptitle('Matched source/world XY crop and scale · image does not supply numericalZ\nNative physical dimensions in construction inventory; screen pixels do not establish1:1');fig.tight_layout();fig.savefig(B/'source-whole-and-centre-comparison.png');plt.close(fig)
old=np.load(R/'quality/author-FLR-broad-interlocking-bodies-a12-2026-11-23/frozen-build/FLR-body-centre-basin-exact.npz');old=tm.Trimesh(old['vertices'],old['faces'],process=False);planes=[(1,822.41),(1,847),(1,872.41),(0,1104.41),(0,1120.41),(0,1143)];sections=[];fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(axis,px)in zip(axs.flat,planes):
 n=np.eye(3)[axis];orig=np.zeros(3);orig[axis]=(px-627)*F if axis==0 else(628-px)*F;pa=1-axis;rec={'axis':axis,'source_px':px,'origin_mm':orig.tolist(),'normal':n.tolist(),'raw_segments':{}}
 for m,label,col in [(old,'Prior A12 body/collar','#888'),(b,'New whole-root body/receptacle','#397da0'),(c,'New centre-root','#b27422')]:
  ss=tm.intersections.mesh_plane(m,n,orig);rec['raw_segments'][label]=ss.tolist()
  for j,s in enumerate(ss):ax.plot(s[:,pa],s[:,2],c=col,lw=.8,label=label if j==0 else None)
 ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(('Sourcey='if axis==1 else'Sourcex=')+str(px));ax.set_xlabel('Xmm'if pa==0 else'Ymm');ax.set_ylabel('Zmm');ax.legend(fontsize=6);sections.append(rec)
fig.suptitle('AUTHOR R14 raw exact triangle-plane segments · equal physical axes\nComparison of placeholder, new continuous receiving pose and centre/root; no crossing/minimum-wall certificate');fig.tight_layout();fig.savefig(B/'whole-junction-physical-sections.png');plt.close(fig);(B/'whole-junction-section-segments.json').write_text(json.dumps(sections,indent=2)+'\n')
print('whole/source/opposing/sections finished')

from pathlib import Path
import sys,numpy as np,trimesh as tm
from PIL import Image
R=Path('/Users/os/repos/baroque-instax-frames');O=R/'build/botanical-FLR-radial-root-r14-2026-11-23';B=O;A=R/'quality/author-FLR-broad-interlocking-bodies-a12-2026-11-23/frozen-build';sys.path.insert(0,str(R/'source'));from critic_mesh_renderer import render;from render_utils import plt
F=.0944206008583691
def mesh(p):
 d=np.load(p);return tm.Trimesh(d['vertices'],d['faces'],process=False)
old=[mesh(A/'FLR-body-centre-basin-exact.npz'),mesh(A/'FLR-centre-exact-solid.npz')];new=[mesh(B/'FLR-body-root-r14-exact.npz'),mesh(B/'FLR-centre-r14-exact.npz')];fig,axs=plt.subplots(2,3,figsize=(18,12),dpi=150);im=Image.open(B/'original-full-source.png')
for row,bb in enumerate([(994,733,1245,939),(1076,812,1161,883)]):
 lo=np.array([(bb[0]-627)*F,(628-bb[3])*F]);hi=np.array([(bb[2]-627)*F,(628-bb[1])*F]);axs[row,0].imshow(im.crop(bb),extent=(lo[0],hi[0],lo[1],hi[1]));axs[row,0].set_aspect('equal');axs[row,0].axis('off');axs[row,0].set_title('Original complete source' if row==0 else 'Original centre/root · depth unknown')
 for ax,models,label in zip(axs[row,1:],[old,new],['Prior A12 (REVISE)','New R14 (AUTHOR, UNAPPROVED)']):render(ax,[(m,np.array([.6]*3))for m in models],90,-90,width=1100,limits=(lo,hi));ax.set_title(label)
fig.suptitle('Actual full native triangles · same source/world XY crop, scale, camera, diffuse clay\nWhole petals/root and all centre bodies shown; no source Z/physical/detail acceptance claim');fig.tight_layout();fig.savefig(B/'source-A12-R14-matched-whole-centre.png');plt.close(fig)
