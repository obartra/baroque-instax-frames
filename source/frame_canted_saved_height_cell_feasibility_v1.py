"""Saved literal-facet complexity/height feasibility only. No stock or3D Boolean."""
from pathlib import Path
from fractions import Fraction as Q
import argparse,json,hashlib,gzip,time,resource
import numpy as np
import shapely
from shapely.geometry import Polygon,Point,box
from shapely.strtree import STRtree

def binding(p):p=Path(p).absolute();return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def plane(t):
 p=[[Q(float(v))for v in row]for row in t];u=[p[1][j]-p[0][j]for j in range(3)];v=[p[2][j]-p[0][j]for j in range(3)];n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
 if not n[2]:return None
 a,b=-n[0]/n[2],-n[1]/n[2];return a,b,p[0][2]-a*p[0][0]-b*p[0][1]
def rat(q):return [str(q.numerator),str(q.denominator)]
def run(config):
 T=time.monotonic();k=json.loads(Path(config).read_text());O=Path(k['output']);assert not O.exists();O.mkdir();save(O/'RAW-ENTRY.json',dict(config=binding(config),producer=binding(__file__),inputs=k));
 for r in k['bindings']:assert binding(r['path'])==r
 out=[]
 for row in k['groups']:
  name=row['id'];D=shapely.from_wkb(Path(row['footprint']['path']).read_bytes());cap=Q(float(row['cap']));allpolys=[];labels=[];raw=[];probes=[];facets={}
  for role in ['lower','upper']:
   n=np.load(row[role]['path']);ts=n['triangles_xyz'];ids=n['source_face_indices'];facets[role]=(ts,ids);mn=ts[:,:,2].min(1);mx=ts[:,:,2].max(1)
   # Retain all facet records, including projected degenerates and analytically irrelevant upper planes.
   np.savez_compressed(O/(name+'-'+role+'-ALL-UNCHANGED-RAW-FACETS.npz'),triangles_xyz=ts,source_face_indices=ids)
   stats=dict(role=role,all_count=len(ts),strictly_above_cap_ids=ids[mn>float(cap)].tolist(),at_or_above_cap_ids=ids[mn>=float(cap)].tolist(),projection_degenerate_ids=[],footprint_disjoint_ids=[],active_ids=[])
   for t,fid,lo in zip(ts,ids,mn):
    p=Polygon(t[:,:2]);
    if p.area==0:stats['projection_degenerate_ids'].append(int(fid));continue
    if role=='upper' and lo>=float(cap):continue
    p=p.intersection(D)
    if p.is_empty:stats['footprint_disjoint_ids'].append(int(fid));continue
    stats['active_ids'].append(int(fid));allpolys.append(p);labels.append([role,int(fid)])
   raw.append(stats)
  save(O/(name+'-RAW-FACET-CLASSIFICATION.json'),raw)
  # All actual intersecting projected pairs retained; no arrangement or pair omission.
  tree=STRtree(allpolys);pairs=0;by={};maxdegree=0
  with gzip.open(O/(name+'-ALL-PROJECTION-INTERSECTING-PAIRS.jsonl.gz'),'wt')as f:
   for i,p in enumerate(allpolys):
    js=tree.query(p,predicate='intersects');maxdegree=max(maxdegree,len(js)-1)
    for j in js:
     j=int(j)
     if j<=i:continue
     f.write(json.dumps([labels[i],labels[j]],separators=(',',':'))+'\n');pairs+=1;key=labels[i][0]+'/'+labels[j][0];by[key]=by.get(key,0)+1
  for xy in row['probes']:
   xyq=list(map(Q,xy));rec=dict(XY=xy,footprint_covers=bool(D.covers(Point(xy))),all_covering={});heights={}
   for role,(ts,ids)in facets.items():
    hs=[]
    for t,fid in zip(ts,ids):
     p=plane(t)
     if p is None:continue
     # Exact binary-rational barycentric inclusion, no proximity threshold.
     a=[(Q(float(v[0])),Q(float(v[1])))for v in t];cross=lambda u,v,w:(v[0]-u[0])*(w[1]-u[1])-(v[1]-u[1])*(w[0]-u[0]);s=[cross(a[j],a[(j+1)%3],xyq)for j in range(3)]
     if not(all(v>=0 for v in s)or all(v<=0 for v in s)):continue
     z=p[0]*xyq[0]+p[1]*xyq[1]+p[2];hs.append(z);rec['all_covering'][role]=rec['all_covering'].get(role,[])+[dict(source_face_id=int(fid),affine_abc=[rat(v)for v in p],Z=rat(z),Z_float=float(z))]
    heights[role]=hs
   h=min([cap,max(heights['lower'])]+([min(heights['upper'])]if heights['upper']else[]))if heights['lower']and rec['footprint_covers']else Q(0);rec.update(H_exact=rat(h),H_float=float(h),positive=h>0);probes.append(rec)
  negs=[]
  for neg in k['mechanics']:
   n=np.load(neg['path']);v=n['V']if'V'in n else n['vertices'];f=n['F']if'F'in n else n['faces'];bb=box(*[float(v[:,i].min())for i in [0,1]],*[float(v[:,i].max())for i in [0,1]])
   if not D.intersects(bb):hit=D.intersection(bb);method='Complete operand XY AABB disjoint proof'
   else:
    ps=[Polygon(t[:,:2])for t in v[f] if Polygon(t[:,:2]).area!=0];hit=D.intersection(shapely.union_all(ps));method='Complete literal triangle XY projection union intersection; vertical projected edges retained in original operand binding'
   p=O/(name+'-MECHANICAL-'+Path(neg['path']).stem+'-ALL-XY-HIT.wkb');p.write_bytes(hit.wkb);negs.append(dict(operand=neg,method=method,hit=binding(p),empty=hit.is_empty,area=hit.area,bounds=list(hit.bounds),operand_Z=[float(v[:,2].min()),float(v[:,2].max())]))
  out.append(dict(id=name,footprint=row['footprint'],footprint_area=D.area,raw_classification=binding(O/(name+'-RAW-FACET-CLASSIFICATION.json')),active_projected_polygons=len(allpolys),all_intersecting_projection_pairs=pairs,pairs_by_roles=by,max_projection_degree=maxdegree,pair_raw=binding(O/(name+'-ALL-PROJECTION-INTERSECTING-PAIRS.jsonl.gz')),all_exact_probes=probes,all_mechanics=negs,mechanical_projection_disjoint=all(x['empty']for x in negs)))
  save(O/'RAW-ACTUAL-COMPLEXITY-PROBES-MECHANICS.json',out)
 # Exact switching fixtures exercise only scalar formula, deliberately do not certify a boundary mesher.
 xs=[Q(-1),Q(0),Q(1,4),Q(1,2),Q(1)];fixture=[]
 for x in xs:
  lower=[1+x,1-x];upper=[Q(3,2)+x,Q(3,2)-x];h=min(Q(8,5),max(lower),min(upper));fixture.append(dict(x=rat(x),lower=[rat(v)for v in lower],upper=[rat(v)for v in upper],H=rat(h),H_le_every_upper=all(h<=u for u in upper),H_le_cap=h<=Q(8,5),H_le_max_lower=h<=max(lower)))
 save(O/'RAW-EXACT-SCALAR-SWITCHING-FIXTURES.json',fixture)
 report=dict(status='DIRECT_HEIGHT_SCALAR_AND_COMPLEXITY_FEASIBILITY_ONLY_NO_STOCK',groups=out,fixtures=binding(O/'RAW-EXACT-SCALAR-SWITCHING-FIXTURES.json'),no_3D_Boolean=True,no_source_wholebody=True,no_geometry_generated=True,full_arrangement_not_launched=True,scope='Projected-pair counts are complexity evidence, not actual arrangement cell counts. Exact probe scalar values do not certify global mesh topology, anatomy or printability. All facet records and pairs retained. A future exact arrangement/boundary implementation requires dedicated shared-edge/step-wall fixtures and independent form review.',seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss);save(O/'REPORT.json',report);print(json.dumps(binding(O/'REPORT.json')))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',required=True);run(p.parse_args().config)
