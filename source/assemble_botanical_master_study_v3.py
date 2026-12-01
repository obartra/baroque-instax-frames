"""New whole-master assembly study. No old relief/floor retained, no print."""
import json,hashlib,shutil
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline
from scipy.spatial import Delaunay
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
from volumetric_carving_primitives import swept_branch
OUT=ROOT/'build/botanical-recarved-whole-study-v3-2026-11-23';OUT.mkdir(exist_ok=True)
parts=[];records=[]
def add(path,z=0,name=None):
 path=ROOT/path if not hasattr(path,'read_bytes') else path;mesh=tm.load(path,process=True);mesh.apply_translation([0,0,z]);parts.append(mesh);records.append({'name':name or path.stem,'path':str(path),'input_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'assembly_translation_mm':[0,0,z]});return mesh
B=ROOT/'build'
add(B/'continuous-rim-2026-11-22/botanical-garland/reference-rim.stl',name='source-aligned architectural profile, not relief')
for p in sorted((B/'botanical-branched-sprays-v6-2026-11-22').glob('*/*.stl')):add(p,-1.45)
for p in sorted((B/'botanical-rail-carving-v8-2026-11-22').glob('*/*.stl')):
 if p.stem not in ['TL-U1','TL-U2','TR-U1','TR-U2','BL-D1']:add(p,-1.75)
add(B/'botanical-connected-acanthus-TL-v8-2026-11-23/TL-connected-gathering.stl')
for ident in ['TR-U1','TR-U2']:add(B/f'botanical-whole-TR-bodies-v3-2026-11-23/{ident}-whole-return.stl')
add(B/'botanical-lower-arch-blade-v1-2026-11-23/BL-D1-recarved.stl')
add(B/'botanical-body-blade-studies-v7-2026-11-22/CL-E1/isolated-master.stl',-1.4)
add(B/'botanical-shell-fan-study-v8-2026-11-22/S01-continuous-rolled-fan.stl',-1.6)
add(B/'botanical-shell-S02-v6-2026-11-22/S02-continuous-rolled-fan.stl',-1.6)
for p in sorted((B/'botanical-shell-accessories-v1-2026-11-22').glob('S*.stl')):add(p,-1.6)
for p in sorted((B/'botanical-wrapped-buds-v1-2026-11-22').glob('*.stl')):add(p,-1.65)
for p in sorted((B/'botanical-companion-flowers-v3-2026-11-22').glob('*/*.stl')):
 if p.parent.name not in ['FUT','BLR']:add(p,-.8)
add(B/'botanical-upper-companion-corolla-v8-2026-11-23/FUT-continuous-corolla.stl')
for p in sorted((B/'botanical-wrapped-companion-v3-2026-11-23').glob('*.stl')):add(p)
for p in sorted((B/'botanical-junction-completions-v1-2026-11-23').glob('*.stl')):add(p)
for name in ['FUT','FTR','FBS']:add(B/f'botanical-companion-centres-v1-2026-11-22/{name}-centre.stl')
for i in [1,2]:
 add(B/f'volumetric-botanical-v19-2026-11-22/flower-{i}-continuous-corolla.stl');add(B/f'botanical-carved-centres-v4-2026-11-23/flower-{i}-seedhead.stl')
 # New natural calyx route rises from low carved branch into actual flower.
 # No retained tall relief pedestal or plain support table.
 pixel=np.array([[154,373],[166,367],[185,335],[195,304]] if i==1 else [[1110,945],[1118,929],[1124,905],[1124,875]],float);xy=np.c_[(pixel[:,0]-627)*.0944206008583691,(628-pixel[:,1])*.0944206008583691];z=[2.1,2.7,4.1,4.97] if i==1 else [2.15,2.65,3.6,4.3];m=swept_branch(np.c_[xy,z],[.40,.56,1.20,1.65],[.30,.40,.60,.70],profile='carved');path=OUT/f'flower-{i}-proposed-calyx.stl';m.export(path);parts.append(m);records.append({'name':path.stem,'path':str(path),'input_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'hidden_calxy_route_inferred':True})
# Existing rejected ground retained for composition diagnosis, not approved.
inner=shapely.box(-39.137339055794,-27.145922746781,39.137339055794,27.523605150215)
ground=add(B/'botanical-recarved-whole-study-v2-2026-11-23/proposed-low-ground.stl',name='UNRESOLVED prior quiet-ground proposal; known broad exposed margins')
from build_catalog import extrude
from remove_false_bottom_rails import manifold,native
# Save raw assembly as separate components; connectivity/intersections not yet
# certified. This is an artistic assembled study, not a printable union.
assembly=tm.util.concatenate(parts);assembly.export(OUT/'raw-whole-sculpture-assembly.ply')
mat=tm.load(B/'continuous-rim-2026-11-22/botanical-garland/mat.stl');mat=native(manifold(mat)^manifold(extrude(inner,-.1,5)));mat.export(OUT/'gray-mat-reserve-only.stl');scene_clay=[(m,np.array([.6]*3)) for m in parts]+[(mat,np.array([.68]*3))];scene_material=[(m,np.array([.075,.073,.070])) for m in parts]+[(mat,np.array([.47,.47,.46]))]
views=[('front-clay',90,-90,None),('front-material',90,-90,None),('left-oblique',25,-120,None),('right-oblique',25,-60,None),('bottom-oblique',15,-90,None),('reverse-rake',90,-90,[.94,0,.342]),('underside',-30,-60,None)]
for name,e,a,l in views:
 fig,ax=plt.subplots(figsize=(10,9),dpi=160);render(ax,scene_material if name=='front-material' else scene_clay,e,a,width=1500,light_direction=l,relief_shadows=False);ax.set_title('Botanical recarved whole assembly · incomplete/unapproved · '+name);fig.tight_layout();fig.savefig(OUT/f'{name}.png');plt.close(fig);print('WHOLE VIEW',name,flush=True)
(OUT/'assembly.json').write_text(json.dumps({'status':'INCOMPLETE UNAPPROVED WHOLE ASSEMBLY STUDY, not sliced/printable','components':records,'placement_note':'Lower stem/leaf relief posed in relation to low ground and source-aligned architectural profile. All transforms are new assembly geometry; isolated local keeps do not approve installed sculpture.','open_issues':['No structural or connectivity/intersection certificate','Proposed ground outer boundary mostly concealed in source; ordinary installed views must reject exposed false ledges','Ground remains broad and plain; primary body/floor relationship unresolved','Calyx/root transitions and source flower return ownership need full inspection','Native mat/back mechanical revision not integrated','Exact whole artistic review pending'],'printed':False,'published':False},indent=2)+'\n')
