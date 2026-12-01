# SPDX-License-Identifier: MIT
"""Identical actual-mesh cameras/materials for before/after sculptural review."""
import json
import os
import numpy as np
from paths import ROOT, P
from build_catalog import read_project_mesh
from render_utils import plt, WHITE, picture, shifted
from render_floral_utils import render

BEFORE=ROOT/'build/floral-rococo-1740-1750'
AFTER=P
OLD='06-Shell-and-Acanthus'
NEW=os.environ.get('BAROQUE_COMPARE_ID',OLD+'-Sculpted-v4')
GOLD=np.array([.82,.57,.22])
BLACK=np.array([.22,.23,.24])


def items(root,did,material):
    file=root/(did+'-Instax-Mini-3-Magnets.3mf')
    meshes=[read_project_mesh(file,i) for i in (1,2)]
    return shifted([(meshes[0],WHITE),(meshes[1],material)],3.6)+picture(False)


def main():
    out=AFTER/'renders';out.mkdir(exist_ok=True)
    fig,axes=plt.subplots(2,2,figsize=(16,14),dpi=160)
    for col,(root,did,label) in enumerate([(BEFORE,OLD,'Previous relief'),(AFTER,NEW,'Sculpted revision')]):
        render(axes[0,col],items(root,did,BLACK),90,-90,limits=([-67,-63],[67,63]),width=1250,relief_shadows=True)
        axes[0,col].set_title(label+' · actual mesh',fontsize=15,weight='bold')
        render(axes[1,col],items(root,did,GOLD),90,-90,limits=([-60,28],[23,61]),width=1400,relief_shadows=True)
        axes[1,col].set_title('Same geometry · principal flower and upper shell',fontsize=11)
    fig.suptitle('SHELL & ACANTHUS · SCULPTURAL COMPARISON',fontsize=23,weight='bold',y=.97)
    fig.text(.5,.025,'Identical scale, cameras, materials and lighting · Full-size uncut film, mat, back and magnet locations preserved',ha='center',fontsize=10)
    fig.subplots_adjust(top=.93,bottom=.06,left=.025,right=.975,wspace=.08,hspace=.06)
    fig.savefig(out/'Shell-and-Acanthus-Before-After.png',facecolor=fig.get_facecolor())
    plt.close(fig)
    print('COMPARISON COMPLETE',flush=True)


if __name__=='__main__':main()
