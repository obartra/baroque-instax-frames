#!/usr/bin/env python3
"""Cheap analytic and saved-WHITE semantic fixtures; no native bank projection."""
from pathlib import Path
import argparse,copy,itertools,json,resource,time,gzip,hashlib
import numpy as np
import shapely
from shapely.geometry import box,Polygon
import frame_native_paired_pose_positive_mask_v1 as n

def run(out,config,front_reports):
    start=time.monotonic();m=n.m;m.require(not out.exists(),'Preserve old fixtures');out.mkdir();tests=[]
    def test(name,fn,negative=False):
        try:fn()
        except (ValueError,AssertionError,RuntimeError) as e:
            if not negative:raise
            tests.append(dict(name=name,status='REJECTED_AS_REQUIRED',reason=str(e)));return
        if negative:raise AssertionError('Unexpected acceptance: '+name)
        tests.append(dict(name=name,status='PASS'))
    k=json.loads(config.read_text());ink=box(-2,-2,2,2).difference(box(-.5,-.5,.5,.5))
    selected=n.local.axis_subset(ink,0,0,-.5,.125);expected=box(-2,-2,-.0625,2).difference(box(-.5,-.5,.5,.5))
    test('Exact_binary_axis_halfspace_retains_hole',lambda:m.require(selected.symmetric_difference(expected).is_empty,'Binary set mismatch'))
    # Binary affine map tests exact set identity; physical camera proof is below.
    u=np.array([1.,0,0]);v=np.array([0,1.,1.]);p=n.local.project_plane(ink,1,u,v)
    moved=n.move_back_projection(p,-.125,u,v);actual=n.local.project_plane(ink,.875,u,v)
    test('Exact_BINARY_pure_BACK_projection_translation_set_equality',lambda:m.require(moved.symmetric_difference(actual).is_empty,'Projection/translation mismatch'))
    # Actual camera co-movement preserves eye-depth ordering (floating algebra bound).
    maximum_error=0.
    for vi in range(1,10):
        eye,u,v=n.camera(*k['views'][vi][1:]);axes=n.declared_axes(k,vi,eye)
        for a,s in axes:
            coordinate=0.;P=np.array([0.,0.,-.5]);P[a]=s*.25;t=(P[a]-coordinate)/eye[a];Q=P-t*eye
            for dz in [0,-.15]:
                A=P+[0,0,dz];B=Q+[0,0,dz];err=abs((A@eye-B@eye)-t);maximum_error=max(maximum_error,float(err));m.require(t>0 and A@eye>B@eye and np.linalg.norm([A@u-B@u,A@v-B@v])<1e-13,'Forward same-ray/co-movement identity')
        test('Declared_axis_whole_box_proof_'+k['views'][vi][0],lambda:None)
    test('Reject_unknown_camera_declaration',lambda:n.declared_axes({**k,'views':k['views'][:-1]},1,n.camera(20,-90)[0]),True)
    test('Reject_cardinal_tiny_component_as_axis',lambda:n.local.axis_subset(ink,0,0,0,1e-6),True)
    test('Reject_invalid_translated_union_without_repair',lambda:n.move_back_projection(Polygon([(0,0),(1,1),(0,1),(1,0)]),-.15,u,v),True)
    # Exercise recovery of the pure BACK partition from a mixed217-row saved bank.
    vi=4;eye,u,v=n.camera(*k['views'][vi][1:]);D=max(float(np.dot(q,eye)) for p in k['poses'] for q in m.stock_vertices(k,[p[0],p[1],0],1.16));tiny=box(48,-2,49,2);raw=tiny.wkb;member=gzip.compress(raw,mtime=0);bankpath=out/'SYNTHETIC-Q32-BANK.bin';bankpath.write_bytes(member);bank=m.binding(bankpath);descriptor=dict(offset=0,length=len(member),raw_sha256=hashlib.sha256(raw).hexdigest());selected,_=m.select(tiny,eye,1.,D,1e-6);projected=n.local.project_plane(selected,1.,u,v);rows=[];planes=[dict(part='front_Q12',group_id=i) for i in range(138)]
    for i in range(79):
        row=dict(group_id=i,MID_installed_mm=1.,positive_commands=1,command_id_range=[i,i],command_IDs_sha256=str(i),geometry_descriptor=descriptor);rows.append(row);planes.append(dict(part='back_Q32',**{q:row[q] for q in ['group_id','MID_installed_mm','positive_commands','command_id_range','command_IDs_sha256']},source_ink=dict(bank=bank,descriptor=descriptor),selected_raw_WKB_sha256=hashlib.sha256(selected.wkb).hexdigest(),projected_raw_WKB_sha256=hashlib.sha256(projected.wkb).hexdigest(),disposition='CONTRIBUTED_VALID_POSITIVE_DEPTH_PLANE'))
    src=dict(view_index=vi,view=dict(name=k['views'][vi][0],eye=eye.tolist(),u=u.tolist(),v=v.tolist()),planes=planes,global_max_stock_camera_depth_mm=D,strict_positive_depth_margin_mm=1e-6)
    def partition(source,label):
        child=out/label;child.mkdir();path=child/'SAVED-MIXED-REPORT.json';m.atom(path,source);b=m.binding(path);cohort=dict(producer=m.binding(__file__),run_contract=m.binding(__file__),method_contract=m.binding(__file__),all2170_plane_rows_reconciled=True,case_rows=300,control_rows=30,view_reports=[None]*10);cohort['view_reports'][vi]=b;cp=child/'COHORT.json';m.atom(cp,cohort)
        oldfront=dict(cases=[dict(uncovered=m.save(child,'UNCOVERED',box(0,0,1,1)))],controls=[{}]);g,proof=n.pure_back(dict(saved_MID_cohort=m.binding(cp)),dict(pure_BACK=b,pure_BACK_kind='PARTITIONED_SAVED_MID'),k,vi,rows,oldfront,bank,child);m.require(g.symmetric_difference(projected).is_empty,'Pure BACK extraction union mismatch');return g
    test('All79_BACK_rows_recover_exact_positive_partition_without_FRONT',lambda:partition(src,'PURE-BACK-POSITIVE'))
    f=copy.deepcopy(src);f['planes'][138]['selected_raw_WKB_sha256']='bad';test('Reject_changed_saved_selected_bytes',lambda:partition(f,'BAD-SELECTED'),True)
    f=copy.deepcopy(src);f['planes'][138]['projected_raw_WKB_sha256']='bad';test('Reject_changed_saved_projected_bytes',lambda:partition(f,'BAD-PROJECTED'),True)
    f=copy.deepcopy(src);f['planes'][138]['disposition']='OMITTED_ENTIRE_NUMERICALLY_INVALID_PLANE';test('Reject_valid_saved_plane_omission',lambda:partition(f,'BAD-VALID-OMISSION'),True)
    f=copy.deepcopy(src);f['planes'][138]['group_id']=79;test('Reject_unknown_BACK_partition_ID',lambda:partition(f,'BAD-BACK-ID'),True)
    # All100 nominal WHITE objects match actual prior saved FRONT reports exactly.
    white_count=0
    for vi,path in enumerate(front_reports):
        front=json.loads(path.read_text());eye,u,v=n.camera(*k['views'][vi][1:])
        for i,pose in enumerate(k['poses']):
            w,_,_=n.stock_white(np.asarray(k['sheet_center_xy'])+pose[:2],k['sheet_xy_mm'],np.asarray(k['image_center_xy'])+pose[:2],k['image_xy_mm'],k['floor_z_mm']+pose[2],1.16,u,v);m.require(w.wkb==m.geom(front['cases'][i]['white']).wkb,'Actual100WHITE mismatch');white_count+=1
    test('All100_current_source_pose_WHITE_WKB_identity',lambda:m.require(white_count==100,'Incomplete WHITE Cartesian'))
    # Build an intentionally INCOMPLETE analytic fixture to exercise loaded semantics.
    vi=5;name,e,az=k['views'][vi];eye,u,v=n.camera(e,az);empty=Polygon();eb=m.save(out,'EMPTY',empty)
    actual_rows=[dict(group_id=i,MID_installed_mm=0.,positive_commands=1,command_id_range=[i,i],command_IDs_sha256=str(i),geometry_descriptor=dict(raw_sha256=str(i))) for i in range(79)]
    front=dict(view=dict(full_eligible_slab_projection=eb),cases=[],controls=[])
    r=dict(schema=n.SCHEMA,producer=m.binding(n.__file__),pose_semantics=n.POSE_SEMANTICS,view_index=vi,view=dict(name=name,eye=eye.tolist(),u=u.tolist(),v=v.tolist()),cases=[],controls=[])
    tuples=[(1.16,p,0,None) for p in k['poses']]+[(.0001,[0,0,0],eps,'positive_floor_epsilon') for eps in k['epsilon_floor_controls_mm']]
    for i,(th,p,eps,kind) in enumerate(tuples):
        white,image,_=n.stock_white(np.asarray(k['sheet_center_xy'])+p[:2],k['sheet_xy_mm'],np.asarray(k['image_center_xy'])+p[:2],k['image_xy_mm'],k['floor_z_mm']+p[2]+eps,th,u,v);wb=m.save(out,'WHITE-%02d'%i,white);missing=m.save(out,'MISSING-%02d'%i,white.difference(empty));rows=[]
        for axis,s in n.AXES[vi]:
          for source in actual_rows:
            rows.append(dict(group_id=source['group_id'],axis=axis,paired_MID_mm=p[2],back_dz_mm=p[2],stock_box_forward_coordinate_mm=n.forward_coordinate(k,p,axis,s),positive_depth_margin_mm=1e-6,positive_commands=1,command_id_range=source['command_id_range'],command_IDs_sha256=source['command_IDs_sha256'],source_ink=dict(descriptor=source['geometry_descriptor']),disposition='EMPTY_LOCAL_POSITIVE_SUBSET'))
        c=dict(view=name,elevation=e,azimuth=az,thickness_mm=th,pose_dx_dy_dz_mm=p,epsilon_floor_mm=eps,control=kind,back_dz_mm=p[2],front_dz_mm=0,white=wb,moved_pure_BACK_projection=eb,paired_base_occluder=eb,local_corrector_invoked=True,local_course_rows=rows,local_forward_box_positive_projection=eb,paired_positive_occluder=eb,uncovered=missing,nominal_white_coverage_complete=False,image_projected_mm2=image.area,image_occluded_mm2=0.,image_unoccluded_mm2=image.difference(empty).area)
        target='controls' if kind else 'cases';r[target].append(c);front[target].append(dict(white=wb))
    removed=dict(view=name,control='enclosure_removed_expected_exposure',exposure_detected=True,white=r['cases'][0]['white']);r['controls'].append(removed);front['controls'].append(removed)
    def check(report):return n.validate_result(k,vi,report,m.binding(n.__file__),front,empty,actual_rows)
    test('Complete10nominal_and3controls_loaded_semantics',lambda:check(r))
    mutations=[('forged_empty',lambda f:f['cases'][0].update(uncovered=eb,nominal_white_coverage_complete=True)),('fixed_BACK_at_shifted_stock',lambda f:f['cases'][1].update(back_dz_mm=0)),('fixed_MID_at_shifted_BACK',lambda f:f['cases'][1]['local_course_rows'][0].update(paired_MID_mm=0)),('shifted_FRONT',lambda f:f['cases'][1].update(front_dz_mm=-.15)),('duplicate_pose',lambda f:f['cases'].__setitem__(1,copy.deepcopy(f['cases'][0]))),('wrong_camera',lambda f:f['view']['eye'].__setitem__(0,0)),('wrong_WHITE',lambda f:f['cases'][0].update(white=eb)),('forged_image_area',lambda f:f['cases'][0].update(image_occluded_mm2=1)),('missing_course',lambda f:f['cases'][0]['local_course_rows'].pop()),('unknown_course',lambda f:f['cases'][0]['local_course_rows'][0].update(group_id=79)),('wrong_forward_coordinate',lambda f:f['cases'][0]['local_course_rows'][0].update(stock_box_forward_coordinate_mm=0)),('wrong_margin',lambda f:f['cases'][0]['local_course_rows'][0].update(positive_depth_margin_mm=0)),('wrong_source_descriptor',lambda f:f['cases'][0]['local_course_rows'][0]['source_ink'].update(descriptor={})),('incomplete_Cartesian',lambda f:f['cases'].pop()),('wrong_pose_semantics',lambda f:f.update(pose_semantics='FIXED_BACK'))]
    for label,mutate in mutations:
        f=copy.deepcopy(r);mutate(f);test('Reject_'+label,lambda f=f:check(f),True)
    report=dict(schema='PAIRED_POSE_NATIVE_MASK_ANALYTIC_FIXTURES_V1',producer=m.binding(n.__file__),fixture_producer=m.binding(__file__),tests=tests,positive=sum(q['status']=='PASS' for q in tests),negative=sum(q['status']=='REJECTED_AS_REQUIRED' for q in tests),actual_saved_WHITE_count=white_count,actual_camera_translation_depth_identity_max_float_error_mm=maximum_error,native_bank_projection_executed=False,resource=dict(seconds=time.monotonic()-start,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss));m.atom(out/'REPORT.json',report);print(json.dumps(dict(report=m.binding(out/'REPORT.json'),positive=report['positive'],negative=report['negative'],resource=report['resource'])))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--config',type=Path,required=True);p.add_argument('--front-root',type=Path,required=True);a=p.parse_args();run(a.output,a.config,[a.front_root/('view-%02d'%v)/'output/REPORT.json' for v in range(10)])
