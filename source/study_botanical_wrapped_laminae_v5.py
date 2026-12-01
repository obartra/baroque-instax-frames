"""True three-dimensional wrapped bud proposal, not padded projected face masks.

Each surface travels from the basal gathering around a body flank into an
inward-returning lip. Visible source regions constrain the intended composition,
but petal ownership, hidden continuation, sections and back are author proposals.
Old P1–P7 do not determine organ count or closed domains.
"""
import json,hashlib
import numpy as np,trimesh as tm
from scipy.interpolate import PchipInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-wrapped-laminae-v5-surface-2026-11-23';OUT.mkdir(exist_ok=True)
P=ROOT/'quality/source-BLR-broad-turns-addendum-2026-11-23/report.txt';raw=P.read_bytes();f=.0944206008583691
cx=(1018-627)*f;yb=(628-987)*f;za=4.8
# Nonidentical visible wraps / rear rows; the number is a constructive hypothesis.
# phi0/1 span around Y-axis; front is phi0=0, true reverse is pi.
units=[
 dict(id='rear-wall',phi=[1.15,4.85],rx=3.55,rz=2.2,h0=8.0,hcos=-3.,phase=.3,roll=.45),
 dict(id='left-side-wrap',phi=[-1.80,-.35],rx=5.65,rz=2.25,h0=7.2,hcos=-1.1,phase=1.1,roll=.6),
 dict(id='right-side-wrap',phi=[.45,1.85],rx=5.55,rz=2.15,h0=7.0,hcos=-.9,phase=.7,roll=.6),
 dict(id='middle-rear-row',phi=[1.0,4.90],rx=3.4,rz=1.65,h0=6.5,hcos=-1.8,phase=2.0,roll=.5),
 dict(id='inner-rear-row',phi=[1.05,4.8],rx=2.75,rz=1.25,h0=6.1,hcos=-1.3,phase=.9,roll=.55),
 dict(id='left-front-wrap',phi=[-.95,.10],rx=4.8,rz=2.35,h0=5.7,hcos=-.35,phase=1.7,roll=.60),
 dict(id='inner-right-tuck',phi=[.20,1.10],rx=3.35,rz=1.35,h0=7.4,hcos=-.7,phase=.2,roll=.80),
 dict(id='principal-front-wrap',phi=[-.50,.65],rx=4.6,rz=2.55,h0=4.5,hcos=.25,phase=.4,roll=.60)]
