"""Conservation-led body experiment with authored spines and carved undersides.

Native relief geometry is a starting mesh, not historical authority. Preserve
its integrated medium/fine carving, remove high contour columns by explicitly
carving the back, and evaluate the actual new volume from all ordinary views.
"""
import json,hashlib
import numpy as np,trimesh as tm,shapely,manifold3d as md
from scipy.interpolate import LinearNDInterpolator,CubicSpline
from scipy.spatial import cKDTree
from paths import ROOT
from remove_false_bottom_rails import manifold,native
from build_catalog import extrude
from critic_mesh_renderer import render
from render_utils import plt
OUT=ROOT/'build/botanical-sculpted-native-body-v1-2026-11-23';OUT.mkdir(exist_ok=True);B=ROOT/'build'
P=B/'continuous-rim-2026-11-22/botanical-garland/front-ornament.stl';old=tm.load(P);base=manifold(old);source_boundaries=json.loads((B/'volumetric-botanical-v15-2026-11-22/source-flower-boundaries.json').read_text());H=shapely.box(-39.137339055794,-27.145922746781,39.137339055794,27.523605150215)
from scipy.interpolate import splprep,splev
for flower in source_boundaries['flowers']:
 p=np.array(flower['outline_px']);sp,_=splprep(p.T,s=.15,per=True);p=np.array(splev(np.linspace(0,1,2000,endpoint=False),sp)).T;xy=np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691];region=shapely.Polygon(xy).buffer(.35);base=base-manifold(extrude(region,.67,15))
old=native(base);up=old.submesh([np.flatnonzero(old.face_normals[:,2]>1e-6)],append=True,repair=False)
# Native projected contours use the solid kernel rather than unioning hundreds
# of thousands of independent triangles in Python. Reconstruct nesting by parity.
contours=md.CrossSection(base.project().to_polygons(),md.FillRule.Positive).to_polygons();domain=shapely.Polygon()
for contour in contours:domain=domain.symmetric_difference(shapely.Polygon(contour))
domain=shapely.make_valid(domain);print('PROJECTED',len(contours),flush=True)
points,ids=np.unique(up.vertices[:,:2],axis=0,return_inverse=True);height=np.full(len(points),-np.inf);np.maximum.at(height,ids,up.vertices[:,2]);field=LinearNDInterpolator(points,height);nearest=cKDTree(points)
# Broad, source-specific spine/adjacent trough proposals. These alter primary
# curvature, not image normals or rendered shading. Roots taper into old body.
units=json.loads((ROOT/'quality/body-unit-contract-v2/proposed-body-units.json').read_text())['units'];features=[]
for f in units:
 if f.get('kind')!='INDIVIDUAL_BLADE_OR_ATTACHED_LOBED_BLADE' or 'spine_root_to_tip_px' not in f:continue
 p=np.array(f['spine_root_to_tip_px']);p=np.c_[(p[:,0]-627)*.0944206008583691,(628-p[:,1])*.0944206008583691];k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];c=CubicSpline(k,p,bc_type='natural');t=np.linspace(0,k[-1],800);sample=c(t);features.append((f['id'],c,t,cKDTree(sample)))
