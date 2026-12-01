"""Extract exact arrays/poses from a strict-readback-bound editable multipart archive."""
import argparse,json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
import frame_native_positive_volumes_project_stream_v1 as prep
import frame_native_single_body_project_stream_v2 as shared
from frame_native_source_readback import transform
class Collector:
 def __init__(self,k,rows,out):
  self.parts={str(p['resource_id']):p for p in k['positive_volumes']};self.arrays={};self.counts={};self.out=out
  for row in rows:
   i=str(row['resource_id']);self.arrays[i]={'vertex':np.empty((row['vertices'],3),np.float64),'triangle':np.empty((row['faces'],3),np.int64)};self.counts[i]={'vertex':0,'triangle':0}
 def add(self,kind,attrs,object_id):
  shared.require(object_id in self.arrays,'Unknown actual resource');n=self.counts[object_id][kind];a=self.arrays[object_id][kind];shared.require(n<len(a),'Extra actual array row');keys=('x','y','z') if kind=='vertex' else ('v1','v2','v3');cast=float if kind=='vertex' else int;a[n]=[cast(attrs[key])for key in keys];self.counts[object_id][kind]+=1
 def finish(self):
  for i,a in self.arrays.items():np.savez_compressed(self.out/('ACTUAL-RESOURCE-'+i+'.npz'),vertices=a['vertex'],faces=a['triangle'])
 def verify(self):
  for i,a in self.arrays.items():
   for kind in a:shared.require(self.counts[i][kind]==len(a[kind]),'Missing actual rows')
   v,f=shared.arrays(shared.checked(self.parts[i]['source_mesh']));shared.require(np.array_equal(a['vertex'],v)and np.array_equal(a['triangle'],f),'Actual extraction differs from strict source arrays')
def run(path):
 k=json.loads(Path(path).read_text());project=shared.checked(k['project']);read=json.loads(shared.checked(k['strict_editable_readback']).read_text());shared.require(read['project']==k['project'] and read['all_source_arrays_exact'],'Exact strict binding required');contract,_=prep.load_config(shared.checked(k['preparation_config']));out=Path(k['output_directory']);shared.require(not out.exists(),'Preserve outputs');out.mkdir(parents=True);collector=Collector(contract,read['volumes'],out)
 with ZipFile(project)as z:root,*_=shared.model_skeleton(z,prep.expected_structure(contract),collector)
 build=root.find(shared.CORE+'build/'+shared.CORE+'item');pose=transform(build.get('transform'));origin=np.asarray(k['review_origin_native_mm'],float);review=pose.copy();review[:3,3]-=origin
 rows=[dict(name=p['name'],resource_id=p['resource_id'],actual_arrays=shared.binding(out/('ACTUAL-RESOURCE-'+str(p['resource_id'])+'.npz')),source_mesh=p['source_mesh'],actual_build_4x4=pose.tolist(),actual_component_4x4=np.eye(4).tolist(),actual_source_to_review_4x4=review.tolist())for p in contract['positive_volumes']]
 raw=dict(status='RAW_ACTUAL_ARCHIVE_ARRAYS_SAVED_BEFORE_EQUALITY_ASSERTIONS',project=k['project'],strict_editable_readback=k['strict_editable_readback'],producer=shared.binding(__file__),config=shared.binding(path),parts=rows,no_geometry_operation=True);prep.save(out/'RAW-EXTRACTED-ARRAYS.json',raw);collector.verify();prep.save(out/'ACTUAL-ARCHIVE-PARTS-AND-POSES.json',dict(raw,status='EXACT_ACTUAL_ARCHIVE_ARRAYS_AND_POSES_VERIFIED',all_triangles_and_components_retained=True,native_executed=False,print_authorized=False,publication_authorized=False));return shared.binding(out/'ACTUAL-ARCHIVE-PARTS-AND-POSES.json')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',required=True);print(json.dumps(run(p.parse_args().config),indent=2))
