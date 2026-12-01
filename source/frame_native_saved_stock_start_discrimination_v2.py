"""One small saved-data assay: source/stock ownership, PL/TOP, and exact native starts.

Streams only selected rows of the unchanged main-part arrays. No full source
array, native execution, Boolean, new stock, weld, remesh, or tolerance waiver.
"""
from pathlib import Path
from zipfile import ZipFile
import argparse,json,gzip,hashlib,time,resource,gc
import numpy as np,shapely
from shapely.geometry import LineString,Point
from shapely.affinity import translate
import frame_native_single_body_project_stream_v2 as common

def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def selected_npz_rows(path,key,wanted):
 wanted=np.asarray(wanted,np.int64);common.require(np.all(np.diff(wanted)>0),'Sorted unique selected rows required')
 with ZipFile(path)as archive,archive.open(key+'.npy')as stream:
  version=np.lib.format.read_magic(stream);common.require(version in [(1,0),(2,0)],'Supported public npy header version required');shape,fortran,dtype=(np.lib.format.read_array_header_1_0(stream)if version==(1,0)else np.lib.format.read_array_header_2_0(stream));common.require(not fortran and len(shape)==2,'Row-major 2D array required');common.require(wanted[0]>=0 and wanted[-1]<shape[0],'Selected row bounds');out=np.empty((len(wanted),shape[1]),dtype);rowbytes=dtype.itemsize*shape[1];position=0
  for first in range(0,shape[0],8192):
   n=min(8192,shape[0]-first);data=stream.read(n*rowbytes);common.require(len(data)==n*rowbytes,'Truncated npy');stop=np.searchsorted(wanted,first+n)
   if stop>position:out[position:stop]=np.frombuffer(data,dtype).reshape(n,shape[1])[wanted[position:stop]-first];position=stop
  common.require(position==len(wanted),'Missing selected rows')
 return out,dict(member=key+'.npy',complete_array_shape=list(shape),loaded_full_array=False,selected_rows=len(wanted),stream_chunk_rows=8192)

def components(v,f):
 parent=np.arange(len(v));
 def root(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=int(parent[i])
  return i
 for a,b,c in f:
  ra,rb,rc=root(int(a)),root(int(b)),root(int(c));parent[rb]=ra;parent[rc]=ra
 roots=np.array([root(i)for i in range(len(v))]);keys=np.unique(roots[f[:,0]]);ids=np.empty(len(f),np.int64);rows=[]
 for cid,key in enumerate(keys):
  fi=np.flatnonzero(roots[f[:,0]]==key);vi=np.unique(f[fi]);ids[fi]=cid;q=v[vi];rows.append(dict(component_id=cid,all_face_ids=fi.tolist(),vertices=len(vi),faces=len(fi),bounds=[q.min(0).tolist(),q.max(0).tolist()],min_Z_mm=float(q[:,2].min()),max_Z_mm=float(q[:,2].max()),touches_bed_literal=bool(np.any(q[:,2]==0))))
 return ids,rows

def raw_sections(triangles,face_ids,plane):
 segments=[];faces=[];coplanar=[];touch=[]
 possible=(triangles[:,:,2].min(1)<=plane)&(triangles[:,:,2].max(1)>=plane)
 for tri,fid in zip(triangles[possible],face_ids[possible]):
  d=tri[:,2]-plane;zero=np.flatnonzero(d==0)
  if len(zero)==3:coplanar.append(int(fid));continue
  pts=[]
  for j in zero:pts.append(tri[j])
  for a,b in [(0,1),(1,2),(2,0)]:
   if d[a]*d[b]<0:
    # Canonical coordinate ordering makes shared-edge interpolation reproducible.
    x,y=tri[a],tri[b]
    if tuple(x)>tuple(y):x,y=y,x
    pts.append(x+(y-x)*((plane-x[2])/(y[2]-x[2])))
  unique=[]
  for point in pts:
   if not any(np.array_equal(point,q)for q in unique):unique.append(point)
  if len(unique)==2:segments.append(unique);faces.append(int(fid))
  elif len(unique)==1:touch.append((int(fid),unique[0].tolist()))
 return np.asarray(segments,float).reshape(-1,2,3),np.asarray(faces,np.int64),np.asarray(coplanar,np.int64),touch

def ray(mesh,xy,planes):
 t=mesh['tri'];lo=mesh['low'];hi=mesh['high'];ids=np.flatnonzero((lo[:,0]<=xy[0])&(hi[:,0]>=xy[0])&(lo[:,1]<=xy[1])&(hi[:,1]>=xy[1]));q=t[ids];den=(q[:,1,1]-q[:,2,1])*(q[:,0,0]-q[:,2,0])+(q[:,2,0]-q[:,1,0])*(q[:,0,1]-q[:,2,1]);valid=den!=0;ids=ids[valid];q=q[valid];den=den[valid]
 w0=((q[:,1,1]-q[:,2,1])*(xy[0]-q[:,2,0])+(q[:,2,0]-q[:,1,0])*(xy[1]-q[:,2,1]))/den;w1=((q[:,2,1]-q[:,0,1])*(xy[0]-q[:,2,0])+(q[:,0,0]-q[:,2,0])*(xy[1]-q[:,2,1]))/den;w2=1-w0-w1;inside=(w0>=0)&(w1>=0)&(w2>=0);ids=ids[inside];z=w0[inside]*q[inside,0,2]+w1[inside]*q[inside,1,2]+w2[inside]*q[inside,2,2];sign=np.sign(mesh['nz'][ids]).astype(int);order=np.argsort(z,kind='stable');ids,z,sign=ids[order],z[order],sign[order];hits=[dict(face_id=int(mesh['fid'][i]),Z_mm=float(h),normal_Z_sign=int(s),stock_index_component_id=int(mesh['comp'][i])if mesh['comp']is not None else None,face_is_literal_native_collapse=bool(mesh['collapsed'][i]))for i,h,s in zip(ids,z,sign)];occupancy=[]
 for plane in planes:
  winding=int(sign[z>plane].sum());surface=bool(np.any(z==plane));occupancy.append(dict(Z_mm=plane,signed_upward_winding=winding,literal_surface_hit=surface,closed_material_winding_nonzero_or_surface=bool(winding or surface)))
 return dict(normal_part_name=mesh['name'],variant=mesh['variant'],hits=hits,occupancy=occupancy)

def make_mesh(name,variant,tri,fid,comp=None,collapsed=None):
 n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);return dict(name=name,variant=variant,tri=tri,fid=fid,comp=comp,collapsed=np.zeros(len(tri),bool)if collapsed is None else collapsed,nz=n[:,2],low=tri[:,:,:2].min(1),high=tri[:,:,:2].max(1))

