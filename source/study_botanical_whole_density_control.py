"""Whole-source density diagnostic. OPEN, unapproved, not printable geometry.

This deliberately retains a declared scalar field, including its limitations,
to expose carving omitted by the prior modular rebuild. No claim of recovered
depth, hidden anatomy or a newly approved master follows from this comparison.
"""
import json,hashlib
from pathlib import Path
import numpy as np, trimesh as tm, shapely, triangle
from scipy import ndimage as ndi
from scipy.interpolate import RegularGridInterpolator
from skimage.measure import find_contours
from PIL import Image
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt

OUT=ROOT/'build/botanical-whole-density-control-v1-2026-11-23';OUT.mkdir(exist_ok=True)
source=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png'
rgb=np.asarray(Image.open(source).convert('RGB'),float);r,g,b=rgb.transpose(2,0,1)
mask=(abs(r-g)<36)&(abs(r-b)<36)&(r>28)
labels,n=ndi.label(mask);counts=np.bincount(labels.ravel());counts[0]=0;main=labels==counts.argmax()
solid=ndi.binary_fill_holes(main);holes=solid&~main;hl,hn=ndi.label(holes);hc=np.bincount(hl.ravel());hc[0]=0;hole=hl==hc.argmax()
def contour(a):
 loops=find_contours(a,.5);q=max(loops,key=len);return q[:,::-1]
outer=contour(solid);inner=contour(hole)
poly=shapely.Polygon(outer,[inner]);assert poly.is_valid
# Whole ring retains the complete source aperture boundary, including flower
# overflow. Small shadow recesses are not silently declared through-holes.
boundaries=[];segments=[];offset=0
for loop in [outer,inner]:
 if np.allclose(loop[0],loop[-1]):loop=loop[:-1]
 boundaries.append(loop);segments.extend(np.c_[np.arange(len(loop))+offset,np.roll(np.arange(len(loop)),-1)+offset]);offset+=len(loop)
xx,yy=np.meshgrid(np.arange(0,rgb.shape[1],2),np.arange(0,rgb.shape[0],2));inside=shapely.contains_xy(poly,xx,yy)
points=np.vstack(boundaries+[np.c_[xx[inside],yy[inside]]]);holepoint=shapely.Polygon(inner).representative_point()
t=triangle.triangulate({'vertices':points,'segments':np.asarray(segments),'holes':[[holepoint.x,holepoint.y]]},'pQ');px=t['vertices'];ff=t['triangles'][:,::-1]
f=.0944206008583691;p=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy';h=np.load(p)
z=RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),h)(px[:,::-1])
v=np.c_[(px[:,0]-627)*f,(628-px[:,1])*f,z]
np.savez_compressed(OUT/'whole-open-exact.npz',vertices=v,faces=ff);mesh=tm.Trimesh(v,ff,process=False);mesh.export(OUT/'whole-open.ply')
(OUT/'source-domain.wkt').write_text(poly.wkt)
# Only the front is displayed. Reverse copies let OPEN underside diagnostics
# display the same face; no reverse geometry is claimed.
display=tm.Trimesh(v,np.vstack([ff,ff[:,::-1]]),process=False)
mat=tm.load(ROOT/'build/botanical-recarved-whole-study-v2-2026-11-23/gray-mat-reserve-only.stl',process=False)
for name,e,a,light,material in [('front-clay',90,-90,None,False),('front-material',90,-90,None,True),('left-oblique',25,-120,None,False),('right-oblique',25,-60,None,False),('bottom-low',8,-90,None,False),('opposite-rake',90,-90,[.94,0,.342],False)]:
 fig,ax=plt.subplots(figsize=(10,10),dpi=160);items=[(display,np.array([.13]*3) if material else np.array([.60]*3)),(mat,np.array([.60]*3) if material else np.array([.72]*3))]
 render(ax,items,e,a,width=1400,light_direction=light);ax.set_title('Whole source-field diagnostic · OPEN / UNAPPROVED');fig.tight_layout();fig.savefig(OUT/(name+'.png'));plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'OPEN WHOLE DENSITY DIAGNOSTIC, not approved carving or printable mesh','inputs':[{'path':str(q.relative_to(ROOT)),'sha256':hashlib.sha256(q.read_bytes()).hexdigest()} for q in [source,p]],'domain':'Exact half-pixel contours of largest connected neutral foreground outer silhouette minus main aperture. All source overflow on that aperture retained. Source profile retained, no duplicate CAD rim. Small dark shadow recesses kept as surface, not assumed through-holes. No new material outside source outline. Segmentation itself remains an inference requiring source/whole review.','foreground_components':int(n),'foreground_pixels_not_in_main':int(mask.sum()-main.sum()),'other_foreground_component_sizes_descending':sorted([int(c) for i,c in enumerate(counts) if i!=counts.argmax() and c],reverse=True)[:30],'depth':'Declared uncalibrated integrated source field without crop/blend/socket roofs or perspective depth exaggeration. Not source-proven anatomy. Existing scalar values sampled every2px plus exact contours.','mat':'Existing independent gray mat reserve for whole installation comparison only; joins/fit/unions not evaluated.','printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
