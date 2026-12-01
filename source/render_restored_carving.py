import sys,json,hashlib
from pathlib import Path
import numpy as np

from paths import ROOT
import build_catalog as b
from render_utils import plt
from render_floral_utils import render
from render_source_rim_collection import zoom
OUT=ROOT/'build/restored-carving-2026-11-22';CAT=json.loads((ROOT/'catalog/current.json').read_text())['frames'];GRAY=np.array([.72,.72,.70]);BLACK=np.array([.18,.19,.20])
for f in CAT:
 if len(sys.argv)>1 and f['slug'] not in sys.argv[1:]:continue
 q=OUT/f['slug'];r=json.loads((q/'checks.json').read_text());p=Path(r['project']);sha=hashlib.sha256(p.read_bytes()).hexdigest();items=[(b.read_project_mesh(p,1),GRAY),(b.read_project_mesh(p,2),BLACK)];bufs=[]
 for name,e,a in [('front',90,-90),('oblique',28,-65)]:
  fig,ax=plt.subplots(figsize=(8,7 if e==90 else 5.5),dpi=150);buf=render(ax,items,e,a,width=1400,relief_shadows=True,return_buffers=True);bufs.append(buf);ax.set_title(f['name']+' · '+('restored carving' if r['changed'] else 'retained carved geometry'),fontsize=16);fig.text(.5,.024,'Actual mesh · gray/black PLA · '+('removable supports configured for front' if r.get('removable_support_required',False) else 'supports off')+' · unprinted',ha='center',fontsize=9);fig.tight_layout(rect=[0,.05,1,.96]);fig.savefig(q/(name+'.png'));plt.close(fig)
 fig,axs=plt.subplots(1,2,figsize=(13,4.5),dpi=150);zoom(axs[0],bufs[0],[0,-42 if f['orientation']=='portrait' else -34],width=115,height=28);axs[0].set_title('Inner and outer bottom edges · front',fontsize=12);axs[1].imshow(bufs[1]['rgb'],origin='lower');axs[1].axis('off');axs[1].set_title('Complete frame · low angle',fontsize=12);fig.suptitle(f['name']+' · rim and underside inspection',fontsize=17);fig.tight_layout(rect=[0,0,1,.92]);fig.savefig(q/'bottom-edges.png');plt.close(fig)
 assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
 (q/'render-manifest.json').write_text(json.dumps({'project_sha256':sha,'images':{n:hashlib.sha256((q/n).read_bytes()).hexdigest() for n in ['front.png','oblique.png','bottom-edges.png']}},indent=2)+'\n');print('RENDERED',f['name'],flush=True)
