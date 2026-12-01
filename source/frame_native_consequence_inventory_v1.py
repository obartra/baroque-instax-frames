#!/usr/bin/env python3
"""Complete saved-cohort inventory and consequence-context questions, not approval.

preflight reads bounded JSON/archive metadata and NPZ headers; no arrays/geometry.
inventory/raw require a hash-bound root lease. raw verifies complete actual parent
and source-query command sets/fields; it performs no contact, source, ray or CSG
assay. Missing context is a concrete query, never a zero-warning redesign veto.
"""
from __future__ import annotations
import argparse, ast, collections, gzip, hashlib, io, json, lzma, math, os
from pathlib import Path
import re, resource, signal, struct, sys, tarfile, time, zipfile

SCHEMA='frame-native-consequence-inventory/v1'
DECISIONS={'CLEAR_SCOPED_DIGITAL','CONDITIONAL_DIGITAL_RISK',
 'UNACCEPTABLE_VISIBLE_STRUCTURAL_OR_FIT','INSUFFICIENT_EVIDENCE'}
CATEGORIES={'buried_noncritical','bounded_lower_arrival','permitted_lower_cut_edge',
 'upper_terminal_detail','continuing_primary_form','mechanical_or_film','unknown'}
QUESTIONS={
 'source_3d':'Establish complete current 3D source ownership/intervals and final surface at this whole domain; previous-MID source presence alone is insufficient.',
 'native_skin':'Identify actual emitted later skin, its full domain/depth and rooted ancestry; a future XY cover or whole-course merge does not backdate initial support.',
 'opposed_exposure':'Locate the whole form first, then inspect front and opposed low/side source/native context; disclose side bays and lower silhouette exposure.',
 'functional':'Check actual protected rail, socket roof/cavity, split peg/slot, magnets, photo room and full film border; native role text is not functional ownership.',
 'ordered_bank':'Resolve complete first-parent unsupported arclength and finite previous/strict-earlier bank ancestry. Whole-parent contact/rooted owner is not rooted onset.',
 'terminal_anatomy':'Determine whether this terminating network is upper terminal detail, a discarded lower arrival or required continuing sculpture; termination/area alone does not choose.',
 'one_course_skin':'For this one-course later-merge network, distinguish permitted exposed lower edge from buried material beneath actually supported skin and from a required flower/cup root.',
 'sustained_form':'For every member of this sustained unrooted network, distinguish growing required form from shrinking terminal finish and trace final skin/descendants.',
}

