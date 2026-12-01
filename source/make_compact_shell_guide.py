# SPDX-License-Identifier: MIT
"""Exact compact packaging guide; independent ornament is drawn around it."""
import json
import numpy as np
from shapely.geometry import Point
from shapely.affinity import scale
from matplotlib.patches import Polygon as Patch
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from paths import ROOT
from build_catalog import rounded_rect

study=ROOT/'studies/compact-shell-acanthus'
study.mkdir(exist_ok=True)
outer=rounded_rect(-49.5,-38.5,49.5,38.5,3)
for x,y,a,b in [(-44,31.5,10,10),(44,-31.5,10,10),
                 (44,31.5,7.8,7.8),(-44,-31.5,7.8,7.8),
                 (0,39,13,6),(0,-38,13,5)]:
    outer=outer.union(scale(Point(x,y).buffer(1,quad_segs=64),a,b))
outer=outer.buffer(.12).buffer(-.12)
fig,ax=plt.subplots(figsize=(12.6,12.6),dpi=100)
fig.patch.set_facecolor('black');ax.set_facecolor('black')
ax.add_patch(Patch(np.array(outer.exterior.coords),facecolor='#dddddd',edgecolor='none'))
ax.add_patch(plt.Rectangle((-36.5,-28.5),73,57,facecolor='#151515',edgecolor='none'))
ax.add_patch(plt.Rectangle((-30,-22),60,44,facecolor='#4985af',edgecolor='none'))
ax.set_xlim(-63,63);ax.set_ylim(-63,63);ax.set_aspect('equal');ax.axis('off')
fig.subplots_adjust(0,0,1,1)
fig.savefig(study/'compact-layout.png',facecolor='black',dpi=100)
plt.close(fig)
record=dict(target_outer_mm=[108,88],opening_mm=[60,44],mat_width_mm=6.5,
            film_bounds_mm=[-47,-27,39,27],clip_positions_mm=[[-44,-31.5],[-44,31.5],[44,-31.5],[44,31.5]],
            magnet_centers_mm=[[0,33],[-27,-33],[27,-33]],outer_wkt=outer.wkt)
(study/'layout.json').write_text(json.dumps(record,indent=2)+'\n')
print(study/'compact-layout.png')
