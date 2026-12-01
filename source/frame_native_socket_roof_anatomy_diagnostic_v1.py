"""Frozen finite source/native roof anatomy diagnostic; no geometry mutation."""
from pathlib import Path
import sys,json,hashlib,gzip,time,resource,gc,importlib.util
import numpy as np,shapely,manifold3d as mf
from shapely.geometry import LineString,Point,Polygon
T=time.monotonic();Kpath=Path(sys.argv[1]).resolve();K=json.loads(Kpath.read_text());O=Path(K['output']);O.mkdir(exist_ok=False)
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def check(b):
 p=Path(b['path']);assert sha(p)==b['sha256'],p;return p
def bind(p):return dict(path=str(p),sha256=sha(p))
for b in K['bindings']:check(b)
spec=importlib.util.spec_from_file_location('frozen_section_partition',check(K['partition_helper']));mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
stream=open(O/'ALL-GEOMETRY.wkb.gz','wb');descriptors=[]
def emit(q,label):
 raw=shapely.to_wkb(q);z=gzip.compress(raw,mtime=0);i=len(descriptors);descriptors.append(dict(label=label,offset=stream.tell(),length=len(z),raw_sha256=hashlib.sha256(raw).hexdigest(),type=q.geom_type,empty=q.is_empty,valid=q.is_valid,area_descriptor_mm2=q.area,bounds=list(q.bounds)if not q.is_empty else []));stream.write(z);return i
sections=[];ambiguous=[]
def section(M,z,label):
 loops=[np.asarray(x,np.float64)for x in M.slice(float(z)).to_polygons()];offset=np.r_[0,np.cumsum([len(x)for x in loops])];points=np.concatenate(loops)if loops else np.empty((0,2));p=O/(label+'-RAW-LOOPS.npz');np.savez_compressed(p,points=points,offset=offset)
 rawrefs=[emit(LineString(np.r_[q,q[:1]])if len(q)>1 else Point(q[0])if len(q)else Polygon(),'complete_raw_loop')for q in loops];material,detail=mod.partition(loops,emit);row=dict(label=label,z_mm=z,raw_loop_arrays=bind(p),raw_loop_refs=rawrefs,partition=detail,positive_material_ref=emit(material,'positive_material_'+label));sections.append(row)
 if any(not q['empty']for q in detail['remnants'].values())or detail['repeated_positive_cells']or detail['nonpositive_cells']:ambiguous.append(dict(section=label,detail=detail))
 return material,row

def load_arrays(b):
 with np.load(check(b),allow_pickle=False)as a:return a['vertices'].copy(),a['faces'].copy()
def manifold(v,f):
 m=mf.Manifold(mf.Mesh64(np.asarray(v,np.float64),np.asarray(f,np.uint64)));assert str(m.status())=='Error.NoError';return m

def clip_above(t,z):
 result=[]
 for a,b in zip(t,np.roll(t,-1,axis=0)):
  aa=a[2]>=z;bb=b[2]>=z
  if aa:result.append(a)
  if aa!=bb:result.append(a+(b-a)*((z-a[2])/(b[2]-a[2])))
 return np.asarray(result,dtype=np.float64).reshape(-1,3)

def projected_surface(v,f,z,roi,label):
 bb=roi.bounds;polys=[];rows=[];degenerate=[];literal_down=[]
 for start in range(0,len(f),40000):
  t=v[f[start:start+40000]];lo=t.min(1);hi=t.max(1);ids=np.flatnonzero((hi[:,2]>=z)&(lo[:,0]<=bb[2])&(hi[:,0]>=bb[0])&(lo[:,1]<=bb[3])&(hi[:,1]>=bb[1]))
  for j in ids:
   tri=t[j];q=clip_above(tri,z)
   if not len(q):continue
   xy=q[:,:2];poly=Polygon(xy)if len(xy)>=3 else LineString(xy)if len(xy)>=2 else Point(xy[0]);normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);isarea=poly.area>0
   if isarea:
    assert poly.is_valid;polys.append(poly)
    if np.all(tri[:,2]==z) and normal[2]<0:literal_down.append(poly)
   else:degenerate.append(emit(poly,'zero_area_projected_source_face'))
   rows.append(dict(face=int(start+j),original_vertices_XYZ=tri.tolist(),clipped_vertices_XYZ=q.tolist(),normal_Z=float(normal[2]),positive_projected_area=isarea))
 union=shapely.union_all(polys)if polys else Polygon();assert union.is_valid
 p=O/(label+'-ALL-FACE-LINEAGE.json');p.write_text(json.dumps(dict(z_min_mm=z,all_faces=rows,all_zero_projected_area_refs=degenerate),indent=2)+'\n');return union,dict(lineage=bind(p),projection_ref=emit(union,label),literal_flat_down_ceiling_ref=emit(shapely.union_all(literal_down)if literal_down else Polygon(),'literal_flat_down_faces_at_clip_plane'),face_count=len(rows),zero_area_faces=len(degenerate))

