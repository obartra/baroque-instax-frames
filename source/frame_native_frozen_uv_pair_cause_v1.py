"""Data-driven finite fixed UV source/analytic-round actual HEIGHT discriminator.
Uses hash/AST-bound exercised predicates; no source/native mutation or projections.
"""
from pathlib import Path
import sys,json,hashlib,ast,math,time,resource,gc,copy
from decimal import Decimal,localcontext
from types import SimpleNamespace
import numpy as np,shapely
from shapely.geometry import LineString,Point
T=time.monotonic();Cpath=Path(sys.argv[1]).resolve();phase=sys.argv[2];C=json.loads(Cpath.read_text());PLAN=json.loads(Path(C['plan']['path']).read_text());O=Path(C['output'])/phase;O.mkdir(parents=True,exist_ok=False)
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def check(b):
 p=Path(b['path']);assert sha(p)==b['sha256'],p;return p
def bind(p):return dict(path=str(p),sha256=sha(p))
def require(t,s):
 if not t:raise ValueError(s)
def atom(p,j):p.write_text(json.dumps(j,indent=2)+'\n')
for b in C['bindings']:check(b)
def predicates(spec):
 p=check(spec['helper']);tree=ast.parse(p.read_text());nodes=[x for x in tree.body if isinstance(x,ast.FunctionDef)and x.name in spec['function_names']];assert [x.name for x in nodes]==spec['function_names'];module=ast.Module(body=nodes,type_ignores=[]);assert hashlib.sha256(ast.dump(module,include_attributes=False).encode()).hexdigest()==spec['AST_sha256'];ns=dict(Decimal=Decimal,np=np,math=math,m=SimpleNamespace(require=require));exec(compile(module,str(p),'exec'),ns);return ns
S=predicates(PLAN['qualified_source_predicates']);N=predicates(PLAN['qualified_native_round_predicates']);samples=copy.deepcopy(PLAN['frozen_exact_two']);assert len(samples)==2
for x in samples:
 u,v,e=[np.asarray(x['camera'][k],float)for k in ['u','v','eye']];q=x['UV'][0]*u+x['UV'][1]*v;assert np.array_equal(q,np.asarray(x['ray_basis_origin_mm']));lo=np.asarray(x['stock_box_lo_mm']);hi=np.asarray(x['stock_box_hi_mm']);L,H=-np.inf,np.inf
 for ax in range(3):
  if e[ax]==0:assert lo[ax]<=q[ax]<=hi[ax]
  else:a,b=sorted(((lo[ax]-q[ax])/e[ax],(hi[ax]-q[ax])/e[ax]));L=max(L,a);H=min(H,b)
 assert [L,H]==x['stock_ray_parameter_interval'];assert np.array_equal(q+H*e,np.asarray(x['frontmost_stock_point_mm']));x['source_hits']={};x['native_hits']={};x['all_AABB_candidates']={}

def interval_scope(L,H,stock):
 a,b=[Decimal.from_float(float(v))for v in stock];return dict(any_part_strictly_ahead_stock=bool(H>b),single_point_strictly_ahead_stock=bool(L==H and L>b),ahead_stock_positive_length=bool(H>max(L,b)),inside_stock_positive_length=bool(min(H,b)>max(L,a)),behind_stock_positive_length=bool(L<min(H,a)),front_boundary_only=bool(L==H==b),interval_decimal=[str(L),str(H)])

