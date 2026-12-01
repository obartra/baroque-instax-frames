# SPDX-License-Identifier: MIT
"""Actual-mesh source-rim review with individual close-ups and version hashes."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
import shapely
from paths import ROOT
import build_catalog as b
from render_utils import plt,shifted,picture
from render_floral_utils import render
from audit_frame_rail_extensions import CAT,DS,geometry

OUT=ROOT/'build/source-rim-collection'
GRAY=np.array([.72,.72,.70]);GOLD=np.array([.82,.57,.22])

def items(p,portrait):
 return shifted([(b.read_project_mesh(p,1),GRAY),(b.read_project_mesh(p,2),GOLD)],3.6)+picture(portrait)

def zoom(ax,buf,center,width=28,height=24):
 rgb=buf['rgb'];lo,hi=np.asarray(buf['lo']),np.asarray(buf['hi']);H,W=rgb.shape[:2];p=np.asarray(center)
 a=np.maximum(np.floor((p-[width/2,height/2]-lo)/(hi-lo)*[W,H]).astype(int),0)
 c=np.minimum(np.ceil((p+[width/2,height/2]-lo)/(hi-lo)*[W,H]).astype(int),[W,H])
 ax.imshow(rgb[a[1]:c[1],a[0]:c[0]],origin='lower');ax.axis('off')

def one(f,d):
 q=OUT/f['slug'];r=json.loads((q/'checks.json').read_text());p=Path(r['project']);sha=hashlib.sha256(p.read_bytes()).hexdigest();assert sha==r['project_sha256'];s=r['natural_carving_scale'];portrait=f['orientation']=='portrait';new=items(p,portrait)
 fig,ax=plt.subplots(figsize=(7,7),dpi=200);buf=render(ax,new,90,-90,limits=([-70,-70],[70,70]),width=1800,relief_shadows=True,return_buffers=True)
 ax.set_title(f['name']+' · source-rim review',fontsize=14);fig.text(.5,.035,f"{r['dimensions_mm'][0]:.1f} × {r['dimensions_mm'][1]:.1f} mm · "+('NEW matching back required' if not r['existing_back_compatible'] else 'existing back retained'),ha='center',fontsize=10);fig.tight_layout(rect=[0,.06,1,.96]);fig.savefig(q/'front.png');plt.close(fig)
 fig,ax=plt.subplots(figsize=(7,7),dpi=200);render(ax,new,38,-65,width=1500,relief_shadows=True);ax.set_title(f['name']+' · oblique',fontsize=14);fig.text(.5,.025,'Actual mesh · diagnostic gold · gray/black PLA project · unprinted',ha='center',fontsize=9);fig.tight_layout(rect=[0,.04,1,.96]);fig.savefig(q/'oblique.png');plt.close(fig)
 old=items(Path(r['source']),portrait);fig0,ax0=plt.subplots();oldbuf=render(ax0,old,90,-90,limits=([-70,-70],[70,70]),width=1800,relief_shadows=True,return_buffers=True);plt.close(fig0)
 g=geometry(f,d);inner=g['a'].buffer(6.5,join_style=2 if d['shape'] in ['rectangle','octagon'] else 1)
 inner_extra=g['hole'].buffer(-.25).difference(inner).difference(g['protected']);outer_extra=g['outer'].difference(g['raw'].buffer(.2))
 extra=inner_extra if r['source_audit']['inward_material_mm3']>.5 else outer_extra
 parts=[p for p in shapely.get_parts(extra) if p.area>.01];center=np.array(max(parts,key=lambda p:p.area).centroid.coords[0]) if parts else np.array([0,-35])
 fig,axes=plt.subplots(2,2,figsize=(11,8),dpi=170)
 zoom(axes[0,0],oldbuf,center);zoom(axes[0,1],buf,center*s)
 for ax,label in zip(axes[0],['Previous geometry · suspect edge','Source contour · current candidate']):ax.set_title(label,fontsize=12)
 bottom=np.array([0,-43 if portrait else -35])
 zoom(axes[1,0],oldbuf,bottom,width=96,height=25);zoom(axes[1,1],buf,bottom*s,width=96*s,height=25*s)
 for ax,label in zip(axes[1],['Previous bottom','Current bottom · genuine carved rim retained']):ax.set_title(label,fontsize=11)
 fig.suptitle(f['name']+' · edge audit',fontsize=19,weight='bold');fig.text(.5,.02,'Same actual-mesh cameras · lower row shows both inner and outer bottom edges',ha='center',fontsize=10);fig.tight_layout(rect=[0,.04,1,.94]);fig.savefig(q/'edge-review.png');plt.close(fig)
 # A second low-angle view shows both the inner and outer edges continuously.
 fig,axes=plt.subplots(1,2,figsize=(12,4),dpi=160)
 for ax,it,label in zip(axes,[old,new],['Previous · 25°','Current · 25°']):render(ax,it,25,-90,width=1400,relief_shadows=True);ax.set_title(label,fontsize=12)
 fig.suptitle(f['name']+' · low-angle base inspection',fontsize=16);fig.tight_layout(rect=[0,0,1,.93]);fig.savefig(q/'low-angle.png');plt.close(fig)
 assert sha==hashlib.sha256(p.read_bytes()).hexdigest()
 (q/'render-manifest.json').write_text(json.dumps(dict(project_sha256=sha,files={n:hashlib.sha256((q/n).read_bytes()).hexdigest() for n in ['front.png','oblique.png','edge-review.png','low-angle.png']}),indent=2)+'\n')
 print('RENDERED',f['name'],flush=True)

def overview():
 for kind in ['front','oblique']:
  fig,axs=plt.subplots(2,4,figsize=(18,12),dpi=150)
  for ax,f in zip(axs.flat,CAT):
   q=OUT/f['slug'];r=json.loads((q/'checks.json').read_text());m=json.loads((q/'render-manifest.json').read_text());assert m['project_sha256']==r['project_sha256'];ax.imshow(plt.imread(q/(kind+'.png')));ax.axis('off')
  fig.suptitle('All eight · source-rim audit · '+kind,fontsize=22,weight='bold');fig.subplots_adjust(top=.94,bottom=.02,left=.01,right=.99,wspace=.01,hspace=.02);fig.savefig(OUT/('Collection-'+kind+'.png'));plt.close(fig)

if __name__=='__main__':
 if 'overview' in sys.argv:overview()
 else:
  for f,d in zip(CAT,DS):
   if len(sys.argv)==1 or f['slug'] in sys.argv[1:]:one(f,d)
