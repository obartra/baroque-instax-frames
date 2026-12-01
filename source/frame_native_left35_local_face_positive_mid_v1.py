#!/usr/bin/env python3
"""Left35 local-face positive native MID patches and forward-box proof.

Every retained point lies ahead of the relevant physical LEFT/BOTTOM stock
face by a fixed positive camera-depth margin. The same coordinate inequality
also puts it ahead of any stock point on its ray. Raw face-unassigned pieces
are retained, never zeroed or waived.
"""
from pathlib import Path
import argparse,collections,gc,gzip,hashlib,itertools,json,resource,time
import numpy as np
import shapely
from shapely.geometry import box,Polygon
from frame_native_oblique_film_mask import camera,project_plane,stock_white
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_common_height_back_positive_prism_v1 as common

SCHEMA='LEFT35_LOCAL_FACE_POSITIVE_NATIVE_MID_PATCHES_V1'

def axis_subset(ink,axis,coordinate,eye_component,margin):
    m.require(axis in (0,1) and eye_component!=0 and np.isfinite([coordinate,eye_component,margin]).all() and margin>0,'Invalid local stock face')
    if ink.is_empty:return ink
    m.require(max(abs(x) for x in ink.bounds)<99,'Ink outside clipping rectangle');limit=coordinate+eye_component*margin
    if axis==0:region=box(-100,-100,limit,100) if eye_component<0 else box(limit,-100,100,100)
    else:region=box(-100,-100,100,limit) if eye_component<0 else box(-100,limit,100,100)
    return ink.intersection(region)

def positive_face_projection(ink,mid_z,axis,c,eye,u,v,margin=1e-6):
    m.require(ink.is_valid,'Invalid original ink');selected=axis_subset(ink,axis,c,eye[axis],margin);r=dict(selected=selected,projected=None,disposition='EMPTY_LOCAL_POSITIVE_SUBSET',minimum_actual_local_depth_margin_mm=None)
    if selected.is_empty:return r
    coords=shapely.get_coordinates(selected);world=np.column_stack([coords,np.full(len(coords),mid_z)]);U=world@u;V=world@v;stock_depth=(c-u[axis]*U-v[axis]*V)/eye[axis];difference=world@eye-stock_depth;m.require(np.all(difference>0),'Local positive depth failed');r['minimum_actual_local_depth_margin_mm']=float(np.min(difference));p=project_plane(selected,mid_z,u,v);r['projected']=p
    if not selected.is_valid or not p.is_valid:r.update(disposition='OMITTED_ENTIRE_NUMERICALLY_INVALID_FACE_COURSE',validity_reason=str(shapely.is_valid_reason(p)))
    else:r['disposition']='CONTRIBUTED_VALID_LOCAL_POSITIVE_PLANE'
    return r

def validate_omission(record,original,eye,u,v):
    m.require(record['disposition']=='OMITTED_ENTIRE_NUMERICALLY_INVALID_FACE_COURSE','Unknown omission');saved=m.geom(record['raw_original']);s=m.geom(record['raw_selected']);p=m.geom(record['raw_projected']);m.require(saved.wkb==original.wkb,'Original ink changed');expected=axis_subset(original,record['axis'],record['stock_face_coordinate_mm'],eye[record['axis']],1e-6);actual=project_plane(expected,record['MID_installed_mm'],u,v);m.require(expected.wkb==s.wkb and actual.wkb==p.wkb and (not expected.is_valid or not actual.is_valid),'Valid/unknown omission forbidden');return True

