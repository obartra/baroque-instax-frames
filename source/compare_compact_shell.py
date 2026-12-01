# SPDX-License-Identifier: MIT
"""Compare real meshes at one physical scale; include corner and fit views."""
import json
import numpy as np
from matplotlib.patches import Polygon as Patch
from shapely import wkt
from paths import ROOT, P
from build_catalog import read_project_mesh
from render_utils import plt, picture, shifted
from render_floral_utils import render

NEW = '09-Compact-Shell-and-Acanthus'
OLD = '06-Shell-and-Acanthus-Sculpted-v4'
GRAY = np.array([.62,.63,.64])
BLACK = np.array([.19,.20,.21])
GOLD = np.array([.82,.57,.22])


def load(root,did,gold=False):
    project=root/(did+'-Instax-Mini-3-Magnets.3mf')
    light,dark=[read_project_mesh(project,n) for n in (1,2)]
    return shifted([(light,GRAY),(dark,GOLD if gold else BLACK)],3.6)+picture(False)


def main():
    out=P/'renders';out.mkdir(exist_ok=True)
    oldroot=ROOT/'build/shell-acanthus-sculpted-v4'
    new=json.loads((P/NEW/'validation.json').read_text())
    old=json.loads((oldroot/OLD/'validation.json').read_text())
    fig,axes=plt.subplots(2,2,figsize=(15,13),dpi=160)
    for ax,root,did,label,report in [
        (axes[0,0],oldroot,OLD,'Previous large version',old),
        (axes[0,1],P,NEW,'Compact corner-flower revision',new)]:
        render(ax,load(root,did),90,-90,limits=([-68,-63],[68,63]),width=1300,relief_shadows=True)
        w,h=report['front_dimensions_mm'][:2]
        ax.set_title(f'{label}\n{w:.1f} × {h:.1f} mm',fontsize=14,weight='bold')
    render(axes[1,0],load(P,NEW,True),90,-90,limits=([-57,16],[57,48]),width=1800,relief_shadows=True)
    axes[1,0].set_title('Actual upper-corner geometry · gold inspection material',fontsize=11)
    ax=axes[1,1]
    outer=wkt.loads((P/NEW/'outer.wkt').read_text())
    ap=wkt.loads((P/NEW/'aperture.wkt').read_text())
    from build_floral_rococo import drawing, petal_overlap
    d=json.loads((ROOT/'source/designs-compact-shell.json').read_text())[0]
    rgb,gold,solid,pix,cx,cy,f=drawing(d)
    inner=ap.buffer(6.5,join_style=2)
    petals=petal_overlap(d,gold,cx,cy,f,inner,ap)
    def draw(poly,color):
        if hasattr(poly,'geoms'):
            for p in poly.geoms:draw(p,color)
        elif not poly.is_empty:
            ax.add_patch(Patch(np.asarray(poly.exterior.coords),facecolor=color,edgecolor='none'))
    draw(outer,'#303236');draw(inner,'#b0b3b5');draw(ap,'#79a8bd');draw(petals,'#303236')
    film=np.array([[-47,-27],[39,-27],[39,27],[-47,27],[-47,-27]])
    ax.plot(*film.T,color='#cc6b38',lw=1.5,ls='--',label='Full uncut 86 × 54 mm film')
    for x,y in new['magnet_centers_mm']:
        ax.add_patch(plt.Circle((x,y),3,facecolor='#d7ae5a',edgecolor='#806335'))
    ax.set_xlim(-58,58);ax.set_ylim(-46,49);ax.set_aspect('equal');ax.axis('off')
    ax.legend(loc='upper center',bbox_to_anchor=(.5,-.02),fontsize=9,frameon=False)
    ax.set_title('Film concealed · aperture fixed at 60 × 44 mm\nGold circles: three hidden magnets',fontsize=11)
    reduction=100*(1-np.prod(new['front_dimensions_mm'][:2])/np.prod(old['front_dimensions_mm'][:2]))
    fig.suptitle('COMPACT SHELL & ACANTHUS · ACTUAL CAD',fontsize=22,weight='bold',y=.98)
    fig.text(.5,.025,f'Common scale at top · {reduction:.1f}% less bounding area · Uncut film and image opening preserved · Mat locally overlapped by petals',ha='center',fontsize=10)
    fig.subplots_adjust(top=.92,bottom=.065,left=.02,right=.98,wspace=.07,hspace=.12)
    fig.savefig(out/'Compact-Shell-Comparison.png',facecolor=fig.get_facecolor());plt.close(fig)
    # A real mesh section answers how a petal is supported, without suggesting
    # the free-floating paper-thin curls seen in a generative beauty drawing.
    import trimesh as tm
    import shapely
    from shapely.geometry import LineString, box
    project=P/(NEW+'-Instax-Mini-3-Magnets.3mf')
    fig,ax=plt.subplots(figsize=(12,5),dpi=160)
    for number,color,label in [(1,'#a6a8ab','Light mat / first 0.36 mm'),(2,'#34383c','Black relief volume / printed with shells and infill')]:
        mesh=read_project_mesh(project,number)
        segments=tm.intersections.mesh_plane(mesh,[1,0,0],[-40.9,0,0])
        lines=[LineString(np.round(segment[:,[1,2]],4)) for segment in segments]
        polygons=shapely.polygonize(lines)
        first=True
        for poly in polygons.geoms:
            part=poly.intersection(box(17,-.1,47,15))
            if part.is_empty or part.area<1e-6:continue
            for p in part.geoms if hasattr(part,'geoms') else [part]:
                ax.add_patch(Patch(np.asarray(p.exterior.coords),facecolor=color,edgecolor=color,lw=.4,label=label if first else None))
                first=False
        assert not first,('missing section',number)
    ax.axhline(0,color='#857f77',lw=1)
    ax.set_xlim(17,47);ax.set_ylim(-.5,10);ax.set_aspect('equal')
    ax.set_xlabel('Position through upper-left flower (mm)');ax.set_ylabel('Height above print bed (mm)')
    ax.spines[['top','right']].set_visible(False)
    ax.legend(loc='upper left',fontsize=9,frameon=False)
    fig.suptitle('FLOWER SUPPORT · ACTUAL MESH SECTION',fontsize=19,weight='bold')
    fig.text(.5,.03,'Closed relief beneath petals · Slice uses shells and 15% infill · Front printed ornament up · Physical strength still needs testing',ha='center',fontsize=9)
    fig.subplots_adjust(left=.09,right=.98,bottom=.23,top=.82)
    fig.savefig(out/'Flower-Support-Section.png',facecolor=fig.get_facecolor());plt.close(fig)
    print('COMPACT COMPARISON COMPLETE',flush=True)


if __name__=='__main__':main()
