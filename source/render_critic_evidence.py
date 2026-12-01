"""Unexaggerated exact-native evidence for independent review; no geometry edits."""
import json,sys,hashlib
from pathlib import Path
import numpy as np,shapely
from paths import ROOT
import build_catalog as b
from critic_mesh_renderer import render
from render_utils import plt
from build_floral_rococo import drawing,choose_geometry,aperture_for
BUILD=ROOT/'build/continuous-rim-2026-11-22'
OUT=ROOT/'quality/critic-evidence-2026-11-22';OUT.mkdir(parents=True,exist_ok=True)
CAT=json.loads((ROOT/'catalog/current.json').read_text())['frames']
DS=json.loads((ROOT/'source/designs-current.json').read_text())
CLAY=np.array([.58,.58,.58]);MAT=np.array([.72,.72,.70]);BLACK=np.array([.18,.19,.20])

def scale_bar(ax,lo,hi):
 x=lo[0]+.05*(hi[0]-lo[0]);y=lo[1]+.05*(hi[1]-lo[1])
 ax.plot([x,x+10],[y,y],color='#111',lw=2)
 ax.text(x+5,y+.02*(hi[1]-lo[1]),'10 mm',ha='center',va='bottom',fontsize=8,color='#111')

def zoom(ax,buf,center,width=28,height=24):
 # Keep world-space extents. A screen pixel is never represented as 1:1 mm.
 lo=np.maximum(np.asarray(center)-[width/2,height/2],buf['lo']);hi=np.minimum(np.asarray(center)+[width/2,height/2],buf['hi'])
 ax.imshow(buf['rgb'],extent=(*np.array([buf['lo'][0],buf['hi'][0]]),*np.array([buf['lo'][1],buf['hi'][1]])),origin='lower',interpolation='none')
 ax.set_xlim(lo[0],hi[0]);ax.set_ylim(lo[1],hi[1]);ax.set_aspect('equal');ax.axis('off');scale_bar(ax,lo,hi)

def section_plot(ax,meshes,origin,normal,along,title):
 for mesh,color in meshes:
  section=mesh.section(plane_origin=origin,plane_normal=normal)
  if section is None:continue
  for line in section.discrete:
   ax.plot(line[:,along],line[:,2],lw=.55,color=color)
 ax.set_aspect('equal');ax.set_title(title,fontsize=10);ax.set_xlabel('X (mm)' if along==0 else 'Y (mm)');ax.set_ylabel('Z (mm)');ax.grid(alpha=.2);ax.set_ylim(-.4,13)

