from pathlib import Path
import json,gzip,hashlib,time,resource,sys,gc
import numpy as np,shapely
from shapely.geometry import Point,LineString
R=Path('/Users/os/repos/baroque-instax-frames');sys.path.insert(0,str(R/'source'));import frame_native_combined_positive_mid_subset_v1 as m
Cpath=Path(sys.argv[1]);C=json.loads(Cpath.read_text());D=Path(C['current_analysis']);old=Path(C['old_native_directory']);O=Path(C['output_directory']);O.mkdir(exist_ok=False);T=time.monotonic()
for ref in C['bindings']:m.checked(ref)
def load(p):
 with np.load(p,allow_pickle=False)as z:return {k:z[k]for k in ['points','offset','line','z','width','height','stroke']}
a=load(D/'paths/ACTUAL-PATHS.npz');b=load(old/'analysis/paths/ACTUAL-PATHS.npz');screen=m.read(m.binding(D/'paths/ALL-LAYER-SCREEN-PREPARED.json'));prefix=json.loads(gzip.decompress((D/'ancestry-output/COMPLETE-COHORT-PREFIX.json.gz').read_bytes()));term=m.read(m.binding(D/'ancestry-output/TERMINAL.json'));ot=m.read(m.binding(old/'analysis/ancestry-output/TERMINAL.json'));op=json.loads(gzip.decompress(m.checked(ot['complete_prefix']).read_bytes()));currentbank=open(m.checked(term['geometry_bank']),'rb');oldbank=open(m.checked(ot['geometry_bank']),'rb')
def get(f,p,ref):
 d=p['descriptors'][ref];f.seek(d['offset']);raw=gzip.decompress(f.read(d['length']));m.require(hashlib.sha256(raw).hexdigest()==d['raw_sha256'],'Geometry binding');return shapely.from_wkb(raw)
families=[]
for f in term['native_unrooted_families']:
 first=prefix['components'][f['all_first_course_ids'][0]];g=get(currentbank,prefix,first['geometry_ref']);nearest=[]
 for q in ot['native_unrooted_families']:
  if q['first_TOP']!=f['first_TOP']:continue
  prev=op['components'][q['all_first_course_ids'][0]];h=get(oldbank,op,prev['geometry_ref']);delta=g.symmetric_difference(h);nearest.append(dict(old_family=q['id'],Hausdorff_mm=g.hausdorff_distance(h),symmetric_difference_area_mm2=delta.area,literal_geometry_equal=delta.is_empty))
 nearest.sort(key=lambda q:q['Hausdorff_mm']);matches=[q['old_family']for q in nearest if q['literal_geometry_equal']];families.append(dict(**f,all_current_members=[prefix['components'][i]for i in f['all_member_ids']],exact_old_first_geometry_family_matches=matches,nearest_same_TOP_old_candidates=nearest[:3],disposition='Preserve actual chronology; exact spatial match permits prior anatomy context only, never physical approval or backdated rooting.'))
def parentink(data,st):
 ids=np.flatnonzero(data['stroke']==st);p=data['points'];off=data['offset'];seg=np.stack([p[off[ids]],p[off[ids+1]-1]],axis=1);return shapely.union_all(shapely.buffer(shapely.linestrings(seg),data['width'][ids]/2,quad_segs=32)),ids
parents=[]
for q in prefix['all_start_parent_owners']:
 st=q['stroke'];ct=q['complete_contact_row'];cands=[x for x in op['all_start_parent_owners']if x['complete_contact_row']['top']==ct['top']];cands.sort(key=lambda x:sum((u-v)**2 for u,v in zip(ct['bounds_XY'],x['complete_contact_row']['bounds_XY'])));g,ids=parentink(a,st);near=[]
 for prev in cands[:3]:
  h,_=parentink(b,prev['stroke']);de=g.symmetric_difference(h);near.append(dict(old_stroke=prev['stroke'],Hausdorff_mm=g.hausdorff_distance(h),symmetric_difference_area_mm2=de.area,literal_geometry_equal=de.is_empty))
 parents.append(dict(stroke=st,TOP=ct['top'],actual_contact=q,all_commands=[dict(command_id=int(i),line=int(a['line'][i]),TOP=float(a['z'][i]),HEIGHT=float(a['height'][i]),width=float(a['width'][i]),source_XY=(a['points'][a['offset'][i]:a['offset'][i+1]]-128).tolist())for i in ids],old_spatial_candidates=near,disposition='Retain no-contact interval and actual ordered material chronology; later merge does not support initiation.'))