# Retain every domain component, including unresolved native remnants. No size
# deletion is an artistic substitute for identifying those components.
polys=[domain] if domain.geom_type=='Polygon' else [g for g in domain.geoms if g.geom_type=='Polygon'];meshes=[];fallback=0
for pi,poly in enumerate(polys):
 poly=poly.simplify(.0001,preserve_topology=True)
 xy,ff=tm.creation.triangulate_polygon(poly,engine='triangle',triangle_args='pq18a0.035');print('TRIANGULATED',pi,len(ff),flush=True)
 mesh=tm.creation.extrude_triangulation(xy,ff,1.);v=mesh.vertices.copy();p=v[:,:2];top=field(p);bad=~np.isfinite(top);fallback+=int(bad.sum())
 if bad.any():_,ix=nearest.query(p[bad]);top[bad]=height[ix]
 # Linear geometric resampling stays inside the native height envelope. The
 # rejected C1 interpolator overshot at near-coincident CSG cut vertices.
 top=np.maximum(top,.85)
 for ident,c,t,tree in features:
  distance,index=tree.query(p);u=t[index]/t[-1];tangent=c(t[index],1);tangent/=np.maximum(np.linalg.norm(tangent,axis=1,keepdims=True),1e-10);normal=np.c_[-tangent[:,1],tangent[:,0]];cross=np.sum((p-c(t[index]))*normal,axis=1);window=np.sin(np.pi*u)**1.3
  top+=.52*np.exp(-(cross/.75)**2)*window-.26*np.exp(-((cross+.80)/.52)**2)*window
 distance=shapely.distance(shapely.points(p),poly.boundary)
 thickness=.48+distance/np.tan(np.deg2rad(30));bottom=np.maximum(.68,top-thickness);v[:,2]=np.where(v[:,2]>.5,top,bottom);mesh.vertices=v;mesh.fix_normals()
 if not mesh.is_volume:
  mesh.export(OUT/f'debug-failed-component-{pi}.ply');raise ValueError({'component':pi,'watertight':mesh.is_watertight,'winding':mesh.is_winding_consistent,'volume':mesh.volume,'euler':mesh.euler_number,'bounds':mesh.bounds.tolist()})
 meshes.append(mesh);print('BODY COMPONENT',pi+1,len(polys),len(mesh.faces),flush=True)
body=tm.util.concatenate(meshes);body.export(OUT/'sculpted-medium-body.stl');parts=[body,tm.load(B/'continuous-rim-2026-11-22/botanical-garland/reference-rim.stl')]
for i in [1,2]:
 for p in [B/f'volumetric-botanical-v15-2026-11-22/flower-{i}-continuous-corolla.stl',B/f'botanical-carved-centres-v3-2026-11-22/flower-{i}-seedhead.stl',B/f'botanical-recarved-whole-study-v2-2026-11-23/flower-{i}-proposed-calyx.stl']:parts.append(tm.load(p))
mat=tm.load(B/'botanical-recarved-whole-study-v2-2026-11-23/gray-mat-reserve-only.stl');tm.util.concatenate(parts).export(OUT/'raw-whole-assembly.ply')
for name,e,a,l in [('front-clay',90,-90,None),('front-material',90,-90,None),('left-oblique',25,-120,None),('right-oblique',25,-60,None),('bottom-oblique',15,-90,None),('reverse-rake',90,-90,[.94,0,.342]),('underside',-30,-60,None)]:
 color=np.array([.075,.073,.070]) if name=='front-material' else np.array([.6]*3);scene=[(m,color) for m in parts]+[(mat,np.array([.47]*3) if name=='front-material' else np.array([.68]*3))];fig,ax=plt.subplots(figsize=(10,9),dpi=160);render(ax,scene,e,a,width=1500,light_direction=l,relief_shadows=False);ax.set_title('Botanical sculpted-body alternative · UNAPPROVED · '+name);fig.tight_layout();fig.savefig(OUT/f'{name}.png');plt.close(fig);print(name,flush=True)
(OUT/'study.json').write_text(json.dumps({'status':'UNAPPROVED primary/body conservation experiment','legacy_starting_mesh_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'legacy_depth_is_not_historical_authority':True,'source_primary_spines_authored':len(features),'author_ridge_mm':.52,'author_trough_mm':-.26,'lower_carving':'free-edge thickness .48mm + 2D boundary distance/tan(30deg); back floor .68. These are proposed artist sections, not calibration or overhang proof','native_components_retained':len(polys),'geometric_c1_resampling':'actual native top vertices, no image or rendering normal map','resampling_outside_fallback_count':fallback,'body_sha256':hashlib.sha256((OUT/'sculpted-medium-body.stl').read_bytes()).hexdigest(),'open_issues':['Native ownership remnants not hidden/deleted','Actual source anatomy and secondary flowers/buds require review','C1 overshoot/fold/thickness/collision not certified','No physical or toolpath checks'],'printed':False},indent=2)+'\n')
