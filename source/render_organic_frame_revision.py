# SPDX-License-Identifier: MIT
"""Render the actual revised meshes, without synthetic image enhancement."""
import json,hashlib
from pathlib import Path
import numpy as np
import shapely
from paths import ROOT
import build_catalog as b
from render_utils import plt,shifted,picture,camera
from render_floral_utils import render

OUT=ROOT/'build/organic-petals-v2'
CAT=json.loads((ROOT/'catalog/current.json').read_text())['frames']
GRAY=np.array([.72,.72,.70]);GOLD=np.array([.82,.57,.22]);BLACK=np.array([.22,.23,.24])
RENDERED_HASHES={}

def items(f,color):
 p=OUT/f['slug']/(f['slug']+'-Updated-Petals.3mf')
 sha=hashlib.sha256(p.read_bytes()).hexdigest()
 if f['slug'] in RENDERED_HASHES:assert RENDERED_HASHES[f['slug']]==sha,'model changed while rendering'
 RENDERED_HASHES[f['slug']]=sha
 return shifted([(b.read_project_mesh(p,1),GRAY),(b.read_project_mesh(p,2),color)],3.6)+picture(f['orientation']=='portrait')

def main():
 fig,axes=plt.subplots(2,4,figsize=(18,11.3),dpi=150)
 for ax,f in zip(axes.flat,CAT):
  render(ax,items(f,BLACK),90,-90,limits=([-65,-65],[65,65]),width=800,relief_shadows=True)
  ax.set_title(f['name'],fontsize=13)
  print('FRONT',f['name'],flush=True)
 fig.suptitle('Updated frame designs · actual CAD geometry',fontsize=21,weight='bold')
 fig.text(.5,.025,'Complete overflowing ornaments · local 30° above-bed undersides · matching mats and backs retained\nGray mat / black ornament · renders, not photographs',ha='center',fontsize=11)
 fig.subplots_adjust(left=.015,right=.985,top=.92,bottom=.08,wspace=.02,hspace=.10)
 fig.savefig(OUT/'Updated-Collection.png');plt.close(fig)
 fig,axes=plt.subplots(2,4,figsize=(18,11.3),dpi=150)
 for ax,f in zip(axes.flat,CAT):
  render(ax,items(f,GOLD),38,-65,width=850,relief_shadows=True)
  ax.set_title(f['name'],fontsize=13)
  print('OBLIQUE',f['name'],flush=True)
 fig.suptitle('Updated frame designs · oblique inspection',fontsize=21,weight='bold')
 fig.text(.5,.025,'Actual meshes · diagnostic gold makes sculpture visible · no physical print has been made from this revision',ha='center',fontsize=11)
 fig.subplots_adjust(left=.015,right=.985,top=.92,bottom=.07,wspace=.02,hspace=.10)
 fig.savefig(OUT/'Updated-Oblique.png');plt.close(fig)
 manifest=[]
 for f in CAT:
  q=OUT/f['slug'];p=q/(f['slug']+'-Updated-Petals.3mf');r=json.loads((q/'checks.json').read_text())
  assert RENDERED_HASHES[f['slug']]==hashlib.sha256(p.read_bytes()).hexdigest()
  manifest.append(dict(design=f['name'],slug=f['slug'],path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),changed_this_pass=r['changed_this_pass']))
 (OUT/'Review-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')

if __name__=='__main__':main()