def run(config):
 start=time.monotonic();k=json.loads(Path(config).read_text());
 for ref in k['bindings']:common.checked(ref)
 out=Path(k['output_directory']);common.require(not out.exists(),'Fresh output required');out.mkdir(parents=True);save(out/'ENTRY-FROZEN-INPUTS.json',dict(config=common.binding(config),producer=common.binding(__file__),inputs=k,native_runs=0,no_geometry_regeneration=True))
 # Load only tiny pre-existing source inventories to select global face rows.
 face_ids=[]
 for group in k['main_source_inventory_groups']:
  with np.load(common.checked(group['facets']),allow_pickle=False)as z:face_ids.append(z['source_face_indices'])
 face_ids=np.unique(np.concatenate(face_ids));main_path=common.checked(k['main_full_arrays']);sf,screen1=selected_npz_rows(main_path,'source_faces',face_ids);af,screen2=selected_npz_rows(main_path,'actual_faces',face_ids);common.require(np.array_equal(sf,af),'Main exact ordered indices changed');vertex_ids=np.unique(sf);sv,screen3=selected_npz_rows(main_path,'source_vertices',vertex_ids);av,screen4=selected_npz_rows(main_path,'actual_source_coordinates',vertex_ids);localf=np.searchsorted(vertex_ids,sf);st=sv[localf];at=av[localf];collapsed=(np.linalg.norm(np.cross(at[:,1]-at[:,0],at[:,2]-at[:,0]),axis=1)==0)&(np.linalg.norm(np.cross(st[:,1]-st[:,0],st[:,2]-st[:,0]),axis=1)>0);mainout=out/'SELECTED-MAIN-SOURCE-ACTUAL-TRIANGLES-ONLY.npz';np.savez_compressed(mainout,global_face_ids=face_ids,global_vertex_ids=vertex_ids,source_faces_global=sf,source_vertices_selected=sv,actual_vertices_selected=av,source_triangles=st,actual_triangles=at,literal_native_collapse_face_ids=face_ids[collapsed]);meshes=[make_mesh('CURRENT-bccbf-UNCHANGED','exact_source',st,face_ids),make_mesh('CURRENT-bccbf-UNCHANGED','actual_native_normalized',at,face_ids,collapsed=collapsed)];del sf,af,sv,av,localf,vertex_ids,face_ids;gc.collect();stock_components=[]
 for part in k['other_normal_parts']:
  with np.load(common.checked(part['full_arrays']),allow_pickle=False)as z:v=z['source_vertices'];f=z['source_faces'];a=z['actual_source_coordinates'];af=z['actual_faces'];collapsed_ids=z['positive_source_faces_collapsed']
  common.require(np.array_equal(f,af),'Part face indices changed');cid,comps=components(v,f);mask=np.zeros(len(f),bool);mask[collapsed_ids]=True;meshes.extend([make_mesh(part['name'],'exact_source',v[f],np.arange(len(f)),cid),make_mesh(part['name'],'actual_native_normalized',a[f],np.arange(len(f)),cid,mask)]);stock_components.append(dict(name=part['name'],all_index_connected_components=comps,source_component_face_labels=common.binding(out/(part['name']+'-INDEX-COMPONENTS.npz'))if False else None));np.savez_compressed(out/(part['name']+'-INDEX-COMPONENTS.npz'),source_face_ids=np.arange(len(f)),source_index_component_id=cid,source_positive_native_collapsed_face_ids=collapsed_ids);stock_components[-1]['source_component_face_labels']=common.binding(out/(part['name']+'-INDEX-COMPONENTS.npz'));del v,f,a,af,cid,mask;gc.collect()
 prefix=json.loads(gzip.decompress(common.checked(k['component_prefix']).read_bytes()));bank=common.checked(k['geometry_bank']).open('rb');components_byid={r['id']:r for r in prefix['components']}
 with np.load(common.checked(k['actual_paths']),allow_pickle=False)as z:a={name:z[name]for name in ['points','offset','line','z','width','height','stroke']}
 p=a['points'];off=a['offset'];low=np.minimum.reduceat(p,off[:-1])-a['width'][:,None]/2;high=np.maximum.reduceat(p,off[:-1])+a['width'][:,None]/2;courses=np.unique(a['z']);allrows=[]
 def footprint(i):return LineString(p[off[i]:off[i+1]]).buffer(float(a['width'][i])/2,quad_segs=32)
 def loadgeo(ref):
  d=prefix['descriptors'][ref];bank.seek(d['offset']);raw=gzip.decompress(bank.read(d['length']));common.require(hashlib.sha256(raw).hexdigest()==d['raw_sha256'],'Component raw geometry changed');return shapely.from_wkb(raw)
 for case in k['cases']:
  records=[];probes=[];sections=[]
  for cid in case['component_ids']:
   owner=components_byid[cid];g=loadgeo(owner['geometry_ref']);top=float(owner['TOP_mm']);prior=float(courses[np.searchsorted(courses,top)-1]);bb=g.bounds;ix=np.flatnonzero((a['z']==top)&(low[:,0]<=bb[2])&(high[:,0]>=bb[0])&(low[:,1]<=bb[3])&(high[:,1]>=bb[1]));ix=np.array([int(i)for i in ix if g.intersection(footprint(int(i))).area>0],np.int64);common.require(len(ix),'Native component lacks actual contributing command');roi=[bb[0]-128-1,bb[1]-128-1,bb[2]-128+1,bb[3]-128+1];rawg=out/('CASE-'+str(case['family_id'])+'-COMPONENT-'+str(cid)+'-ACTUAL-NATIVE-Q8.wkb');rawg.write_bytes(g.wkb);course_rec=dict(component_id=cid,TOP_mm=top,actual_previous_TOP_mm=prior,component=owner,raw_native_footprint=common.binding(rawg),all_contributing_commands=[])
   # Full source/stock section segments for each actually used PL/MID/TOP, no polygon healing.
   plane_values=sorted(set(float(x)for i in ix for x in [top-float(a['height'][i]),top-float(a['height'][i])/2,top]))
   for mi,m in enumerate(meshes):
    for plane in plane_values:
     seg,ids,cop,touches=raw_sections(m['tri'],m['fid'],plane);q=out/('CASE-'+str(case['family_id'])+'-COMPONENT-'+str(cid)+'-MESH-'+str(mi)+'-Z'+str(plane).replace('.','p')+'.npz');np.savez_compressed(q,raw_segments_xyz=seg,global_or_part_face_ids=ids,coplanar_face_ids=cop,touch_points_json=np.array(json.dumps(touches)));sections.append(dict(component_id=cid,normal_part=m['name'],variant=m['variant'],plane_Z_mm=plane,raw=common.binding(q),segments=len(seg),coplanar_faces=len(cop),touch_points=len(touches)))
   for i0 in ix:
    i=int(i0);height=float(a['height'][i]);pl=top-height;mid=top-height/2;xy=p[off[i]:off[i+1]];bead=footprint(i);b=bead.bounds;previous=np.flatnonzero((a['z']==prior)&(low[:,0]<=b[2])&(high[:,0]>=b[0])&(low[:,1]<=b[3])&(high[:,1]>=b[1]));earlier=np.flatnonzero((a['z']==top)&(np.arange(len(a['z']))<i)&(low[:,0]<=b[2])&(high[:,0]>=b[0])&(low[:,1]<=b[3])&(high[:,1]>=b[1]));contacts={}
    for label,ids in [('actual_previous_TOP',previous),('strictly_earlier_current',earlier)]:
     hits=[]
     for j0 in ids:
      j=int(j0);inter=bead.intersection(footprint(j))
      if not inter.is_empty:hits.append(dict(command_id=j,line=int(a['line'][j]),TOP_mm=float(a['z'][j]),PL_mm=float(a['z'][j]-a['height'][j]),HEIGHT_mm=float(a['height'][j]),positive_area=inter.area>0,area_mm2=inter.area,boundary_contact_only=inter.area==0))
     contacts[label]=hits
    probe_xy=[]
    for left,right in zip(xy,xy[1:]):probe_xy.extend([left,(left+right)/2,right])
    probe_xy=np.unique(np.asarray(probe_xy),axis=0);probe_ids=[]
    for x in probe_xy:
     sourcexy=x-128;pid=len(probes);probe_ids.append(pid);probes.append(dict(probe_id=pid,component_id=cid,command_id=i,line=int(a['line'][i]),source_XY=sourcexy.tolist(),PL_mm=pl,MID_mm=mid,TOP_mm=top,normal_part_ray_profiles=[ray(m,sourcexy,[pl,mid,top])for m in meshes]))
    course_rec['all_contributing_commands'].append(dict(command_id=i,line=int(a['line'][i]),stroke=int(a['stroke'][i]),TOP_mm=top,HEIGHT_mm=height,PL_mm=pl,actual_previous_TOP_mm=prior,all_actual_XY=(xy-128).tolist(),width_mm=float(a['width'][i]),all_prior_and_earlier_contacts=contacts,probe_ids=probe_ids))
   records.append(course_rec)
  save(out/('CASE-'+str(case['family_id'])+'-RAW-PROFILES-SECTIONS-COORDINATES.json'),dict(case=case,actual_components_and_commands=records,all_exact_command_vertex_and_segment_midpoint_probes=probes,whole_group_source_and_stock_raw_sections=sections,raw_saved_before_cause_assertions=True));allrows.append(dict(family_id=case['family_id'],group=case['group'],raw=common.binding(out/('CASE-'+str(case['family_id'])+'-RAW-PROFILES-SECTIONS-COORDINATES.json')),components=records,probe_count=len(probes)))
  save(out/'COMPLETED-CASE-PREFIX.json',dict(cases=allrows,seconds=time.monotonic()-start));print(json.dumps(dict(family=case['family_id'],components=len(records),probes=len(probes),seconds=time.monotonic()-start)),flush=True);gc.collect()
 report=dict(status='SAVED_STOCK_START_DISCRIMINATION_RAW_EVIDENCE_COMPLETE_NOT_REPAIR_APPROVAL',config=common.binding(config),producer=common.binding(__file__),main_selected_array_screen=[screen1,screen2,screen3,screen4],main_selected_triangles=common.binding(mainout),all_other_normal_part_index_components=stock_components,cases=allrows,source_full_arrays_loaded=False,no_geometry_regeneration=True,native_runs=0,no_boolean=True,limits=['Ray ownership is exact signed vertical surface evidence for actual command vertices and exact segment midpoints; it does not claim complete bead-volume containment or whole-part interpenetration. All hits, zeros, on-surface events and source/native changes retained; no epsilon or area cutoff.','PL=TOP-actual HEIGHT is recorded separately from actual previous deposited TOP. Neither lower source material nor later rooted material is assumed to be previously deposited.','Index-connected stock components do not imply geometric contact with a different source part. Actual native chronology and sampled owner profiles remain separate.','Raw whole-group PL/MID/TOP triangle intersections preserve rail/mat/ornament context; no plane snapping, topology healing, material union or new stock.'],seconds=time.monotonic()-start,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,print_authorized=False,publication_authorized=False);save(out/'RAW-DISCRIMINATION-REPORT.json',report);print(json.dumps(common.binding(out/'RAW-DISCRIMINATION-REPORT.json')))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',required=True);print(json.dumps(run(p.parse_args().config)))
