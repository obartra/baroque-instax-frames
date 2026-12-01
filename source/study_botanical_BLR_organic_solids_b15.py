"""AUTHOR alternative whole bud anatomy: round complete carved solids.
No source-height primary mound, planar wrap sheets, new core or silhouette clip.
All body ownership, sections, hidden anatomy and depth remain artist hypotheses.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from skimage.measure import marching_cubes
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
out=ROOT/'build/botanical-BLR-organic-solids-b15-2026-11-23';out.mkdir(exist_ok=True);f=.0944206008583691
# Pixel XY centers/radii only locate complete whole bodies, never old face
# polygons. Authored whole 3D eggs return continuously on every side.
records=[
 dict(id='rear broad returned arch',center_px=[1019,897],radii_px=[44,23],zc=4.2,rz=1.55,tilt=20,scoop=dict(center_px=[1018,914],zc=6.4,radii_mm=[3.4,2.6,2.8])),
 dict(id='intervening unequal returned arch',center_px=[1012,910],radii_px=[34,20],zc=4.6,rz=1.4,tilt=24,scoop=dict(center_px=[1012,925],zc=6.7,radii_mm=[2.6,2.3,2.9])),
 dict(id='inner short gathered fan',center_px=[1013,921],radii_px=[27,16],zc=4.7,rz=1.2,tilt=20,scoop=dict(center_px=[1013,935],zc=6.5,radii_mm=[2.2,2.1,2.3])),
 dict(id='outer left complete wrap',center_px=[980,938],radii_px=[22,40],zc=3.7,rz=2.25,tilt=3,cant=-14),
 dict(id='outer right complete wrap',center_px=[1054,947],radii_px=[24,41],zc=3.5,rz=2.1,tilt=2,cant=13),
 dict(id='left foreground broad wrap',center_px=[989,951],radii_px=[22,31],zc=3.7,rz=2.35,tilt=-9,cant=-10),
 dict(id='principal foreground full body',center_px=[1013,963],radii_px=[28,28],zc=3.75,rz=2.45,tilt=-8,cant=5,upper_heart=.075),
 dict(id='inner right upright whole turn',center_px=[1040,924],radii_px=[15,28],zc=4.2,rz=2.05,tilt=10,cant=-10),
 dict(id='right foreground canted wrap',center_px=[1045,958],radii_px=[22,31],zc=3.7,rz=2.2,tilt=-12,cant=14)]
for a in records:
 a['center_world_mm']=[(a['center_px'][0]-627)*f,(628-a['center_px'][1])*f,a['zc']];a['radii_mm']=[a['radii_px'][0]*f,a['radii_px'][1]*f,a['rz']]
 # Rigid whole orientation gives unequal forward/outside body inclinations.
 ax=np.radians(a['tilt']);ay=np.radians(a.get('cant',0));Rx=np.array([[1,0,0],[0,np.cos(ax),-np.sin(ax)],[0,np.sin(ax),np.cos(ax)]]);Ry=np.array([[np.cos(ay),0,np.sin(ay)],[0,1,0],[-np.sin(ay),0,np.cos(ay)]]);a['rotation']=(Rx@Ry).tolist()
step=.045;lo=np.array([(950-627)*f,(628-1000)*f,.6]);hi=np.array([(1087-627)*f,(628-867)*f,7.6]);xs=np.arange(lo[0],hi[0]+step,step);ys=np.arange(lo[1],hi[1]+step,step);zs=np.arange(lo[2],hi[2]+step,step)
field=np.full((len(zs),len(ys),len(xs)),np.inf,np.float32);xx,yy=np.meshgrid(xs,ys)
def ellipsoid(p,center,radii,R=None,heart=0):
 q=p-np.asarray(center);q=q if R is None else q@np.asarray(R);rad=np.asarray(radii);q=q/rad
 if heart:
  upper=1/(1+np.exp(-q[...,1]*8));q[...,1]/=(1-heart*np.exp(-(q[...,0]/.35)**2)*upper)
 return (np.linalg.norm(q,axis=-1)-1)*min(rad)
for iz,z in enumerate(zs):
 p=np.stack([xx,yy,np.full_like(xx,z)],axis=-1);u=np.full(xx.shape,np.inf)
 for a in records:
  d=ellipsoid(p,a['center_world_mm'],a['radii_mm'],a['rotation'],a.get('upper_heart',0))
  if a.get('scoop'):
   s=a['scoop'];c=[(s['center_px'][0]-627)*f,(628-s['center_px'][1])*f,s['zc']];d=np.maximum(d,-ellipsoid(p,c,s['radii_mm']))
  u=np.minimum(u,d)
 # Unequal partly tucked compact interior units. No platform/dot array.
 for x,y,z0,rx,ry,rz,angle in [(999,927,4.62,.21,.29,.25,20),(1005,924,4.71,.25,.18,.29,-28),(1011,926,4.84,.17,.28,.22,43),(1017,924,4.72,.27,.20,.25,-16),(1022,929,4.53,.19,.28,.23,30),(1007,931,4.48,.25,.18,.20,12)]:
  t=np.radians(angle);R=[[np.cos(t),-np.sin(t),0],[np.sin(t),np.cos(t),0],[0,0,1]];u=np.minimum(u,ellipsoid(p,[(x-627)*f,(628-y)*f,z0],[rx,ry,rz],R))
 field[iz]=u
 if iz%40==0:print('whole bud grid',iz,'/',len(zs),flush=True)
# No cavity/island deletion. Retain all extracted boundaries for review.
v,faces,_,_=marching_cubes(field,level=0,spacing=(step,step,step),allow_degenerate=False);v=v[:,::-1]+lo;m=tm.Trimesh(v,faces,process=False);m.fix_normals(multibody=True);np.savez_compressed(out/'whole-bud-exact-solid.npz',vertices=m.vertices,faces=m.faces);np.savez_compressed(out/'whole-authored-volume-grid.npz',field_mm=field,origin_mm=lo,step_mm=step);m.export(out/'whole-bud-organic-b15.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(title,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('BLR whole organic solid proposal B15 · UNAPPROVED');fig.tight_layout();fig.savefig(out/'actual-views.png');plt.close(fig)
(out/'study.json').write_text(json.dumps({'status':'UNAPPROVED wholemacroanatomy artistproposal, notdetailcomplete, noengineering/artpass','source':'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png','construction':'Nine independent complete rounded bent/canted carved solids plus six unequal partlytuckedinterior bodies. Rearthree have independent continuous concave scoops/complete rounded reverse; foreground/sidepetals have broadconvex/fulloutside eggsections, no planar chartedge closure, no common silhouette-mound, no newrootcore, no oldmask orsourceheightfield. Allsourceownership/bodycount/curvature/hiddenZ explicitlyinferred. Source-specific finecarving notyetadded; primarywholebodymustfirstpass. Exactindividualimplicitunion sampled.045mm, no surfaceorcomponent/cavitydeletion, notsourcecalibratedtolerance. Wholebulb/occlusion/softblobrisks mustbeindependentlyjudged, notassumedfixedbyellipsoids.','whole_bodies':records,'component_count':len(m.split(only_watertight=False)),'bounds_mm':m.bounds.tolist(),'closed':bool(m.is_watertight),'printed':False},indent=2)+'\n');(out/'generator.py').write_bytes(Path(__file__).read_bytes())
