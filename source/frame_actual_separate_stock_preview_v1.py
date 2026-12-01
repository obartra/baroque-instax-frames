"""Actual immutable source + standalone stock preview; no sourceunion or repair.
All source and stock faces supplied separately to exercised boundedrenderer.
"""
from pathlib import Path
import sys,json,hashlib,time,resource
import numpy as np,trimesh as tm
ROOT=Path('/Users/os/repos/baroque-instax-frames');sys.path.insert(0,str(ROOT/'source'))
from critic_mesh_renderer_bounded_v2 import render
from render_utils import plt,camera
Cpath=Path(sys.argv[1]);C=json.loads(Cpath.read_text());O=Path(C['output']);O.mkdir(exist_ok=False);T0=time.monotonic()
def B(p):p=Path(p);return dict(path=str(p.resolve()),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
for b in C['bindings']:assert B(b['path'])=={k:b[k]for k in ['path','sha256']}
with np.load(C['source']['path'],allow_pickle=False)as a:sv=a['vertices'];sf=a['faces'];source=tm.Trimesh(vertices=sv,faces=sf,process=False)
with np.load(C['stock']['path'],allow_pickle=False)as a:mv=a['vertices'];mf=a['faces'];stock=tm.Trimesh(vertices=mv,faces=mf,process=False)
elev=C['elev'];azim=C['azim'];T=camera(elev,azim)[3]
if C['view_scope']=='whole':
 v=sv@T;lo=v[:,:2].min(axis=0)-[4,9];hi=v[:,:2].max(axis=0)+[4,4]
else:
 bounds=np.asarray(C['context_box_mm']);corners=np.array([[x,y,z]for x in bounds[:,0]for y in bounds[:,1]for z in bounds[:,2]]);v=corners@T;lo=v[:,:2].min(axis=0)-[2,4];hi=v[:,:2].max(axis=0)+[2,2]
limits=[lo.tolist(),hi.tolist()];gray=np.array([.66,.66,.66]);black=np.array([.1,.1,.1]);amber=np.array([.84,.37,.10]);fig,ax=plt.subplots(figsize=(8,7.6),dpi=160)
def finish(name):
 ax.set_aspect('equal');ax.axis('off');fig.tight_layout(pad=.1);fig.canvas.draw();fig.savefig(O/name)
d=render(ax,[(source,gray),(stock,amber)],elev,azim,limits=limits,width=1000,return_buffers=True);finish('ACTUAL-SEPARATE-SOURCE-AND-STOCK-DIAGNOSTIC.png');ax.clear();g=render(ax,[(source,gray),(stock,gray)],elev,azim,limits=limits,width=1000,return_buffers=True);finish('ACTUAL-SEPARATE-SOURCE-AND-STOCK-NEUTRAL.png');ax.clear();b=render(ax,[(source,black),(stock,black)],elev,azim,limits=limits,width=1000,return_buffers=True);assert np.array_equal(d['depth'],g['depth'])and np.array_equal(g['depth'],b['depth']);h,w=g['depth'].shape;px=g['lo'][0]+(np.arange(w)+.5)*(g['hi'][0]-g['lo'][0])/w;py=g['lo'][1]+(np.arange(h)+.5)*(g['hi'][1]-g['lo'][1])/h
with np.errstate(invalid='ignore'):worldz=px[None,:]*T[2,0]+py[:,None]*T[2,1]+g['depth']*T[2,2]
allowance=64*np.finfo(float).eps*max(1.,float(np.abs(sv).max()),float(np.abs(mv).max()));mask=np.isfinite(g['depth'])&(worldz>.36+allowance);rgb=g['rgb'].copy();rgb[mask]=b['rgb'][mask];ax.clear();ax.imshow(rgb,extent=(g['lo'][0],g['hi'][0],g['lo'][1],g['hi'][1]),origin='lower',interpolation='none');finish('ACTUAL-SEPARATE-SOURCE-AND-STOCK-INTENDED.png');ax.clear();alone=render(ax,[(stock,amber)],elev,azim,limits=limits,width=1000,return_buffers=True);finish('ACTUAL-STOCK-ALONE.png');ax.clear()
source_baseline=C.get('same_camera_existing_source_images')
if not source_baseline:
 baseline=render(ax,[(source,gray)],elev,azim,limits=limits,width=1000,return_buffers=True);finish('ACTUAL-UNCHANGED-SOURCE-ALONE.png');source_baseline=dict(neutral=B(O/'ACTUAL-UNCHANGED-SOURCE-ALONE.png'))
np.savez_compressed(O/'ALL-ACTUAL-PREVIEW-BUFFERS.npz',camera=T,lo=g['lo'],hi=g['hi'],depth=g['depth'],world_z=worldz,diagnostic_rgb=d['rgb'],neutral_rgb=g['rgb'],intended_rgb=rgb,stock_alone_depth=alone['depth'],stock_alone_rgb=alone['rgb']);plt.close(fig);images={p.name:B(p)for p in O.glob('*.png')};R=dict(status='ACTUAL_SEPARATE_SOURCE_PLUS_STOCK_PREVIEW_ONLY_UNREVIEWED',contract=B(Cpath),source=C['source'],stock=C['stock'],source_all_faces=len(sf),source_all_vertices=len(sv),stock_all_faces=len(mf),stock_all_vertices=len(mv),source_bounds=[sv.min(axis=0).tolist(),sv.max(axis=0).tolist()],stock_bounds=[mv.min(axis=0).tolist(),mv.max(axis=0).tolist()],elev=elev,azim=azim,view_scope=C['view_scope'],limits=limits,camera=T.tolist(),source_baseline=source_baseline,images=images,buffers=B(O/'ALL-ACTUAL-PREVIEW-BUFFERS.npz'),stock_visible_diagnostic_pixels=int(np.any(d['rgb']!=g['rgb'],axis=2).sum()),all_source_and_stock_faces_supplied=True,source_mesh_union=0,source_faces_removed=0,stock_faces_removed=0,material_rule='Source+stock renderedasseparateimmutable actualmeshes; amberdiagnosticstock, neutralallgray, andactualsingleGraythrough.36/Blackabove.36 bypixelworldZ withfloatroundoffonly. No sourceunion/deformation, reliefexaggeration orgeometryfiltering. Usualphysicalbackfaceculling/depthocclusion unchanged.',claims='Actualmeshappearance diagnostic only. Not sourceinternalbearing/nativeprintability/railPASS. Sourcegeometryremainscomplete; stockmayburylowerforms andmustbeinspected. Allsmall/disconnectedstockcomponents included.',seconds=time.monotonic()-T0,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss);p=O/'REPORT.json';p.write_text(json.dumps(R,indent=2)+'\n');print(json.dumps(dict(report=B(p),images=images,seconds=R['seconds'],stock_visible_pixels=R['stock_visible_diagnostic_pixels'])))