def validate_cases(k,report,base,producer):
    m.require(report['schema']==SCHEMA and report['producer']==producer,'Wrong local producer/schema');eye,u,v=camera(35,-125);m.require(report['view']==dict(name='Left35',eye=eye.tolist(),u=u.tolist(),v=v.tolist()),'Camera mismatch');m.require(len(report['cases'])==10,'Exact10nominalcases required')
    base_occ=m.geom(base['positive_prism_union_occluder'])
    for i,(c,p) in enumerate(zip(report['cases'],k['poses'])):
        expected=['Left35',35,-125,1.16,p,0,None];m.require([c[q] for q in ['view','elevation','azimuth','thickness_mm','pose_dx_dy_dz_mm','epsilon_floor_mm','control']]==expected,'Wrong/duplicate local finite tuple');white=m.geom(c['white']);w,image,_=stock_white(np.asarray(k['sheet_center_xy'])+p[:2],k['sheet_xy_mm'],np.asarray(k['image_center_xy'])+p[:2],k['image_xy_mm'],k['floor_z_mm']+p[2],1.16,u,v);m.require(w.wkb==white.wkb==m.geom(base['cases'][i]['white']).wkb,'Unchanged full WHITE identity failed')
        m.require(len(c['faces'])==2,'Exactly two local stock faces required');left=m.geom(c['faces'][0]['positive_projection']);bottom=m.geom(c['faces'][1]['positive_projection']);occ=m.geom(c['forward_box_positive_occluder']);expected_occ=shapely.union_all([base_occ,left,bottom]);m.require(occ.symmetric_difference(expected_occ).is_empty,'Wrong loaded positive union');missing=m.geom(c['uncovered']);m.require(missing.wkb==white.difference(occ).wkb,'Exact whole WHITE difference failed');m.require(type(c['nominal_white_coverage_complete'])is bool and c['nominal_white_coverage_complete']==bool(missing.is_empty),'Wrong coverage flag');m.require(c['image_projected_mm2']==image.area and c['image_occluded_mm2']==image.intersection(occ).area and c['image_unoccluded_mm2']==image.difference(occ).area,'Image areas mismatch')
        for f,axis,label in zip(c['faces'],[0,1],['LEFT','BOTTOM']):
            coordinate=float(k['sheet_center_xy'][axis]+p[axis]-k['sheet_xy_mm'][axis]/2);m.require(f['stock_face_coordinate_mm']==coordinate and f['positive_depth_margin_mm']==1e-6,'Wrong local physical face coordinate/margin');m.require(f['axis']==axis and f['face']==label and len(f['course_rows'])==79 and [q['group_id'] for q in f['course_rows']]==list(range(79)),'Complete local face79course inventory');part=m.geom(f['raw_physical_face_residual']);remaining=m.geom(f['strict_face_remaining']);m.require(remaining.wkb==part.difference(m.geom(f['positive_projection'])).wkb,'Strict face remaining changed')
        unassigned=m.geom(c['raw_face_unassigned']);after=m.geom(c['unassigned_after_forward_box_bound']);m.require(after.wkb==unassigned.difference(occ).wkb,'Unassigned raw residue silently waived')
    return True