with np.load(check(K['paths']),allow_pickle=False)as a:A={k:a[k]for k in ['points','offset','z','height','width','line','stroke']}
P=A['points']-np.array(K['native_XY_translation']);off=A['offset'];lens=np.diff(off);assert len(A['z'])==K['expected_commands'];assert len(np.unique(A['z']))==K['expected_TOPs'];assert np.all(lens>=2)
# Full-point AABBs; whole selected course commands are included, never first/last approximations.
lo=np.minimum.reduceat(P,off[:-1])-A['width'][:,None]/2;hi=np.maximum.reduceat(P,off[:-1])+A['width'][:,None]/2
roofs=[];socket_arrays=[]
for b in K['sockets']:
 v,f=load_arrays(b);top=float(v[:,2].max());t=v[f];t=t[np.all(t[:,:,2]==top,axis=1)];q=shapely.union_all(shapely.polygons(t[:,:,:2]));assert q.is_valid and not q.is_empty;roofs.append(q);socket_arrays.append((v,f));emit(q,'full_original_negative_socket_ceiling')
roi=shapely.union_all(roofs);V,F=load_arrays(K['current_source']);M=manifold(V,F);current={};plane_rows=[]
for p in K['planes']:
 source,sr=section(M,p['MID'],p['id']);current[p['id']]=source
 ids=np.flatnonzero(A['z']==p['TOP']);assert len(ids)==p['expected_commands'];assert np.unique(A['height'][ids]).tolist()==p['actual_HEIGHTs'];assert sorted(np.unique(lens[ids]).tolist())==p['point_counts'];assert p['MID']==float(p['TOP']-p['actual_HEIGHTs'][0]/2)
 lines=np.array([LineString(P[off[i]:off[i+1]])for i in ids],dtype=object);beads=shapely.buffer(lines,A['width'][ids]/2,quad_segs=32);ink=shapely.union_all(beads);assert ink.is_valid;inkref=emit(ink,'all_complete_polyline_Q32_course_ink');cases=[]
 for si,roof in enumerate(roofs):
  required=source.intersection(roof);outside=roof.difference(source);missing=required.difference(ink);query_missing=roof.difference(ink)
  cases.append(dict(socket=si,full_negative_ref=emit(roof,'negative_ceiling'),source_required_ref=emit(required,'source_material_within_entire_negative_ceiling'),source_void_ref=emit(outside,'source_void_within_entire_negative_ceiling'),source_required_not_native_ref=emit(missing,'source_required_minus_actual_ink'),full_negative_not_native_ref=emit(query_missing,'full_negative_minus_actual_ink'),required_native_missing_empty=missing.is_empty,required_native_missing_area_descriptor_mm2=missing.area,full_negative_native_missing_empty=query_missing.is_empty))
 plane_rows.append(dict(**p,source_section=sr,all_actual_command_IDs=ids.tolist(),all_actual_line_IDs=A['line'][ids].tolist(),all_actual_point_counts=lens[ids].tolist(),ink_ref=inkref,cases=cases));del beads,lines,ink;gc.collect()
below,br=section(M,K['below_ceiling_control_Z'],'CURRENT-BELOW-CEILING-CONTROL');exposure=[]
PV,PF=load_arrays(K['actual_original_pegs']);backv,backf=load_arrays(K['paired_back']);BM=manifold(backv,backf);backpeg,bs=section(BM,K['actual_peg_head_control_Z'],'PAIRED-BACK-ACTUAL-UPPER-PEG-CONTROL');pegM=manifold(PV,PF);pegsec,ps=section(pegM,K['actual_peg_head_control_Z'],'ORIGINAL-PEGS-UPPER-CONTROL')
for si,roof in enumerate(roofs):
 above,ar=projected_surface(V,F,K['ceiling_Z'],roof,'SOCKET%d-CURRENT-SOURCE-ALL-SURFACES-ABOVE-CEILING'%si);sky=roof.difference(above);pegproj,pr=projected_surface(PV,PF,K['upper_latch_min_Z'],roof,'SOCKET%d-ACTUAL-FULL-UPPER-LATCH-PROJECTION'%si);active=pegproj.intersection(roof);active_sky=active.intersection(sky);cavity=roof.difference(below);head=pegsec.intersection(roof);actual_head=backpeg.intersection(roof)
 exposure.append(dict(socket=si,source_projection=ar,sky_exposed_within_full_negative_ref=emit(sky,'sky_exposed_negative_ceiling_XY'),sky_exposed_empty=sky.is_empty,peg_projection=pr,active_peghead_in_negative_ref=emit(active,'actual_upper_latch_projection_within_negative'),active_peghead_sky_exposure_ref=emit(active_sky,'actual_upper_latch_XY_with_no_source_above_ceiling'),active_peghead_sky_exposure_empty=active_sky.is_empty,below_ceiling_source_material_ref=emit(below.intersection(roof),'source_intrusion_in_negative_at_below_ceiling_control'),below_ceiling_cavity_ref=emit(cavity,'actual_cavity_at_below_ceiling_control'),full_negative_cavity_at_below_control=below.intersection(roof).is_empty,original_peg_head_control_ref=emit(head,'original_upper_peg_section_in_negative'),paired_peg_head_control_ref=emit(actual_head,'paired_current_back_upper_peg_in_negative'),original_paired_head_delta_ref=emit(head.symmetric_difference(actual_head),'original_paired_upper_peg_delta'),original_paired_head_exact_equal=head.symmetric_difference(actual_head).is_empty,semantics='Full original socket domain retained; upper latch/head projection is a separately reported active subset, not a waiver for other cavity corners. Sky exposure is vertical only; higher sculpture is not relabelled as a flat4.7 ceiling.'))
