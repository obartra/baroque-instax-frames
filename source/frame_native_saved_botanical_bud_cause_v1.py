"""One bounded saved-only Botanical bud arrival/stock/source assay; no native or mesh repair."""
from pathlib import Path
from zipfile import ZipFile
import argparse,json,gzip,hashlib,gc,time,resource
import numpy as np,shapely
from shapely.geometry import LineString,Point,box
from shapely.affinity import translate
import frame_native_saved_stock_start_discrimination_v2 as helper
import frame_native_single_body_project_stream_v2 as common

def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def stream_faces(path,vertices,bounds):
 records=[];faceids=[]
 with ZipFile(path)as z,z.open('source_faces.npy')as f:
  v=np.lib.format.read_magic(f);shape,fort,dtype=np.lib.format.read_array_header_1_0(f)if v==(1,0)else np.lib.format.read_array_header_2_0(f);common.require(not fort and shape[1]==3,'Rowmajor face array')
  for first in range(0,shape[0],8192):
   n=min(8192,shape[0]-first);data=f.read(n*3*dtype.itemsize);common.require(len(data)==n*3*dtype.itemsize,'Face stream complete');q=np.frombuffer(data,dtype).reshape(n,3);tri=vertices[q];lo=tri[:,:,:2].min(1);hi=tri[:,:,:2].max(1);ix=np.flatnonzero((lo[:,0]<=bounds[2])&(hi[:,0]>=bounds[0])&(lo[:,1]<=bounds[3])&(hi[:,1]>=bounds[1]));records.append(q[ix].copy());faceids.append(ix+first)
 return np.concatenate(records),np.concatenate(faceids)
def profile(mesh,xy,planes):
 tri=mesh['tri'];ids=np.flatnonzero((mesh['low'][:,0]<=xy[0])&(mesh['high'][:,0]>=xy[0])&(mesh['low'][:,1]<=xy[1])&(mesh['high'][:,1]>=xy[1]));q=tri[ids];u=q[:,1,:2]-q[:,0,:2];v=q[:,2,:2]-q[:,0,:2];p=np.asarray(xy)-q[:,0,:2];den=u[:,0]*v[:,1]-u[:,1]*v[:,0];good=den!=0;ids=ids[good];q=q[good];u=u[good];v=v[good];p=p[good];den=den[good];w1=(p[:,0]*v[:,1]-p[:,1]*v[:,0])/den;w2=(u[:,0]*p[:,1]-u[:,1]*p[:,0])/den;keep=(w1>=0)&(w2>=0)&(w1+w2<=1);ids=ids[keep];q=q[keep];w1=w1[keep];w2=w2[keep];zs=q[:,0,2]+w1*(q[:,1,2]-q[:,0,2])+w2*(q[:,2,2]-q[:,0,2]);sign=np.sign(mesh['nz'][ids]);order=np.argsort(zs,kind='stable');ids,zs,sign=ids[order],zs[order],sign[order];hits=[dict(face_id=int(mesh['fid'][j]),Z_mm=float(z),normal_Z_sign=int(s),triangle=tri[j].tolist())for j,z,s in zip(ids,zs,sign)];occ=[dict(Z_mm=float(z),signed_upward_winding=int(sign[zs>z].sum()),literal_surface=bool(np.any(zs==z)),material=bool(sign[zs>z].sum()or np.any(zs==z)))for z in planes];return dict(name=mesh['name'],variant=mesh['variant'],hits=hits,planes=occ)
