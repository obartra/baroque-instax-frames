"""Actual full-front two-height material preview, extracted from exercised renderer.
No slicing, geometry edits or review verdicts. Config supplies exact body/camera.
"""
from pathlib import Path
import sys,json,hashlib,time
import numpy as np,trimesh as tm
ROOT=Path('/Users/os/repos/baroque-instax-frames');sys.path.insert(0,str(ROOT/'source'))
from critic_mesh_renderer_bounded_v2 import render
from render_utils import plt,camera
C=json.loads(Path(sys.argv[1]).read_text());O=Path(C['out']);O.mkdir();start=time.monotonic()
def bind(p):
 p=Path(p);return {'path':str(p.resolve()),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
for q in C['bindings']:assert bind(q['path'])=={k:q[k]for k in ['path','sha256']}
a=np.load(C['body']['path'],allow_pickle=False);v=np.asarray(a['vertices']);f=np.asarray(a['faces']);M=tm.Trimesh(vertices=v,faces=f,process=False)
T=camera(C['elev'],C['azim'])[3];whole=v@T;wholelo=whole[:,:2].min(0);wholehi=whole[:,:2].max(0);lo=wholelo-np.array([4.,9.]);hi=wholehi+np.array([4.,4.]);limits=[lo.tolist(),hi.tolist()]
if 'render_limits_mm' in C:
 lo,hi=np.asarray(C['render_limits_mm'],float);assert lo.shape==(2,)and hi.shape==(2,)and np.all(np.isfinite([lo,hi]))and np.all(hi>lo);limits=[lo.tolist(),hi.tolist()]
fig,ax=plt.subplots(figsize=(8,7.6),dpi=160)
g=render(ax,[(M,np.array([.66,.66,.66]))],C['elev'],C['azim'],limits=limits,width=1000,return_buffers=True)
def scalebar():
 length=float(C.get('scale_bar_mm',20));tick=float(C.get('scale_bar_tick_mm',.4));gap=float(C.get('scale_bar_label_gap_mm',1));x,y=lo+np.asarray(C.get('scale_bar_offset_mm',[4,3]));ax.plot([x,x+length],[y,y],color='#302c27',linewidth=2);ax.plot([x,x],[y-tick,y+tick],color='#302c27',linewidth=1);ax.plot([x+length,x+length],[y-tick,y+tick],color='#302c27',linewidth=1);ax.text(x+length/2,y+gap,str(length)+' mm',ha='center',va='bottom',fontsize=8)
scalebar();fig.tight_layout(pad=.1);fig.canvas.draw();registration={'axes_transform_matrix':ax.transData.get_affine().get_matrix().tolist(),'canvas_pixels':list(fig.canvas.get_width_height())};fig.savefig(O/'ACTUAL-NEUTRAL-VIEW.png')
ax.clear();b=render(ax,[(M,np.array([.10,.10,.10]))],C['elev'],C['azim'],limits=limits,width=1000,return_buffers=True)
assert np.array_equal(g['depth'],b['depth']);T=g['camera'];assert np.max(np.abs(T.T@T-np.eye(3)))<1e-12
h,w=g['depth'].shape;px=g['lo'][0]+(np.arange(w)+.5)*(g['hi'][0]-g['lo'][0])/w;py=g['lo'][1]+(np.arange(h)+.5)*(g['hi'][1]-g['lo'][1])/h
with np.errstate(invalid='ignore'):worldz=px[None,:]*T[2,0]+py[:,None]*T[2,1]+g['depth']*T[2,2]
numeric_allowance=64*np.finfo(np.float64).eps*max(1.,float(np.abs(v).max()));gray_upper=.36+numeric_allowance
finite=np.isfinite(g['depth']);black=finite&(worldz>gray_upper);rgb=g['rgb'].copy();rgb[black]=b['rgb'][black]
ax.clear();ax.imshow(rgb,extent=(g['lo'][0],g['hi'][0],g['lo'][1],g['hi'][1]),origin='lower',interpolation='none');ax.set_aspect('equal');ax.axis('off');scalebar();fig.tight_layout(pad=.1);fig.canvas.draw();intended_registration={'axes_transform_matrix':ax.transData.get_affine().get_matrix().tolist(),'canvas_pixels':list(fig.canvas.get_width_height())};fig.savefig(O/'ACTUAL-INTENDED-VIEW.png')
np.savez_compressed(O/'ACTUAL-VIEW-BUFFERS.npz',depth=g['depth'],world_z=worldz,camera=T,lo=g['lo'],hi=g['hi'],black_material_mask=black,neutral_rgb=g['rgb'],black_pass_rgb=b['rgb'],intended_rgb=rgb)
plt.close(fig)
report={'status':'ACTUAL_COMPOSITION_PREVIEW_ONLY_UNREVIEWED','body':C['body'],'source_all_faces':len(f),'source_vertices':len(v),'body_bounds_mm':[v.min(0).tolist(),v.max(0).tolist()],'camera':T.tolist(),'elev':C['elev'],'azim':C['azim'],'orthographic':True,'whole_all_vertex_projected_bounds_mm':[wholelo.tolist(),wholehi.tolist()],'render_limits_mm':limits,'neutral_registration':registration,'intended_registration':intended_registration,'raster_size_pixels':[w,h],'scale_bar_mm':C.get('scale_bar_mm',20),'scale_bar_outside_body_envelope':'render_limits_mm'not in C,'local_viewport_crop_only_all_source_faces_supplied':'render_limits_mm'in C,'local_world_ROI_mm':C.get('local_world_ROI_mm'),'gray_top_mm':.36,'gray_top_numeric_upper':gray_upper,'numeric_roundoff_allowance_mm':numeric_allowance,'material_rule':'All actual mesh faces supplied in two identical-depth bounded render passes. Pixel world Z reconstructed from pixel-centre XY and depth by inverse orthographic camera; Gray through .36, Black above. Float64 roundoff allowance only. No material partition caps, geometry filtering, retouch, relief exaggeration, or Portrait ellipse guide.','images':{n:bind(O/n)for n in ['ACTUAL-NEUTRAL-VIEW.png','ACTUAL-INTENDED-VIEW.png']},'buffers':bind(O/'ACTUAL-VIEW-BUFFERS.npz'),'producer':bind(__file__),'renderer':C['renderer'],'template':C['template'],'elapsed_seconds':time.monotonic()-start,'limits_of_claim':['Render producer exits without inspecting or approving its own images. Independent whole and low review pending.','Current body changes need actual whole and low review; this producer assigns no anatomical ownership or approval.','Exact room, sockets and matching-back checks remain separate; this front-only view does not establish whole-pair manufacture.','These exact current-body images grant no native, physical, print, publication or index approval.']}
(O/'REPORT.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'report':bind(O/'REPORT.json'),'images':report['images'],'buffers':report['buffers'],'seconds':report['elapsed_seconds']}),flush=True)