def fixtures():
 rows=[]
 with localcontext()as ctx:
  ctx.prec=256
  h=S['hit_triangle']([[0,0,1],[2,0,1],[0,2,1]],[.5,.5,0],[0,0,1],-10);assert h['kind']=='TRANSVERSE_SURFACE_HIT'and h['barycentric_float']==[.5,.25,.25];rows.append('source_known_positive_transverse')
  assert S['hit_triangle']([[0,0,1],[2,0,1],[0,2,1]],[2,2,0],[0,0,1],-10)is None;rows.append('source_removed_outside_negative')
  h=S['hit_triangle']([[0,0,1],[2,0,1],[0,2,1]],[1,1,0],[0,0,1],-10);assert h['boundary_contact'];rows.append('source_boundary_retained')
 with localcontext()as ctx:
  ctx.prec=100
  pieces,ivs=N['capsule_intervals']([-2,0],[1,0],[0,-1],[0,1],.5,0,4);assert ivs==[(Decimal('1.5'),Decimal('2.5'))];rows.append('native_known_positive_round_HEIGHT')
  assert N['capsule_intervals']([-2,2],[1,0],[0,-1],[0,1],.5,0,4)[1]==[];rows.append('native_removed_geometry_negative')
  assert N['capsule_intervals']([-2,.5],[1,0],[0,0],[0,0],.5,0,4)[1]==[(Decimal(2),Decimal(2))];rows.append('native_tangent_retained')
  # A real polyline elbow: middle vertex must not be replaced by end-to-end chord.
  p=[[0,0],[1,1],[2,0]];iv=[]
  for a,b in zip(p,p[1:]):iv.extend(N['capsule_intervals']([1,.9],[0,1],a,b,.2,-1,1)[1])
  assert iv;assert not N['capsule_intervals']([1,.9],[0,1],p[0],p[-1],.2,-.1,.1)[1];rows.append('full_polyline_elbow_not_endpoint_chord')
  zlo=Decimal('3.7')-Decimal('.1')-Decimal('3.6')-Decimal('.15');assert zlo==Decimal('-.15');rows.append('actual_BACK_HEIGHT_and_pose_translation')
  assert interval_scope(Decimal(-2),Decimal(-1),[-.5,.5])['behind_stock_positive_length'];assert interval_scope(Decimal(0),Decimal('.25'),[-.5,.5])['inside_stock_positive_length'];assert interval_scope(Decimal(1),Decimal(2),[-.5,.5])['ahead_stock_positive_length'];rows.append('before_stock_clip_three_depth_categories')
  px,py=.9999*math.cos(math.pi/48),.9999*math.sin(math.pi/48);assert N['owned_point']([px,py],[1,0],[0,0],[0,0],1,0)>0;assert not Point(0,0).buffer(1,quad_segs=12).covers(Point(px,py));rows.append('Q12_roundness_known_difference')
 return [dict(name=x,status='PASS')for x in rows]
F=fixtures();atom(O/'PREDICATE-CONTROLS.json',dict(producer=bind(__file__),controls=F,actual_geometry_query_started=False));report=dict(schema='FINITE_FIXED_UV_PAIR_SOURCE_NATIVE_CAUSE_V1',phase=phase,producer=bind(__file__),contract=bind(Cpath),plan=C['plan'],controls=bind(O/'PREDICATE-CONTROLS.json'),samples=samples,parts=[],scope='ExactlytwofrozenUVs; allsource/nativepartsandbefore-forward-stock ownership retained. No wholemask/sourcepatch/allangle/physicalproof.',print_authorized=False);atom(O/'PREFIX.json',report)
if phase=='preflight':
 atom(O/'REPORT.json',dict(**report,status='CHEAP_PREDICATE_AND_EXACT_STOCK_CAMERA_PREFLIGHT_PASS_NO_QUERY',source_queries=0,native_queries=0));print('PREFLIGHT_PASS');raise SystemExit(0)
