"""Associate an unchanged qualified BACK projection with a new FRONT subset bank.

No BACK geometry/projection is regenerated; all original raw references persist.
"""
from pathlib import Path
import argparse,json,time,resource
import shapely
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_common_height_back_positive_prism_v1 as common
import frame_native_paired_subject_adapter_v1 as adapter

def run(path):
 T=time.monotonic();c=m.read(m.binding(path));[m.checked(q)for q in c['dependencies']];adapter.install(m.read(c['subject_contract']));k=m.read(c['config']);src=m.read(c['saved_back']);old=m.read(src['contract']);m.require(src['producer']==old['pure_back_producer'],'Wrong saved BACK producer');m.checked(src['producer'])
 for key in ['config','subject_contract','back_packet','back_assay','back_package']:m.require(old[key]==c[key],'Changed BACK/config/pose source '+key)
 vi=c['view_index'];eye,u,v=common.camera(*k['views'][vi][1:]);m.require(src['schema']==common.SCHEMA and src['view_index']==vi and src['config']==c['config']and src['view']==dict(name=k['views'][vi][0],eye=eye.tolist(),u=u.tolist(),v=v.tolist()),'Changed saved BACK camera/config')
 rows,bank,proof=common.back_courses(m.read(c['back_packet']),m.read(c['back_assay']),c['back_package']);common.validate_course_inventory(src['courses'],range(79))
 for a,b in zip(src['courses'],rows):m.require(all(a[key]==value for key,value in b.items()),'Changed saved actual BACK course metadata')
 D,n=common.stock_depth_bound(k,eye);m.require(src['global_max_all_stock_camera_depth_mm']==D and src['stock_prism_vertex_evaluations']==n and src['strict_positive_margin_mm']==1e-6,'Changed saved BACK positivity domain')
 g=m.geom(src['back_positive_common_HEIGHT_projection']);expected=shapely.union_all([m.geom(q)for q in src['chunks']]);m.require(g.is_valid and expected.symmetric_difference(g).is_empty,'Changed saved BACK raw union');m.checked(c['front_bank'])
 r=dict(src);r.update(producer=m.binding(__file__),contract=m.binding(path),bank=c['front_bank'],immutable_back_reuse=dict(source=c['saved_back'],original_producer=src['producer'],original_front_bank_association=src['bank'],actual_geometry_and_projection_regenerated=False,all_raw_references_unchanged=True),resource=dict(seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss));out=Path(c['output']);m.require(not out.exists(),'Preserve BACK reuse report');out.parent.mkdir(parents=True,exist_ok=True);m.atom(out,r);print(json.dumps(dict(report=m.binding(out),resource=r['resource'])))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--contract',type=Path,required=True);a=p.parse_args();run(a.contract.resolve())