# All21 .36 directional residuals classified against complete actual sourceMID .32.
oldrows=json.loads(check(K['old_bridge_report']).read_text())['all140_old_bridges'];transition=[]
def load_wkb(b):
 raw=gzip.decompress(check(b).read_bytes());assert hashlib.sha256(raw).hexdigest()==b['uncompressed_WKB_sha256'];return shapely.from_wkb(raw)
for row in oldrows:
 if row['TOP']!=.36 or row['old_not_current']['empty']:continue
 missing=load_wkb(row['old_not_current']);owned=missing.intersection(current['CURRENT-MID032']);void=missing.difference(current['CURRENT-MID032']);transition.append(dict(old_bridge=row['old_bridge'],raw_old_not_current=row['old_not_current'],source_owned_ref=emit(owned,'TOP036_old_bridge_remainder_in_current_sourceMID032'),source_void_ref=emit(void,'TOP036_old_bridge_remainder_outside_current_sourceMID032'),source_owned_empty=owned.is_empty,source_owned_area_descriptor_mm2=owned.area,source_owned_bounds=list(owned.bounds)if not owned.is_empty else []))
# Release current kernel before one old causal section; no Boolean kernel operation.
del M,V,F,BM,backv,backf,pegM,PV,PF;gc.collect();ov,of=load_arrays(K['old_source']);OM=manifold(ov,of);old32,oldsr=section(OM,.32,'OLD-C2617-MID032');cause=[]
for row in transition:
 missing=load_wkb(row['raw_old_not_current']);oldowned=missing.intersection(old32);cur=current['CURRENT-MID032'].intersection(missing);cause.append(dict(old_bridge=row['old_bridge'],old_source_owned_ref=emit(oldowned,'old_source_owned_directional_remainder'),current_source_owned_ref=emit(cur,'current_source_owned_directional_remainder'),source_ownership_delta_ref=emit(oldowned.symmetric_difference(cur),'old_current_source_owned_remainder_delta'),old_current_source_owned_exact_equal=oldowned.symmetric_difference(cur).is_empty))
stream.close();result=dict(status='COMPLETE_ONE_FROZEN_ROOF_ANATOMY_DIAGNOSTIC_RAW_NOT_APPROVAL',contract=bind(Kpath),producer=bind(__file__),source=K['current_source'],back=K['paired_back'],all_sections=sections,all_plane_cases=plane_rows,all_socket_active_cavity_exposure=exposure,all21_TOP036_directional_residual_classifications=transition,all21_old_current_source_causal_classifications=cause,ambiguous_partition_states=ambiguous,geometry_descriptors=descriptors,geometry_bank=bind(O/'ALL-GEOMETRY.wkb.gz'),scope=['All original full socket domains, actual paired upper peg controls and source upward vertical exposure kept separate. No sourcevoid waiver or fulloblique/physical certificate.','Samecourse source-minusink describes nominal material fidelity, not automatic failure of intentionally sparse interior infill. All differences retained.','No mesh Boolean, repair, body/native/render, altered geometry, simplified command, area cutoff or tolerance-to-EMPTY.','Complete Manifold slice rawcontours plus exercised noded-linework signed-winding interpretation; all zero/nonpositive/multiple-winding/remnant states retained.'],resources=dict(seconds=time.monotonic()-T,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
(O/'REPORT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(sections=len(sections),planes=len(plane_rows),exposure=[{k:x[k]for k in ['socket','sky_exposed_empty','active_peghead_sky_exposure_empty','full_negative_cavity_at_below_control','original_paired_head_exact_equal']}for x in exposure],transition_owned=sum(not x['source_owned_empty']for x in transition),ambiguous_sections=len(ambiguous),resources=result['resources'])))
