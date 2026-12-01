"""Parameterized extraction of the exercised complete saved-back native assay.
No geometry/setting mutation or print dispatch. Inputs remain hash bound.
"""
from pathlib import Path
import sys,json,hashlib,gzip,time,resource,gc,argparse
import numpy as np,shapely,manifold3d as m
from shapely.geometry import Polygon,Point,LineString,box
from shapely.affinity import translate
parser=argparse.ArgumentParser(description='Saved native full back functional queries; never prints.');parser.add_argument('--contract',required=True,type=Path);parser.add_argument('--output',required=True,type=Path);args=parser.parse_args();O=args.output.resolve();O.mkdir(exist_ok=False,parents=True);R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'studies/frame-renewal/canted-octagon/r50-original-source-3d-curved-belly-diagnostic-r01'));from section_linework_r02 import partition
K=json.load(open(args.contract));T=time.monotonic();out=O/'raw';out.mkdir(exist_ok=False)
bind=lambda p:dict(path=str(Path(p).resolve()),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
for r in K['inputs'].values():assert bind(r['path'])==r
J=json.load(open(K['inputs']['functional_report']['path']));C=json.load(open(K['inputs']['config']['path']));P=json.load(open(K['inputs']['native_packet']['path']));a=dict(np.load(K['inputs']['paths']['path']));pts=a['points']-128;off=a['offset'];zvals,starts=np.unique(a['z'],return_index=True);stops=np.r_[starts[1:],len(a['z'])];assert len(zvals)==K['expected_courses']
stream=open(out/'ALL-GEOMETRY.wkb.gz','wb');ds=[]
def emit(q,label):
 raw=shapely.to_wkb(q);rawz=gzip.compress(raw,mtime=0);ref=len(ds);ds.append(dict(label=label,offset=stream.tell(),length=len(rawz),raw_sha256=hashlib.sha256(raw).hexdigest()));stream.write(rawz);return ref
def mesh(rec):
 assert bind(rec['path'])['sha256']==rec['sha256'];d=np.load(rec['path']);q=m.Manifold(m.Mesh64(np.array(d['vertices'],np.float64),np.array(d['faces'],np.uint64)));assert str(q.status())=='Error.NoError';return q
cache={}
def section(M,z,label):
 loops=[np.asarray(q,np.float64)for q in M.slice(float(z)).to_polygons()];key=hashlib.sha256(b''.join(len(q).to_bytes(8,'little')+q.tobytes()for q in loops)).hexdigest()
 if key in cache:return cache[key]
 rawrefs=[emit(LineString(np.r_[q,q[:1]])if len(q)>1 else Point(q[0])if len(q)else Polygon(),'complete_raw_loop')for q in loops]
 q,detail=partition(loops,emit);ref=emit(q,label);result=(q,dict(geometry_ref=ref,raw_loop_refs=rawrefs,partition=detail));cache[key]=result;return result
back=mesh(P['back']);queries=[]
query_keys=K.get('query_keys',dict(whole='whole',interior='interior_query'))
for r in J['query_rows']:
 whole_ref=r[query_keys['whole']];interior_ref=r[query_keys['interior']]
 queries.append(dict(id=r['id'],kind=r['kind'],description=r['description'],whole=mesh(whole_ref),interior=mesh(interior_ref),whole_binding=whole_ref,interior_binding=interior_ref))
courses=[];native={};alltests=[]
for ci,(z,start,stop)in enumerate(zip(zvals,starts,stops)):
 h=float(a['height'][start]);assert np.all(a['height'][start:stop]==h);mid=float(z-h/2);installed_mid=mid-3.6
 segs=np.stack([pts[off[start:stop]],pts[off[start+1:stop+1]-1]],axis=1);beads=shapely.buffer(shapely.linestrings(segs),a['width'][start:stop]/2,quad_segs=32);ink=shapely.union_all(beads);native[float(z)]=ink;inkref=emit(ink,'all_nominal_native_ink');source,sr=section(back,installed_mid,'actual_source_mid');source_native_absent=source.difference(ink);native_source_absent=ink.difference(source)
 cr=dict(course=ci,TOP=float(z),height=h,installed_MID=installed_mid,command_ids=[int(start),int(stop-1)],line_range=[int(a['line'][start]),int(a['line'][stop-1])],all_native_ref=inkref,source=sr,source_minus_native_ref=emit(source_native_absent,'all_source_minus_native'),source_minus_native_mm2=source_native_absent.area,native_minus_source_ref=emit(native_source_absent,'all_native_minus_source'),native_minus_source_mm2=native_source_absent.area)
 rr=[]
 for q in queries:
  whole,wr=section(q['whole'],installed_mid,'whole_functional_query');interior,ir=section(q['interior'],installed_mid,'interior_functional_query')
  if whole.is_empty and interior.is_empty:continue
  raw=(whole.difference(ink)if q['kind']=='positive'else whole.intersection(ink));core=(interior.difference(ink)if q['kind']=='positive'else interior.intersection(ink));source_res=(whole.difference(source)if q['kind']=='positive'else whole.intersection(source))
  row=dict(id=q['id'],kind=q['kind'],TOP=float(z),MID=mid,installed_MID=installed_mid,whole_section=wr,interior_section=ir,whole_area_mm2=whole.area,raw_residual_ref=emit(raw,'all_native_functional_residual'),raw_residual_mm2=raw.area,raw_residual_empty=raw.is_empty,interior_residual_ref=emit(core,'all_native_interior_residual'),interior_residual_mm2=core.area,interior_residual_empty=core.is_empty,source_residual_ref=emit(source_res,'source_same_query_residual'),source_residual_mm2=source_res.area,source_residual_empty=source_res.is_empty)
  if q['id'].startswith('active-complete-fork-slot'):
   clear=whole.difference(ink);b=whole.bounds;bottom=LineString([(b[0],b[1]),(b[2],b[1])]);top=LineString([(b[0],b[3]),(b[2],b[3])]);parts=list(shapely.get_parts(clear));partsinfo=[]
   for part in parts:partsinfo.append(dict(geometry_ref=emit(part,'all_fork_void_component'),area=part.area,bottom_opening_mm=part.intersection(bottom).length,top_opening_mm=part.intersection(top).length,connects_both_depth_sides=part.intersection(bottom).length>0 and part.intersection(top).length>0))
   row.update(all_clear_slot_parts=partsinfo,through_depth_clear_component_present=any(p['connects_both_depth_sides']for p in partsinfo))
  if q['id'].startswith('complete-open-magnet-bore'):
   i=int(q['id'].rsplit('-',1)[1]);row['centre_to_nearest_nominal_ink_mm']=Point(C['magnet_centers'][i]).distance(ink)
  rr.append(row);alltests.append(row)
 cr['all_functional_tests']=rr;courses.append(cr)
 if ci%15==0:print('saved actualcourse',ci+1,len(zvals),flush=True)
 # Native only retained as complete layer objects; no per-bead cache.
 del beads,source_native_absent,native_source_absent;gc.collect()
# Named boundary source witnesses do not replace the per-course complete query assays.
boundary=[]
for z in K['named_print_boundary_levels']:
 q,r=section(back,z-3.6,'actual_source_named_boundary');boundary.append(dict(print_Z=z,installed_Z=z-3.6,source=r,source_area_mm2=q.area))
# All bridge endpoint contacts; actual ordered predecessor command IDs retained.
lo=np.minimum.reduceat(pts,off[:-1])-a['width'][:,None]/2;hi=np.maximum.reduceat(pts,off[:-1])+a['width'][:,None]/2
cachebead={}
def bead(i):
 if i not in cachebead:cachebead[i]=LineString(pts[off[i]:off[i+1]]).buffer(float(a['width'][i])/2,quad_segs=32)
 return cachebead[i]
def hits(start,stop,q):
 ii=np.arange(start,stop);b=q.bounds;ii=ii[(lo[ii,0]<=b[2])&(hi[ii,0]>=b[0])&(lo[ii,1]<=b[3])&(hi[ii,1]>=b[1])];return[int(i)for i in ii if q.intersection(bead(int(i))).area>0]
bridges=[]
for i,b in enumerate(P['bridges']):
 ids=np.flatnonzero((a['line']>=b['line'])&(a['line']<=b['endline']));li=int(np.searchsorted(zvals,b['z']));ee=[]
 for name,j,xy in [('start',int(ids[0]),pts[off[ids[0]]]),('end',int(ids[-1]),pts[off[ids[-1]+1]-1])]:
  q=Point(xy).buffer(float(a['width'][j])/2,quad_segs=32);ph=hits(starts[li-1],stops[li-1],q);eh=hits(starts[li],j,q);ee.append(dict(endpoint=name,command_id=j,line=int(a['line'][j]),installed_XY=xy.tolist(),previous_positive_ids=ph,previous_positive_lines=a['line'][ph].tolist(),earlier_positive_ids=eh,earlier_positive_lines=a['line'][eh].tolist()))
 bridges.append(dict(id=i,screen=b,all_command_ids=ids.tolist(),endpoints=ee))
stream.close();result=dict(status='ONE_FIXED_SAVED_BACK_NATIVE_FUNCTIONAL_ASSAY_RAW_NOT_APPROVAL',contract=bind(args.contract),exact_back=P['back'],exact_current_front=P['front'],all_query_definitions=[{k:v for k,v in q.items()if k not in ['whole','interior']}for q in queries],all_courses=courses,named_boundary_source=boundary,all_bridges=bridges,geometry_descriptors=ds,geometry_bank=bind(out/'ALL-GEOMETRY.wkb.gz'),resource=dict(seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),producer=bind(__file__),scope='Complete nominalQ32bead footprints and source/query MID sections, fullrawsourcecontours/arrangements retained. No material cutoff or epsilonemptywaiver. Native extrusion heights retained; discreteplanes are not continuous3D solid equivalence or physical tolerances.',print_authorized=False,publication_authorized=False);(out/'RAW-COMPLETE-SAVED-BACK-FUNCTIONAL-ASSAY.json').write_text(json.dumps(result,indent=2)+'\n');print(result['resource'])