# Unequal projected lip heights are authored from named visible source regions;
# none of these transverse sequences asserts hidden petal count or depth.
lip_heights={
'rear-wall':[8.2,9.35,10,10.57,10.67,10.29,9.54,8.21,6.8],
'middle-rear-row':[6.5,7.4,8.3,8.7,8.45,8.6,8.0,7.5,6.5],
'inner-rear-row':[5.5,6.3,7.2,7.55,7.4,7.6,7.0,6.1,5.6],
'left-side-wrap':[6.6,7.0,7.2,6.9,6.5,6.9,6.0,5.7,5.7],
'right-side-wrap':[6.0,6.2,6.6,7.1,7.5,7.7,7.6,7.3,6.7],
'left-front-wrap':[4.2,4.8,5.3,6.0,6.2,6.0,5.4,5.2,4.7],
'inner-right-tuck':[5.7,6.4,7.8,8.3,8.6,8.35,7.9,6.8,6.0],
'principal-front-wrap':[4.2,4.65,4.9,5.0,4.9,4.5,4.6,4.8,4.6]}
# Source broad folds redirect transverse faces; these are not narrow veins.
fold_profiles={
'left-side-wrap':[0,.03,.10,-.08,.02,.12,.02,-.03,0],
'right-side-wrap':[0,-.03,.03,.12,.02,-.07,.10,.04,0],
'left-front-wrap':[0,.04,.12,.02,-.08,.07,.12,.04,0],
'principal-front-wrap':[0,.05,.13,.02,-.08,.02,.14,.07,0]}
meshes=[];records=[]
t,s=np.meshgrid(np.linspace(.00001,1,155),np.linspace(-1,1,145),indexing='ij')
for j,u in enumerate(units):
 phi0,phi1=u['phi'];mid=(phi0+phi1)/2;half=(phi1-phi0)/2
 width=PchipInterpolator([0,.18,.55,.82,1],[1,1,1,1.0,.96])(t)
 blend=np.clip((t-.16)/.40,0,1);blend=blend*blend*(3-2*blend)
 phi=mid+half*s*width+.10*blend*np.sin(np.pi*t)*np.sin(np.pi*(s+1)/2)*np.sin(u['phase'])
 radial=np.ones_like(t)
 # Broad asymmetric sweeps alter the face, not a periodic fine vein texture.
 radial+=.01*t**2*np.sin(np.pi*t)**1.4*np.cos(np.pi*(s-.2))
 h=PchipInterpolator(np.linspace(-1,1,9),lip_heights[u['id']])(s)
 if u['id'] in fold_profiles:
  radial+=t**1.6*PchipInterpolator(np.linspace(-1,1,9),fold_profiles[u['id']])(s)*np.sin(np.pi*t/2)**1.2
 # Complete broad face rises around a shoulder and returns down/in through
 # its inner side; terminal axial fall is part of the turning lamina, not a
 # narrow offset rim. The lower analytic body remains unchanged in definition.
 axial=PchipInterpolator([0,.18,.55,.77,.87,.94,1],[0,.16,.52,.87,1.,.98,.86])(t)
 y=yb+h*axial
 physical_y=np.maximum(y-yb,0)
 radial*=np.sqrt(1-np.exp(-physical_y/2.8))
 radius_blend=axial**3
 # The terminal lip crosses inward and turns toward its inner face. Unequal
 # cross-poses avoid a constant rim around every edge.
 turn=PchipInterpolator([0,.68,.82,.91,.96,1],[0,0,0,.28,.78,1.30])(t)
 turn*=.82+.22*np.sin(np.pi*(s+.25))+(.13 if u['id']=='inner-right-tuck' else 0)
 rx=5.55*(1-radius_blend)+u['rx']*radius_blend;rz=2.45*(1-radius_blend)+u['rz']*radius_blend
 x=cx+rx*radial*np.sin(phi)
 z=za+rz*radial*np.cos(phi)
 x-=turn*np.sin(phi);z-=turn*np.cos(phi)
 z+=.12*blend*np.sin(np.pi*t)**1.1*np.sin(np.pi*s+u['phase'])
 points=np.stack([x,y,z],axis=2);n,m=points.shape[:2];ids=np.arange(n*m).reshape(n,m);a,b,c,d=[q.ravel() for q in [ids[:-1,:-1],ids[1:,:-1],ids[1:,1:],ids[:-1,1:]]];ff=np.vstack([np.c_[a,b,c],np.c_[a,c,d]]);mesh=tm.Trimesh(points.reshape(-1,3),ff,process=False)
 np.savez_compressed(OUT/f"{u['id']}-authored-middle.npz",vertices=mesh.vertices,faces=mesh.faces)
 mesh.export(OUT/f"{u['id']}-open-middle.ply");meshes.append(tm.Trimesh(mesh.vertices,np.vstack([mesh.faces,mesh.faces[:,::-1]]),process=False));records.append(dict(u,lip_height_stations_mm=lip_heights[u['id']],broad_cross_fold=fold_profiles.get(u['id'])))
# Small proposed uneven tucked interior group; visible result judged after wraps.
rng=np.random.default_rng(123);center=np.array([cx-.25,(628-925)*f,5.0])
for i in range(19):
 a=rng.uniform(0,2*np.pi);r=np.sqrt(rng.uniform())
 pos=center+np.array([1.30*r*np.cos(a),.53*r*np.sin(a),.22*(1-r*r)])
 grain=tm.creation.icosphere(subdivisions=2);grain.apply_scale([rng.uniform(.14,.23),rng.uniform(.15,.23),rng.uniform(.18,.27)]);grain.apply_translation(pos);meshes.append(grain)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
 render(ax,[(m,np.array([.6]*3)) for m in meshes],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle('BLR complete broad turning faces V5 · OPEN / UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'OPEN zero-thickness author study, NOT solid/printable','source_addendum_sha256':hashlib.sha256(raw).hexdigest(),'proposed_wrapping_surfaces':records,'source_projected_face_masks_not_domains':True,'hidden_body_construction_authored':True,'petal_count_not_source_claim':True,'root_proposal':'V4 physical-Y meridian formula retained; whole terminal axial section now reaches its shoulder at t=.87, turns through .98 to .86 Y-height at the terminal, with unequal inward depth 1.3*(.82+.22*sin(pi*(s+.25))). The upper section and broad face curvature are new author geometry; no inherited approval.','printed':False},indent=2)+'\n')
(OUT/'generator.py').write_bytes(__import__('pathlib').Path(__file__).read_bytes())