def run(contract_path):
    T=time.monotonic();c=json.loads(contract_path.read_text());m.require(m.binding(__file__)==c['producer'],'Local producer changed');[m.checked(d) for d in c['dependencies']];method=m.read(c['method_contract']);bindings=method['bindings'];base=m.read(bindings['common_HEIGHT_Left35']);cohort=m.read(bindings['common_HEIGHT_cohort']);m.require(bindings['common_HEIGHT_Left35'] in cohort['view_reports'],'Base report missing from current actual cohort');base_contract=m.read(bindings['common_HEIGHT_contract']);m.require(base['producer']==base_contract['producer'],'Wrong base producer');k=json.loads(m.checked(base['config']).read_text());common.validate_case_rows(k,base['config'],base['bank'],base,base_contract['producer']);cause=m.read(bindings['pointcause_and_facepartitions']);m.require(cause['source_report']==bindings['common_HEIGHT_Left35'],'Different physical face source');packet=m.read(bindings['back_packet']);assay=m.read(bindings['back_assay']);rows,bank,back_validation=m.validate_back(packet,assay,bindings['back_package']);del packet,assay;gc.collect();out=Path(c['output']);m.require(not out.exists(),'Preserve earlier trial');out.mkdir();eye,u,v=camera(35,-125);m.require(eye[0]<0 and eye[1]<0 and eye[2]>0,'Frozen visible faces changed');base_occ=m.geom(base['positive_prism_union_occluder']);result=dict(schema=SCHEMA,producer=m.binding(__file__),contract=m.binding(contract_path),method_contract=c['method_contract'],view=dict(name='Left35',eye=eye.tolist(),u=u.tolist(),v=v.tolist()),base_common_HEIGHT_report=bindings['common_HEIGHT_Left35'],back_inventory=back_validation,cases=[],print_authorized=False);m.atom(out/'PREFIX.json',result)
    with open(bank['path'],'rb') as stream:
      for i,p in enumerate(k['poses']):
        caseout=out/('case-%02d'%i);caseout.mkdir();face_source=cause['cases'][i];m.require(face_source['case']==i and face_source['pose']==p and face_source['raw_original_uncovered']==base['cases'][i]['uncovered'],'Wrong cause/facecase binding');center=np.asarray(k['sheet_center_xy'])+p[:2];half=np.asarray(k['sheet_xy_mm'])/2;case=dict(view='Left35',elevation=35,azimuth=-125,thickness_mm=1.16,pose_dx_dy_dz_mm=p,epsilon_floor_mm=0,control=None,white=base['cases'][i]['white'],faces=[])
        for axis,label in [(0,'LEFT'),(1,'BOTTOM')]:
            coordinate=float(center[axis]-half[axis]);f=dict(axis=axis,face=label,stock_face_coordinate_mm=coordinate,positive_depth_margin_mm=1e-6,course_rows=[],chunks=[]);chunk=[]
            for row in rows:
                d=row['geometry_descriptor'];stream.seek(d['offset']);raw=gzip.decompress(stream.read(d['length']));m.require(hashlib.sha256(raw).hexdigest()==d['raw_sha256'],'Saved Q32 ink hash');ink=shapely.from_wkb(raw);del raw;q=positive_face_projection(ink,row['MID_installed_mm'],axis,coordinate,eye,u,v);rec=dict(group_id=row['group_id'],axis=axis,stock_face_coordinate_mm=coordinate,MID_installed_mm=row['MID_installed_mm'],positive_commands=row['positive_commands'],command_id_range=row['command_id_range'],command_IDs_sha256=row['command_IDs_sha256'],source_ink=dict(bank=bank,descriptor=d),disposition=q['disposition'],minimum_actual_local_depth_margin_mm=q['minimum_actual_local_depth_margin_mm'])
                if q['disposition']=='CONTRIBUTED_VALID_LOCAL_POSITIVE_PLANE':
                    rec['raw_projection']=m.save(caseout,'%s-COURSE-%02d-POSITIVE'%(label,row['group_id']),q['projected']);chunk.append(q['projected'])
                elif q['disposition']=='OMITTED_ENTIRE_NUMERICALLY_INVALID_FACE_COURSE':
                    stem='%s-COURSE-%02d-INVALID-'%(label,row['group_id']);rec.update(raw_original=m.save(caseout,stem+'ORIGINAL',ink),raw_selected=m.save(caseout,stem+'SELECTED',q['selected']),raw_projected=m.save(caseout,stem+'PROJECTED',q['projected']),validity_reason=q['validity_reason']);validate_omission(rec,ink,eye,u,v)
                f['course_rows'].append(rec)
                if len(chunk)==16:
                    union=shapely.union_all(chunk);m.require(union.is_valid,'Invalid local chunk union');f['chunks'].append(m.save(caseout,label+'-CHUNK-%02d'%len(f['chunks']),union));chunk.clear();del union
                m.atom(caseout/(label+'-PREFIX.json'),f);del q,ink
            if chunk:
                union=shapely.union_all(chunk);m.require(union.is_valid,'Invalid final chunk union');f['chunks'].append(m.save(caseout,label+'-CHUNK-%02d'%len(f['chunks']),union));chunk.clear();del union
            face_occ=shapely.union_all([m.geom(b) for b in f['chunks']]);m.require(face_occ.is_valid,'Invalid positive face plane union');f['positive_projection']=m.save(caseout,label+'-LOCAL-POSITIVE-PROJECTION',face_occ);prior=next(z for z in face_source['faces'] if z['face']==label);m.require(prior['fixed_axis']=='XY'[axis] and prior['fixed_coordinate_mm']==coordinate,'Physical face coordinate mismatch');f['raw_physical_face_residual']=prior['raw'];f['strict_face_remaining']=m.save(caseout,label+'-STRICT-FACE-REMAINING',m.geom(prior['raw']).difference(face_occ));case['faces'].append(f);del face_occ
        left=m.geom(case['faces'][0]['positive_projection']);bottom=m.geom(case['faces'][1]['positive_projection']);occ=shapely.union_all([base_occ,left,bottom]);m.require(occ.is_valid,'Invalid local positive union');white=m.geom(case['white']);missing=white.difference(occ);_,image,_=stock_white(center,k['sheet_xy_mm'],np.asarray(k['image_center_xy'])+p[:2],k['image_xy_mm'],k['floor_z_mm']+p[2],1.16,u,v);case.update(forward_box_positive_occluder=m.save(caseout,'KNOWN-BASE-PLUS-FORWARD-BOX-POSITIVE-PLANES',occ),uncovered=m.save(caseout,'FULL-WHITE-UNCOVERED',missing),nominal_white_coverage_complete=bool(missing.is_empty),image_projected_mm2=float(image.area),image_occluded_mm2=float(image.intersection(occ).area),image_unoccluded_mm2=float(image.difference(occ).area),raw_face_unassigned=face_source['unassigned_raw'],raw_TOP_face_residual=next(z for z in face_source['faces'] if z['face']=='TOP')['raw']);unassigned=m.geom(case['raw_face_unassigned']);case['unassigned_after_forward_box_bound']=m.save(caseout,'RAW-UNASSIGNED-AFTER-PROVEN-FORWARD-BOUND',unassigned.difference(occ));case['strict_physical_face_partition_remaining']=m.save(caseout,'STRICT-PHYSICAL-FACE-PARTITION-REMAINING',shapely.union_all([m.geom(f['strict_face_remaining']) for f in case['faces']]+[unassigned,m.geom(case['raw_TOP_face_residual'])]));m.atom(caseout/'REPORT.json',case);result['cases'].append(case);m.atom(out/'PREFIX.json',result);print(json.dumps(dict(case=i,uncovered_mm2=missing.area,empty=missing.is_empty,strict_face_unassigned_area_mm2=unassigned.area,elapsed=time.monotonic()-T)),flush=True);del case,left,bottom,occ,white,missing,unassigned;gc.collect()
    result.update(all1580_face_course_case_rows_reconciled=sum(len(f['course_rows']) for q in result['cases'] for f in q['faces'])==1580,nominal_empty=sum(q['nominal_white_coverage_complete'] for q in result['cases']),resource=dict(seconds=time.monotonic()-T,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss));result['decision']='FINITE_LEFT35_ALL10_NOMINAL_FORWARD_BOX_POSITIVE_PROOF' if result['nominal_empty']==10 else 'INCOMPLETE_POSITIVE_LOCAL_FACE_SUBSET_NOT_PAIR_FAILURE';m.atom(out/'REPORT.json',result);validate_cases(k,json.loads((out/'REPORT.json').read_text()),base,c['producer']);print(json.dumps(dict(report=m.binding(out/'REPORT.json'),decision=result['decision'],resource=result['resource'])),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract',required=True,type=Path);a=p.parse_args();run(a.contract.resolve())
