"""Intentional leaf/shell volumes for source-traced studies, never print approval.

These primitives use authored outlines, spines, poses and overlap order. They do
not infer primary sculpture from image brightness or preserve an extrusion wall.
Every resulting motif still requires actual-mesh independent artistic review.
"""
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import PchipInterpolator

def rounded_height_lamina(vertices,faces,skin):
 """Paired curved skins with an inward semicircular free-edge section.

 Top and underside remain single valued in XY; no normal-offset crossings.
 The authored middle surface and full XY silhouette are retained. Actual
 normal thickness varies with slope and is not a manufacturing calibration.
 """
 p=np.asarray(vertices,float);ff=np.asarray(faces,int);surface=tm.Trimesh(p,ff,process=False)
 if np.median(surface.face_normals[:,2])<0:ff=ff[:,::-1];surface=tm.Trimesh(p,ff,process=False)
 counts=np.bincount(surface.edges_unique_inverse);edges=surface.edges_unique[counts==1];boundary=np.unique(edges)
 # A chord between two boundary vertices needs an interior sample; otherwise
 # upper and lower skins would share that entire internal edge at zero height.
 mask=np.zeros(len(p),bool);mask[boundary]=True
 bad=np.flatnonzero((counts>1)&mask[surface.edges_unique].all(axis=1));mid={};verts=list(p);thick=list(np.broadcast_to(np.asarray(skin).reshape(-1),(len(p),)))
 for edge_id in bad:
  a,b=surface.edges_unique[edge_id];mid[int(edge_id)]=len(verts);verts.append((p[a]+p[b])/2);thick.append((thick[a]+thick[b])/2)
 newfaces=[]
 for face,edge_ids in zip(ff,surface.faces_unique_edges):
  touched=any(int(e) in mid for e in edge_ids)
  if not touched and not mask[face].all():newfaces.append(face);continue
  center_id=len(verts);verts.append(p[face].mean(axis=0));thick.append(float(np.mean(np.asarray(skin).reshape(-1))) if np.asarray(skin).size==1 else np.mean(np.asarray(skin)[face]))
  ring=[]
  for j in range(3):
   a=int(face[j]);b=int(face[(j+1)%3]);ring.append(a)
   # faces_unique_edges order is library-specific; use the actual endpoints.
   candidates=[int(e) for e in edge_ids if set(surface.edges_unique[e])=={a,b}]
   if candidates and candidates[0] in mid:ring.append(mid[candidates[0]])
  newfaces.extend([[center_id,a,b] for a,b in zip(ring,np.roll(ring,-1))])
 p=np.asarray(verts);ff=np.asarray(newfaces,int);skin=np.asarray(thick);surface=tm.Trimesh(p,ff,process=False)
 counts=np.bincount(surface.edges_unique_inverse);edges=surface.edges_unique[counts==1];boundary=np.unique(edges)
 lines=shapely.MultiLineString(p[edges,:2].tolist());distance=shapely.distance(shapely.points(p[:,:2]),lines)
 radius=np.broadcast_to(np.asarray(skin).reshape(-1),(len(p),))/2
 h=np.sqrt(np.maximum(radius*radius-np.maximum(radius-distance,0)**2,0));h[boundary]=0
 inside=np.setdiff1d(np.arange(len(p)),boundary);lower_ids=np.arange(len(p));lower_ids[inside]=len(p)+np.arange(len(inside))
 top=p.copy();top[:,2]+=h;bottom=p[inside].copy();bottom[:,2]-=h[inside]
 mesh=tm.Trimesh(np.vstack([top,bottom]),np.vstack([ff,lower_ids[ff[:,::-1]]]),process=False);mesh.fix_normals();assert mesh.is_volume
 return mesh