def run(config):
 T=time.monotonic();k=json.loads(Path(config).read_text());[common.checked(x)for x in k['bindings']];O=Path(k['output_directory']);common.require(not O.exists(),'Fresh output');O.mkdir();save(O/'RAW-ENTRY-BEFORE-ASSERTIONS.json',dict(config=common.binding(config),producer=common.binding(__file__),inputs=k))
 prefix=json.loads(gzip.decompress(common.checked(k['current_prefix']).read_bytes()));oldprefix=json.loads(gzip.decompress(common.checked(k['old_prefix']).read_bytes()));bank=common.checked(k['current_bank']).open('rb');oldbank=common.checked(k['old_bank']).open('rb')
 def geo(p,f,ref):d=p['descriptors'][ref];f.seek(d['offset']);b=gzip.decompress(f.read(d['length']));common.require(hashlib.sha256(b).hexdigest()==d['raw_sha256'],'Geometry binding');return shapely.from_wkb(b)
 def gsave(name,g):p=O/(name+'.wkb');p.write_bytes(g.wkb);return dict(raw=common.binding(p),area_mm2=g.area,length_mm=g.length,empty=g.is_empty,bounds=list(g.bounds))
 fixed=json.loads(common.checked(k['fixed_report']).read_text());targets=[r for r in fixed['every_target_comparison']if r['kind']=='FOUR-ROUTE-TARGET-FULL-FAMILY'and r['owner']==1471];common.require([r['TOP']for r in targets]==[2.76,2.84,2.92],'All original target courses');meshes=[];stocks=[]
 for i,name in [(1,'PL-local-bud-underside'),(2,'ROOT-prior-native-bank')]:
  with np.load(common.checked(k['part_arrays'][i]),allow_pickle=False)as z:sv=z['source_vertices'];sf=z['source_faces'];av=z['actual_source_coordinates'];af=z['actual_faces']
  common.require(np.array_equal(sf,af),'Exact stock faces');meshes += [helper.make_mesh(name,'exact_source',sv[sf],np.arange(len(sf))),helper.make_mesh(name,'actual_native',av[af],np.arange(len(af)))];stocks.append(dict(name=name,min_Z=float(sv[:,2].min()),max_Z=float(sv[:,2].max()),bounds=[sv.min(0).tolist(),sv.max(0).tolist()]))
 bounds=[min(r['target_bounds_nativeXY'][0]-128 for r in targets),min(r['target_bounds_nativeXY'][1]-128 for r in targets),max(r['target_bounds_nativeXY'][2]-128 for r in targets),max(r['target_bounds_nativeXY'][3]-128 for r in targets)]
 for m in meshes:bounds=[min(bounds[0],m['low'][:,0].min()),min(bounds[1],m['low'][:,1].min()),max(bounds[2],m['high'][:,0].max()),max(bounds[3],m['high'][:,1].max())]
 bounds=[bounds[0]-1,bounds[1]-1,bounds[2]+1,bounds[3]+1];main=common.checked(k['part_arrays'][0])
 with np.load(main,allow_pickle=False)as z:sv=z['source_vertices']
 sf,fids=stream_faces(main,sv,bounds);vi=np.unique(sf);vs=sv[vi];del sv;gc.collect();av,astream=helper.selected_npz_rows(main,'actual_source_coordinates',vi);ov,ostream=helper.selected_npz_rows(common.checked(k['old_normalized_arrays']),'old_normalized_source_coordinates',vi);lf=np.searchsorted(vi,sf);st=vs[lf];at=av[lf];ot=ov[lf];np.savez_compressed(O/'RAW-EXACT-MAIN-PATCH-ALL-Z-TRIANGLES.npz',global_face_ids=fids,global_vertex_ids=vi,global_faces=sf,source_triangles=st,current_native_triangles=at,old_native_triangles=ot);meshes += [helper.make_mesh('CURRENT-5edb','exact_source',st,fids),helper.make_mesh('CURRENT-5edb','current_native',at,fids),helper.make_mesh('CURRENT-5edb','old_native',ot,fids)];del sf,vi,vs,av,ov,lf;gc.collect()
 with np.load(common.checked(k['paths']),allow_pickle=False)as z:a={n:z[n]for n in ['points','offset','line','z','width','height','stroke']}
 p=a['points'];off=a['offset'];lo=np.minimum.reduceat(p,off[:-1])-a['width'][:,None]/2;hi=np.maximum.reduceat(p,off[:-1])+a['width'][:,None]/2;tops=np.unique(a['z']);commands=[];probes=[];planes=set();native_rows=[]
 def bead(i):return LineString(p[off[i]:off[i+1]]).buffer(float(a['width'][i])/2,quad_segs=32)
 for cid in k['current_component_ids']:
  c=prefix['components'][cid];g=geo(prefix,bank,c['geometry_ref']);top=c['TOP_mm'];prior=float(tops[np.searchsorted(tops,top)-1]);bb=g.bounds;ids=np.flatnonzero((a['z']==top)&(lo[:,0]<=bb[2])&(hi[:,0]>=bb[0])&(lo[:,1]<=bb[3])&(hi[:,1]>=bb[1]));ids=[int(i)for i in ids if g.intersection(bead(int(i))).area>0];native_rows.append(dict(component=c,raw=gsave('COMPONENT-'+str(cid),g),all_contributing_command_ids=ids))
  for i in ids:
   h=float(a['height'][i]);pl=top-h;mid=top-h/2;prevheight=float(a['height'][np.flatnonzero(a['z']==prior)[0]]);prevmid=prior-prevheight/2;planes.update([pl,mid,top,prior,prevmid]);xy=p[off[i]:off[i+1]];raw=dict(command_id=i,line=int(a['line'][i]),stroke=int(a['stroke'][i]),component_id=cid,TOP=top,HEIGHT=h,WIDTH=float(a['width'][i]),PL=pl,MID=mid,previous_TOP=prior,previous_HEIGHT=prevheight,previous_MID=prevmid,source_XY=(xy-128).tolist());commands.append(raw)
   for q in np.unique(np.r_[xy,(xy[:-1]+xy[1:])/2],axis=0):probes.append(dict(kind='ACTUAL_COMMAND_VERTEX_OR_MIDPOINT',command_id=i,component_id=cid,XY=(q-128).tolist(),planes=[pl,mid,top,prior,prevmid]))
 # Exact original target and missing boundaries are probes, not continuous containment claims.
 fixedbank=common.checked(fixed['raw_bank']).open('rb')
 def fixedgeo(ref):d=fixed['geometry_descriptors'][ref];fixedbank.seek(d['offset']);b=gzip.decompress(fixedbank.read(d['length']));common.require(hashlib.sha256(b).hexdigest()==d['raw_sha256'],'Fixed raw bank');return shapely.from_wkb(b)
 for r in targets:
  for label,ref in [('FULL_ORIGINAL_TARGET',r['target_ref']),('ALL_CURRENT_MISSING',r['current']['missing_ref']),('ALL_NEW_MISSING',r['every_new_missing_part_ref'])]:
   g=fixedgeo(ref);gsave(label+'-TOP'+str(r['TOP']),g)
   for xy in shapely.get_coordinates(g):probes.append(dict(kind=label,TOP=r['TOP'],XY=(xy-128).tolist(),planes=[r['TOP']-.08,r['TOP']-.04,r['TOP']]))
 arrival_TOPs=[float(z)for z in tops if 2.44<=z<=2.92]
 for z in arrival_TOPs:
  h=float(a['height'][np.flatnonzero(a['z']==z)[0]]);planes.update([z-h,z-h/2,z])
 profiles=[]
 for q in probes:profiles.append(dict(**q,profiles=[profile(m,q['XY'],q['planes'])for m in meshes]))
 save(O/'RAW-ALL-EXACT-PROFILES-BEFORE-CAUSE-CLAIMS.json',dict(commands=commands,profiles=profiles,stocks=stocks,selection_bounds_sourceXY=bounds,selected_main_faces=len(fids),selected_main_all_Z=True,source_vertex_array_loaded_bytes=2628677*3*8,source_faces_streamed=True,native_arrays_streamed=True,actual_stream=astream,old_stream=ostream))
 sections=[];domain=box(*bounds)
 for mi,m in enumerate(meshes):
  for z in sorted(planes):
   seg,fid,cop,touch=helper.raw_sections(m['tri'],m['fid'],z);np.savez_compressed(O/('M'+str(mi)+'-Z'+str(z).replace('.','p')+'-RAW-SECTION.npz'),segments=seg,face_ids=fid,coplanar_face_ids=cop,touch_json=np.array(json.dumps(touch)));lines=[LineString(q[:,:2]).intersection(domain)for q in seg];cells=list(shapely.polygonize(shapely.get_parts(shapely.union_all([domain.boundary,*lines]))).geoms);material=[];cellrows=[]
   for j,cell in enumerate(cells):q=cell.representative_point();pr=profile(m,[q.x,q.y],[z]);inside=pr['planes'][0]['material'];cellrows.append(dict(cell=j,inside=inside,profile=pr,geometry=gsave('M'+str(mi)+'-Z'+str(z).replace('.','p')+'-CELL'+str(j),cell)))
   # Save every cell and raw segment; no healing, snapping, buffer or area cutoff.
   for j,cell in enumerate(cells):
    if cellrows[j]['inside']:material.append(cell)
   mat=shapely.union_all(material);native=[]
   for side,pr,fp in [('old',oldprefix,oldbank),('current',prefix,bank)]:
    for c in pr['components']:
     if c['TOP_mm']not in arrival_TOPs:continue
     if not box(*c['bounds_source_XY']).intersects(domain):continue
     cg=translate(geo(pr,fp,c['geometry_ref']),xoff=-128,yoff=-128);inter=mat.intersection(cg)
     if not inter.is_empty:native.append(dict(side=side,component_id=c['id'],TOP=c['TOP_mm'],rooted=c['rooted_native_component_ancestry'],intersection=gsave('M'+str(mi)+'-Z'+str(z).replace('.','p')+'-'+side+'-C'+str(c['id']),inter)))
   target_intersections=[dict(TOP=r['TOP'],kind=label,plane_material_overlap=gsave('M'+str(mi)+'-Z'+str(z).replace('.','p')+'-'+label+'-TARGET'+str(r['TOP']),mat.intersection(translate(fixedgeo(ref),xoff=-128,yoff=-128))))for r in targets for label,ref in [('FULL_ORIGINAL_TARGET',r['target_ref']),('ALL_CURRENT_MISSING',r['current']['missing_ref']),('ALL_NEW_MISSING',r['every_new_missing_part_ref'])]]
   sections.append(dict(target_intersections=target_intersections,mesh_name=m['name'],variant=m['variant'],plane=z,raw_cells=cellrows,material=gsave('M'+str(mi)+'-Z'+str(z).replace('.','p')+'-MATERIAL',mat),all_actual_native_intersections=native,coplanar_faces=cop.tolist(),touches=touch))
 save(O/'RAW-ALL-PLANE-MATERIAL-AND-NATIVE-ARRIVALS.json',dict(sections=sections,full_current_components=native_rows,complete_commands=commands,targets=targets,limits='Literal local clipped-plane assay. Every polygonization cell/winding/raw segment retained; no epsilon snapping/healing. All target boundary/command probes are sampled evidence, not continuous bead-volume containment or adhesion. TOP source material is not prior deposited ink. Source form triangles retained exactly by strict reader; any native missing footprint remains a deposition difference and is not waived.'))
 report=dict(status='SAVED_BOTANICAL_BUD_CAUSE_RAW_ASSAY_COMPLETE_NOT_APPROVAL',config=common.binding(config),producer=common.binding(__file__),raw_profiles=common.binding(O/'RAW-ALL-EXACT-PROFILES-BEFORE-CAUSE-CLAIMS.json'),raw_planes=common.binding(O/'RAW-ALL-PLANE-MATERIAL-AND-NATIVE-ARRIVALS.json'),raw_main_patch=common.binding(O/'RAW-EXACT-MAIN-PATCH-ALL-Z-TRIANGLES.npz'),component_ids=k['current_component_ids'],stock_bounds=stocks,seconds=time.monotonic()-T,RSS=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,no_native=True,no_mesh_regeneration=True,no_threshold_waiver=True,print_authorized=False,publication_authorized=False);save(O/'RAW-REPORT.json',report);print(json.dumps(common.binding(O/'RAW-REPORT.json')))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',required=True);print(json.dumps(run(p.parse_args().config)))
