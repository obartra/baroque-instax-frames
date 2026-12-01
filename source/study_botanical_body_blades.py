"""Isolated actual-volume blade studies; not integrated or approved fronts."""
import sys,json,hashlib
from pathlib import Path
import numpy as np,shapely,trimesh as tm
from paths import ROOT
from volumetric_carving_primitives import loft_leaf,carved_lamina
from critic_mesh_renderer import render
from render_utils import plt
VERSION=sys.argv[1] if len(sys.argv)>1 else 'v1'
Q=ROOT/('build/botanical-body-blade-studies-2026-11-22' if VERSION=='v1' else f'build/botanical-body-blade-studies-{VERSION}-2026-11-22');Q.mkdir(exist_ok=True)
source=ROOT/'quality/historical-body-trace-botanical-2026-11-22/single-unit-traces.json';data=json.loads(source.read_text());records=[]
for ident in ['CL-E1','S02-LC1']:
 f=next(x for x in data['units'] if x['id']==ident);p=shapely.Polygon(f['outline_mm_xy']);xy=np.array(f['spine_root_to_tip_mm_xy'])
 if ident=='CL-E1':
  xy=np.vstack([xy,f['tip_mm_xy']]);z=[3.45,4.1,5.05,6.12,6.6,6.18,5.80]
  pose={'left':[0,-.15,-.5,-.85,-.65,-.25,0],'right':[0,.1,.3,.7,1.0,.35,.05],'spine_rise':.38,'spine_width':.48,'veins':[{'t':.35,'bend':.038,'depth':.11},{'t':.57,'bend':.025,'depth':.14},{'t':.76,'bend':.030,'depth':.09}]}
 else:
  z=[3.55,4.25,4.65,4.30,5.10,4.80];pose={'left':[0,-.2,-.30,-.35,-.10,.05],'right':[0,.3,.5,.45,.28,.02],'spine_rise':.10,'spine_width':.35,'veins':[]}
 controls=np.c_[xy,z]
 if VERSION=='v1':mesh,notes=loft_leaf(p,controls,side_pose=pose,skin=.68 if ident=='CL-E1' else .57)
 else:
  if ident=='CL-E1':
   pose['blade_shoulder']=.57;secondary=f['secondary_lobe_paths_mm_xy']
  else:
   controls[:,2]=[3.55,4.10,4.95,4.80,5.44,5.92];pose={'left':[0,-.10,-.20,-.55,-.35,.05],'right':[0,.32,.72,.64,.20,-.10],'spine_rise':.10,'blade_shoulder':.35};secondary=[]
  if VERSION not in ['v1','v2','v3','v4','v5']:pose['closure']='height'
  if VERSION not in ['v1','v2','v3','v4','v5','v6'] and ident=='CL-E1':pose['primary_fanning']=True
  mesh,notes=carved_lamina(p,controls,pose,secondary,skin=.55 if ident=='CL-E1' else .45,continuous_spine=VERSION not in ['v1','v2','v3'],authored_surface=VERSION not in ['v1','v2','v3','v4'])
 folder=Q/ident;folder.mkdir(exist_ok=True);path=folder/'isolated-master.stl';mesh.export(path)
 fig,axs=plt.subplots(2,3,figsize=(16,10),dpi=160)
 for ax,(label,e,a,light) in zip(axs.flat,[('front',90,-90,None),('oblique left',25,-120,None),('oblique right',25,-60,None),('reverse rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low true side',5,-90,None)]):
  buf=render(ax,[(mesh,np.array([.59]*3))],e,a,width=900,light_direction=light,return_buffers=True,relief_shadows=False);ax.set_title(label)
  lo,hi=buf['lo'],buf['hi'];x,y=lo+.06*(hi-lo);ax.plot([x,x+2],[y,y],color='#222',lw=2);ax.text(x+1,y+.2,'2 mm',ha='center',fontsize=8)
 fig.suptitle(ident+' · isolated 3D pose study · unapproved · no print adaptation');fig.tight_layout();fig.savefig(folder/'actual-volume-views.png');plt.close(fig)
 record={'id':ident,'master':str(path),'master_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'source_trace':f,'authored_pose':notes,'status':'UNAPPROVED isolated study; no frame integrated','views':{'path':str(folder/'actual-volume-views.png'),'sha256':hashlib.sha256((folder/'actual-volume-views.png').read_bytes()).hexdigest()},'new_source_z_not_inferred_from_shading':True}
 (folder/'study.json').write_text(json.dumps(record,indent=2)+'\n');records.append(record);print('ISOLATED STUDY',ident,flush=True)
(Q/'manifest.json').write_text(json.dumps({'source_trace_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'studies':records,'approved':False,'printed':False},indent=2)+'\n')
