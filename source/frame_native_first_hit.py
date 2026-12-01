#!/usr/bin/env python3
"""Whole actual-command TOP/tool locator against exact source triangles.
A finite nominal footprint diagnostic, not 3D extrusion or surface approval.
"""
from pathlib import Path
import argparse,hashlib,json,time,zipfile,sys
import numpy as np,shapely,trimesh as tm
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parent))
from critic_mesh_renderer import render
from render_utils import plt
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
def ref(p):p=Path(p).resolve();return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def checked(x):
 p=Path(x['path']);assert ref(p)['sha256']==x['sha256'];return p
k=json.loads(args.config.read_text());source=checked(k['source']);paths=checked(k['actual_paths']);auditpath=checked(k['parse_audit']);project=checked(k['project']);audit=json.loads(auditpath.read_text());assert ref(project)['sha256']==audit['project_sha256']
O=args.output;O.mkdir(exist_ok=False,parents=True);v=np.load(source);m=tm.Trimesh(v['vertices'],v['faces'],process=False);pitch=float(k['pixel_pitch_mm']);assert pitch>0;shift=np.array(k['native_to_source_xy_translation_mm']);assert shift.shape==(2,)
lo=np.floor((m.bounds[0,:2]-.5)/pitch)*pitch;hi=np.ceil((m.bounds[1,:2]+.5)/pitch)*pitch;size=np.rint((hi-lo)/pitch).astype(int);width,height=map(int,size)
fig,ax=plt.subplots();src=render(ax,[(m,np.array([.6,.6,.6]))],90,-90,limits=(lo,hi),width=width,return_buffers=True)['depth'];plt.close(fig);assert src.shape==(height,width)
with np.load(paths)as loaded:a={n:loaded[n]for n in loaded.files}
assert len(a['z'])and np.all(np.diff(a['z'])>=0)and np.all(a['volume']>0)and np.all(a['width']>0)
with zipfile.ZipFile(project)as z:colors=json.loads(z.read('Metadata/project_settings.config'))['filament_colour']
assert all(0<=int(t)<len(colors)for t in np.unique(a['tool']));zc=Image.new('F',(width,height),float('-inf'));tc=Image.new('I',(width,height),-1);zd=ImageDraw.Draw(zc);td=ImageDraw.Draw(tc);boundslo=np.array([np.inf,np.inf]);boundshi=-boundslo.copy();outside=0;segments_count=0;started=time.monotonic()
for start in range(0,len(a['z']),10000):
 segments=[];owners=[]
 for i in range(start,min(start+10000,len(a['z']))):
  points=a['points'][a['offset'][i]:a['offset'][i+1]]+shift
  for x,y in zip(points[:-1],points[1:]):segments.append([x,y]);owners.append(i)
 owners=np.array(owners,dtype=int);polys=shapely.buffer(shapely.linestrings(np.array(segments)),a['width'][owners]/2,quad_segs=12);bb=shapely.bounds(polys);boundslo=np.minimum(boundslo,bb[:,:2].min(0));boundshi=np.maximum(boundshi,bb[:,2:].max(0));outside+=int(((bb[:,0]<lo[0])|(bb[:,1]<lo[1])|(bb[:,2]>hi[0])|(bb[:,3]>hi[1])).sum())
 for i,poly in zip(owners,polys):
  assert poly.geom_type=='Polygon'and not poly.interiors;coords=[tuple(x)for x in (np.asarray(poly.exterior.coords)-lo)/pitch];zd.polygon(coords,fill=float(a['z'][i]));td.polygon(coords,fill=int(a['tool'][i]));segments_count+=1
 if start%200000==0:print('STREAMED',min(start+10000,len(a['z'])),'/',len(a['z']),flush=True)
native=np.asarray(zc).copy();tools=np.asarray(tc).copy();assert np.array_equal(np.isfinite(native),tools>=0);rgb=np.ones((height,width,3))*.93
for tool in np.unique(a['tool']):
 c=colors[int(tool)].lstrip('#');rgb[tools==tool]=np.array([int(c[j:j+2],16)for j in[0,2,4]])/255
