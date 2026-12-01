"""Actual mesh evidence for unapproved volumetric Botanical experiments."""
import sys,json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from paths import ROOT
import build_catalog as b
from critic_mesh_renderer import render
from render_utils import plt
VERSION=sys.argv[1] if len(sys.argv)>1 else 'v1'
Q=ROOT/f'build/volumetric-botanical-{VERSION}-2026-11-22';OUT=Q/'review';OUT.mkdir(exist_ok=True)
rec=json.loads((Q/'candidate.json').read_text());project=Path(rec['project']);sha=hashlib.sha256(project.read_bytes()).hexdigest();assert sha==rec['project_sha256']
mat,art=[b.read_project_mesh(project,i) for i in (1,2)];oldpath=rec.get('previous_candidate',rec['source']);old=b.read_project_mesh(oldpath,2)
clay=np.array([.58]*3);gray=np.array([.72,.72,.70]);black=np.array([.18,.19,.20]);views={}
def bar(ax,lo,hi):
 x,y=lo+.05*(hi-lo);ax.plot([x,x+10],[y,y],color='#111',lw=2);ax.text(x+5,y+1,'10 mm',ha='center',fontsize=8)
def crop(ax,buf,bounds,title):
 x0,y0,x1,y1=bounds;lo=buf['lo'];hi=buf['hi'];ax.imshow(buf['rgb'],extent=(lo[0],hi[0],lo[1],hi[1]),origin='lower');ax.set_xlim(x0,x1);ax.set_ylim(y0,y1);ax.set_aspect('equal');ax.axis('off');ax.set_title(title);bar(ax,np.array([x0,y0]),np.array([x1,y1]))
buffers={}
for name,e,a,light,material in [('front_clay',90,-90,None,False),('front_material',90,-90,None,True),('oblique_left',28,-115,None,False),('oblique_right',28,-65,None,False),('bottom_oblique',15,-90,None,False),('raking_left',90,-90,[-.94,0,.342],False),('raking_right',90,-90,[.94,0,.342],False)]:
 fig,ax=plt.subplots(figsize=(8,7),dpi=160);buf=render(ax,[(mat,gray if material else clay),(art,black if material else clay)],e,a,width=1400,relief_shadows=False,return_buffers=True,light_direction=light);bar(ax,buf['lo'],buf['hi']);buffers[name]=buf
 ax.set_title('Botanical Garland · '+VERSION+' · '+name.replace('_',' '));fig.text(.5,.025,'Unapproved actual mesh · no depth exaggeration · screen scale varies',ha='center',fontsize=9);fig.tight_layout(rect=[0,.05,1,.96]);fig.savefig(OUT/(name+'.png'));plt.close(fig);views[name]={'camera':[e,a],'light':light,'path':str(OUT/(name+'.png'))};print('RENDER',name,flush=True)
for i in range(2):
 f=rec['features'][i];x0,y0,x1,y1=f['outline_mm'];bounds=[x0-5,y0-5,x1+5,y1+5];fig,axs=plt.subplots(2,2,figsize=(12,10),dpi=170)
 for ax,name in zip(axs.flat,['front_clay','raking_left','raking_right','oblique_right']):
  if name=='oblique_right':
   piece=tm.load(Q/f'flower-{i+1}-master.stl');buf=render(ax,[(piece,clay)],25,-65,width=1000,relief_shadows=False,return_buffers=True);bar(ax,buf['lo'],buf['hi']);ax.set_title('Isolated flower · true 25° oblique')
  else:crop(ax,buffers[name],bounds,name.replace('_',' '))
 fig.suptitle(f['name']+' · '+VERSION);fig.tight_layout();path=OUT/f'flower-{i+1}-details.png';fig.savefig(path);plt.close(fig);views[f'flower_{i+1}_details']={'path':str(path)}
 # Actual triangles in exact equal-scale sections, no height exaggeration.
 cx,cy=f['center_mm'];fig,axs=plt.subplots(1,2,figsize=(14,5),dpi=170)
 for ax,origin,normal,along in [(axs[0],[0,cy,0],[0,1,0],0),(axs[1],[cx,0,0],[1,0,0],1)]:
  for m,col,label in [(old,'#b77','previous'),(art,'#333','candidate'),(mat,'#aaa','mat')]:
   section=m.section(plane_origin=origin,plane_normal=normal)
   if section is not None:
    for line in section.discrete:ax.plot(line[:,along],line[:,2],color=col,lw=.6)
  ax.set_xlim(bounds[along],bounds[along+2]);ax.set_ylim(0,13);ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_xlabel('X (mm)' if along==0 else 'Y (mm)');ax.set_ylabel('Z (mm)');ax.set_title('Exact cut · prior red / candidate dark / mat gray')
 fig.suptitle(f['name']+' · actual sections');fig.tight_layout();path=OUT/f'flower-{i+1}-sections.png';fig.savefig(path);plt.close(fig);views[f'flower_{i+1}_sections']={'path':str(path)}
 fig,axs=plt.subplots(1,2,figsize=(13,6),dpi=170);piece=tm.load(Q/f'flower-{i+1}-master.stl')
 for ax,e,a in [(axs[0],-25,-65),(axs[1],18,115)]:
  buf=render(ax,[(piece,clay)],e,a,width=1100,relief_shadows=False,return_buffers=True);bar(ax,buf['lo'],buf['hi']);ax.set_title(f'Isolated underside/root · elevation {e}° / azimuth {a}°')
 fig.suptitle(f['name']+' · actual root/return evidence');fig.tight_layout();path=OUT/f'flower-{i+1}-underside.png';fig.savefig(path);plt.close(fig);views[f'flower_{i+1}_underside']={'path':str(path)}