def rounded_lamina_surface(vertices,faces,skin):
 """Close an unstructured curved sheet with actual round free edges."""
 surface=tm.Trimesh(vertices,faces,process=False)
 if np.median(surface.face_normals[:,2])<0:surface.invert()
 p=np.asarray(surface.vertices);normal=surface.vertex_normals;N=len(p);thickness=np.broadcast_to(np.asarray(skin).reshape(-1,1),(N,1));v=[p+normal*thickness/2,p-normal*thickness/2];ff=[surface.faces,surface.faces[:,::-1]+N]
 counts=np.bincount(surface.edges_unique_inverse);edges=surface.edges_unique[counts==1];adj={}
 for a,b in edges:adj.setdefault(int(a),[]).append(int(b));adj.setdefault(int(b),[]).append(int(a))
 assert all(len(x)==2 for x in adj.values()),'Non-simple free border'
 start=next(iter(adj));border=[start];last=None;current=start
 while True:
  options=adj[current];nxt=options[0] if options[0]!=last else options[1]
  if nxt==start:break
  border.append(nxt);last,current=current,nxt
 assert len(border)==len(edges)
 border=np.array(border);xy=p[border,:2]
 if np.sum(xy[:,0]*np.roll(xy[:,1],-1)-xy[:,1]*np.roll(xy[:,0],-1))<0:border=border[::-1]
 tangent=np.roll(p[border],-1,axis=0)-np.roll(p[border],1,axis=0);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);out=np.cross(tangent,normal[border]);out/=np.linalg.norm(out,axis=1,keepdims=True)
 rings=[border]
 for angle in np.linspace(0,np.pi,9)[1:-1]:
  rings.append(np.arange(len(border))+sum(len(a) for a in v));v.append(p[border]+thickness[border]/2*(np.cos(angle)*normal[border]+np.sin(angle)*out))
 rings.append(border+N)
 for a,b in zip(rings[:-1],rings[1:]):ff.extend([np.c_[a,np.roll(a,-1),np.roll(b,-1)],np.c_[a,np.roll(b,-1),b]])
 mesh=tm.Trimesh(np.vstack(v),np.vstack(ff),process=False);mesh.fix_normals();assert mesh.is_volume
 return mesh