common=np.isfinite(native)&np.isfinite(src);diff=np.where(common,native-src,np.nan);missing=np.isfinite(src)&~np.isfinite(native);extra=np.isfinite(native)&~np.isfinite(src);np.savez_compressed(O/'ALL-BUFFERS.npz',source_Z=src,actual_command_TOP=native,highest_TOP_tool=tools,actual_palette_rgb=rgb,TOP_minus_sourceZ=diff,source_occupied_native_void=missing,native_occupied_source_void=extra)
extent=[lo[0],hi[0],lo[1],hi[1]];fig,axs=plt.subplots(1,4,figsize=(22,7),dpi=130)
for ax,x,title in [(axs[0],src,'Actual source triangle first-hit Z'),(axs[1],native,'All actual positive command highest TOP')]:
 im=ax.imshow(np.ma.masked_invalid(np.where(np.isfinite(x),x,np.nan)),origin='lower',extent=extent,cmap='cividis',vmin=0,vmax=float(m.bounds[1,2]),interpolation='none');ax.set_title(title,fontsize=9)
axs[2].imshow(rgb,origin='lower',extent=extent,interpolation='none');axs[2].set_title('Actual highest-TOP filament palette\nNominal capsules; no closed-loop interior filling',fontsize=9)
im=axs[3].imshow(np.ma.masked_invalid(diff),origin='lower',extent=extent,cmap='coolwarm',vmin=-.16,vmax=.16,interpolation='none');axs[3].set_title('TOP minus sourceZ (display saturates ±.16 mm)\nFull extrema retained, not a tolerance',fontsize=9)
for ax in axs:ax.set_aspect('equal');ax.axis('off')
fig.colorbar(im,ax=axs[3],shrink=.6);fig.suptitle('WHOLE ACTUAL-COMMAND FIRST-HIT LOCATOR · source and nominal WIDTH/2 footprints\nNot a surface reconstruction, physical result, adhesion/bridge test or print approval.');fig.savefig(O/'WHOLE-SOURCE-NATIVE-MATERIAL-HEIGHT.png');plt.close(fig)
q=np.quantile(diff[common],[0,.01,.05,.5,.95,.99,1]).tolist();layers=[]
for z in np.unique(a['z']):
 ii=a['z']==z;hs=np.unique(a['height'][ii]);layers.append(dict(TOP_mm=float(z),HEIGHT_mm=hs.tolist(),MID_mm=(z-hs/2).tolist(),positive_commands=int(ii.sum()),tools=np.unique(a['tool'][ii]).tolist()))
r=dict(status='WHOLE_NATIVE_LOCATOR_FINISHED_NOT_MANUFACTURING_APPROVAL',config=ref(args.config),producer=ref(__file__),source=k['source'],actual_paths=k['actual_paths'],parse_audit=k['parse_audit'],project=k['project'],image=ref(O/'WHOLE-SOURCE-NATIVE-MATERIAL-HEIGHT.png'),buffers=ref(O/'ALL-BUFFERS.npz'),pixel_pitch_mm=pitch,source_display_bounds=[lo.tolist(),hi.tolist()],native_to_source_xy_translation_mm=shift.tolist(),all_positive_commands=len(a['z']),all_streamed_polyline_segments=segments_count,full_nominal_capsule_bounds=[boundslo.tolist(),boundshi.tolist()],segments_with_bounds_outside_display=outside,palette=colors,source_occupied_native_void_pixels=int(missing.sum()),native_occupied_source_void_pixels=int(extra.sum()),all_common_TOP_minus_sourceZ_quantiles_mm=q,all_actual_layers=layers,elapsed_seconds=time.monotonic()-started,limits=['Every actual positive command/segment retained; ascendingTOP and actualsameTOPcommandorder. No cutoff by area/role/length; later voids never erase older deposits.','Only per-segment WIDTH/2 round capsules drawn; no closed-path interior fill. 12 quadrant segments and finite pixel raster are approximations, not physical extrusion.','Source sampled triangle firsthit; native actual commandTOP differs from source sliceMID=TOP-HEIGHT/2. All physical TOP/HEIGHT/MID retained.','All raw coverage pixels/extrema retained; display saturation is not criterion. Need 3D/ordered/source-feature classification; no acceptance from image similarity.'],print_authorized=False)
(O/'REPORT.json').write_text(json.dumps(r,indent=2)+'\n');print(ref(O/'REPORT.json'),flush=True)
