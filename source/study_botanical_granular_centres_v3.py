"""Two new complete carved granular centres, not scaled copies of FUL.
Continuous star-shaped whole bodies, unequal overlapping rounded grain caps.
No self-intersection guarantee follows; independent geometry/art review needed.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
f=.0944206008583691
for name,bbox,za,height,seed in [('FLR',[1081,817,1155,877],4.25,2.65,9381),('FUR',[1043,248,1087,291],3.1,2.25,12941)]:
 out=ROOT/f'build/botanical-{name}-granular-centre-v3-2026-11-23';out.mkdir(exist_ok=True);lo=np.array([(bbox[0]-627)*f,(628-bbox[3])*f]);hi=np.array([(bbox[2]-627)*f,(628-bbox[1])*f]);center=(lo+hi)/2;radii=(hi-lo)/2
 unit=tm.intersections.slice_mesh_plane(tm.creation.icosphere(subdivisions=7),[0,0,1],[0,0,0],cap=True,engine='triangle');u=unit.vertices.copy();u[:,2]=np.maximum(u[:,2],0)
 rng=np.random.default_rng(seed);sites=[];world=[];spaces=[]
 for _ in range(18000):
  theta=rng.uniform(0,2*np.pi);z=rng.uniform(.003,1);r=np.sqrt(1-z*z);q=np.array([r*np.cos(theta),r*np.sin(theta),z]);p=q*np.r_[radii,height];spacing=(.43+.52*(1-z)**1.05)*rng.uniform(.85,1.18)
  if world and np.min(np.linalg.norm(np.asarray(world)-p,axis=1)/(np.asarray(spaces)+spacing))<.5:continue
  sites.append(q);world.append(p);spaces.append(spacing)
 sites=np.asarray(sites);tree=cKDTree(sites);nearest=tree.query(sites,k=2)[0][:,1];dist,ids=tree.query(u,k=min(16,len(sites)));radius=nearest*rng.uniform(.95,1.35,len(sites));rise=(.13+.20*(1-sites[:,2])**.7)*rng.uniform(.7,1.25,len(sites));q=np.maximum(1-(dist/radius[ids])**2,0);puff=np.max(rise[ids]*np.sqrt(q),axis=1)
 fade=np.clip(u[:,2]/.045,0,1);fade=fade*fade*(3-2*fade);radial=1+puff/3*fade;v=u*np.r_[radii,height]*radial[:,None];v[:,:2]+=center;v[:,2]+=za
 m=tm.Trimesh(v,unit.faces,process=False);np.savez_compressed(out/'cap-exact-solid.npz',vertices=v,faces=m.faces);m.export(out/'granular-cap.stl')
 fig,axs=plt.subplots(1,3,figsize=(12,4),dpi=170)
 for ax,(title,e,a) in zip(axs,[('front',90,-90),('oblique',25,-120),('low',5,-90)]):render(ax,[(m,np.array([.6]*3))],e,a,width=1000);ax.set_title(title)
 fig.suptitle(f'{name} new unequal granular centre · UNAPPROVED');fig.tight_layout();fig.savefig(out/'actual-views.png');plt.close(fig)
 (out/'study.json').write_text(json.dumps({'status':'UNAPPROVED new source-inspired complete carving; notunchangedrepair','source':'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png','source_bbox_px':bbox,'bbox_semantics':'FLR from earlier centre trace; FUR approximate author observedcentre envelope, notsourceexact dimensionaltolerance','construction':'Independent unequal Poisson whole grain directions with physicalspacing/rise variation, overlapping broad rounded caps in continuous radial boundary. Whole centre is closed hemisphere, not independently intersecting scale shells. Fine morphology/packing/hiddenanatomy deliberately inferred from source cluster. Topology alone does not certify embedding. No generic identical circle rows; own flower seed/sites/geometry.','site_count':len(sites),'sites':sites.tolist(),'base_z_mm':za,'primary_height_mm':height,'printed':False},indent=2)+'\n');(out/'generator.py').write_bytes(Path(__file__).read_bytes())
