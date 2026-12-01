"""BLR: explicit convex wrapping faces and contained interior, no aperture ring.

Source traces constrain visible XY and overlap identity, not inferred hidden Z.
The back/calyx and all physical pose values are new sculptural proposals.
"""
import json,hashlib
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline
from paths import ROOT
from volumetric_carving_primitives import carved_lamina,swept_branch
from model_clustered_seedhead import triangulated_volume
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-wrapped-companion-v3-2026-11-23';OUT.mkdir(exist_ok=True)
P=ROOT/'quality/source-full-organ-botanical-2026-11-23/frozen-full-organ-contract.json';raw=P.read_bytes();contract=json.loads(raw);(OUT/'whole-organ-source-contract.json').write_bytes(raw)
FACE=ROOT/'quality/body-unit-contract-v2/rail-corner-extension/proposed-extension-units.json';rawface=FACE.read_bytes();faces=json.loads(rawface);(OUT/'source-face-contract.json').write_bytes(rawface)
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
organ=next(u for u in contract['organs'] if u['id']=='BLR');edge=world(organ['proposed_closed_visible_body_study_projection_px']);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(edge,axis=0),axis=1))];edge=CubicSpline(d,edge,bc_type='periodic')(np.linspace(0,d[-1],1000,endpoint=False));poly=shapely.Polygon(edge);assert poly.is_valid
center=world([[1018,938]])[0];border=edge-center;theta=np.arctan2(border[:,1],border[:,0]);order=np.argsort(theta);theta=theta[order];rr=np.linalg.norm(border,axis=1)[order]
def envelope(p):
 delta=p-center;angle=np.arctan2(delta[:,1],delta[:,0]);rad=np.interp(angle,np.r_[theta-2*np.pi,theta,theta+2*np.pi],np.tile(rr,3));r=np.clip(np.linalg.norm(delta,axis=1)/rad,0,1);return np.maximum(1-r*r,0)**.65
patch=world([[1014,925]])[0]
def top(p):
 e=envelope(p);recess=.95*np.exp(-np.sum(((p-patch)/[1.7,1.0])**2,axis=1));return 3.48+1.95*e-recess
# The v1 whole-organ cap was rejected by the maker: from oblique views it
# produced a basal platter beneath the petals. No full-silhouette back retained.
# A small actual calyx ovoid and narrow internal root gather replace it. These
# are explicitly inferred construction and must remain behind the petal bodies.
base_xy=world([[1017,981]])[0];core=tm.creation.icosphere(subdivisions=4);core.apply_scale([1.35,1.45,.78]);core.apply_translation([*base_xy,3.35]);core.export(OUT/'BLR-proposed-calyx.stl');parts=[core];records=[]
gather_xy=world([[1017,982],[1019,955],[1020,924]]);gather=swept_branch(np.c_[gather_xy,[3.40,3.85,4.20]],[.60,.48,.32],[.43,.36,.24],profile='carved');gather.export(OUT/'BLR-internal-petal-root-gather.stl');parts.append(gather)
# Longitudinal heights create broad convex forward wraps. Outer and inner
# faces have independent sections; no regular radial bud or circular mouth.
poses={
'BLR-P1':([3.70,4.15,4.90,5.30],[0,.40,.65,.15],[0,.25,.35,.10]),
'BLR-P2':([3.7,5.8,6.15,5.85],[0,-.60,-.50,-.05],[0,-.20,-.35,.10]),
'BLR-P3':([4.5,4.65,5.75],[0,-.10,.10],[0,.20,-.05]),
'BLR-P4':([3.8,6.0,6.25,5.95],[0,-.55,-.40,-.05],[0,-.25,-.50,.10]),
'BLR-P5':([3.65,5.45,5.85,5.55],[0,-.30,-.25,.05],[0,-.60,-.45,-.05]),
'BLR-P6':([3.8,6.15,6.85,6.55],[0,-.65,-.45,-.05],[0,-.40,-.50,.15]),
'BLR-P7':([3.8,6.55,6.85],[0,-.75,-.25],[0,-.60,-.10])}
for unit in faces['units']:
 ident=unit['id']
 if ident not in poses:continue
 spine=unit['spine_root_to_tip_px'];outline=unit['proposed_closed_study_projection_px']
 if ident=='BLR-P1':
  # Rear visible-face mask ended inside its actual bowl and left a source-wall
  # gap near (992,914). Propose a continuous rear petal back/root behind the
  # foreground wraps. The lower continuation is inferred and independently
  # reviewed as a petal, not a full-organ backing plate.
  outline=[[974,904],[980,900],[983,894],[988,888],[996,883],[1005,879],[1015,875],[1025,874],[1035,876],[1044,879],[1050,882],[1053,890],[1053,899],[1059,905],[1041,930],[1024,968],[1013,982],[1000,980],[984,962],[975,942],[974,925],[974,904]]
  spine=[[1017,958],[1017,935],[1017,909],[1021,880]]
 xy=world(spine);z,left,right=poses[ident];t=np.linspace(0,1,len(xy));interpolate=lambda a:np.interp(t,np.linspace(0,1,len(a)),a);xyz=np.c_[xy,interpolate(z)];domain=shapely.Polygon(world(outline))
 pose={'left':interpolate(left).tolist(),'right':interpolate(right).tolist(),'spine_rise':.08,'blade_shoulder':.12,'closure':'height','occluded_root_anchor_outside_visible_face':True,'spine_parameterization':'chord','edge_section_sampling':True,'primary_fanning':False}
 mesh,notes=carved_lamina(domain,xyz,pose,(),skin=.58,continuous_spine=False,authored_surface=True);mesh.export(OUT/f'{ident}-wrap.stl');parts.append(mesh);records.append({'id':ident,'authored_spine_xyz':xyz.tolist(),'author_hidden_rear_petal_completion_px':outline if ident=='BLR-P1' else None,'construction':notes});print(ident,flush=True)
# Small separately posed interior grains live behind the high lips. A few
# exposed beads are proposals; no complete seed dome/ring asserted by source.
for i,(px,py,z,r) in enumerate([(1002,925,4.65,.22),(1009,923,4.70,.25),(1017,924,4.62,.23),(1024,925,4.72,.21),(1013,930,4.80,.24)]):
 p=world([[px,py]])[0];m=tm.creation.icosphere(subdivisions=3,radius=r);m.apply_scale([1,.8,1.15]);m.apply_translation([*p,z]);m.export(OUT/f'BLR-interior-grain-{i+1}.stl');parts.append(m)
root=world([[984,1013],[1003,1004],[1017,989]]);stem=swept_branch(np.c_[root,[2.25,2.6,3.45]],[.30,.42,.62],[.25,.32,.42],profile='carved');stem.export(OUT/'BLR-proposed-local-root.stl');parts.append(stem)
tm.util.concatenate(parts).export(OUT/'BLR-raw-assembly.ply')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):render(ax,[(p,np.array([.6]*3)) for p in parts],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle('BLR wrapping-body proposal · source visible faces + authored back/overlaps · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-volume-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED geometric wrapped-body study, not final union','source_sha256':hashlib.sha256(raw).hexdigest(),'source_face_sha256':hashlib.sha256(rawface).hexdigest(),'units':records,'underbody':'Small local calyx and narrow internal root gather only; NO whole-organ silhouette cap. Rear petal has explicitly authored concealed continuation behind foreground wraps.','full_aperture_ring':False,'printed':False,'open_issues':['Source contact and actual occlusions require independent review','Separate parts not certified connected','Fine grains uncalibrated','Hidden calyx and back authored, not observed']},indent=2)+'\n')