def carved_lamina(poly,spine_xyz,side_pose,secondary_paths=(),skin=.55,continuous_spine=False,authored_surface=False):
 """Fixed complete XY domain, authored 3D spine/blades, no folded UV rows."""
 from scipy.interpolate import CubicSpline
 from scipy.spatial import Delaunay,cKDTree
 xy=np.array(poly.exterior.coords);distance=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))];edge=CubicSpline(distance,xy,bc_type='periodic')(np.linspace(0,distance[-1],900,endpoint=False));poly=shapely.Polygon(edge)
 step=.06 if authored_surface else .105
 bounds=poly.bounds;xx,yy=np.meshgrid(np.arange(bounds[0],bounds[2],step),np.arange(bounds[1],bounds[3],step));grid=np.c_[xx.ravel(),yy.ravel()];grid=grid[shapely.contains_xy(poly,grid[:,0],grid[:,1])];points=np.vstack([edge,grid])
 if side_pose.get('edge_section_sampling'):
  rings=[]
  for inset in [.015,.035,.065,.105,.16,.23,.30]:
   inner=poly.buffer(-inset)
   for part in ([inner] if inner.geom_type=='Polygon' else getattr(inner,'geoms',[])):
    if part.is_empty:continue
    line=part.exterior;u=np.linspace(0,line.length,max(20,int(line.length/.045)),endpoint=False);rings.extend([line.interpolate(v).coords[0] for v in u])
  if rings:points=np.unique(np.vstack([points,np.array(rings)]),axis=0)
 ff=Delaunay(points).simplices;centers=points[ff].mean(axis=1);ff=ff[shapely.contains_xy(poly.buffer(1e-7),centers[:,0],centers[:,1])]
 controls=np.array(spine_xyz);knots=np.r_[0,np.cumsum(np.linalg.norm(np.diff(controls[:,:2],axis=0),axis=1))] if side_pose.get('spine_parameterization')=='chord' else np.linspace(0,1,len(controls));knots=knots/knots[-1];curve=(CubicSpline(knots,controls,axis=0,bc_type='natural') if continuous_spine else PchipInterpolator(knots,controls,axis=0));tt=np.linspace(.0001,.9999,900);path=curve(tt);tree=cKDTree(path[:,:2]);_,ids=tree.query(points)
 tangent=curve.derivative()(tt)[:,:2];tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);normal=np.c_[-tangent[:,1],tangent[:,0]];lo=[];hi=[]
 for c,n in zip(path,normal):
  # The sampled spline boundary differs from its analytic cusp by microns.
  # This numerical query guard does not alter the actual meshed XY domain.
  lines=poly.buffer(.0002).intersection(shapely.LineString([c[:2]-n*100,c[:2]+n*100]));lines=list(lines.geoms) if hasattr(lines,'geoms') else [lines];valid=[x for x in lines if x.geom_type=='LineString' and x.distance(shapely.Point(c[:2]))<1e-5]
  if not valid:
   if authored_surface and side_pose.get('occluded_root_anchor_outside_visible_face') and len(lo)<int(.35*len(path)):
    # A source-visible face can begin beyond its concealed centre/root.
    # No domain is enlarged or spine clamped. Outside controls contribute
    # no samples to the fitted visible surface; actual attachment is pending.
    lo.append(0.);hi.append(0.);continue
   raise ValueError(('Spine outside blade',c))
  offsets=(np.array(valid[0].coords)-c[:2])@n;lo.append(offsets.min());hi.append(offsets.max())
 if authored_surface:
  from scipy.interpolate import RBFInterpolator
  # Fit the proposed primary anatomy to authored, continuous cross-sections.
  # This is a geometry surface, not a shader or photograph-derived relief.
  sample_t=np.linspace(.004,.996,48);cent=curve(sample_t);direction=curve.derivative()(sample_t)[:,:2];direction/=np.linalg.norm(direction,axis=1,keepdims=True);norm=np.c_[-direction[:,1],direction[:,0]]
  samples=[];values=[]
  for j,t0 in enumerate(sample_t):
   l=PchipInterpolator(knots,side_pose['left'])(t0);r=PchipInterpolator(knots,side_pose['right'])(t0)
   for s0 in np.linspace(-.96,.96,11):
    width=np.interp(t0,tt,np.array(lo) if s0<0 else np.array(hi));cross=abs(s0)*width
    p=cent[j,:2]+norm[j]*cross
    value=cent[j,2]+l*max(-s0,0)**1.6+r*max(s0,0)**1.6
    value+=side_pose.get('spine_rise',.32)*np.exp(-(cross/.55)**2)*np.sin(np.pi*t0)**.8
    value+=side_pose.get('blade_shoulder',.5)*np.sin(np.pi*abs(s0))**1.5*np.sin(np.pi*t0)**.8
    if poly.buffer(.005).contains(shapely.Point(p)):samples.append(p);values.append(value)
  xy_controls=np.array(samples);height_controls=np.array(values)
  z=RBFInterpolator(xy_controls,height_controls,kernel='thin_plate_spline',smoothing=.018)(points)
  if side_pose.get('primary_fanning'):
   # Source-specific lobe spines gather gradually into the main spine.
   # These are authored primary ridges/one-sided troughs, not texture/noise.
   for j,line in enumerate(secondary_paths):
    line=np.asarray(line);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))];c=CubicSpline(k,line,bc_type='natural');sample_t=np.linspace(0,k[-1],700);sample=c(sample_t);_,guess=cKDTree(sample).query(points);u=sample_t[guess]
    for _ in range(8):
     delta=c(u)-points;first=c(u,1);second=c(u,2);denom=np.sum(first*first+delta*second,axis=1);step=np.sum(delta*first,axis=1)/np.where(np.abs(denom)>1e-10,denom,1e-10);u=np.clip(u-np.clip(step,-.04,.04),0,k[-1])
    tangent=c(u,1);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);n=np.c_[-tangent[:,1],tangent[:,0]];cross=np.sum((points-c(u))*n,axis=1);v=u/k[-1];gather=np.sin(np.pi*v)**1.15
    width=[.56,.65,.49][j%3]*(.70+.30*np.sin(np.pi*v));rise=[.35,.27,.31][j%3]
    z+=rise*np.exp(-(cross/width)**2)*gather
    z-=[.10,.14,.09][j%3]*np.exp(-((cross+width*.90)/(.18+.03*j))**2)*gather
  mesh=(rounded_height_lamina if side_pose.get('closure')=='height' else rounded_lamina_surface)(np.c_[points,z],ff,skin)
  return mesh,{'spine_controls_mm':controls.tolist(),'side_pose':side_pose,'secondary_source_paths_mm':[np.asarray(p).tolist() for p in secondary_paths],'surface_method':'Thin-plate interpolation of authored 3D spine/cross-section controls, not source shading','surface_control_xy_mm':xy_controls.tolist(),'surface_control_z_mm':height_controls.tolist(),'interpolation_smoothing_study_parameter':.018,'complete_xy_domain':True,'skin_calibrated':False,'source_outline_smoothed_for_proposed_master':True}
 t=tt[ids].copy()
 # The coarse nearest sample is only an initial guess. Evaluate the true
 # continuous closest point: sampled ids otherwise imprint steps in both skins.
 d1=curve.derivative();d2=curve.derivative(2)
 for _ in range(10):
  delta=curve(t)[:,:2]-points;first=d1(t)[:,:2];second=d2(t)[:,:2]
  gradient=np.sum(delta*first,axis=1);hessian=np.sum(first*first+delta*second,axis=1)
  step=gradient/np.where(np.abs(hessian)>1e-9,hessian,1e-9)
  t=np.clip(t-np.clip(step,-.01,.01),.0001,.9999)
 actual=curve(t);tangent_actual=d1(t)[:,:2];tangent_actual/=np.linalg.norm(tangent_actual,axis=1,keepdims=True)
 normal_actual=np.c_[-tangent_actual[:,1],tangent_actual[:,0]]
 cross=np.sum((points-actual[:,:2])*normal_actual,axis=1)
 left_width=PchipInterpolator(tt,-np.array(lo))(t);right_width=PchipInterpolator(tt,np.array(hi))(t)
 s=cross/np.maximum(np.where(cross<0,left_width,right_width),.03);s=np.clip(s,-1,1)
 left=PchipInterpolator(knots,side_pose['left'])(t);right=PchipInterpolator(knots,side_pose['right'])(t)
 z=actual[:,2]+left*np.maximum(-s,0)**1.6+right*np.maximum(s,0)**1.6
 z+=side_pose.get('spine_rise',.32)*np.exp(-(cross/.55)**2)*np.sin(np.pi*t)**.8
 # Broad blade shoulders turn down before their free edge; unequal lobe poses
 # follow source-specified paths, not one repeating sinusoidal leaf stamp.
 z+=side_pose.get('blade_shoulder',.5)*np.sin(np.pi*np.abs(s))**1.5*np.sin(np.pi*t)**.8
 for j,line in enumerate(secondary_paths):
  line=np.asarray(line);dist=np.full(len(points),np.inf)
  for a,b in zip(line,line[1:]):
   direction=b-a;q=np.clip(((points-a)@direction)/(direction@direction),0,1)
   dist=np.minimum(dist,np.linalg.norm(points-(a+q[:,None]*direction),axis=1))
  z+=(.19+.045*(j%2))*np.exp(-(dist/(.68+.08*j))**2)*np.sin(np.pi*t)**.7
 mesh=rounded_lamina_surface(np.c_[points,z],ff,skin)
 return mesh,{'spine_controls_mm':controls.tolist(),'side_pose':side_pose,'secondary_source_paths_mm':[np.asarray(p).tolist() for p in secondary_paths],'complete_xy_domain':True,'skin_calibrated':False,'source_outline_smoothed_for_proposed_master':True}

