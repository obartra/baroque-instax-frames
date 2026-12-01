"""Intrinsic whole-blade coordinates for explicitly posed carved laminas.

Positive graph-Laplacian coordinates avoid global RBF oscillations at tight
turns. Geometry remains the complete authored/source-proposed XY domain; Z is
an explicit longitudinal/unequal cross-section pose, never source brightness.
"""
import numpy as np,trimesh as tm,shapely
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.spatial import cKDTree
from scipy.optimize import isotonic_regression
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import splu
from volumetric_carving_primitives import rounded_height_lamina

def harmonic_blade(poly,spine_xyz,left,right,skin=.65,area=.003):
 edge=np.asarray(poly.exterior.coords);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(edge,axis=0),axis=1))];edge=CubicSpline(d,edge,bc_type='periodic')(np.linspace(0,d[-1],1400,endpoint=False));poly=shapely.Polygon(edge);assert poly.is_valid
 xy,ff=tm.creation.triangulate_polygon(poly,engine='triangle',triangle_args=f'pq20a{area}');surface=tm.Trimesh(np.c_[xy,np.zeros(len(xy))],ff,process=False);edges=surface.edges_unique;counts=np.bincount(surface.edges_unique_inverse);boundary_edges=edges[counts==1];boundary=np.unique(boundary_edges);N=len(xy)
 # Order the actual triangulation boundary, retaining all visible lobe edges.
 adj={}
 for a,b in boundary_edges:adj.setdefault(int(a),[]).append(int(b));adj.setdefault(int(b),[]).append(int(a))
 assert all(len(v)==2 for v in adj.values());start=int(boundary[0]);walk=[start];last=-1;now=start
 while True:
  options=adj[now];nxt=options[0] if options[0]!=last else options[1]
  if nxt==start:break
  walk.append(nxt);last,now=now,nxt
 assert len(walk)==len(boundary);walk=np.array(walk)
 spine=np.asarray(spine_xyz,float);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(spine[:,:2],axis=0),axis=1))];k/=k[-1];curve=PchipInterpolator(k,spine,axis=0);ts=np.linspace(0,1,1800);path=curve(ts);tree=cKDTree(path[:,:2]);_,nearest=tree.query(xy)
 root=int(np.argmin(np.linalg.norm(xy[walk]-spine[0,:2],axis=1)));walk=np.roll(walk,-root);tip=int(np.argmin(np.linalg.norm(xy[walk]-spine[-1,:2],axis=1)))
 assert tip>0;chains=[walk[:tip+1],np.r_[walk[0],walk[:tip-1:-1]]];bu=np.zeros(N);bv=np.zeros(N)
 for sign,chain in zip([-1.,1.],chains):
  values=ts[nearest[chain]].copy();values[0]=0.;values[-1]=1.;values=isotonic_regression(values,increasing=True).x;values[0]=0.;values[-1]=1.;bu[chain]=values;bv[chain]=sign
 bv[walk[0]]=0;bv[walk[tip]]=0
 # Anchor the longitudinal chart to the interior source-direction path. This
 # gives an intrinsic coordinate at C-returns, where nearest-spine charts jump.
 sample_t=np.linspace(.002,.998,max(30,int(np.sum(np.linalg.norm(np.diff(spine[:,:2],axis=0),axis=1))/.075)))
 curve_xy=curve(sample_t)[:,:2]
 triangle_polys=shapely.polygons(xy[ff]);tree_tri=shapely.STRtree(triangle_polys);pairs=tree_tri.query(shapely.points(curve_xy),predicate='covered_by')
 chosen={}
 for row,face_id in pairs.T:chosen.setdefault(int(row),int(face_id))
 selected=np.array(sorted(chosen));faceids=np.array([chosen[int(i)] for i in selected]);target_u=sample_t[selected]
 abc=xy[ff[faceids]];rel=curve_xy[selected]-abc[:,2];a0=abc[:,0]-abc[:,2];b0=abc[:,1]-abc[:,2];den=a0[:,0]*b0[:,1]-b0[:,0]*a0[:,1]
 wa=(rel[:,0]*b0[:,1]-b0[:,0]*rel[:,1])/den;wb=(a0[:,0]*rel[:,1]-rel[:,0]*a0[:,1])/den;bary=np.c_[wa,wb,1-wa-wb]
 assert bary.min()>-1e-8 and bary.max()<1+1e-8
 A=coo_matrix((bary.ravel(),(np.repeat(np.arange(len(selected)),3),ff[faceids].ravel())),shape=(len(selected),N)).tocsr()
 known=boundary;free=np.setdiff1d(np.arange(N),known)
 # Piecewise-linear finite-element Dirichlet energy: cotangent weights
 # depend on the actual triangle angles, not irregular vertex degree.
 tri=xy[ff];ab=tri[:,1]-tri[:,0];ac=tri[:,2]-tri[:,0];twice=np.abs(ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]);assert twice.min()>0
 rows=[];cols=[];weights=[]
 for j in range(3):
  a=(j+1)%3;b=(j+2)%3;aa=tri[:,a]-tri[:,j];bb=tri[:,b]-tri[:,j];cot=np.sum(aa*bb,axis=1)/twice/2
  rows.extend([ff[:,a],ff[:,b]]);cols.extend([ff[:,b],ff[:,a]]);weights.extend([cot,cot])
 W=coo_matrix((np.concatenate(weights),(np.concatenate(rows),np.concatenate(cols))),shape=(N,N)).tocsr()
 # Constrained Delaunay interior cotangent sums should be positive. Only
 # boundary edges can be negative; they have both endpoints fixed.
 free_edge=W[free][:,free];assert free_edge.data.min()>-1e-8
 L=diags(np.asarray(W.sum(axis=1)).ravel())-W
 # Continuous barycentric curve constraints avoid snapping the anatomical
 # spine to alternating vertices, which imprints a zigzag ridge in the skin.
 C=A[:,free];D=A[:,known];penalty=25.
 factor=splu((L[free][:,free]+penalty*(C.T@C)).tocsc())
 u=bu.copy();v=bv.copy()
 u[free]=factor.solve(-L[free][:,known]@bu[known]+penalty*C.T@(target_u-D@bu[known]))
 v[free]=factor.solve(-L[free][:,known]@bv[known]-penalty*C.T@(D@bv[known]))
 assert u.min()>-.002 and u.max()<1.002 and abs(v).max()<1.002,(u.min(),u.max(),abs(v).max())
 # The author controls front/back bends and unequal blade faces explicitly.
 z=PchipInterpolator(k,spine[:,2])(u)+PchipInterpolator(k,left)(u)*np.maximum(-v,0)**1.5+PchipInterpolator(k,right)(u)*np.maximum(v,0)**1.5
 z+=.20*np.exp(-(v/.28)**2)*np.sin(np.pi*u)**.8+.32*np.sin(np.pi*abs(v))**1.4*np.sin(np.pi*u)**.8
 mesh=rounded_height_lamina(np.c_[xy,z],ff,skin)
 return mesh,{'construction':'Cotangent FEM intrinsic harmonic U/V whole-blade chart + explicit authored longitudinal and unequal transverse sections; no RBF or source shading','spine_xyz_mm':spine.tolist(),'left_sections_mm':list(left),'right_sections_mm':list(right),'chart_boundary':'two ordered source-domain walks root-to-tip, isotonic nearest-direction boundary parameter; no XY mask changed','continuous_barycentric_curve_constraints':len(selected),'curve_constraint_method':'Soft continuous barycentric FEM rows, no snapped anatomical path','max_curve_u_residual':float(abs(A@u-target_u).max()),'max_curve_v_residual':float(abs(A@v).max()),'u_range':[float(u.min()),float(u.max())],'v_range':[float(v.min()),float(v.max())],'author_z_range':[float(z.min()),float(z.max())],'skin_nominal_vertical_mm':skin,'physical_calibration':False},(xy,ff,u,v,z)
