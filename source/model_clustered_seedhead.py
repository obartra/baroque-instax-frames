"""Source-envelope centre study with individually formed interlocking scales.

Explicit convex primary cap and unequal polygonal scale volumes; no image depth,
normal map, circular badge or regular particle rows. Artistic review is pending.
"""
import json
import numpy as np,shapely,trimesh as tm,manifold3d as md
from scipy.spatial import Delaunay,Voronoi,SphericalVoronoi
from paths import ROOT
from remove_false_bottom_rails import manifold,native

def triangulated_volume(poly,upper,lower,step=.12):
 exterior=np.array(poly.exterior.coords[:-1]);boundary=[]
 for a,b in zip(exterior,np.roll(exterior,-1,axis=0)):
  count=max(1,int(np.ceil(np.linalg.norm(b-a)/step)))
  boundary.extend(a+(b-a)*np.linspace(0,1,count,endpoint=False)[:,None])
 bounds=poly.bounds;xx,yy=np.meshgrid(np.arange(bounds[0],bounds[2]+step,step),np.arange(bounds[1],bounds[3]+step,step));grid=np.c_[xx.ravel(),yy.ravel()];grid=grid[shapely.contains_xy(poly,grid[:,0],grid[:,1])]
 xy=np.unique(np.round(np.vstack([boundary,grid]),10),axis=0);faces=Delaunay(xy).simplices
 faces=faces[shapely.contains_xy(poly.buffer(1e-8),xy[faces].mean(axis=1)[:,0],xy[faces].mean(axis=1)[:,1])]
 mesh=tm.creation.extrude_triangulation(xy,faces,1.);v=np.array(mesh.vertices,copy=True);is_top=v[:,2]>.5
 v[:,2]=np.where(is_top,upper(v[:,:2]),lower(v[:,:2]));mesh.vertices=v;mesh.fix_normals();assert mesh.is_volume
 return mesh

def clustered_seedhead(i,out,method='spherical',trace_override=None):
 trace=trace_override if trace_override is not None else json.loads((ROOT/'quality/sculptural-target-botanical-2026-11-22/candidate-v5/centre-fold-target.json').read_text())['centres'][i]
 poly=shapely.Polygon(trace['world_polygon_xy_mm']);center=np.array(poly.centroid.coords[0]);outline=np.array(poly.exterior.coords[:-1]);delta=outline-center;a=np.arctan2(delta[:,1],delta[:,0]);rr=np.linalg.norm(delta,axis=1);o=np.argsort(a);a=a[o];rr=rr[o]
 def rho(xy):
  d=xy-center;theta=np.arctan2(d[:,1],d[:,0]);R=np.interp(theta,np.r_[a[-1]-2*np.pi,a,a[0]+2*np.pi],np.r_[rr[-1],rr,rr[0]])
  return np.clip(np.linalg.norm(d,axis=1)/R,0,1)
 z0,height=trace.get('proposed_3d_cap_mm',(5.16,3.00) if i==0 else (4.85,2.56))
 def dome(xy):
  r=rho(xy);theta=np.arctan2(xy[:,1]-center[1],xy[:,0]-center[0]);return z0+height*np.maximum(1-r*r,0)**.66+.08*np.sin(theta*3+.4)*r*(1-r)
 core=triangulated_volume(poly,lambda p:dome(p)-.13,lambda p:(z0-.28)+.25*(1-rho(p)**2),.15)
 if method in ['spherical','local-rounded','carved-full','graded-carved']:return spherical_scales(i,out,trace,poly,center,a,rr,z0,height,core,local_rounded=method=='local-rounded',carved_full=method in ['carved-full','graded-carved'],graded=method=='graded-carved')
 rng=np.random.default_rng(8901+i);points=[];bounds=poly.bounds
 for _ in range(12000):
  p=rng.uniform(bounds[:2],bounds[2:]);size=.50+.15*(.5+.5*np.sin(p[0]*1.1+p[1]*.6))
  if not poly.contains(shapely.Point(p)) or any(np.linalg.norm(p-q)<size for q in points):continue
  points.append(p)
 # Distant guard sites bound the outer cells without becoming ornament.
 points=np.array(points);guard=center+np.array([[x,y] for x in [-30,0,30] for y in [-30,0,30] if x or y]);vor=Voronoi(np.vstack([points,guard]));parts=[core];records=[]
 for j,p in enumerate(points):
  ids=vor.regions[vor.point_region[j]]
  if -1 in ids or not ids:continue
  cell=shapely.Polygon(vor.vertices[ids]).intersection(poly).buffer(-.026,join_style=1)
  if cell.is_empty or cell.area<.035 or cell.geom_type!='Polygon':continue
  cell=cell.buffer(.018,join_style=1);maxd=max(np.linalg.norm(np.array(cell.exterior.coords)-np.array(cell.centroid.coords[0]),axis=1));cc=np.array(cell.centroid.coords[0]);rise=rng.uniform(.18,.36)
  def upper(xy):
   distance=shapely.distance(shapely.points(xy),cell.boundary);bulge=np.sin(np.clip(distance/(maxd*.8),0,1)*np.pi/2)**.75
   return dome(xy)+rise*bulge
  scale=triangulated_volume(cell,upper,lambda xy:dome(xy)-.28,.10);parts.append(scale);records.append({'cell_polygon_mm':list(cell.exterior.coords),'rise_mm':rise})
 mesh=native(md.Manifold.batch_boolean([manifold(p) for p in parts],md.OpType.Add));mesh.export(out/f'flower-{i+1}-seedhead.stl')
 (out/f'flower-{i+1}-scale-contract.json').write_text(json.dumps({'source_envelope':trace,'construction':'Individually convex unequal interlocking scales over explicit primary cap; no particle rows','scales':records,'source_hidden_z_uncertain':True,'approved':False},indent=2)+'\n')
 return mesh

