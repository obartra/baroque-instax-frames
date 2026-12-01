"""Literal PL height-stock boundary extraction; no CSG/repair/tolerance.
Every input triangle and every zero/infinite/positive incidence is returned as
metadata. Exact binary64-coordinate identity only; no component/area cutoff.
"""
import numpy as np
from fractions import Fraction as F

def boundary_mesh(xy,triangles,lower,upper):
 xy=[list(p)for p in np.asarray(xy,float)];lo=list(map(float,lower));hi=list(map(float,upper));cross={};cross_exact=[];polys=[];zero=[];unresolved=[];source_poly=[]
 def crossing(a,b):
  key=tuple(sorted((int(a),int(b))))
  if key in cross:return cross[key]
  a,b=key;ha=F(hi[a])-F(lo[a]);hb=F(hi[b])-F(lo[b]);t=ha/(ha-hb);p=[(1-t)*F(xy[a][j])+t*F(xy[b][j])for j in range(2)];z=(1-t)*F(lo[a])+t*F(lo[b]);i=len(xy);xy.append(list(map(float,p)));lo.append(float(z));hi.append(float(z));cross[key]=i;cross_exact.append(dict(input_edge=key,output_vertex=i,t=str(t),exact_XY=list(map(str,p)),exact_Z=str(z)));return i
 for ti,ids in enumerate(np.asarray(triangles,int)):
  ids=list(map(int,ids))
  if not all(np.isfinite(lo[i])and np.isfinite(hi[i])for i in ids):unresolved.append(ti);continue
  hs=[F(hi[i])-F(lo[i])for i in ids];p=[]
  for j,a in enumerate(ids):
   k=(j+1)%3;b=ids[k]
   if hs[j]>=0:p.append(a)
   if hs[j]*hs[k]<0:p.append(crossing(a,b))
  # Remove only repeated adjacent IDENTICAL indices generated at exact zero.
  q=[]
  for v in p:
   if not q or q[-1]!=v:q.append(v)
  if len(q)>1 and q[0]==q[-1]:q.pop()
  if not any(v>0 for v in hs)or len(q)<3:zero.append(dict(source_triangle=ti,vertices=q,source_height_differences=list(map(str,hs))));continue
  area=sum(F(xy[a][0])*F(xy[b][1])-F(xy[b][0])*F(xy[a][1])for a,b in zip(q,q[1:]+q[:1]))
  if area<0:q.reverse()
  if area==0:zero.append(dict(source_triangle=ti,vertices=q,source_height_differences=list(map(str,hs)),positive_input_but_binary_output_zero_XY=True))
  polys.append(q);source_poly.append(ti)
 verts=[];bot={};top={}
 def indices(i):
  if i not in bot:
   bot[i]=len(verts);verts.append([*xy[i],lo[i]])
   if lo[i]==hi[i]:top[i]=bot[i]
   else:top[i]=len(verts);verts.append([*xy[i],hi[i]])
  return bot[i],top[i]
 faces=[];roles=[];edge={}
 for pi,q in enumerate(polys):
  for i in q:indices(i)
  for k in range(1,len(q)-1):faces.append([top[q[0]],top[q[k]],top[q[k+1]]]);roles.append([0,source_poly[pi]]);faces.append([bot[q[0]],bot[q[k+1]],bot[q[k]]]);roles.append([1,source_poly[pi]])
  for a,b in zip(q,q[1:]+q[:1]):edge.setdefault(tuple(sorted((a,b))),[]).append((a,b,source_poly[pi]))
 edge_issues=[];zero_walls=[]
 for key,entries in edge.items():
  if len(entries)==2:
   if entries[0][:2]==entries[1][:2]:edge_issues.append(dict(edge=key,entries=entries,status='SAME_ORIENTATION_INTERIOR_EDGE'))
   continue
  if len(entries)>2:edge_issues.append(dict(edge=key,entries=entries,status='MULTIPLE_INTERIOR_EDGE_INCIDENCE'));continue
  a,b,ti=entries[0];ba,ta=indices(a);bb,tb=indices(b)
  if ba==ta and bb==tb:zero_walls.append(dict(edge=key,source_triangle=ti,status='EXACT_ZERO_HEIGHT_BOUNDARY_LINE'));continue
  if ba==ta:faces.append([ba,bb,tb]);roles.append([2,ti])
  elif bb==tb:faces.append([ba,bb,ta]);roles.append([2,ti])
  else:faces.extend([[ba,bb,tb],[ba,tb,ta]]);roles.extend([[2,ti],[2,ti]])
 vertices=np.asarray(verts,float).reshape(-1,3);faces=np.asarray(faces,np.int64).reshape(-1,3);fxyz=vertices[faces];norm=np.cross(fxyz[:,1]-fxyz[:,0],fxyz[:,2]-fxyz[:,0]);zero_faces=np.flatnonzero((norm==0).all(axis=1))
 return dict(vertices=vertices,faces=faces,face_source_role=np.asarray(roles,np.int64),all_expanded_XY=np.asarray(xy),all_expanded_lower=np.asarray(lo),all_expanded_upper=np.asarray(hi),positive_polygon_source_triangles=np.asarray(source_poly,np.int64),positive_polygon_vertices=polys,all_exact_zero_incidents=zero,all_exact_zero_height_walls=zero_walls,all_zero_normal_face_ids=zero_faces,unresolved_input_triangles=unresolved,edge_issues=edge_issues,all_exact_crossings=cross_exact)