def loft_leaf(poly,spine_xyz,knots=None,side_pose=None,skin=.65,resolution=(145,85)):
 """Curved lamina with independently posed sides and a tapering raised spine.

 `poly` is a complete source-traced blade, not a bbox. `spine_xyz` starts at its
 natural attachment and ends at its tip. Each normal section must meet one
 connected blade interval; ambiguous traces fail instead of filling a hull.
 `side_pose` contains explicit left/right heights at the same spine knots.
 """
 from model_volumetric_botanical import rounded_sheet
 controls=np.asarray(spine_xyz,float);knots=np.linspace(0,1,len(controls)) if knots is None else np.asarray(knots,float)
 ns,nt=resolution;t=np.linspace(.001,.999,ns);curve=PchipInterpolator(knots,controls,axis=0);path=curve(t);tangent=curve.derivative()(t)[:,:2];tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);normal=np.c_[-tangent[:,1],tangent[:,0]]
 s=np.linspace(-1,1,nt);points=[];diagnostic=[]
 if side_pose is None:raise ValueError('Left/right blade poses must be authored per motif')
 left_z=PchipInterpolator(knots,side_pose['left'])(t);right_z=PchipInterpolator(knots,side_pose['right'])(t)
 for j,(c,n) in enumerate(zip(path,normal)):
  line=shapely.LineString([c[:2]-n*100,c[:2]+n*100]);section=poly.intersection(line)
  if section.is_empty:raise ValueError(('Spine leaves traced blade',float(t[j]),c.tolist()))
  sections=list(section.geoms) if hasattr(section,'geoms') else [section]
  candidates=[a for a in sections if a.distance(shapely.Point(c[:2]))<1e-5 and a.geom_type=='LineString']
  if len(candidates)!=1:raise ValueError(('Ambiguous lamina interval',float(t[j]),len(candidates)))
  offsets=(np.array(candidates[0].coords)-c[:2])@n;lo,hi=offsets.min(),offsets.max()
  cross=np.where(s<0,-s*lo,s*hi);xy=c[:2]+cross[:,None]*n
  # A genuine spine, unequal concave blades and explicit edge turns. Secondary
  # vein positions remain authored data; no noise or texture substitutes form.
  z=c[2]+left_z[j]*np.maximum(-s,0)**1.45+right_z[j]*np.maximum(s,0)**1.45
  z+=side_pose.get('spine_rise',.32)*np.exp(-(cross/side_pose.get('spine_width',.55))**2)*np.sin(np.pi*t[j])**.7
  for vein in side_pose.get('veins',[]):
   centre=vein['t']+vein.get('bend',.035)*np.abs(cross)
   z-=vein.get('depth',.10)*np.exp(-((t[j]-centre)/vein.get('width',.028))**2)*(1-np.exp(-(cross/.55)**2))
  points.append(np.c_[xy,z]);diagnostic.append([float(t[j]),float(lo),float(hi)])
 points=np.array(points);thickness=skin*(.85+.15*np.cos(np.pi*t)[:,None]**2)*np.ones((1,nt))
 return rounded_sheet(points,thickness),{'sections_t_left_right_mm':diagnostic,'source_outline_area_mm2':poly.area,'spine_controls_mm':controls.tolist(),'side_pose':side_pose,'skin_calibrated':False}