down=lambda a:np.nextafter(a,-np.inf)
up=lambda a:np.nextafter(a,np.inf)
if phase=='source':
 for label,b,count in [('FRONT',PLAN['source_front'],C['expected_source_faces']['FRONT']),('BACK',PLAN['source_back'],C['expected_source_faces']['BACK'])]:
  with np.load(check(b),allow_pickle=False)as a:V=a['vertices'];Fidx=a['faces']
  assert len(Fidx)==count and np.isfinite(V).all();part=dict(part=label,source=b,vertices=len(V),faces=count,all_faces_processed=0,bounds=[V.min(0).tolist(),V.max(0).tolist()]);report['parts'].append(part)
  for x in samples:
   x['source_hits'][label]=[];x['all_AABB_candidates'][label]=[];x['source_fullsheet_AABB_Z_relation']=x.get('source_fullsheet_AABB_Z_relation',{});dz=x['pose'][2]if label=='BACK'else 0.;x['source_fullsheet_AABB_Z_relation'][label]=dict(source_installed_Z=[float(V[:,2].min()+dz),float(V[:,2].max()+dz)],full_sheet_Z=[x['stock_box_lo_mm'][2],x['stock_box_hi_mm'][2]],strict_Z_disjoint=bool(V[:,2].min()+dz>x['stock_box_hi_mm'][2]or V[:,2].max()+dz<x['stock_box_lo_mm'][2]))
  for start in range(0,count,16384):
   stop=min(start+16384,count);tri=V[Fidx[start:stop]];low=tri.min(1);high=tri.max(1)
   for x in samples:
    q=np.asarray(x['ray_basis_origin_mm']);e=np.asarray(x['camera']['eye']);dz=x['pose'][2]if label=='BACK'else 0.;qlow=down(q-np.array([0.,0.,dz]));qhigh=up(q-np.array([0.,0.,dz]));L=np.full(stop-start,-np.inf);H=np.full(stop-start,np.inf);valid=np.ones(stop-start,bool)
    for ax in range(3):
     if e[ax]==0:valid&=(low[:,ax]<=qhigh[ax])&(high[:,ax]>=qlow[ax]);continue
     if e[ax]>0:near=down(down(low[:,ax]-qhigh[ax])/e[ax]);far=up(up(high[:,ax]-qlow[ax])/e[ax])
     else:near=down(up(high[:,ax]-qlow[ax])/e[ax]);far=up(down(low[:,ax]-qhigh[ax])/e[ax])
     L=np.maximum(L,near);H=np.minimum(H,far)
    ids=np.flatnonzero(valid&(L<=H));x['all_AABB_candidates'][label].extend((start+ids).tolist())
    with localcontext()as ctx:
     ctx.prec=256;Q=[S['d'](v)for v in q];Q[2]-=S['d'](dz);E=[S['d'](v)for v in e];floor=Decimal.from_float(float(down((float(V[:,2].min())-(q[2]-dz))/e[2])))-1
     for j in ids:
      hit=S['hit_triangle'](tri[j],Q,E,floor)
      if hit is None:continue
      fid=start+int(j);t0,t1=map(Decimal,hit['depth_interval_decimal']);scope=interval_scope(t0,t1,x['stock_ray_parameter_interval']);world=None if hit['local_XYZ_mm']is None else [hit['local_XYZ_mm'][0],hit['local_XYZ_mm'][1],hit['local_XYZ_mm'][2]+dz];inside_box=False;world_decimal=None
      if world is not None:
       world_decimal=[S['d'](q[ax])+t0*E[ax]for ax in range(3)];inside_box=all(S['d'](x['stock_box_lo_mm'][ax])<world_decimal[ax]<S['d'](x['stock_box_hi_mm'][ax])for ax in range(3))
      hit['strict_positive_above_query_floor']=hit.pop('strict_positive_margin');hit['distance_above_query_floor_mm']=hit.pop('ahead_stock_mm')
      x['source_hits'][label].append(dict(source_face_id=fid,source_vertex_ids=Fidx[fid].tolist(),source_vertices_XYZ=tri[j].tolist(),BACK_dz=dz,query_floor_is_full_body_Z_bound_not_stock=floor.to_eng_string(),hit=hit,actual_stock_depth_classification=scope,world_XYZ=world,world_XYZ_decimal=None if world_decimal is None else[str(v)for v in world_decimal],strict_full_sheet_interior_surface_witness=bool(inside_box and not hit['boundary_contact']and hit['kind']=='TRANSVERSE_SURFACE_HIT')))
   part['all_faces_processed']=stop;atom(O/'PREFIX.json',report)
  del V,Fidx;gc.collect()
