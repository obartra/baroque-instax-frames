"""One bounded 2D prospective full native bud-bank footprint preflight, no stock/native."""
from pathlib import Path
from fractions import Fraction as F
import json,gzip,hashlib,argparse,math,time,resource
import numpy as np,shapely
from shapely.geometry import Point,LineString,Polygon
from shapely.affinity import translate

def binding(p):
 p=Path(p).resolve();h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return dict(path=str(p),sha256=h.hexdigest())
def save(p,d):Path(p).write_text(json.dumps(d,indent=2)+'\n')
def exact_cert(poly,xy):
 # Certifies represented binary-float polygon only; no physical/manufacturing tolerance.
 parts=list(shapely.get_parts(poly));center=Point(xy);owner=next((q for q in parts if q.geom_type=='Polygon'and q.contains(center)),None)
 if owner is None:return dict(center=list(xy),strictly_inside=False)
 p=[F(float(v))for v in xy];ds=[];winding=0;boundary=False
 for ri,ring in enumerate([owner.exterior,*owner.interiors]):
  a=list(ring.coords);w=0
  for j,(aa,bb)in enumerate(zip(a,a[1:])):
   u=[F(float(x))for x in aa];v=[F(float(x))for x in bb];d=[v[i]-u[i]for i in [0,1]];pu=[p[i]-u[i]for i in [0,1]];den=d[0]**2+d[1]**2;t=(pu[0]*d[0]+pu[1]*d[1])/den if den else F(0);t=max(F(0),min(F(1),t));sq=sum((p[i]-u[i]-t*d[i])**2 for i in [0,1]);ds.append((sq,ri,j));cross=d[0]*pu[1]-d[1]*pu[0]
   if sq==0:boundary=True
   if u[1]<=p[1]<v[1]and cross>0:w+=1
   if v[1]<=p[1]<u[1]and cross<0:w-=1
  if ri==0:winding=w
  elif w!=0:return dict(center=list(xy),strictly_inside=False,reason='Exact hole winding')
 if winding==0 or boundary:return dict(center=list(xy),strictly_inside=False,reason='Exact boundary/outside')
 sq,ri,j=min(ds);r=math.sqrt(float(sq))
 while F(r)**2>sq:r=math.nextafter(r,-math.inf)
 return dict(center=list(xy),strictly_inside=True,exact_outer_winding=winding,radius_float_mm=r,diameter_float_mm=2*r,radius_hex=r.hex(),exact_nearest_boundary_distance_squared=[str(sq.numerator),str(sq.denominator)],nearest_ring=ri,nearest_segment=j,exact_radius_squared_leq_all_segment_distance_squared=bool(all(F(r)**2<=v[0]for v in ds)),meaning='Certified closed Euclidean disk in this represented polygon by exact binary-rational center/segment distances and winding. Candidate lower bound, not optimal inradius, source ownership, Bambu emission or physical printability.')
def widths(g):
 if g.is_empty:return dict(empty=True)
 hull=g.convex_hull;v=np.asarray(hull.exterior.coords)[:-1];rows=[]
 for i in range(len(v)):
  edge=v[(i+1)%len(v)]-v[i];norm=np.linalg.norm(edge)
  if norm==0:continue
  n=np.array([-edge[1],edge[0]])/norm;p=v@n;rows.append(dict(edge=i,unit_normal=n.tolist(),min=float(p.min()),max=float(p.max()),width_mm=float(p.max()-p.min())))
 return dict(bounds=list(g.bounds),X_span=g.bounds[2]-g.bounds[0],Y_span=g.bounds[3]-g.bounds[1],convex_hull_min_caliper_width_mm=min(r['width_mm']for r in rows),all_hull_calipers=rows,meaning='Floating caliper breadth of whole footprint/hull, not minimum neck width or an emission guarantee.')
