"""Reuse exact BACK prisms across a new FRONT/config with identical physical domain.

V1 remains immutable and requires literal FRONT config identity. This explicit
adapter permits only new FRONT identities; BACK input/course/camera/stock/pose
identities and every saved raw BACK reference are checked and retained.
"""
from pathlib import Path
import argparse,json,time,resource
import shapely
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_common_height_back_positive_prism_v1 as common
import frame_native_paired_subject_guard_modes_v2 as guard

PHYSICAL=('room_mm','sheet_xy_mm','image_xy_mm','sheet_center_xy','image_center_xy','poses','views','thickness_probes_mm','epsilon_floor_controls_mm','floor_z_mm')
def run(path):
 T=time.monotonic();c=m.read(m.binding(path));[m.checked(q)for q in c['dependencies']];proof=guard.install(m.read(c['subject_contract']));k=m.read(c['config']);src=m.read(c['saved_back']);old=m.read(src['contract']);oldk=m.read(old['config']);oldsubject=m.read(old['subject_contract']);newsubject=m.read(c['subject_contract'])
 m.require(src['producer']==old['pure_back_producer'],'Wrong original pure BACK producer');m.checked(src['producer'])
 for key in ['back_packet','back_assay','back_package']:m.require(old[key]==c[key],'Changed BACK input '+key)
 for key in ['back_packet','back_source_mesh','back_paths','back_assay','back_bank','back_package','back_commands','back_courses','back_course_key','back_package_binding_mode','pose_count','nominal_pose_count','extra_pose_count','pose_guard_mode']:m.require(oldsubject[key]==newsubject[key],'Changed actual BACK or physical domain '+key)
 for key in PHYSICAL:m.require(oldk[key]==k[key],'Changed physical camera/WHITE/stock domain '+key)
 vi=c['view_index'];eye,u,v=common.camera(*k['views'][vi][1:]);m.require(src['schema']==common.SCHEMA and src['view_index']==vi and src['config']==old['config']and src['view']==dict(name=k['views'][vi][0],eye=eye.tolist(),u=u.tolist(),v=v.tolist()),'Changed saved BACK camera/config')
 rows,bank,validation=common.back_courses(m.read(c['back_packet']),m.read(c['back_assay']),c['back_package']);common.validate_course_inventory(src['courses'],range(79))
 for a,b in zip(src['courses'],rows):m.require(all(a[key]==value for key,value in b.items()),'Changed actual BACK course metadata')
 D,n=common.stock_depth_bound(k,eye);m.require(src['global_max_all_stock_camera_depth_mm']==D and src['stock_prism_vertex_evaluations']==n and src['strict_positive_margin_mm']==1e-6,'Changed positivity domain')
 g=m.geom(src['back_positive_common_HEIGHT_projection']);expected=shapely.union_all([m.geom(q)for q in src['chunks']]);m.require(g.is_valid and expected.symmetric_difference(g).is_empty,'Changed saved raw BACK union');m.checked(c['front_bank'])
 r=dict(src);r.update(producer=m.binding(__file__),contract=m.binding(path),config=c['config'],bank=c['front_bank'],immutable_back_reuse=dict(source=c['saved_back'],original_producer=src['producer'],original_front_config=src['config'],original_front_bank_association=src['bank'],all_physical_fields_equal=list(PHYSICAL),actual_geometry_and_projection_regenerated=False,all_raw_references_unchanged=True,old_FRONT_geometry_not_reused=True,scope='Pure BACK only; current FRONT/config association is explicit. Full source/native BACK/course/pose/stock/camera validation retained.'),current_subject_validation_adapter=proof,actual_back_inventory=validation,resource=dict(seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
 out=Path(c['output']);m.require(not out.exists(),'Preserve reuse report');out.parent.mkdir(parents=True,exist_ok=True);m.atom(out,r);print(json.dumps(dict(report=m.binding(out),resource=r['resource'])))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--contract',type=Path,required=True);a=p.parse_args();run(a.contract.resolve())
