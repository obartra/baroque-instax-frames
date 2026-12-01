# SPDX-License-Identifier: MIT
"""Render all eight finished mesh assemblies at one physical scale."""
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from paths import P
import render_floral_rococo as r


def main():
    fig, axes = plt.subplots(2,4,figsize=(23,13),dpi=160)
    fig.patch.set_facecolor('#ebe7df')
    records = []
    for ax,d in zip(axes.flat,r.DS):
        report,front,pic,rear,assembly,gilt = r.load(d)
        front[0] = (front[0][0],np.array([.69,.69,.69]))
        assembly = r.shifted(front,3.6)+pic+rear
        r.render(ax,assembly,90,-90,limits=((-65,-65),(65,65)),width=1050)
        w,h,z = report['front_dimensions_mm']
        ax.set_title(d['name'].replace('Rocaille ','')+f'\n{w:.1f} × {h:.1f} mm · {report["image_area_visible_percent"]:.1f}% image visible',fontsize=13,weight='bold')
        records.append(dict(id=d['id'],dimensions_mm=[w,h,z]))
    fig.suptitle('EIGHT FLORAL ROCAILLE INSTAX FRAMES',fontsize=23,weight='bold',y=.98)
    fig.text(.5,.025,'Actual printable meshes at common physical scale · Black ornament / gray mat\nFull uncut film hidden · Mat6.5mm even offset · Four PLA snaps · Three6×3mm magnets',ha='center',fontsize=12)
    fig.subplots_adjust(left=.015,right=.985,bottom=.075,top=.91,hspace=.12,wspace=.02)
    out=P/'renders';out.mkdir(exist_ok=True)
    fig.savefig(out/'Eight-Rocaille-Frames-Actual-Meshes.png',facecolor=fig.get_facecolor())
    plt.close(fig)
    (out/'catalog-render-dimensions.json').write_text(json.dumps(records,indent=2)+'\n')


if __name__=='__main__':
    main()
