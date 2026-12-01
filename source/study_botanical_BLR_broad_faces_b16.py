"""AUTHOR whole solid carving, B16. Not an approved or printable master.

Broad face station authoring replaces A5's narrow crest/hollow delta tracks.
Source ownership, depth, backs and roots remain explicit interpretations.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely,triangle
from scipy.interpolate import RBFInterpolator,RegularGridInterpolator
from scipy.ndimage import gaussian_filter
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-BLR-broad-faces-b16-2026-11-23';O.mkdir(exist_ok=True)
P=ROOT/'build/botanical-BLR-compact-carved-a5-2026-11-23/whole-bud-authored-top-exact.npz'
H=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy'
S=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png'
C=ROOT/'quality/source-full-organ-botanical-2026-11-23/frozen-full-organ-contract.json'
d=np.load(P);v=d['vertices'].copy();ff=d['faces'];px=d['source_px'];F=.0944206008583691
outline=np.asarray(next(x for x in json.loads(C.read_text())['organs']if x['id']=='BLR')['proposed_closed_visible_body_study_projection_px'])[:-1];poly=shapely.Polygon(outline)
# Author full-width section stations, not offsets along lip/vein lines. All Zmm
# is proposed sculpture, never inferred measurements from tone.
ROWS=[
 (875,[(1015,3.25),(1025,3.3),(1035,3.2)]),
 (881,[(994,3.45),(1005,3.6),(1018,3.55),(1032,3.5),(1044,3.25)]),
 (887,[(985,3.55),(995,3.65),(1007,3.5),(1020,3.35),(1032,3.35),(1046,3.2)]),
 (893,[(980,3.35),(990,3.7),(1002,3.45),(1015,3.15),(1029,3.2),(1042,3.25),(1051,2.95)]),
 (899,[(976,3.6),(985,4.25),(996,4.35),(1008,4.4),(1018,4.35),(1026,4.1),(1035,4.2),(1044,3.8),(1054,2.8)]),
 (904,[(972,3.9),(982,4.3),(991,4.15),(1002,3.9),(1014,3.85),(1026,3.8),(1035,4.15),(1042,4.6),(1051,3.45),(1061,2.9)]),
 (910,[(968,4.0),(979,4.7),(989,4.4),(999,4.9),(1009,4.95),(1020,4.8),(1030,4.75),(1040,5.35),(1048,5.1),(1057,3.35),(1069,2.8)]),
 (916,[(962,3.5),(974,4.7),(985,4.85),(994,4.25),(1006,4.2),(1017,4.05),(1027,4.6),(1036,5.5),(1046,5.45),(1054,4.3),(1067,3.3),(1074,2.8)]),
 (923,[(959,3.35),(972,4.8),(982,5.0),(991,5.25),(1002,4.25),(1013,4.2),(1022,4.7),(1031,5.5),(1040,5.8),(1049,5.4),(1058,4.5),(1070,3.6),(1078,2.9)]),
 (931,[(958,3.45),(970,4.9),(981,5.6),(989,5.7),(998,5.35),(1008,4.9),(1018,5.2),(1028,5.8),(1039,5.95),(1050,5.6),(1060,4.7),(1072,3.8),(1078,2.8)]),
 (939,[(959,3.45),(971,5.0),(983,5.75),(995,5.9),(1005,5.7),(1015,5.9),(1024,6.05),(1035,5.9),(1046,5.45),(1056,5.5),(1068,4.7),(1077,2.8)]),
 (949,[(960,3.3),(972,4.9),(985,5.85),(999,6.05),(1013,6.3),(1025,6.2),(1037,5.75),(1049,5.8),(1062,5.0),(1075,2.8)]),
 (961,[(964,3.1),(978,4.75),(993,6.0),(1007,6.4),(1020,6.3),(1034,5.9),(1046,5.55),(1059,4.65),(1070,2.75)]),
 (973,[(974,2.8),(985,4.2),(999,5.6),(1013,5.9),(1027,5.6),(1041,4.9),(1055,3.9),(1062,2.65)]),
 (983,[(991,2.75),(1003,4.05),(1016,4.45),(1029,4.05),(1041,3.45),(1048,2.7)]),
 (990,[(1007,2.65),(1018,2.9),(1030,2.75)])]
knots=np.array([[x,y,z]for y,row in ROWS for x,z in row]);primary=RBFInterpolator(knots[:,:2],knots[:,2],kernel='thin_plate_spline',smoothing=.5)(px)
h=np.load(H);fine=h-gaussian_filter(h,3.0);medium=gaussian_filter(h,2.5)-gaussian_filter(h,8.0);sample=lambda a:RegularGridInterpolator((np.arange(len(h)),np.arange(h.shape[1])),a)(px[:,::-1])
dist=shapely.distance(shapely.points(px),poly.boundary);fade=np.clip(dist/4,0,1);fine=np.clip(sample(fine),-.20,.20)*.6*fade;medium=np.clip(sample(medium),-.35,.35)*.45*fade
# Source fine is subordinate; no engraved hooks or artificial rim tracks.
v[:,2]=primary+fine+medium
# A small partly seen centre is inherited only as locators/unequal low sublobes;
# the whole new foreground pose must decide how much is visible.
for x,y,sx,sy,a in [(997.7,925.3,1.6,1.8,.23),(1002.4,923.2,2,1.55,.31),(1007,921.2,1.55,1.8,.34),(1012.1,920.1,1.7,1.3,.28),(1017.3,921.4,1.8,1.5,.36),(1021.5,924.2,1.4,1.9,.25)]:v[:,2]+=a*np.exp(-.5*((px[:,0]-x)/sx)**2-.5*((px[:,1]-y)/sy)**2)
np.savez_compressed(O/'whole-bud-authored-top-exact.npz',vertices=v,faces=ff,source_px=px,primary_z=primary,fine=fine,medium=medium)
# Same approximate whole projection; independently continuous retreating
# reverse. No new basal root, field-filled void, common petal pad or core.
edges=tm.Trimesh(v,ff,process=False).edges_sorted;unique,count=np.unique(edges,axis=0,return_counts=True);bedges=unique[count==1];nring=len(np.unique(bedges));ring=px[:nring];assert len(bedges)==nring
vv=[v];faces=[ff];prev=np.arange(nring);rz=v[:nring,2];center=np.array([1017,951.]);seg=np.c_[np.arange(nring),np.roll(np.arange(nring),-1)]
for k in range(1,49):
 theta=k/48*np.pi/2;q=ring*(1-.48*(1-np.cos(theta)))+center*.48*(1-np.cos(theta));z=1.4+(rz-1.4)*(1-np.sin(theta));offset=sum(map(len,vv));ids=np.arange(offset,offset+nring);vv.append(np.c_[(q[:,0]-627)*F,(628-q[:,1])*F,z])
 for i in range(nring):
  j=(i+1)%nring;faces.append(np.array([[prev[i],ids[i],ids[j]],[prev[i],ids[j],prev[j]]]))
 prev=ids
q=ring*.52+center*.48;t=triangle.triangulate({'vertices':q,'segments':seg},'pQ');assert np.allclose(t['vertices'][:nring],q);offset=sum(map(len,vv));bv=np.c_[(t['vertices'][:,0]-627)*F,(628-t['vertices'][:,1])*F,np.full(len(t['vertices']),1.4)];mapping=np.r_[prev,np.arange(offset,offset+len(bv)-nring)];vv.append(bv[nring:]);faces.append(mapping[t['triangles']]);m=tm.Trimesh(np.vstack(vv),np.vstack(faces),process=False);m.fix_normals()
np.savez_compressed(O/'body-exact-solid.npz',vertices=m.vertices,faces=m.faces);m.export(O/'BLR-broad-faces-b16.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=160)
for ax,(title,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('BLR B16 broad whole-face station study · UNAPPROVED');fig.tight_layout();fig.savefig(O/'actual-views.png');plt.close(fig)
(O/'study.json').write_text(json.dumps({'status':'UNAPPROVED author wholeface solid-carving interpretation','construction':'Full-width manually authored primary Z stations without narrow crest/hollow delta tracks; separate bounded source-medium/fine only. Whole convex foreground, rear canted faces, high broad inner-right face are artist hypotheses, no measured sourceZ. Existing approximate wholebody domain retained, independent narrowed curved reverse at1.4mm, no added root/core/collar. Source shape/counterexamples/contacts/manufacturing all pending.','source_stations_xyz_px_mm':knots.tolist(),'inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in[P,H,S,C]],'bounds_mm':m.bounds.tolist(),'printed':False},indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes());print(m.bounds,flush=True)
