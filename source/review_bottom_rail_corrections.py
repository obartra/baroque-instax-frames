# SPDX-License-Identifier: MIT
"""Compare the rejected and corrected bottom rims using actual native meshes."""
import json,sys,numpy as np
from pathlib import Path
from paths import ROOT
import build_catalog as b
from render_utils import plt,shifted,picture,camera
from render_floral_utils import render

OUT=ROOT/'build/no-false-bottom-rails'
CAT=json.loads((ROOT/'catalog/current.json').read_text())['frames']
GRAY=np.array([.72,.72,.70]);GOLD=np.array([.82,.57,.22]);BLACK=np.array([.22,.23,.24])

def main():
 fig,axes=plt.subplots(4,2,figsize=(16,13),dpi=150)
 full,axs=plt.subplots(2,2,figsize=(13,11),dpi=150)
 for n,slug in enumerate(['segmental-arch','botanical-garland']):
  f=next(f for f in CAT if f['slug']==slug);q=OUT/slug;r=json.loads((q/'checks.json').read_text())
  for j,p in enumerate([Path(r['source']),Path(r['project'])]):
   mat,art=[b.read_project_mesh(p,i) for i in [1,2]]
   items=shifted([(mat,GRAY),(art,GOLD)],3.6)+picture(f['orientation']=='portrait')
   for k,elev in enumerate([90,30]):
    ax=axes[n*2+k,j];center=np.array([0,-43 if n==0 else -34.5,7]);pos=center@camera(elev,-90)[3]
    limits=([pos[0]-48,pos[1]-12],[pos[0]+48,pos[1]+12])
    render(ax,items,elev,-90,limits=limits,width=1400,relief_shadows=True)
    ax.set_title(f['name']+' · '+('rejected band' if j==0 else 'corrected original rim')+f' · {elev}°',fontsize=12)
   if j==1:
    actual=shifted([(mat,GRAY),(art,BLACK)],3.6)+picture(f['orientation']=='portrait')
    render(axs[n,0],actual,90,-90,width=1000,relief_shadows=True);axs[n,0].set_title(f['name']+' · corrected front')
    render(axs[n,1],items,38,-65,width=1000,relief_shadows=True);axs[n,1].set_title(f['name']+' · corrected oblique')
  print('RENDERED',slug,flush=True)
 fig.suptitle('Bottom rims · no added frame extensions',fontsize=21,weight='bold');fig.subplots_adjust(top=.94,bottom=.04,left=.015,right=.985,hspace=.1,wspace=.04)
 fig.text(.5,.012,'Actual mesh comparisons · gold is diagnostic · matching mats and backs unchanged',ha='center',fontsize=11);fig.savefig(OUT/'Bottom-Rim-Before-After.png');plt.close(fig)
 full.suptitle('Corrected frame rims · actual meshes',fontsize=21,weight='bold');full.tight_layout(rect=[0,.04,1,.94]);full.text(.5,.02,'Local subtraction of artificial rail material · unprinted review candidates',ha='center',fontsize=11);full.savefig(OUT/'Corrected-Frames.png');plt.close(full)

if __name__=='__main__':main()