for f,d in zip(CAT,DS):
 if len(sys.argv)>1 and f['slug'] not in sys.argv[1:]:continue
 q=BUILD/f['slug'];out=OUT/f['slug'];out.mkdir(exist_ok=True)
 r=json.loads((q/'checks.json').read_text());p=Path(r['project']);sha=hashlib.sha256(p.read_bytes()).hexdigest();assert sha==r['project_sha256']
 mat,art=[b.read_project_mesh(p,i) for i in (1,2)];clay=[(mat,CLAY),(art,CLAY)];material=[(mat,MAT),(art,BLACK)];records={};buffers={}
 views=[('front_clay',90,-90,None),('oblique_left',28,-115,None),('oblique_right',28,-65,None),('bottom_oblique',15,-90,None),('raking_left',90,-90,[-.94,0,.342]),('raking_right',90,-90,[.94,0,.342])]
 for name,e,a,light in views:
  fig,ax=plt.subplots(figsize=(7,7),dpi=150);buf=render(ax,clay,e,a,width=1100,relief_shadows=False,light_direction=light,return_buffers=True);buffers[name]=buf
  scale_bar(ax,buf['lo'],buf['hi']);ax.set_title(f['name']+' · '+name.replace('_',' '),fontsize=13);fig.text(.5,.035,f"Exact native triangles · {np.ptp(art.bounds,axis=0)[0]:.1f} × {np.ptp(art.bounds,axis=0)[1]:.1f} mm overall · display scale varies",ha='center',fontsize=8);fig.tight_layout(rect=[0,.05,1,.96]);fig.savefig(out/(name+'.png'));plt.close(fig);records[name]={'path':str(out/(name+'.png')),'camera_elevation':e,'camera_azimuth':a,'light_world':light,'mesh_sha256':sha,'lighting_note':'Directional Lambertian + ambient; terrain-shadow approximation disabled'}
 # A front crop and a low-angle whole view expose both edges without hiding
 # them under a presentation material or digitally exaggerating relief.
 bottom_lo=float(art.bounds[0,1]-1);bottom_hi=float(-d['opening'][1]/2+3)
 fig,axs=plt.subplots(1,2,figsize=(13,4.5),dpi=150);zoom(axs[0],buffers['front_clay'],[0,(bottom_lo+bottom_hi)/2],width=float(np.ptp(art.bounds,axis=0)[0]+2),height=bottom_hi-bottom_lo);axs[0].set_title('Inner and outer bottom edge · full outer extent');bb=buffers['bottom_oblique'];zoom(axs[1],bb,(bb['lo']+bb['hi'])/2,*(bb['hi']-bb['lo']));axs[1].set_title('Bottom low view · 15°');fig.suptitle(f['name']+' · unexaggerated bottom evidence');fig.tight_layout();fig.savefig(out/'bottom_edges.png');plt.close(fig);records['bottom_edges']={'path':str(out/'bottom_edges.png'),'mesh_sha256':sha,'front_y_limits_mm':[bottom_lo,bottom_hi]}
 # Feature regions are located from the existing full protected outline, not
 # a silhouette fabricated from lighting. Sections are exact plane/mesh cuts.
 # The old protected masks are mat-overlap masks, not full flowers. Use the
 # source's named full-motif regions, expanded to include roots and neighbours.
 rgb,gold,solid,pix,cx,cy,f0=drawing(d);factor=choose_geometry(d,pix,f0,aperture_for(d))[5]*r['natural_carving_scale'];H,W=rgb.shape[:2]
 regions=[];names=[]
 for feature in d.get('refine_regions',[]):
  xx,yy,rx,ry=feature['ellipse'];x=(xx*W-cx)*factor;y=(cy-yy*H)*factor;dx=rx*W*factor*1.35+2;dy=ry*H*factor*1.35+2
  regions.append(shapely.box(x-dx,y-dy,x+dx,y+dy));names.append(feature['feature'])
 if f['slug']=='portrait-oval':
  regions=[shapely.box(-51,-13,-21,23),shapely.box(20,-24,54,19),shapely.box(-22,35,22,59),shapely.box(-25,-57,25,-32)];names=['left principal bloom and root','right principal bloom and root','upper shell and attachment','lower scroll and attachment']
 if not regions:
  bounds=art.bounds;regions=[shapely.box(bounds[0,0],bounds[1,1]-24,bounds[0,0]+28,bounds[1,1])];names=['upper-left motif (fallback)']
 centers=[np.array(x.centroid.coords[0]) for x in regions]
 fig,axs=plt.subplots(len(centers),2,figsize=(13,5*len(centers)),dpi=150,squeeze=False)
 sections=[]
 for i,(region,center) in enumerate(zip(regions,centers)):
  x,y=center;section_plot(axs[i,0],[(art,'#444444'),(mat,'#999999')],[0,y,0],[0,1,0],0,f'{names[i]} · cut Y={y:.2f}')
  section_plot(axs[i,1],[(art,'#444444'),(mat,'#999999')],[x,0,0],[1,0,0],1,f'{names[i]} · cut X={x:.2f}')
  for ax,coord in [(axs[i,0],0),(axs[i,1],1)]:ax.set_xlim(region.bounds[coord]-4,region.bounds[coord+2]+4)
  sections.extend([{'plane_origin':[0,float(y),0],'plane_normal':[0,1,0]},{'plane_origin':[float(x),0,0],'plane_normal':[1,0,0]}])
 fig.suptitle(f['name']+' · exact sculpture/mat cross-sections; equal XY/Z scale',fontsize=14);fig.tight_layout(rect=[0,0,1,.96]);fig.savefig(out/'critical_sections.png');plt.close(fig);records['critical_sections']={'path':str(out/'critical_sections.png'),'mesh_sha256':sha,'planes':sections}
 # Both raking directions show precisely the same front and geometry.
 fig,axs=plt.subplots(2,len(centers),figsize=(7*len(centers),10),dpi=150,squeeze=False)
 for j,(region,center) in enumerate(zip(regions,centers)):
  ww=region.bounds[2]-region.bounds[0]+6;hh=region.bounds[3]-region.bounds[1]+6
  for i,name in enumerate(['raking_left','raking_right']):zoom(axs[i,j],buffers[name],center,width=ww,height=hh);axs[i,j].set_title(f'{names[j]} · {name.replace("_"," ")}')
 fig.suptitle(f['name']+' · same full ornament under opposite raking directions');fig.tight_layout();fig.savefig(out/'principal_details.png');plt.close(fig);records['principal_details']={'path':str(out/'principal_details.png'),'mesh_sha256':sha,'region_bounds_mm':[list(x.bounds) for x in regions]}
 # Shell/root and bottom junction sections are additional full-architecture
 # cuts. Empty portions in these plots are genuinely empty mesh space.
 top=float(art.bounds[1,1]);bottom=float(art.bounds[0,1]);fig,axs=plt.subplots(1,3,figsize=(15,5),dpi=150)
 section_plot(axs[0],[(art,'#444'),(mat,'#999')],[0,0,0],[1,0,0],1,'Centreline · shell lip/root and bottom junction');axs[0].set_xlim(bottom-1,top+1)
 for ax,y,label in [(axs[1],top-9,'Upper ornament'),(axs[2],bottom+9,'Bottom ornament/rail')]:section_plot(ax,[(art,'#444'),(mat,'#999')],[0,y,0],[0,1,0],0,f'{label} · Y={y:.2f}')
 fig.suptitle(f['name']+' · exact architecture cuts, equal scale');fig.tight_layout();fig.savefig(out/'architecture_sections.png');plt.close(fig);records['architecture_sections']={'path':str(out/'architecture_sections.png'),'mesh_sha256':sha}
 # Every perimeter edge receives a separate low oblique; no hidden back edge
 # is declared inspected from the two presentation obliques.
 fig,axs=plt.subplots(2,4,figsize=(20,10),dpi=130)
 edge_cameras=[]
 for ax,a in zip(axs.flat,range(-180,180,45)):
  buf=render(ax,clay,20,a,width=750,relief_shadows=False,return_buffers=True);scale_bar(ax,buf['lo'],buf['hi']);ax.set_title(f'20° elevation / {a}° azimuth');edge_cameras.append([20,a])
 fig.suptitle(f['name']+' · all-edge coverage · actual neutral mesh');fig.tight_layout();fig.savefig(out/'all_edges.png');plt.close(fig);records['all_edges']={'path':str(out/'all_edges.png'),'mesh_sha256':sha,'cameras_elevation_azimuth':edge_cameras}
 assert sha==hashlib.sha256(p.read_bytes()).hexdigest()
 for name,rec in records.items():rec['sha256']=hashlib.sha256(Path(rec['path']).read_bytes()).hexdigest()
 (out/'manifest.json').write_text(json.dumps({'project':str(p),'project_sha256':sha,'status':'Evidence only, no geometry or quality approval','views':records},indent=2)+'\n');print('CRITIC EVIDENCE',f['slug'],flush=True)