def run(config):
 T=time.monotonic();k=json.loads(Path(config).read_text());[None if binding(r['path'])==r else (_ for _ in ()).throw(ValueError('Changed binding'))for r in k['bindings']];O=Path(k['output']);assert not O.exists();O.mkdir();save(O/'RAW-ENTRY-BEFORE-ASSERTIONS.json',dict(config=binding(config),producer=binding(__file__),inputs=k))
 def out(name,g):p=O/(name+'.wkb');p.write_bytes(g.wkb);return dict(raw=binding(p),empty=g.is_empty,geometry_type=g.geom_type,area_mm2=g.area,length_mm=g.length,bounds=list(g.bounds))
 def bankgeo(meta,path,ref):d=meta['descriptors'][ref];f=Path(path).open('rb');f.seek(d['offset']);raw=gzip.decompress(f.read(d['length']));f.close();assert hashlib.sha256(raw).hexdigest()==d['raw_sha256'];return shapely.from_wkb(raw)
 prefix=json.loads(gzip.decompress(Path(k['prefix']['path']).read_bytes()));oldprefix=json.loads(gzip.decompress(Path(k['old_prefix']['path']).read_bytes()));c=prefix['components'][1401];assert c['TOP_mm']==2.52 and c['rooted_native_component_ancestry'];B=translate(bankgeo(prefix,k['bank']['path'],c['geometry_ref']),xoff=-128,yoff=-128);oldc=oldprefix['components'][1402];OB=translate(bankgeo(oldprefix,k['old_bank']['path'],oldc['geometry_ref']),xoff=-128,yoff=-128)
 route=json.loads(Path(k['route']['path']).read_text());D=bankgeo(route,route['raw_bank']['path'],route['domain_ref']);planes=json.loads(Path(k['planes']['path']).read_text());patchscope=json.loads(Path(k['profiles']['path']).read_text())['selection_bounds_sourceXY'];assert B.bounds[0]>=patchscope[0]and B.bounds[1]>=patchscope[1]and B.bounds[2]<=patchscope[2]and B.bounds[3]<=patchscope[3];records=planes['sections'];get=lambda name,var,z:next(r for r in records if r['mesh_name']==name and r['variant']==var and r['plane']==z);load=lambda r:shapely.from_wkb(Path(r['material']['raw']['path']).read_bytes());oldroot=load(get('ROOT-prior-native-bank','exact_source',2.56000005));actualroot=load(get('ROOT-prior-native-bank','actual_native',2.56000005));newclip=B.intersection(D);expanded=B.difference(D)
 refs={name:out(name,g)for name,g in [('PROSPECTIVE-FULL-CURRENT1401-BANK',B),('OLD-TARGET-UNION-D-NOT-ANATOMY',D),('ACTUAL-OLD-ROOT-PATCH',oldroot),('ACTUAL-SERIALIZED-OLD-ROOT-PATCH',actualroot),('CURRENT1401-CLIPPED-TO-OLD-D',newclip),('PROSPECTIVE-BANK-OUTSIDE-OLD-D',expanded),('OLD1402-BANK',OB),('CURRENT1401-OLD1402-SYMMETRIC-DIFFERENCE',B.symmetric_difference(OB)),('OLDROOT-MINUS-CURRENT-FULLBANK',oldroot.difference(B))]};save(O/'RAW-FOOTPRINTS-BEFORE-ASSERTIONS.json',dict(footprints=refs,current1401=c,old1402=oldc,Z_bottom=k['Z_bottom'],Z_top=k['Z_top']))
 with np.load(k['paths']['path'],allow_pickle=False)as z:a={n:z[n]for n in ['points','offset','line','z','width','height','stroke']}
 p=a['points'];off=a['offset'];bb=np.asarray(B.bounds)+np.array([128,128,128,128]);lo=np.minimum.reduceat(p,off[:-1])-a['width'][:,None]/2;hi=np.maximum.reduceat(p,off[:-1])+a['width'][:,None]/2;ix=np.flatnonzero((a['z']==2.52)&(lo[:,0]<=bb[2])&(hi[:,0]>=bb[0])&(lo[:,1]<=bb[3])&(hi[:,1]>=bb[1]));commands=[];centers=[list(B.centroid.coords)[0],list(B.representative_point().coords)[0],[(B.bounds[0]+B.bounds[2])/2,(B.bounds[1]+B.bounds[3])/2],list(oldroot.centroid.coords)[0]]
 for i in ix:
  xy=p[off[i]:off[i+1]]-128;bead=LineString(xy).buffer(float(a['width'][i])/2,quad_segs=8)
  if bead.intersection(B).area<=0:continue
  commands.append(dict(command_id=int(i),line=int(a['line'][i]),stroke=int(a['stroke'][i]),WIDTH=float(a['width'][i]),HEIGHT=float(a['height'][i]),XY=xy.tolist()));centers.extend(((xy[:-1]+xy[1:])/2).tolist())
 centers=np.unique(np.array(centers),axis=0).tolist();forms=dict(full1401=B,actual_old_root=oldroot,serialized_old_root=actualroot,current1401_Dclip=newclip);certs={n:[exact_cert(g,q)for q in centers]for n,g in forms.items()};measure={n:widths(g)for n,g in forms.items()};certref=O/'ALL-DECLARED-CANDIDATE-EXACT-DISK-CERTIFICATES.json';save(certref,dict(candidates=centers,certificates=certs))
 # Retain full source/PL material and projected prospective constant column at every relevant exact plane.
 compare=[];critical=[2.56000005,2.6399999000000003,2.72000005,2.80000005,2.8799999]
 for z in critical:
  source=load(get('CURRENT-5edb','exact_source',z));pl=load(get('PL-local-bud-underside','exact_source',z));oldcombo=source.union(pl).union(oldroot);newcombo=source.union(pl).union(B);compare.append(dict(plane=z,source=out('Z'+str(z)+'-UNCHANGED-SOURCE',source),PL=out('Z'+str(z)+'-UNCHANGED-PL',pl),oldroot=refs['ACTUAL-OLD-ROOT-PATCH'],fullbank=refs['PROSPECTIVE-FULL-CURRENT1401-BANK'],added_outside_oldD=out('Z'+str(z)+'-COLUMN-OUTSIDE-D',expanded),new_minus_source_and_PL=out('Z'+str(z)+'-FULLBANK-MINUS-SOURCE-PL',B.difference(source.union(pl))),new_vs_old_combined=out('Z'+str(z)+'-PROSPECTIVE-MINUS-CURRENT-COMBINED',newcombo.difference(oldcombo))))
 # Explicit transverse widths at actual onset and complete original critical centerline coordinates.
 transverse=[]
 for name,xy in [('NEW1446-FIRST',[49.157,-43.557]),('ORIGINAL1471-CRITICAL-A',[49.004,-43.566]),('ORIGINAL1471-CRITICAL-B',[49.107,-43.499])]:
  for form,g in forms.items():
   for axis,vec in [('X',[1,0]),('Y',[0,1])]:
    q=np.asarray(xy);v=np.asarray(vec);hit=g.intersection(LineString([q-10*v,q+10*v]));transverse.append(dict(probe=name,XY=xy,form=form,axis=axis,all_intervals=out('WIDTH-'+name+'-'+form+'-'+axis,hit),total_intersection_length_mm=hit.length))
 # Exact installed/source coordinate protected operands; full XY projection is conservative if Z overlaps.
 guards=[];guardcfg=json.loads(Path(k['protected_config']['path']).read_text())
 for neg in guardcfg['negative_meshes']:
  with np.load(neg['mesh']['path'],allow_pickle=False)as z:v=z['V']if'V'in z else z['vertices'];f=z['F']if'F'in z else z['faces']
  nlo=v.min(0);nhi=v.max(0);xysep=bool(B.bounds[2]<nlo[0]or B.bounds[0]>nhi[0]or B.bounds[3]<nlo[1]or B.bounds[1]>nhi[1]);zsep=bool(k['Z_top']<nlo[2]or k['Z_bottom']>nhi[2]);hit=Polygon()if xysep or zsep else B.intersection(shapely.union_all([Polygon(v[t,:2])for t in f]));guards.append(dict(name=neg['name'],input=neg['mesh'],negative_bounds=[nlo.tolist(),nhi.tolist()],literal_XY_AABB_separation=xysep,literal_Z_AABB_separation=zsep,intersection=out('GUARD-'+neg['name'],hit),scope='Strict AABB separation establishes no possible collision, otherwise conservative full XY projection intersection; no 3D Boolean.'))
 for neg in guardcfg['negative_projections']:
  ng=shapely.from_wkb(Path(neg['geometry']['path']).read_bytes());guards.append(dict(name=neg['name'],input=neg['geometry'],intersection=out('GUARD-'+neg['name'],B.intersection(ng))))
 # Retained upper/source AIR includes existing exact finite exceptions only, never expanded to B or old D.
 air=json.loads(Path(k['AIR_report']['path']).read_text());airrows=[]
 for r in air['all27_actual_interior_AIR_checks']:
  if r['group']!=1471 or r['z1']<k['Z_bottom']or r['z0']>k['Z_top']:continue
  ag=bankgeo(air,air['allraw']['path'],r['retained_TOP_AIR']);airrows.append(dict(name=r['name'],z0=r['z0'],z1=r['z1'],retained_AIR=out('AIR-'+r['name']+'-FIXED-KEEPOUT',ag),full_candidate=out('AIR-'+r['name']+'-FULL-CANDIDATE-HIT',B.intersection(ag)),old_root=out('AIR-'+r['name']+'-OLD-ROOT-HIT',oldroot.intersection(ag)),prospective_outside_oldD=out('AIR-'+r['name']+'-OUTSIDE-OLD-D-HIT',expanded.intersection(ag)),scope='Frozen source0583 retained upper/source AIR guard with its existing finite1471 exceptions; original exact geometry retained, no new mask exception. Its historical source lineage is explicit, current5edb preservation evidence is bound separately.'))
 with np.load(k['main_patch']['path'],allow_pickle=False)as z:tris=z['source_triangles'];ids=z['global_face_ids']
 def projected(q):
  g=Polygon(q[:,:2]);return g if g.area!=0 else (LineString(q[:,:2])if len(np.unique(q[:,:2],axis=0))>1 else Point(q[0,:2]))
 pp=[projected(t)for t in tris];projection=shapely.union_all(pp);upper=[];upperids=[]
 for t,fid in zip(tris,ids):
  poly=list(t)
  clipped=[]
  for u,v in zip(poly,poly[1:]+poly[:1]):
   if u[2]>=k['Z_top']:clipped.append(u)
   if (u[2]<k['Z_top']<v[2])or(v[2]<k['Z_top']<u[2]):clipped.append(u+(v-u)*((k['Z_top']-u[2])/(v[2]-u[2])))
  if len(clipped)>=3:upper.append(projected(np.asarray(clipped)));upperids.append(int(fid))
 up=shapely.union_all(upper);provenance=dict(full_local_allZ_source_projection=out('ALL-Z-EXACT-LOCAL-SOURCE-PROJECTION',projection),candidate_outside_actual_source_projection=out('FULLBANK-OUTSIDE-ALL-Z-SOURCE',B.difference(projection)),strict_upper_above292_projection=out('STRICT-UPPER-SOURCE-ABOVE292-PROJECTION',up),candidate_outside_upper_source_projection=out('FULLBANK-OUTSIDE-UPPER-SOURCE',B.difference(up)),all_projected_upper_face_ids=upperids,source_patch_selection_bounds=patchscope,meaning='Exact current5edb local all-Z triangles establish source neighborhood/projection only. A native connected bank or XY projection is not an anatomical organ ownership label. Expanded bank requires its own wholeform review; existing tiny-stock appearance approval is not transferred.')
 proc=json.loads(Path(k['settings']['path']).read_text());ss=proc['candidate_sliced643']['settings'];keys=['wall_generator','min_bead_width','min_feature_size','nozzle_diameter','line_width','outer_wall_line_width','inner_wall_line_width','initial_layer_line_width','wall_loops','filter_out_gap_fill','detect_thin_wall','wall_transition_length'];settings={n:ss.get(n)for n in keys};raw=dict(footprints=refs,widths=measure,all_disk_certificates=binding(certref),actual_complete_rooted_bank_commands=commands,all_transverse_widths=transverse,exact_plane_comparisons=compare,protected_guards=guards,retained_upper_source_AIR=airrows,wholeform_provenance=provenance,actual_effective_settings=settings,complete_current1401_record=c,old1402_record=oldc);save(O/'RAW-ALL-MEASUREMENTS-BEFORE-DISPOSITION.json',raw)
 airhits=[r['name']for r in airrows if not r['full_candidate']['empty']];hardhits=[r['name']for r in guards if not r['intersection']['empty']];best={n:max((q['diameter_float_mm']for q in cs if q.get('strictly_inside')),default=0)for n,cs in certs.items()};status='STOP_NONEMPTY_PROTECTED_OR_RETAINED_AIR_INTERSECTION'if airhits or hardhits else'PROSPECTIVE_FULLBANK_2D_PREFLIGHT_REQUIRES_OWNFORM_REVIEW_NOT_STOCK_AUTHORIZATION'
 report=dict(status=status,config=binding(config),producer=binding(__file__),raw=binding(O/'RAW-ALL-MEASUREMENTS-BEFORE-DISPOSITION.json'),candidate_2D=refs['PROSPECTIVE-FULL-CURRENT1401-BANK'],candidate_Z=[k['Z_bottom'],k['Z_top']],candidate_outside_oldD=refs['PROSPECTIVE-BANK-OUTSIDE-OLD-D'],explicit_design_change='Whole bank footprint beyond old D is an unadopted prospective geometry/design change. D is the old three-course nominal target union, not an anatomical mask, and is not silently enlarged.',actual_rooted_bank_area=B.area,old_root_patch_area=oldroot.area,removed_by_old_D_clip_area_mm2=expanded.area,all_widths=measure,best_declared_certified_disk_diameters_mm=best,actual_bank_WIDTH_values=sorted(set(c['WIDTH']for c in commands)),actual_settings=settings,hard_guard_hits=hardhits,retained_AIR_hits=airhits,critical_planes=critical,current_original1471_family1446='Complete all3 original targets and all current1446/1473 chronology/fidelity remain bound; this 2D proposal does not alter or qualify them.',wholeform_provenance=provenance,interpretation='Clipping width and certified represented disks are measured, but neither establishes Bambu emission or physical printability. Any retained AIR/protected hit stops this candidate. A clean footprint still needs wholeform review and separately authorized actual geometry/native verification.',no_threshold_waiver=True,no_stock_generated=True,no_native=True,no_global_source_operation=True,no_render=True,no_index_edit=True,seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,print_authorized=False,publication_authorized=False);save(O/'REPORT.json',report);print(json.dumps(binding(O/'REPORT.json')))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',required=True);run(p.parse_args().config)