if VERSION in ['v3','v4']:
 contract=json.loads((ROOT/'quality/sculptural-target-botanical-2026-11-22/candidate-v2/junction-contract.json').read_text());center=np.array(contract['flower_center_mm']);direction=np.array(contract['nominal_world_direction_xy']);cross=np.array([-direction[1],direction[0]])
 fig,axs=plt.subplots(1,4,figsize=(18,5),dpi=170)
 for ax,radius in zip(axs[:3],[3,5,7]):
  point=center+direction*radius;normal=np.r_[direction,0]
  for mesh,col in [(art,'#222'),(mat,'#aaa')]:
   sec=mesh.section(plane_origin=np.r_[point,0],plane_normal=normal)
   if sec is not None:
    for line in sec.discrete:ax.plot((line[:,:2]-point)@cross,line[:,2],color=col,lw=.65)
  ax.set_xlim(-3.8,3.8);ax.set_ylim(0,11);ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(f'Transverse gathering · r={radius} mm');ax.set_xlabel('Transverse offset (mm)')
 ax=axs[3]
 for mesh,col in [(art,'#222'),(mat,'#aaa')]:
  sec=mesh.section(plane_origin=np.r_[center,0],plane_normal=np.r_[cross,0])
  if sec is not None:
   for line in sec.discrete:ax.plot((line[:,:2]-center)@direction,line[:,2],color=col,lw=.65)
 ax.set_xlim(-3,12);ax.set_ylim(0,11);ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title('Longitudinal gathering / distal lip');ax.set_xlabel('Distance from flower centre (mm)')
 fig.suptitle('P01/P02 junction · exact equal-scale sections · native triangles');fig.tight_layout();path=OUT/'p01-p02-junction-sections.png';fig.savefig(path);plt.close(fig);views['p01_p02_junction_sections']={'path':str(path)}
# Mat, full rim and all perimeter edges remain visible for whole-object review.
fig,axs=plt.subplots(2,4,figsize=(20,10),dpi=140)
for ax,a in zip(axs.flat,range(-180,180,45)):
 buf=render(ax,[(mat,clay),(art,clay)],20,a,width=800,relief_shadows=False,return_buffers=True);bar(ax,buf['lo'],buf['hi']);ax.set_title(f'20° / azimuth {a}°')
fig.suptitle('Botanical Garland · '+VERSION+' · all edges');fig.tight_layout();path=OUT/'all_edges.png';fig.savefig(path);plt.close(fig);views['all_edges']={'path':str(path)}
fig,axs=plt.subplots(1,2,figsize=(14,7),dpi=160)
for ax,m,label in [(axs[0],old,Path(oldpath).stem),(axs[1],art,VERSION+' volumetric experiment')]:
 buf=render(ax,[(mat,clay),(m,clay)],90,-90,limits=([-61,-51],[61,52]),width=1400,relief_shadows=False,return_buffers=True);bar(ax,buf['lo'],buf['hi']);ax.set_title(label)
fig.tight_layout();path=OUT/'comparison.png';fig.savefig(path);plt.close(fig);views['comparison']={'path':str(path)}
for item in views.values():item['sha256']=hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()
(OUT/'manifest.json').write_text(json.dumps({'project_sha256':sha,'comparison_source':oldpath,'comparison_source_sha256':hashlib.sha256(Path(oldpath).read_bytes()).hexdigest(),'status':'Unapproved experimental actual-mesh evidence','views':views},indent=2)+'\n')
assert hashlib.sha256(project.read_bytes()).hexdigest()==sha
print('REVIEW RENDERS COMPLETE',OUT,flush=True)
