"""Whole TR return bodies, separating source lamina from visible-face masks."""
import json,hashlib,sys
import numpy as np,trimesh as tm,shapely
from paths import ROOT
from volumetric_carving_primitives import carved_lamina
from critic_mesh_renderer import render
from render_utils import plt
VERSION=sys.argv[1] if len(sys.argv)>1 else 'v2';OUT=ROOT/f'build/botanical-whole-TR-bodies-{VERSION}-2026-11-23';OUT.mkdir(exist_ok=True)
P=ROOT/'quality/source-acanthus-whole-body-addendum-2026-11-23/frozen-TR-whole-visible-body-proposals.json';raw=P.read_bytes();data=json.loads(raw);(OUT/'source-contract.json').write_bytes(raw)
def world(p):
 p=np.asarray(p,float);return np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691]
POSES={
'TR-U1':{'z':[2.35,2.65,3.0,3.7,4.2,4.45,4.25,3.8,3.6],'left':[0,.15,.40,.60,.65,.30,-.15,-.25,-.05],'right':[0,-.10,-.35,-.55,-.30,.15,.45,.20,0]},
'TR-U2':{'z':[2.30,2.65,3.20,3.80,4.25,4.85,4.70,4.35,4.0],'left':[0,-.20,-.55,-.80,-.70,-.40,.10,.25,.05],'right':[0,.15,.40,.60,.55,.20,-.10,-.15,0]}}
records=[]
for body in data['bodies']:
 ident=body['id'];poses=POSES[ident];main=next(p for p in body['paths'] if p['class']=='PRIMARY_BLADE_DIRECTION');poly=shapely.Polygon(world(body['proposed_closed_visible_body_projection_px']));xyz=np.c_[world(main['source_direction_px']),poses['z']]
 secondary=[world(p['source_direction_px']) for p in body['paths'] if p['class'].startswith('SUBORDINATE')];pose={'left':poses['left'],'right':poses['right'],'spine_rise':.18,'blade_shoulder':.36,'closure':'height','edge_section_sampling':True,'spine_parameterization':'chord','occluded_root_anchor_outside_visible_face':True,'primary_fanning':True}
 if VERSION=='v1':mesh,notes=carved_lamina(poly,xyz,pose,secondary,skin=.65,authored_surface=True)
 else:
  from harmonic_carving_fem_barycentric import harmonic_blade
  mesh,notes,chart=harmonic_blade(poly,xyz,poses['left'],poses['right']);np.savez_compressed(OUT/f'{ident}-authored-chart.npz',xy=chart[0],faces=chart[1],u=chart[2],v=chart[3],z=chart[4])
 mesh.export(OUT/f'{ident}-whole-return.stl');records.append({'id':ident,'authored_spine_xyz_mm':xyz.tolist(),'pose':notes,'source_outline_is_proposed_not_clipping_approval':True});print(ident,flush=True)
 fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
 for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):render(ax,[(mesh,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
 fig.suptitle(ident+' whole connected return proposal · authored asymmetric sections · UNAPPROVED');fig.tight_layout();fig.savefig(OUT/f'{ident}-actual-volume-views.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED whole visible-body TR studies','source_sha256':hashlib.sha256(raw).hexdigest(),'bodies':records,'no_fine_texture_added':True,'printed':False,'open_issues':['Primary anatomy and turn quality require independent review','Neighboring crescent/source root depth uncertainty retained','No installed joints/ground or support/feature calibration proof']},indent=2)+'\n')
