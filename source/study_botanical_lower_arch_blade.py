"""Rechecked BL-D1 broad arch and unequal two returns; no invented third lobe."""
import json,hashlib
import numpy as np,trimesh as tm,shapely
from paths import ROOT
from volumetric_carving_primitives import carved_lamina
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-lower-arch-blade-v1-2026-11-23';OUT.mkdir(exist_ok=True)
P=ROOT/'quality/source-acanthus-anatomy-2026-11-23/TR-BL-frozen-source-anatomy.json';raw=P.read_bytes();data=json.loads(raw);u=next(u for u in data['units'] if u['id']=='BL-D1');(OUT/'source-contract.json').write_bytes(raw)
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
paths={p['id']:p for p in u['paths']};poly=shapely.Polygon(world(u['additional_rechecked_visible_body_proposal_px']));spine=world(paths['BL-D1-AX']['source_path_px']);z=[2.5,2.85,3.25,3.75,4.15,4.4,4.25,3.85,3.55];xyz=np.c_[spine,z]
pose={'left':[0,.10,.20,.35,.45,.35,.10,-.20,-.05],'right':[0,-.10,-.25,-.40,-.45,-.20,.15,.30,.10],'spine_rise':.20,'blade_shoulder':.38,'closure':'height','edge_section_sampling':True,'spine_parameterization':'chord','occluded_root_anchor_outside_visible_face':True,'primary_fanning':True}
secondary=[world(paths['BL-D1-MIDDLE']['source_path_px'])];mesh,notes=carved_lamina(poly,xyz,pose,secondary,skin=.62,authored_surface=True);mesh.export(OUT/'BL-D1-recarved.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):render(ax,[(mesh,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
fig.suptitle('BL-D1 source-rechecked arch and unequal returns · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/'actual-volume-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED source-rechecked whole visible arch study','source_sha256':hashlib.sha256(raw).hexdigest(),'mesh_sha256':hashlib.sha256((OUT/'BL-D1-recarved.stl').read_bytes()).hexdigest(),'source_outline_status':u['additional_body_proposal_status'],'unsupported_old_third_lobe_not_used':True,'no_fine_veins_or_texture_added':True,'actual_construction':notes,'printed':False,'open_issues':['Source arch/returns and root/neighbor relationship require independent review','Skin/detail resolution and installed ground/back not certified']},indent=2)+'\n')
