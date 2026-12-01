"""Continuous radial carved seedhead; a new sculptural proposal.

All units are actual varied radial relief in one spherical triangulation.
No intersecting independently offset scale shells or boolean seams. This
construction statement is not a substitute for exact crossing/art review.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-radial-seedhead-v2-2026-11-23';OUT.mkdir(exist_ok=True)
contract=ROOT/'quality/sculptural-target-botanical-2026-11-22/candidate-v5/centre-fold-target.json';trace=json.loads(contract.read_text())['centres'][0];poly=np.asarray(trace['world_polygon_xy_mm']);lo=poly.min(0);hi=poly.max(0);center=(lo+hi)*.5;radii=(hi-lo)*.5;za=5.68;height=3.02
unit=tm.intersections.slice_mesh_plane(tm.creation.icosphere(subdivisions=7),[0,0,1],[0,0,0],cap=True,engine='triangle');u=unit.vertices.copy();u[:,2]=np.maximum(u[:,2],0)
# Actual primary ellipse and unequal graded cell directions; author choice,
# not proof of the source illustration's hidden seed arrangement.
rng=np.random.default_rng(23231);sites=[];world=[]
for _ in range(14000):
 theta=rng.uniform(0,2*np.pi);z=rng.uniform(.02,1);r=np.sqrt(1-z*z);q=np.array([r*np.cos(theta),r*np.sin(theta),z]);p=q*np.r_[radii,height];separation=.47+.65*(1-z)**1.1
 if world and np.min(np.linalg.norm(np.asarray(world)-p,axis=1))<separation:continue
 sites.append(q);world.append(p)
sites=np.asarray(sites);tree=cKDTree(sites);nearest=tree.query(sites,k=2)[0][:,1];dist,ids=tree.query(u,k=12)
physical_rise=.10+.20*(1-sites[:,2])**.8
face_radius=nearest*.68
# Each entire unit is one curved convex cap. Neighbouring whole caps define
# narrow carved seams; second-neighbour changes do not crease a face interior.
q=np.maximum(1-(dist/face_radius[ids])**2,0)
puff=np.max(physical_rise[ids]*q**1.15,axis=1)
fade=np.clip(u[:,2]/.22,0,1);fade=fade*fade*(3-2*fade)
radial=1+(puff/3.0)*fade
v=u*np.r_[radii,height]*radial[:,None];v[:,:2]+=center;v[:,2]+=za
mesh=tm.Trimesh(v,unit.faces,process=False);np.savez_compressed(OUT/'cap-exact-solid.npz',vertices=v,faces=mesh.faces);mesh.export(OUT/'cap-radial-carving.stl')
oldp=ROOT/'build/botanical-FUL-edge-turns-v49-2026-11-23/cap-exact-solid.npz';d=np.load(oldp);old=tm.Trimesh(d['vertices'],d['faces'],process=False)
fig,axs=plt.subplots(2,3,figsize=(12,8),dpi=160)
for ax,(m,title,e,a) in zip(axs.flat,[(old,'previous front',90,-90),(mesh,'new front',90,-90),(mesh,'new oblique',25,-120),(old,'previous low',5,-90),(mesh,'new low',5,-90),(mesh,'new reverse',-45,-70)]):render(ax,[(m,np.array([.6]*3))],e,a,width=900);ax.set_title(title)
fig.suptitle('New continuous whole seedhead carving · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-comparison.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED NEW SCULPTURE, not visually unchanged repair','source_contract_sha256':hashlib.sha256(contract.read_bytes()).hexdigest(),'construction':'Single exact hemisphere triangulation, elliptical primary cap from source approximate envelope bounds, varied graded Poisson cell directions, continuous whole convex radial unit faces with narrow neighbour seams fading toward original elliptical basal edge. Scale rise.10–.30mm is artist proposal, not calibrated printer minimum. No old independent normal-offset scale shells. No clipping/dropping of cell faces to force numerical pass. New wholecap/source/flower/style/crossing/export review required.','center_mm':center.tolist(),'radii_mm':radii.tolist(),'base_z_mm':za,'primary_height_mm':height,'cell_sites':sites.tolist(),'closed':bool(mesh.is_watertight),'euler':int(mesh.euler_number),'zero_area_faces':int((mesh.area_faces==0).sum()),'printed':False},indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes())
