"""Bounded primary-return and margin-role study, not a printable master.

Start with exact authored V19 middle triangles; preserve their whole topology
and root/cup layout. Remove the uniform perimeter crest recipe, then pose the
two named lower returned faces as full, asymmetrical turning laminas.
"""
import json,hashlib,sys
import numpy as np,trimesh as tm
from scipy.interpolate import PchipInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
SURFACE_ONLY='--surface-only' in sys.argv
OUT=ROOT/f"build/botanical-principal-turns-v21{'-surface-only' if SURFACE_ONLY else ''}-2026-11-23";OUT.mkdir(exist_ok=True)
BASE=ROOT/'build/volumetric-botanical-v19-2026-11-22'
contract=json.loads((BASE/'source-flower-boundaries.json').read_text())
# Sector stations of the existing authored surface are frozen input metadata.
import ast
tree=ast.parse((ROOT/'source/sculpt_botanical_petals.py').read_text())
namespace={}
# FLOWERS includes only literal data in this source; import it without executing
# its downstream geometry by loading the assignment itself.
for node in tree.body:
 if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='FLOWERS' for t in node.targets):
  exec(compile(ast.Module(body=[node],type_ignores=[]),'<flower-sectors>','exec'),{'np':np},namespace)
FLOWERS=namespace['FLOWERS']
records=[]
for i in [0,1]:
 path=BASE/f'flower-{i+1}-authored-middle-surface.npz';d=np.load(path);vertices=d['vertices'].copy();faces=d['faces'];p=vertices.reshape(420,110,3);n,k=p.shape[:2]
 f=FLOWERS[i];seams=np.r_[f['seams'],f['seams'][0]+2*np.pi];theta,t=np.meshgrid(np.linspace(seams[0],seams[-1],n,endpoint=False),np.linspace(0,1,k),indexing='ij')
 weights=[]
 def smooth(q):q=np.clip(q,0,1);return q*q*(3-2*q)
 for j in range(5):
  mid=(seams[j]+seams[j+1])/2;half=(seams[j+1]-seams[j])/2;delta=np.arctan2(np.sin(theta-mid),np.cos(theta-mid));weights.append(smooth((half+(.34 if i==0 else .30)/2-abs(delta))/(.34 if i==0 else .30)))
 weights=np.array(weights);weights/=weights.sum(axis=0)
 u=np.clip((t-.62)/.38,0,1);outer=smooth((t-.79)/.15);tip=smooth((t-.94)/.06);crest=np.sum(weights*np.array([.35,.20,.26,.31,.22])[:,None,None],axis=0)
 uniform=.60*np.sin(np.pi*u)**1.5-crest*outer+.37*tip
 p[:,:,2]-=uniform
 cx,cy=((201,280) if i==0 else (1120,846));center=np.array([(cx-627)*.0944206008583691,(628-cy)*.0944206008583691])
 delta=p[:,:,:2]-center;radius=np.linalg.norm(delta,axis=2);unit=delta/np.maximum(radius[:,:,None],1e-10)
 old_angle=1.55 if i==0 else 2.56;angle=1.74 if i==0 else 2.82;width=.16 if i==0 else .25
 old_a=np.arctan2(np.sin(theta-old_angle),np.cos(theta-old_angle));oldw=np.exp(-(old_a/(.19 if i==0 else .21))**2);roll=smooth((t-.82)/.18)
 # Undo the particular V19 radial/lift recipe, then replace the whole face.
 radius+=(2.05 if i==0 else 1.30)*oldw*roll;p[:,:,2]-=(1.20 if i==0 else .80)*oldw*roll
 stations=[0,.62,.76,.85,.92,1]
 flow_angle=PchipInterpolator(stations,[angle-.12,angle-.12,angle-.09,angle-.04,angle,angle])(t)
 a=np.arctan2(np.sin(theta-flow_angle),np.cos(theta-flow_angle));w=np.exp(-(a/width)**2)
 rd=[0,0,.15,.55,-.70,-2.0] if i==0 else [0,0,.20,.55,-.50,-1.45]
 zd=[0,0,.15,.45,1.0,.75] if i==0 else [0,0,.15,.45,.95,.70]
 radius+=w*PchipInterpolator(stations,rd)(t)
 # Different lateral faces across the rolled terminal, not a spherical knob.
 lateral=np.clip(a/width,-1,1);p[:,:,2]+=w*PchipInterpolator(stations,zd)(t)*(1+.18*lateral)
 p[:,:,:2]=center+radius[:,:,None]*unit
 surface=tm.Trimesh(p.reshape(-1,3),faces,process=False);np.savez_compressed(OUT/f'flower-{i+1}-authored-middle.npz',vertices=surface.vertices,faces=surface.faces)
 if SURFACE_ONLY:mesh=surface;mesh.export(OUT/f'flower-{i+1}-open-middle.ply');closure={'status':'Open middle-surface artist study only'}
 else:
  from thicken_carved_surface import distance_skin
  from remove_false_bottom_rails import manifold,native
  mesh,closure=distance_skin(surface,.64,pitch=.065,surface_step=.055)
  np.savez_compressed(OUT/f'flower-{i+1}-raw-solid.npz',vertices=mesh.vertices,faces=mesh.faces)
  mesh=native(manifold(mesh).simplify(.00001));np.savez_compressed(OUT/f'flower-{i+1}-final-solid.npz',vertices=mesh.vertices,faces=mesh.faces)
  import io
  serialized=mesh.export(file_type='stl');check=tm.load(io.BytesIO(serialized),file_type='stl',process=False);uv,inv=np.unique(check.vertices,axis=0,return_inverse=True);check=tm.Trimesh(uv,inv[check.faces],process=False);closure['exact_float32_stl_indexed']={'watertight':bool(check.is_watertight),'is_volume':bool(check.is_volume),'winding_consistent':bool(check.is_winding_consistent),'zero_area_faces':int(np.count_nonzero(check.area_faces==0))};assert check.is_volume and not np.count_nonzero(check.area_faces==0),closure; (OUT/f'flower-{i+1}-continuous-corolla.stl').write_bytes(serialized)
 display=tm.Trimesh(mesh.vertices,np.vstack([mesh.faces,mesh.faces[:,::-1]]),process=False) if SURFACE_ONLY else mesh
 cap=tm.load(ROOT/f'build/botanical-carved-centres-v4-2026-11-23/flower-{i+1}-seedhead.stl')
 fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=170)
 for ax,(name,e,a,l) in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('underside',-30,-65,None),('low side',5,-90,None)]):
  render(ax,[(display,np.array([.6]*3)),(cap,np.array([.6]*3))],e,a,width=1100,light_direction=l,relief_shadows=False);ax.set_title(name)
 fig.suptitle(f"Principal {i+1} · V21 {'OPEN SURFACE' if SURFACE_ONLY else 'closed solid'} turn study · UNAPPROVED");fig.tight_layout();fig.savefig(OUT/f'flower-{i+1}-actual-views.png');plt.close(fig)
 records.append({'flower':i+1,'frozen_middle_input':str(path),'input_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'uniform_crest_recipe_removed':True,'whole_lower_face':{'angle_radians':angle,'angular_half_width':width,'source_localization':'FUL narrow lower-left return174–199/351–388; FLR lower-left face1029–1065/848–892','curved_flow_angle_stations_rad':[angle-.12,angle-.12,angle-.09,angle-.04,angle,angle],'radial_stations':stations,'radial_delta_mm':rd,'z_delta_mm':zd,'unequal_lateral_factor':.18},'closure':closure})
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED artistic returned-face study','whole_source_boundary_is_a_proposal_not_cutting_authority':True,'changes':records,'printed':False,'published':False},indent=2)+'\n')

(OUT/'generator.py').write_bytes((ROOT/'source/study_botanical_principal_turns_v20.py').read_bytes())