# Each current bridge start/end disk against every prior/strictly-earlier actual candidate.
p=a['points'];off=a['offset'];lo=np.minimum.reduceat(p,off[:-1])-a['width'][:,None]/2;hi=np.maximum.reduceat(p,off[:-1])+a['width'][:,None]/2;zvals,starts=np.unique(a['z'],return_index=True);stops=np.r_[starts[1:],len(a['z'])];cache={}
def bead(i):
 if i not in cache:cache[i]=LineString(p[off[i]:off[i+1]]).buffer(float(a['width'][i])/2,quad_segs=32)
 return cache[i]
def hits(start,stop,q):
 ii=np.arange(start,stop);bb=q.bounds;ii=ii[(lo[ii,0]<=bb[2])&(hi[ii,0]>=bb[0])&(lo[ii,1]<=bb[3])&(hi[ii,1]>=bb[1])];return[int(i)for i in ii if q.intersection(bead(int(i))).area>0]
bridges=[]
for bi,g in enumerate(screen['all_bridge_group_checks']):
 ids=np.flatnonzero((a['line']>=g['line'])&(a['line']<=g['endline']));ci=int(np.searchsorted(zvals,g['z']));ee=[]
 for name,j,xy in [('start',int(ids[0]),p[off[ids[0]]]),('end',int(ids[-1]),p[off[ids[-1]+1]-1])]:
  disk=Point(xy).buffer(float(a['width'][j])/2,quad_segs=32);prior=hits(starts[ci-1],stops[ci-1],disk) if ci else [];earlier=hits(starts[ci],j,disk);ee.append(dict(endpoint=name,command_id=j,line=int(a['line'][j]),source_XY=(xy-128).tolist(),previous_actual_command_ids=prior,strictly_earlier_actual_command_ids=earlier,prior_or_earlier_positive=bool(prior or earlier)))
 bridges.append(dict(id=bi,screen=g,all_command_ids=ids.tolist(),endpoints=ee,both_banks_actual_prior_or_earlier_positive=all(q['prior_or_earlier_positive']for q in ee),scope='Actual ordered Q32 endpoint disks; total bridge length is not a span or physical bridging allowance.'))
 currentbbox=[float(np.min(p[off[ids]]-a['width'][ids,None]/2,axis=0)[0]),float(np.min(p[off[ids]]-a['width'][ids,None]/2,axis=0)[1]),float(np.max(p[off[ids+1]-1]+a['width'][ids,None]/2,axis=0)[0]),float(np.max(p[off[ids+1]-1]+a['width'][ids,None]/2,axis=0)[1])];bridges[-1]['source_group_bbox']=list(np.array(currentbbox)-128)
 if len(cache)>5000:cache.clear()
r=dict(status='COMPLETE_CONTROL_SPATIAL_COHORTS_NOT_PHYSICAL_APPROVAL',producer=m.binding(__file__),config=m.binding(Cpath),current_paths=m.binding(D/'paths/ACTUAL-PATHS.npz'),old_paths=m.binding(old/'analysis/paths/ACTUAL-PATHS.npz'),all_families=families,all_parents=parents,all_bridges=bridges,summary=dict(families=len(families),parents=len(parents),bridges=len(bridges),exact_family_matches=sum(bool(q['exact_old_first_geometry_family_matches'])for q in families),families_without_exact_match=[q['id']for q in families if not q['exact_old_first_geometry_family_matches']],parents_without_exact_spatial_geometry=[q['stroke']for q in parents if not any(x['literal_geometry_equal']for x in q['old_spatial_candidates'])],bridge_missing_bank_ids=[q['id']for q in bridges if not q['both_banks_actual_prior_or_earlier_positive']]),resource=dict(seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),print_authorized=False);m.atom(O/'REPORT.json',r);print(json.dumps(dict(summary=r['summary'],resource=r['resource'])))
