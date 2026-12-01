import json
from pathlib import Path
import numpy as np
from paths import ROOT
import build_catalog as b
from render_utils import plt
from render_floral_utils import render
from render_source_rim_collection import zoom
BUILD=ROOT/'build/continuous-rim-2026-11-22'
CAT=json.loads((ROOT/'catalog/current.json').read_text())['frames']
fig,axs=plt.subplots(3,2,figsize=(13,17),dpi=150)
for row,slug in enumerate(['cushion-cartouche','portrait-oval','canted-octagon']):
 f=next(f for f in CAT if f['slug']==slug);r=json.loads((BUILD/slug/'checks.json').read_text())
 for col,(p,label) in enumerate([(r['previous_project'],'Previous restored carving'),(r['project'],'Corrected inner moulding')]):
  items=[(b.read_project_mesh(p,1),np.array([.72,.72,.70])),(b.read_project_mesh(p,2),np.array([.18,.19,.20]))]
  if row<2:render(axs[row,col],items,90,-90,width=1400,relief_shadows=True)
  else:
   ff,aa=plt.subplots();buf=render(aa,items,90,-90,width=1600,relief_shadows=True,return_buffers=True);plt.close(ff);zoom(axs[row,col],buf,[0,-31],width=100,height=35)
  axs[row,col].set_title(f['name']+' · '+label,fontsize=12)
fig.suptitle('Inner moulding correction · actual meshes',fontsize=20);fig.text(.5,.014,'Same scale, lighting and materials · complete flower relief retained · unprinted candidates, full quality review pending',ha='center',fontsize=11);fig.tight_layout(rect=[0,.035,1,.97]);fig.savefig(BUILD/'Rim-Comparison.png');plt.close(fig)
for kind in ['front','bottom-edges']:
 fig,axs=plt.subplots(4,2,figsize=(16,19 if kind=='front' else 12),dpi=150)
 for ax,f in zip(axs.flat,CAT):ax.imshow(plt.imread(BUILD/f['slug']/(kind+'.png')));ax.axis('off')
 fig.tight_layout();fig.savefig(BUILD/('All-'+kind+'.png'));plt.close(fig)
print('REVIEW COMPARISON AND CONTACT SHEETS READY')
