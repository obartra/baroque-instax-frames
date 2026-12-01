"""Secondary carving transfer over an explicitly authored primary leaf.

This is an experiment, not a claim that image-derived legacy relief is carving
truth. Actual legacy surface geometry contributes only bounded local residual;
the reviewed 3D primary pose controls the broad blade. All three actual meshes
are shown for critique, including adverse-light and underside evidence.
"""
import json,hashlib
import numpy as np,trimesh as tm,shapely,manifold3d as md
from scipy.interpolate import LinearNDInterpolator,RBFInterpolator
from scipy.ndimage import gaussian_filter,map_coordinates
from paths import ROOT
from build_catalog import extrude
from remove_false_bottom_rails import manifold,native
from volumetric_carving_primitives import rounded_height_lamina
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-carving-transfer-CL-v1-2026-11-23';OUT.mkdir(exist_ok=True)
PRIMARY=ROOT/'build/botanical-body-blade-studies-v7-2026-11-22/CL-E1';rec=json.loads((PRIMARY/'study.json').read_text());(OUT/'authored-primary-study.json').write_bytes((PRIMARY/'study.json').read_bytes());poly=shapely.Polygon(rec['source_trace']['outline_mm_xy'])
OLD=ROOT/'build/continuous-rim-2026-11-22/botanical-garland/front-ornament.stl';old=tm.load(OLD);clip=native(manifold(old)^manifold(extrude(poly,.67,15)));clip.export(OUT/'legacy-source-leaf-crop.stl');surface=clip.submesh([np.flatnonzero(clip.face_normals[:,2]>1e-6)],append=True,repair=False);surface.remove_unreferenced_vertices();p=surface.vertices.copy();f=surface.faces.copy()
# Sample native secondary folds into a masked Cartesian field solely to
# separate them from its old broad height interpretation. No image pixels.
interp=LinearNDInterpolator(p[:,:2],p[:,2]);step=.07;x=np.arange(poly.bounds[0]-.4,poly.bounds[2]+.4,step);y=np.arange(poly.bounds[1]-.4,poly.bounds[3]+.4,step);xx,yy=np.meshgrid(x,y,indexing='ij');field=interp(xx,yy);valid=np.isfinite(field);sigma=.70/step;blur=gaussian_filter(np.nan_to_num(field),sigma)/np.maximum(gaussian_filter(valid.astype(float),sigma),1e-8);smooth=map_coordinates(blur,[(p[:,0]-x[0])/step,(p[:,1]-y[0])/step],order=1,mode='nearest');residual=p[:,2]-smooth
primary=tm.load(PRIMARY/'isolated-master.stl');xy,ids=np.unique(primary.vertices[:,:2],axis=0,return_inverse=True);z=np.bincount(ids,weights=primary.vertices[:,2])/np.bincount(ids);macro=LinearNDInterpolator(xy,z)(p[:,:2]);outside=~np.isfinite(macro)
if outside.any():
 notes=rec['authored_pose'];rbf=RBFInterpolator(np.array(notes['surface_control_xy_mm']),np.array(notes['surface_control_z_mm']),kernel='thin_plate_spline',smoothing=.018);macro[outside]=rbf(p[outside,:2])
# Explicit bounded transfer study, NOT texture used as approval of a weak pose.
residual=np.clip(residual,-.32,.32)*.75;p[:,2]=macro+residual
mesh=rounded_height_lamina(p,f,.55);mesh.export(OUT/'new-authored-leaf-with-secondary-folds.stl')
fig,axs=plt.subplots(3,4,figsize=(18,13),dpi=160)
for row,m,label in zip(axs,[clip,primary,mesh],['Legacy actual crop: no inherited approval','Authored V7 primary control','V1 secondary-fold transfer over authored primary']):
 for ax,(e,a,l) in zip(row,[(90,-90,None),(25,-120,None),(90,-90,[.94,0,.342]),(-25,-65,None)]):render(ax,[(m,np.array([.6]*3))],e,a,width=1000,light_direction=l,relief_shadows=False);ax.set_title(label)
fig.suptitle('Actual geometry comparison · CL-E1 only · UNAPPROVED transfer study');fig.tight_layout();fig.savefig(OUT/'actual-volume-comparison.png');plt.close(fig)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED conservation/transfer experiment, not whole carving acceptance','legacy_native_sha256':hashlib.sha256(OLD.read_bytes()).hexdigest(),'primary_native_sha256':hashlib.sha256((PRIMARY/'isolated-master.stl').read_bytes()).hexdigest(),'primary_broad_pose_author_controls_preserved':True,'secondary_source':'actual native legacy top triangles, originally relief-derived; no historical depth authority','lowpass_sigma_mm':.70,'clipped_secondary_residual_mm':[-.32,.32],'residual_weight':.75,'outside_primary_linear_interpolation_vertices':int(outside.sum()),'fallback_author_rbf_not_legacy_z':True,'mesh_sha256':hashlib.sha256((OUT/'new-authored-leaf-with-secondary-folds.stl').read_bytes()).hexdigest(),'printed':False},indent=2)+'\n');print('TRANSFER STUDY COMPLETE',flush=True)