def spherical_scales(i,out,trace,poly,center,a,rr,z0,height,core,local_rounded=False,carved_full=False,graded=False):
 """Scale cells follow real cap area, avoiding long stretched skirt cells."""
 def mapping(u):
  theta=np.arctan2(u[:,1],u[:,0]);R=np.interp(theta,np.r_[a[-1]-2*np.pi,a,a[0]+2*np.pi],np.r_[rr[-1],rr,rr[0]])
  return np.c_[center+u[:,:2]*R[:,None],z0+height*np.maximum(u[:,2],0)**1.32]
 def normal(u):
  s=np.cross(u,[0.,0.,1.]);bad=np.linalg.norm(s,axis=1)<1e-8;s[bad]=[1,0,0];s/=np.linalg.norm(s,axis=1,keepdims=True);t=np.cross(u,s)
  eps=1e-4
  def move(v):q=u+eps*v;q/=np.linalg.norm(q,axis=1,keepdims=True);return mapping(q)
  n=np.cross(move(s)-move(-s),move(t)-move(-t));n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12);n[n[:,2]<0]*=-1;return n
 rng=np.random.default_rng(12120+i);sites=[];world=[]
 for _ in range(18000):
  theta=rng.uniform(0,2*np.pi);z=rng.uniform(.015,1);r=np.sqrt(1-z*z);u=np.array([r*np.cos(theta),r*np.sin(theta),z]);p=mapping(u[None,:])[0]
  # Deliberately unequal scale territories, judged as primary form later.
  separation=(.86+.23*(.5+.5*np.sin(theta*2.3+z*4.7))) if carved_full else (.55+.19*(.5+.5*np.sin(theta*2.3+z*4.7)))
  if graded:separation=(.47+.70*(1-z)**1.15)*trace.get('scale_spacing_multiplier',1.)
  if world and np.min(np.linalg.norm(np.array(world)-p,axis=1))<separation:continue
  sites.append(u);world.append(p)
 sites=np.array(sites);guard=np.array([[np.sqrt(.75)*np.cos(th),np.sqrt(.75)*np.sin(th),-.5] for th in np.linspace(0,2*np.pi,24,endpoint=False)]+[[0,0,-1]])
 vor=SphericalVoronoi(np.vstack([sites,guard]));vor.sort_vertices_of_regions();parts=[core];records=[];originals=[core]
 if local_rounded or carved_full:
  core.export(out/f'flower-{i+1}-original-core.stl');np.savez_compressed(out/f'flower-{i+1}-original-core.npz',vertices=core.vertices,faces=core.faces)
 targets=np.array([[194,294],[210,289],[202,303]] if i==0 else [[1104,861],[1125,858],[1141,861]],float)
 targets=np.c_[(targets[:,0]-627)*.0944206008583691,(628-targets[:,1])*.0944206008583691]
 selected=set(np.argmin(np.linalg.norm(np.array(world)[:,None,:2]-targets[None,:,:],axis=2),axis=0).tolist()) if local_rounded else set()
 def scale_mesh(u,border,rise,refined=False):
  if refined:
   # Round the physical polygon corners with quadratic arcs wholly within
   # each territory. This is new 3D surface, not a normal/shading change.
   curved=[]
   for prev,p,nex in zip(np.roll(border,1,axis=0),border,np.roll(border,-1,axis=0)):
    start=(prev+p)/2;end=(p+nex)/2
    for t in np.linspace(0,1,10,endpoint=False):curved.append((1-t)**2*start+2*(1-t)*t*p+t*t*end)
   border=np.array(curved);border/=np.linalg.norm(border,axis=1,keepdims=True)
  rings=np.linspace(0,1,17)[1:] if refined else [.25,.50,.75,1.]
  unit=[u];fractions=[0.]
  for s in rings:
   ring=(1-s)*u+s*border;ring/=np.linalg.norm(ring,axis=1,keepdims=True);unit.extend(ring);fractions.extend([s]*len(border))
  unit=np.array(unit);fraction=np.array(fractions);base=mapping(unit);n=normal(unit)
  top=base+n*(.025+rise*np.cos(fraction*np.pi/2)**1.25)[:,None];bottom=base-n*.26
  count=len(border);faces=[]
  for k in range(count):faces.append([0,1+k,1+(k+1)%count])
  for layer in range(len(rings)-1):
   x=1+layer*count;y=x+count
   for k in range(count):l=(k+1)%count;faces.extend([[x+k,y+k,y+l],[x+k,y+l,x+l]])
  ff=np.array(faces);N=len(top);faces=[ff,ff[:,::-1]+N];outer=np.arange(1+(len(rings)-1)*count,1+len(rings)*count)
  for p,q in zip(outer,np.roll(outer,-1)):faces.extend([[[p,q,q+N],[p,q+N,p+N]]])
  mesh=tm.Trimesh(np.vstack([top,bottom]),np.vstack(faces),process=False);mesh.fix_normals();assert mesh.is_volume
  return mesh
 for j,u in enumerate(sites):
  border=vor.vertices[vor.regions[j]];clipped=[]
  for p,q in zip(border,np.roll(border,-1,axis=0)):
   if p[2]>=0:clipped.append(p)
   if (p[2]>=0)!=(q[2]>=0):
    c=p+(q-p)*(-p[2]/(q[2]-p[2]));c/=np.linalg.norm(c);clipped.append(c)
  if len(clipped)<3:continue
  border=np.array(clipped);border=.982*border+.018*u;border/=np.linalg.norm(border,axis=1,keepdims=True)
  rise=rng.uniform(.19,.37)
  if graded:rise=.10+.20*(1-u[2])**.8
  original=scale_mesh(u,border,rise);originals.append(original)
  mesh=scale_mesh(u,border,rise,True) if j in selected or carved_full else original;parts.append(mesh)
  import hashlib
  record={'site_unit':u.tolist(),'cell_spherical_border':border.tolist(),'convex_rise_mm':rise,'local_rounded_revision':j in selected,'whole_new_anatomical_study':carved_full,'original_triangles_sha256':hashlib.sha256(original.triangles.tobytes()).hexdigest(),'triangles_sha256':hashlib.sha256(mesh.triangles.tobytes()).hexdigest()}
  if carved_full:
   mesh.export(out/f'flower-{i+1}-scale-{j:03d}.stl')
   np.savez_compressed(out/f'flower-{i+1}-scale-{j:03d}.npz',vertices=mesh.vertices,faces=mesh.faces)
  if local_rounded:
   original.export(out/f'flower-{i+1}-original-scale-{j:03d}.stl')
   np.savez_compressed(out/f'flower-{i+1}-original-scale-{j:03d}.npz',vertices=original.vertices,faces=original.faces)
   component=out/f'flower-{i+1}-scale-{j:03d}.stl';mesh.export(component)
   if j not in selected:assert record['original_triangles_sha256']==record['triangles_sha256']
  records.append(record)
 if local_rounded:
  import hashlib
  control=native(md.Manifold.batch_boolean([manifold(p) for p in originals],md.OpType.Add))
  original_path=out/f'flower-{i+1}-v11-reconstructed-control.stl';control.export(original_path)
  assert hashlib.sha256(original_path.read_bytes()).hexdigest()==hashlib.sha256((ROOT/f'build/volumetric-botanical-v11-2026-11-22/flower-{i+1}-seedhead.stl').read_bytes()).hexdigest(),'V11 component reconstruction changed'
 mesh=native(md.Manifold.batch_boolean([manifold(p) for p in parts],md.OpType.Add));mesh.export(out/f'flower-{i+1}-seedhead.stl')
 (out/f'flower-{i+1}-scale-contract.json').write_text(json.dumps({'source_envelope':trace,'construction':'Unequal convex interlocking scales tessellated on the actual 3D cap, not XY-projected dots or stretched flat cells','scales':records,'hidden_z_inferred':True,'approved':False},indent=2)+'\n')
 return mesh