elif phase=='native':
 for inv in PLAN['actual_native_inventories']:
  label=inv['part'];b=inv['paths'];count=inv['positive_commands'];tr=inv['native_to_installed_translation'];
  with np.load(check(b),allow_pickle=False)as a:A={k:a[k]for k in ['points','offset','z','height','width','line']}
  off=A['offset'];assert len(A['z'])==count and np.all(np.diff(off)>=2)and np.isfinite(A['points']).all();part=dict(part=label,paths=b,all_commands=count,commands_processed=0,translation=tr);report['parts'].append(part)
  for x in samples:x['native_hits'][label]=[];x['all_AABB_candidates'][label]=[]
  for start in range(0,count,16384):
   stop=min(start+16384,count);sl=slice(start,stop);offset=off[start:stop];xylo0=np.minimum.reduceat(A['points'],off[:-1])[sl]+tr[:2];xyhi0=np.maximum.reduceat(A['points'],off[:-1])[sl]+tr[:2];r=A['width'][sl]/2;bblo=down(xylo0-r[:,None]);bbhi=up(xyhi0+r[:,None])
   for x in samples:
    q=np.asarray(x['ray_basis_origin_mm']);e=np.asarray(x['camera']['eye']);dz=x['pose'][2]if label=='BACK'else 0.;bottom=down(down(down(A['z'][sl]-A['height'][sl])+tr[2])+dz);top=up(up(A['z'][sl]+tr[2])+dz);L=down(down(bottom-q[2])/e[2]);H=up(up(top-q[2])/e[2]);valid=L<=H
    for ax in range(2):
     lowt=L if e[ax]>=0 else H;hight=H if e[ax]>=0 else L;lo=down(down(e[ax]*lowt)+q[ax]);hi=up(up(e[ax]*hight)+q[ax]);valid&=(lo<=bbhi[:,ax])&(hi>=bblo[:,ax])
    ids=np.flatnonzero(valid);x['all_AABB_candidates'][label].extend((start+ids).tolist())
    with localcontext()as ctx:
     ctx.prec=100;eq=[N['d'](v)for v in e];qd=[N['d'](v)for v in q]
     for j in ids:
      cid=start+int(j);xy=A['points'][off[cid]:off[cid+1]]+tr[:2];zlo=N['d'](A['z'][cid])-N['d'](A['height'][cid])+N['d'](tr[2])+N['d'](dz);zhi=N['d'](A['z'][cid])+N['d'](tr[2])+N['d'](dz);lo=(zlo-qd[2])/eq[2];hi=(zhi-qd[2])/eq[2];pieces=[];alliv=[]
      for seg,(a,bxy)in enumerate(zip(xy,xy[1:])):
       prim,ivs=N['capsule_intervals'](q[:2],e[:2],a,bxy,A['width'][cid]/2,lo,hi);pieces.extend([dict(segment=seg,primitive=name,depth_interval_decimal=[str(iv[0]),str(iv[1])])for name,iv in prim]);alliv.extend(ivs)
      merged=[]
      for a,bhi in sorted(alliv):
       if merged and a<=merged[-1][1]:merged[-1]=(merged[-1][0],max(merged[-1][1],bhi))
       else:merged.append((a,bhi))
      if not merged:continue
      owners=[]
      for a,bhi in merged:
       t=(a+bhi)/2;world=[qd[ax]+t*eq[ax]for ax in range(3)];margin=max(N['owned_point'](q[:2],e[:2],aa,bb,A['width'][cid]/2,t)for aa,bb in zip(xy,xy[1:]));strict=a<bhi and margin>0 and zlo<world[2]<zhi;scope=interval_scope(a,bhi,x['stock_ray_parameter_interval']);rayxy=LineString([(q+float(lo)*e)[:2],(q+float(hi)*e)[:2]]);q12=LineString(xy).buffer(float(A['width'][cid])/2,quad_segs=12);q12hit=rayxy.intersection(q12);frontstart=max(a,N['d'](x['stock_ray_parameter_interval'][1]));front_q12=LineString([(q+float(frontstart)*e)[:2],(q+float(bhi)*e)[:2]]).intersection(q12)if frontstart<bhi else Point();owners.append(dict(**scope,strict_positive_round_HEIGHT=bool(strict),radial_squared_margin_decimal=str(margin),representative_world_XYZ_decimal=[str(v)for v in world],representative_world_XYZ_mm=[float(v)for v in world],Q12_whole_HEIGHT_ray_intersection_nonempty=not q12hit.is_empty,Q12_forward_strict_line_length_positive=front_q12.length>0,Q12_forward_line_length_descriptor_mm=front_q12.length))
      x['native_hits'][label].append(dict(command_id=cid,line=int(A['line'][cid]),complete_polyline_XY=xy.tolist(),width_mm=float(A['width'][cid]),TOP=float(A['z'][cid]),HEIGHT=float(A['height'][cid]),actual_installed_HEIGHT_interval_decimal=[str(zlo),str(zhi)],BACK_dz=dz,all_segment_primitive_intervals=pieces,merged_owner_intervals=owners))
   part['commands_processed']=stop;atom(O/'PREFIX.json',report)
  del A;gc.collect()
else:raise ValueError(phase)
report.update(status='COMPLETE_ONE_FIXED_TWO_UV_CAUSE_QUERY_RAW_NOT_MASK_OR_PHYSICAL_APPROVAL',resource=dict(seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss));atom(O/'REPORT.json',report);print(json.dumps(dict(phase=phase,report=bind(O/'REPORT.json'),parts=report['parts'],resource=report['resource'])))