def swept_branch(controls_xyz,widths,heights,samples=160,sides=64,profile='ellipse'):
 """An explicitly routed tapering branch; width/height are half axes."""
 controls=np.asarray(controls_xyz,float);t=np.linspace(0,1,samples);k=np.linspace(0,1,len(controls));path=PchipInterpolator(k,controls,axis=0)(t)
 tangent=np.gradient(path,axis=0);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);side=np.cross(tangent,[0,0,1]);side/=np.linalg.norm(side,axis=1,keepdims=True);up=np.cross(side,tangent)
 w=PchipInterpolator(k,widths)(t);h=PchipInterpolator(k,heights)(t);a=np.linspace(0,2*np.pi,sides,endpoint=False)
 axial=np.sin(a)[None,:]*np.ones((samples,1))
 if profile=='carved':
  front=np.maximum(np.sin(a),0);back=np.minimum(np.sin(a),0)
  axial=np.broadcast_to(front**.8+.70*back,(samples,sides)).copy()
  # One unequal longitudinal scoop beside the convex spine; no noise or pipe
  # texture. Its depth fades at natural attachment ends.
  axial-=.26*np.exp(-((np.cos(a)[None,:]-.32)/.20)**2)*front[None,:]*np.sin(np.pi*t[:,None])**.6
 ring=path[:,None,:]+side[:,None,:]*w[:,None,None]*np.cos(a)[None,:,None]+up[:,None,:]*h[:,None,None]*axial[:,:,None]
 v=ring.reshape(-1,3);faces=[];i=np.arange(sides);j=(i+1)%sides
 for q in range(samples-1):faces.extend([np.c_[q*sides+i,q*sides+j,(q+1)*sides+j],np.c_[q*sides+i,(q+1)*sides+j,(q+1)*sides+i]])
 v=np.vstack([v,path[0],path[-1]]);faces.extend([np.c_[np.full(sides,len(v)-2),j,i],np.c_[np.full(sides,len(v)-1),(samples-1)*sides+i,(samples-1)*sides+j]])
 mesh=tm.Trimesh(v,np.vstack(faces),process=False);mesh.fix_normals();assert mesh.is_volume
 return mesh
