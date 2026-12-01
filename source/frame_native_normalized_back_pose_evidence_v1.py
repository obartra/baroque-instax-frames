"""Saved-array exact pose provenance, never a fabricated literal package report."""
from pathlib import Path
import argparse,json,time,resource
import numpy as np
import frame_native_combined_positive_mid_subset_v1 as m
SCHEMA='NORMALIZED_ASSEMBLED_SOURCE_NATIVE_POSE_EVIDENCE_V1'
def run(path):
 T=time.monotonic();c=m.read(m.binding(path));p=m.read(c['packet']);rb=m.read(p['strict_readback']);assembled=p['back'];printsrc=rb['inputs']['source'];m.checked(assembled);m.checked(printsrc);m.require(rb['inputs']['editable']==p['editable'],'Wrong actual native editable')
 with np.load(assembled['path'],allow_pickle=False)as z:av=z['vertices'];af=z['faces']
 with np.load(printsrc['path'],allow_pickle=False)as z:pv=z['vertices'];pf=z['faces']
 shift=np.asarray(c['assembled_to_print_translation_mm'],float);m.require(shift.shape==(3,)and av.shape==pv.shape and np.array_equal(af,pf)and np.array_equal(av+shift,pv),'Not exact full ordered source translation')
 P=np.eye(4);P[:3,3]=shift;parts=rb['parts'];m.require([q['stage']for q in parts]==['editable','sliced'],'Incomplete strict native readback')
 matrices=[];declared=[];limit=rb['numerical_serialization_contract']['absolute_coordinate_limit_mm'];m.require(np.isfinite(limit)and limit>0,'Missing numerical serialization contract')
 for q in parts:
  m.require(q['source']==printsrc and q['all_indexed_source_vertices_and_faces_retained']and q['exact_ordered_face_indices_equal']and [q['vertices'],q['faces']]==[len(av),len(af)],'Strict readback lost source part')
  actual=np.asarray(q['actual_total_4x4']);declared.append(np.asarray(q['declared_source_to_native_4x4']));m.require(0<=q['maximum_source_coordinate_delta_mm']<=limit,'Strict common-coordinate envelope failed');matrices.append(actual)
 m.require(parts[0]['editable_coordinates_exact']is True and np.array_equal(matrices[0],declared[0])and np.array_equal(declared[0],declared[1]),'Editable literal or shared declared placement changed');N=declared[0]@P;expected=np.eye(4);expected[:3,3]=c['normalized_assembled_to_native_translation_mm'];m.require(np.array_equal(N,expected),'Normalized native pose changed');m.require(np.array_equal(np.asarray(av+shift)+matrices[0][:3,3],av+expected[:3,3]),'Composed editable literal vertex placement differs')
 r=dict(schema=SCHEMA,producer=m.binding(__file__),contract=m.binding(path),packet=c['packet'],strict_readback=p['strict_readback'],native_input=p['editable'],sources=[assembled],actual_literal_printable_source=printsrc,actual_editable_printable_to_native_4x4=matrices[0].tolist(),actual_sliced_rebased_mesh_to_native_4x4=matrices[1].tolist(),shared_declared_printable_to_native_4x4=declared[0].tolist(),strict_sliced_common_coordinate_delta_mm=parts[1]['maximum_source_coordinate_delta_mm'],numerical_serialization_contract=rb['numerical_serialization_contract'],assembled_to_print_4x4=P.tolist(),normalized_assembled_to_native_4x4=N.tolist(),pose_translation=expected[:3,3].tolist(),pose_translation_semantics='NORMALIZED_COMPOSED_ASSEMBLED_SOURCE_TO_NATIVE_NOT_LITERAL_BUILD',all_ordered_faces_identical=True,all_vertices_exact_translation=True,vertices=len(av),faces=len(af),measured_subtraction_delta_range=[(pv-av).min(axis=0).tolist(),(pv-av).max(axis=0).tolist()],literal_package_report_claim=False,geometry_native_regenerated=False,resource=dict(seconds=time.monotonic()-T,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),print_authorized=False);out=Path(c['output']);m.require(not out.exists(),'Preserve normalized evidence');m.atom(out,r);print(json.dumps(dict(report=m.binding(out),resource=r['resource'])))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--contract',type=Path,required=True);a=p.parse_args();run(a.contract.resolve())