class Invalid(ValueError): pass
def require(ok,msg):
 if not ok: raise Invalid(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def binding(p):return {'path':str(Path(p).resolve()),'sha256':file_sha(p)}
def refkey(r):return (r['path'],r.get('member'),r.get('sha256'))
def bounded_read(f,limit):
 b=f.read(limit+1);require(len(b)<=limit,'Input exceeds declared expanded-byte bound');return b

class Reader:
 def __init__(self,limits):self.limits=limits;self.checked={};self.bytes_read=0
 def checkfile(self,p,expected):
  key=(p,expected)
  if key not in self.checked:
   require(Path(p).is_file(),'Missing current input: '+p)
   require(file_sha(p)==expected,'Stale input: '+p)
   self.checked[key]=Path(p).stat().st_size
 def raw(self,r):
  self.checkfile(r['path'],r.get('container_sha256',r['sha256'])if r.get('member')else r['sha256'])
  if r.get('member'):
   require(r.get('container_sha256'),'Archive member requires container identity')
   with tarfile.open(r['path'],'r:*') as t:
    matches=[m for m in t.getmembers()if m.name==r['member']]
    require(len(matches)==1 and matches[0].isfile(),'Missing/ambiguous non-file archive member')
    require(matches[0].size<=self.limits['max_member_bytes'],'Archive member too large')
    with t.extractfile(matches[0])as f:b=bounded_read(f,self.limits['max_member_bytes'])
   require(sha(b)==r['sha256'],'Stale archive member '+r['member'])
  else:
   with Path(r['path']).open('rb')as f:b=bounded_read(f,self.limits['max_member_bytes'])
  self.bytes_read+=len(b);require(self.bytes_read<=self.limits['max_selected_input_bytes'],'Selected input bound exceeded')
  return b
 def json(self,r):
  b=self.raw(r);codec=r.get('codec','plain')
  if codec=='gzip':
   with gzip.GzipFile(fileobj=io.BytesIO(b))as f:b=bounded_read(f,self.limits['max_expanded_json_bytes'])
  elif codec=='xz':
   with lzma.LZMAFile(io.BytesIO(b))as f:b=bounded_read(f,self.limits['max_expanded_json_bytes'])
  else:require(codec=='plain','Unknown compression')
  require(len(b)<=self.limits['max_expanded_json_bytes'],'Expanded JSON bound exceeded')
  return json.loads(b)

def cause_rows(d):
 if not d:return []
 candidates=[v for v in d.values()if isinstance(v,list)and v and isinstance(v[0],dict)and 'query_index'in v[0]and 'classification'in v[0]]
 require(len(candidates)==1,'Source cause query schema is absent/ambiguous')
 return candidates[0]
def descriptor(prefix,ref):
 d=prefix['descriptors'][ref]
 return {'ref':ref,'raw_sha256':d['raw_sha256'],'storage':d.get('storage','retained_legacy_WKB')}
def subject_check(d,screen,prefix,contacts,causes):
 g=d['gcode']['sha256']
 require(screen['gcode_sha256']==g,'Screen native differs')
 require(contacts['gcode_sha256']==g,'Parent native differs')
 require(prefix['lineage']['inputs']['paths']['sha256']==d['canonical']['sha256'],'Prefix canonical differs')
 if causes:
  require(causes['current_native']['sha256']==d['native']['sha256'],'Source cause native differs')
def load_design(d,rd):
 rd.checkfile(d['native']['path'],d['native']['sha256'])
 docs={k:rd.json(d[k])for k in ['handoff','terminal','prefix','screen','contacts']}
 docs['causes']=rd.json(d['source_causes'])if d.get('source_causes')else None
 docs['anatomy']=rd.json(d['source_disposition'])if d.get('source_disposition')else None
 subject_check(d,docs['screen'],docs['prefix'],docs['contacts'],docs['causes'])
 p=docs['prefix'];t=docs['terminal'];s=docs['screen'];c=docs['contacts'];families=t['native_unrooted_families']
 members=[x for f in families for x in f['all_member_ids']];flags=[x['stroke']for x in s['all_stroke_start_flags']]
 owners=[x['stroke']for x in p['all_start_parent_owners']];parents=[x['stroke']for x in c['cases']]
 require(len(flags)==len(set(flags))and set(flags)==set(owners)==set(parents),'Incomplete/duplicate current parents')
 require(len(members)==len(set(members)),'Duplicate family member ownership')
 unrooted={x['id']for x in p['components']if not x['rooted_native_component_ancestry']}
 require(set(members)==unrooted,'Families do not cover every current unrooted component')
 require(len(p['courses'])==t['courses']==s['logical_layers_completed'],'Course census differs')
 require(t['complete_flagged_parents']==len(flags)==c['complete_parents'],'Parent census differs')
 expected=d['expected']
 observed=dict(courses=len(p['courses']),families=len(families),members=len(members),parents=len(flags),bridges=len(s['all_bridge_group_checks']))
 for k,v in expected.items():require(observed.get(k)==v,'Unexpected '+d['id']+' '+k)
 docs['census']=observed;return docs

def npz_headers(r,rd):
 rd.checkfile(r['path'],r['sha256']);out={};total=0
 with zipfile.ZipFile(r['path'])as z:
  require(len(z.namelist())==len(set(z.namelist())),'Duplicate NPZ member')
  for m in z.infolist():
   require(m.filename.endswith('.npy'),'Unexpected NPZ member')
   with z.open(m)as f:
    require(f.read(6)==b'\x93NUMPY','Invalid NPY header');version=f.read(2)
    n=struct.unpack('<H'if version[0]==1 else'<I',f.read(2 if version[0]==1 else 4))[0]
    require(n<=65536,'NPY header too large');h=ast.literal_eval(f.read(n).decode('latin1'))
   require(not h['fortran_order'],'Unexpected Fortran layout')
   match=re.fullmatch(r'[<>=|]([bui fcSU])(\d+)',h['descr']);require(match is not None,'Unsupported dtype')
   size=int(match[2])*(4 if match[1]=='U'else 1);count=math.prod(h['shape']);total+=count*size
   out[m.filename[:-4]]=dict(shape=h['shape'],dtype=h['descr'],uncompressed_bytes=count*size)
 return dict(fields=out,total_array_bytes=total)

def anatomy_maps(doc):
 out={}
 if not doc:return out
 for f in doc.get('all30_first_arrival_family_decisions',[]):out['family:'+str(f['family'])]=f.get('feature_locations',[])
 for p in doc.get('all57_complete_parent_cause_decisions',[]):out['parent:'+str(p['stroke'])]=[p['feature_location']]
 return out
def query_summary(q,ref):
 return dict(input=ref,query_index=q['query_index'],kind=q['kind'],classification=q['classification'],
  current_TOP=q['current_actual_TOP'],current_HEIGHT=q['current_actual_HEIGHT'],current_MID=q['current_source_MID'],
  previous_TOP=q['previous_actual_TOP'],previous_HEIGHT=q['previous_actual_HEIGHT'],previous_MID=q['previous_source_MID'],
  complete_command_ids=q['actual_current_command_ids'],footprint_ref=q['complete_footprint_ref'],
  source_plane_evidence_only=True)

def default_questions(row):
 qs=['source_3d','native_skin','opposed_exposure','functional']
 if row['kind']=='family':
  f=row['ancestry']
  if f['first_rooted_merge_TOP']is not None and f['course_count']==1:qs.insert(0,'one_course_skin')
  elif f['first_rooted_merge_TOP']is None:qs.insert(0,'terminal_anatomy')
  else:qs.insert(0,'sustained_form')
 else:qs.insert(0,'ordered_bank')
 return qs
def context_candidate(row,ctx,design,reader):
 # These are evidence-backed proposals, never independent reviewer decisions.
 if not ctx:return 'INSUFFICIENT_EVIDENCE',default_questions(row),None
 require(ctx['case']==row['case']and ctx['gcode_sha256']==design['gcode']['sha256'],'Context case/native mismatch')
 require(ctx['subject_sha256']==design['subject']['sha256']and ctx['canonical_sha256']==design['canonical']['sha256'],'Context source/array subject differs')
 require(ctx['whole_domain_complete']is True,'Partial context cannot certify a whole case')
 require(ctx['category']in CATEGORIES,'Unknown context category')
 evidence=ctx.get('evidence',[]);require(evidence,'Context needs bound evidence')
 for e in evidence:reader.checkfile(e['path'],e['sha256'])
 complete={x:ctx.get(x,{}).get('complete')is True for x in ['source_3d','native_emitted_skin','opposed_exposure','functional']}
 for aspect,ok in complete.items():
  if ok:
   c=ctx[aspect];require(c.get('method')and c.get('evidence_indices')and all(type(i)is int and 0<=i<len(evidence)for i in c['evidence_indices']),'Complete context lacks located method/evidence: '+aspect)
 missing=[q for q,k in [('source_3d','source_3d'),('native_skin','native_emitted_skin'),('opposed_exposure','opposed_exposure'),('functional','functional')]if not complete[k]]
 exposure=ctx.get('opposed_exposure',{})
 require(not complete['opposed_exposure']or all(exposure.get(k)for k in ['front','left','right']),'Complete exposure needs actual front/opposed evidence locators')
 fn=ctx.get('functional',{})
 require(not complete['functional']or all(k in fn for k in ['rail','sockets','pegs_slots','magnets','photo_room','film_mask']),'Complete functional scope missing protected domain')
 if ctx.get('concrete_blocking_consequence'):
  require(ctx.get('blocking_evidence_indices')and ctx.get('blocking_owner'),'A veto requires located consequence/evidence, not a raw gap')
  return 'UNACCEPTABLE_VISIBLE_STRUCTURAL_OR_FIT',[],ctx
 if missing:return 'INSUFFICIENT_EVIDENCE',missing,ctx
 require(ctx.get('physical_consequence')and ctx.get('strongest_failure_case'),'Risk context lacks physical consequence/failure search')
 if ctx['category']in {'buried_noncritical','bounded_lower_arrival','permitted_lower_cut_edge','upper_terminal_detail'}:
  require(fn.get('critical_failure')is False,'Risk classification cannot hide a critical failure')
  require(ctx['native_emitted_skin'].get('future_contact_backdated')is False,'Future contact backdated')
  if ctx['category']in {'buried_noncritical','bounded_lower_arrival'}:
   require(ctx['native_emitted_skin'].get('rooted_skin')is True and ctx['native_emitted_skin'].get('depth_domain_evidence'),'Burial needs actual rooted skin/depth domain')
  if ctx['category']=='upper_terminal_detail':require(ctx['native_emitted_skin'].get('does_not_seed_required_continuation')is True,'Upper terminal criterion lacks continuation proof')
  if ctx['category']=='permitted_lower_cut_edge':require(ctx['source_3d'].get('whole_upper_form_and_rail_preserved')is True,'Thin lower edge does not waive lost upper form')
  return 'CONDITIONAL_DIGITAL_RISK',[],ctx
 if ctx.get('ordered_finite_root_certificate')and fn.get('critical_failure')is False:
  return 'CLEAR_SCOPED_DIGITAL',[],ctx
 return 'INSUFFICIENT_EVIDENCE',['ordered_bank'],ctx

def rows_for(d,docs,ctxs,reader):
 p=docs['prefix'];by={x['id']:x for x in p['components']};fams=docs['terminal']['native_unrooted_families'];owners={x['stroke']:x for x in p['all_start_parent_owners']}
 causes=cause_rows(docs['causes']);cq={('member',q['member'])if 'member'in q else('parent',q['stroke']):q for q in causes}
 anatomy=anatomy_maps(docs['anatomy']);rows=[];famof={m:f['id']for f in fams for m in f['all_member_ids']}
 for f in fams:
  members=[]
  for m in f['all_member_ids']:
   c=by[m];members.append({k:c[k]for k in ['id','course','TOP_mm','area_mm2','bounds_source_XY','rooted_native_component_ancestry','first_layer_actual_bed','all_previous_contacts']})
   members[-1]['geometry']=descriptor(p,c['geometry_ref'])
  mechanism='ONE_COURSE_LATER_MERGE'if f['course_count']==1 and f['first_rooted_merge_TOP']is not None else'UNROOTED_NETWORK_TERMINATES_WITHOUT_RECORDED_MERGE'if f['first_rooted_merge_TOP']is None else'SUSTAINED_UNROOTED_THEN_MERGE'
  row=dict(case='family:'+str(f['id']),kind='family',ancestry=f,members=members,factual_mechanism=mechanism,
   source_queries=[query_summary(cq['member',m],d['source_causes'])for m in f['all_member_ids']if('member',m)in cq],
   source_query_missing_members=[m for m in f['all_member_ids']if('member',m)not in cq])
  rows.append(row)
 for st,o in sorted(owners.items()):
  c=o['complete_contact_row'];families=sorted({famof[x['component_id']]for x in o['all_current_owners']if x['component_id']in famof})
  row=dict(case='parent:'+str(st),kind='parent',family_ids=families,current_owner_components=o['all_current_owners'],
   complete_contact=c,Q12_previous_grounded_overlap_mm2=o['Q12_previous_grounded_overlap_mm2'],
   geometry=descriptor(p,o['full_parent_geometry_ref']),
   factual_mechanism='COMPLETE_PARENT_HAS_CONTACT_BUT_ONSET_IS_SEPARATE'if c['previous_contact']or c['strictly_earlier_contact']else'COMPLETE_PARENT_NO_PREVIOUS_OR_EARLIER_CONTACT',
   source_queries=[query_summary(cq['parent',st],d['source_causes'])]if('parent',st)in cq else[],
   source_query_missing_parents=[]if('parent',st)in cq else[st])
  rows.append(row)
 for row in rows:
  row['anatomy_recorded']=anatomy.get(row['case'],[])
  decision,questions,ctx=context_candidate(row,ctxs.get(row['case']),d,reader)
  row.update(proposed_context_disposition=decision,consequence_questions=questions,context_certificate=ctx,independent_approval=False)
 # Every bridge retains an index and all raw facts in a separately bound source.
 bridges=[]
 for i,b in enumerate(docs['screen']['all_bridge_group_checks']):
  bridges.append(dict(case='bridge:'+str(i),raw_screen_index=i,TOP=b['z'],line=b['line'],width=b['width'],
   max_prior_uncovered_interval_mm=b['max_prior_uncovered_centerline_interval_mm'],
   previous_endpoint_contacts=[b['group_start_prior_overlap'],b['group_end_prior_overlap']],
   factual_context='BOTH_PREVIOUS_ENDPOINTS_CONTACT__CALIBRATION_AND_BANK_ANCESTRY_SEPARATE'if b['group_start_prior_overlap']and b['group_end_prior_overlap']else'MISSING_PREVIOUS_ENDPOINT__NEEDS_COMPLETE_ORDERED_LATERAL_BANK_CHAIN',
   raw_ref=d['screen'],independent_approval=False))
 return rows,bridges

def raw_comparison(d,docs,rows,reader):
 import numpy as np
 for r in d['source_files']:reader.checkfile(r['path'],r['sha256'])
 reader.checkfile(d['subject']['path'],d['subject']['sha256'])
 with zipfile.ZipFile(d['native']['path'])as z:
  require(z.namelist().count(d['gcode']['member'])==1,'Missing/ambiguous native Gcode')
  h=hashlib.sha256()
  with z.open(d['gcode']['member'])as stream:
   for b in iter(lambda:stream.read(1024*1024),b''):h.update(b)
  require(h.hexdigest()==d['gcode']['sha256'],'Embedded native Gcode differs')
 reader.checkfile(d['canonical']['path'],d['canonical']['sha256'])
 with np.load(d['canonical']['path'],allow_pickle=False)as z:a={k:z[k]for k in ['points','offset','line','z','width','height','stroke']}
 require(len(a['z'])==docs['screen']['positive_commands'],'Canonical command census mismatch')
 require(np.all(np.diff(a['line'])>=0)and a['offset'][0]==0 and a['offset'][-1]==len(a['points']),'Canonical order invalid')
 starts=np.r_[0,np.flatnonzero(np.diff(a['stroke']))+1];ends=np.r_[starts[1:],len(a['z'])]
 spans={int(a['stroke'][i]):(int(i),int(j))for i,j in zip(starts,ends)};require(len(spans)==len(starts),'Repeated noncontiguous parent')
 for row in rows:
  if row['kind']=='parent':
   st=int(row['case'].split(':')[1]);lo,hi=spans[st];ids=list(range(lo,hi));c=row['complete_contact']
   require(hi-lo==c['commands']and int(a['line'][lo])==c['lines'][0]and int(a['line'][hi-1])==c['lines'][1],'Complete parent command boundary mismatch')
   require(float(a['z'][lo])==c['top']and np.all(a['z'][lo:hi]==a['z'][lo]),'Parent TOP mismatch')
   pts=a['points'][a['offset'][lo]:a['offset'][hi]];h=hashlib.sha256();length=0.
   for i in ids:
    q=a['points'][a['offset'][i]:a['offset'][i+1]];h.update(np.asarray(q,dtype='<f8').tobytes());h.update(np.asarray([a['width'][i],a['height'][i]],dtype='<f8').tobytes());length+=float(np.linalg.norm(np.diff(q,axis=0),axis=1).sum())
   row['raw_parent_comparison']=dict(complete_command_ids=ids,point_count=len(pts),ordered_points_width_height_sha256=h.hexdigest(),whole_centerline_length_mm=length,WIDTH_values=np.unique(a['width'][lo:hi]).tolist(),HEIGHT_values=np.unique(a['height'][lo:hi]).tolist(),source_bounds_centerline=[(pts.min(0)-128).tolist(),(pts.max(0)-128).tolist()],onset_native_XY=pts[0].tolist(),scope='Complete actual parent fields verified, no new contact/ray/source assay or physical approval')
  for q in row['source_queries']:
   ids=np.array(q['complete_command_ids'],dtype=int);require(len(ids)>0 and np.all(a['z'][ids]==q['current_TOP']),'Source query current command set differs')
   if row['kind']=='parent':require(ids.tolist()==row['raw_parent_comparison']['complete_command_ids'],'Source cause did not use whole current parent')
 # Rootedness is never upgraded by this verification.
 return dict(canonical_verified=True,complete_flagged_parent_field_comparisons=sum(r['kind']=='parent'for r in rows),new_geometry_assay=False)

def check_lease(args,config,designs):
 require(args.lease,'Inventory/raw execution requires a root-reviewed exact lease')
 lease=json.loads(Path(args.lease).read_text());require(lease.get('released')is True,'Lease not released')
 require(lease['config_sha256']==file_sha(args.config)and lease['producer_sha256']==file_sha(__file__),'Lease does not bind exact config/producer')
 require(lease['mode']==args.mode and set(lease['designs'])=={d['id']for d in designs},'Lease scope differs')
 require(lease['max_output_bytes']<=config['limits']['max_output_bytes'],'Lease output exceeds frozen maximum')
 signal.alarm(int(lease['max_seconds']));return lease
def atomic_json(path,obj,maxbytes,maxexpanded):
 raw=(json.dumps(obj,separators=(',',':'),allow_nan=False)+'\n').encode();require(len(raw)<=maxexpanded,'Expanded complete output exceeds frozen maximum; no row discarded')
 b=gzip.compress(raw,9,mtime=0);require(len(b)<=maxbytes,'Compressed complete output exceeds lease; no row was discarded')
 path=Path(path);require(not path.exists(),'Refusing to overwrite result');tmp=path.with_name(path.name+'.tmp');tmp.write_bytes(b);tmp.replace(path);return len(b)

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--config',type=Path);ap.add_argument('--mode',choices=['preflight','inventory','raw'],default='preflight');ap.add_argument('--design',action='append');ap.add_argument('--output',type=Path);ap.add_argument('--lease',type=Path);ap.add_argument('--self-check',action='store_true');args=ap.parse_args()
 if args.self_check:return self_check()
 require(args.config,'Config required');config=json.loads(args.config.read_text());require(config['schema']==SCHEMA,'Wrong schema');designs=[d for d in config['designs']if not args.design or d['id']in args.design];require(designs,'No selected designs')
 require(not args.design or set(args.design)=={d['id']for d in designs},'Unknown design selector')
 lease=check_lease(args,config,designs)if args.mode!='preflight'else None
 if args.mode=='preflight':signal.alarm(config['limits']['preflight_max_seconds'])
 T=time.monotonic();reports=[];rd=Reader(config['limits']);contexts=rd.json(config['contexts'])if config.get('contexts')else {'designs':{}}
 for d in designs:
  docs=load_design(d,rd);headers=npz_headers(d['canonical'],rd)
  if args.mode=='preflight':
   reports.append(dict(design=d['id'],census=docs['census'],npz_headers=headers,metadata_roles='Saved complete factual cohort/source-at-plane context only; no source/native surface or independent disposition recomputed',planned_rows=sum(docs['census'][k]for k in ['families','parents','bridges']),raw_materialization_required=False));continue
  ctxs=contexts.get('designs',{}).get(d['id'],{})
  rows,bridges=rows_for(d,docs,ctxs,rd);raw=raw_comparison(d,docs,rows,rd)if args.mode=='raw'else None
  reports.append(dict(design=d['id'],native=d['native'],gcode=d['gcode'],canonical=d['canonical'],census=docs['census'],rows=rows,bridges=bridges,raw_comparison=raw,decision_counts=dict(collections.Counter(r['proposed_context_disposition']for r in rows))))
 result=dict(schema=SCHEMA,mode=args.mode,status='COMPLETE_SAVED_COHORT_CONTEXT_INVENTORY_NOT_APPROVAL',config=binding(args.config),producer=binding(__file__),designs=reports,question_dictionary=QUESTIONS,checked_input_files=len(rd.checked),selected_input_bytes=rd.bytes_read,resource=dict(seconds=time.monotonic()-T,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),bounds=config['limits'],independent_approval=False,print_authorized=False,publication_authorized=False)
 if lease:
  require(result['resource']['peak_RSS_bytes']<=lease['max_RSS_bytes'],'Measured RSS exceeds lease')
  require(args.output,'Output directory required');args.output.mkdir(exist_ok=False,parents=True)
  atomic_json(args.output/'REPORT.json.gz',result,lease['max_output_bytes'],config['limits']['max_expanded_output_bytes'])
  print(json.dumps(dict(output=str(args.output/'REPORT.json.gz'),censuses=[r['census']for r in reports],resource=result['resource']),indent=2))
 else:print(json.dumps(result,indent=2))

def self_check():
 # Mechanism facts cannot manufacture upper-detail labels or approval.
 f=dict(case='family:7',kind='family',ancestry={'first_rooted_merge_TOP':None,'course_count':1})
 require(default_questions(f)[0]=='terminal_anatomy','A terminating path was falsely called upper detail')
 p=dict(case='parent:9',kind='parent');require(default_questions(p)[0]=='ordered_bank','Parent onset question missing')
 require(context_candidate(p,None,{'gcode':{'sha256':'x'}},None)[0]=='INSUFFICIENT_EVIDENCE','Missing context incorrectly accepted')
 try:context_candidate(p,{'case':'parent:9','gcode_sha256':'wrong'}, {'gcode':{'sha256':'x'}},None)
 except Invalid:pass
 else:raise Invalid('Wrong native context not rejected')
 print(json.dumps({'status':'SELF_CHECK_PASSED','checks':['terminating_network_not_automatic_upper_detail','whole_parent_requires_onset_context','missing_context_not_pass','wrong_native_context_rejected']}))

if __name__=='__main__':
 try:main()
 except (Invalid,OSError,KeyError,ValueError)as exc:
  print(json.dumps({'status':'INCOMPLETE_NO_APPROVAL','error':str(exc)},indent=2),file=sys.stderr);raise SystemExit(2)
