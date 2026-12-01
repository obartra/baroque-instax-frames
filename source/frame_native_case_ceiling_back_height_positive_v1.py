"""Per-case positive BACK common actual-HEIGHT subset strictly above full stock Z.
Saved native ink only; exact case WHITE retained. No source/native regeneration.
"""
from pathlib import Path
import argparse,hashlib,gzip,json,math,time,resource,gc
from decimal import Decimal,localcontext
import numpy as np
import shapely
from shapely.geometry import Polygon,Point,box
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_common_height_back_positive_prism_v1 as common
import frame_native_paired_subject_adapter_v1 as adapter
from frame_native_full_slab_film_mask import project_slab
from frame_native_oblique_film_mask import camera,stock_white

def inward_float(x,lower):
    f=float(x)
    if (Decimal.from_float(f)<x if lower else Decimal.from_float(f)>x):
        f=float(np.nextafter(f,np.inf if lower else -np.inf))
    return f

def proof_camera(eye,u,v):
    with localcontext()as c:
        c.prec=100;E,U,V=[[Decimal.from_float(float(a))for a in q]for q in [eye,u,v]]
        cross=[U[1]*V[2]-U[2]*V[1],U[2]*V[0]-U[0]*V[2],U[0]*V[1]-U[1]*V[0]];det=sum(a*b for a,b in zip(cross,E))
        m.require(cross[2]>0 and det>0,'Camera must preserve strictlypositive depth from positiveZ at matchedUV')
        return dict(cross_U_V_Z_decimal=str(cross[2]),det_U_V_eye_decimal=str(det),depth_per_positive_Z_decimal=str(det/cross[2]),claim='At identical actualUV, deltaXYZ isparallelcross(U,V); positiveZdifference gives positiveeye-depth exactly for these represented floatcamera coefficients. No exactorthonormal assumption.')

def fixtures():
    results=[]
    for e,u,v in [(np.array([0.,0.,1.]),np.array([1.,0.,0.]),np.array([0.,1.,0.])),camera(35,-125)]:
        p=proof_camera(e,u,v);m.require(Decimal(p['depth_per_positive_Z_decimal'])>0,'Positive camera fixture');results.append(dict(test='matchedUV_positiveZ_implies_forward',status='PASS',proof=p))
    try:proof_camera(np.array([0.,0.,-1.]),np.array([1.,0.,0.]),np.array([0.,1.,0.]))
    except ValueError:results.append(dict(test='reversed_eye_rejected',status='PASS'))
    else:raise ValueError('Reversed eye accepted')
    with localcontext()as c:
        c.prec=100
        for x in [Decimal('0.1'),Decimal('-0.189'),Decimal('3.6')-Decimal('0.0999999')-Decimal('3.6')-Decimal('.15')]:
            lo=inward_float(x,True);hi=inward_float(x,False);m.require(Decimal.from_float(lo)>=x and Decimal.from_float(hi)<=x,'Inward interval rounding');results.append(dict(test='actualHEIGHT_inward_rounding',status='PASS',x=str(x),lower=lo,upper=hi))
    e,u,v=camera(35,-125);g=box(-1,-1,1,1).difference(box(-.3,-.3,.3,.3));stock=-.189;floor=float(np.nextafter(stock,np.inf));p=project_slab(g,floor,-.15,u,v,stock);m.require(p.is_valid and not p.is_empty,'Real clipped prism positive');results.append(dict(test='genuine_partial_HEIGHT_prism_with_hole',status='PASS'))
    try:project_slab(g,stock,-.15,u,v,stock)
    except ValueError:results.append(dict(test='equal_ceiling_rejected_by_strict_slab_guard',status='PASS'))
    else:raise ValueError('Equal ceiling accepted')
    m.require(project_slab(Polygon(),floor,-.15,u,v,stock).is_empty,'Removed prism control');results.append(dict(test='removed_geometry_stays_empty',status='PASS'))
    return results

def context(path):
    c=json.loads(path.read_text());m.require(m.binding(__file__)==c['producer'],'Producer changed')
    for x in c['dependencies']:m.checked(x)
    subject=m.read(c['subject']);proof=adapter.install(subject);k=m.read(c['config']);m.require(c['config']==subject['front_config'],'Subject/currentconfig mismatch')
    packet=m.read(c['back_packet']);assay=m.read(c['back_assay']);rows,bank,val=common.back_courses(packet,assay,c['back_package']);m.require(packet['paths']==subject['back_paths'],'Back paths mismatch')
    m.require(c['source_front']==subject['front_source_mesh']and c['source_back']==subject['back_source_mesh'],'Actualsource bindings mismatch')
    for b in [c['source_front'],c['source_back']]:m.checked(b)
    base=m.read(c['base']);vi=c['view_index'];base_lineage=m.read(base['contract'])if 'config'not in base else base;m.checked(base['producer']);m.require(base['view_index']==vi and base_lineage['config']==c['config'],'Base view/config mismatch');eye,u,v=camera(*k['views'][vi][1:]);m.require(base['view']==dict(name=k['views'][vi][0],eye=eye.tolist(),u=u.tolist(),v=v.tolist()),'Frozen camera changed');m.require(len(base['cases'])==len(k['poses'])and len(base['controls'])==3,'Complete fixed cases/controls required')
    with np.load(m.checked(packet['paths']),allow_pickle=False)as a:z=a['z'];h=a['height'];line=a['line']
    seen=np.zeros(len(z),bool)
    for row in rows:
        ids=np.flatnonzero(z==row['TOP_native_mm']);m.require(not seen[ids].any(),'Duplicate command partition');seen[ids]=True
        with localcontext()as cx:
            cx.prec=100;lower=max(Decimal.from_float(float(z[i]))-Decimal.from_float(float(h[i]))+Decimal.from_float(-3.6)for i in ids);upper=min(Decimal.from_float(float(z[i]))+Decimal.from_float(-3.6)for i in ids)
        row['common_actual_bottom_decimal']=str(lower);row['common_actual_top_decimal']=str(upper);row['common_actual_bottom_inward_float']=inward_float(lower,True);row['common_actual_top_inward_float']=inward_float(upper,False)
    m.require(seen.all()and len(rows)==79,'Complete79nativeHEIGHT required');del assay,packet,z,h,line,seen;gc.collect()
    cp=proof_camera(eye,u,v);controls=fixtures();return c,k,rows,bank,val,base,eye,u,v,cp,controls,proof

def run(path,phase):
    t=time.monotonic();c,k,rows,bank,val,base,eye,u,v,cp,controls,proof=context(path);out=Path(c['output'])/phase;m.require(not out.exists(),'Preserve earlier output');out.mkdir(parents=True)
    report=dict(schema='CASE_CEILING_BACK_COMMON_ACTUAL_HEIGHT_POSITIVE_SUBSET_V1',producer=m.binding(__file__),contract=m.binding(path),base=c['base'],config=c['config'],subject=c['subject'],view_index=c['view_index'],view=base['view'],actual_back_inventory=val,all79_HEIGHT_inventory=rows,camera_forward_proof=cp,predicate_controls=controls,subject_guard=proof,source_or_native_changes=0,print_authorized=False)
    m.atom(out/'PREFIX.json',report)
    if phase=='preflight':
        report.update(status='PREFLIGHT_PASS_NO_PRISM_PROJECTION',resource=dict(seconds=time.monotonic()-t,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss));m.atom(out/'REPORT.json',report);print(json.dumps(dict(status=report['status'],resource=report['resource'])));return
    m.require(phase=='project','Unknown phase');cache={};all_cases=[];all_controls=[]
    def evaluate(q,index,control=False):
        p=q['pose_dx_dy_dz_mm'];th=q['thickness_mm'];eps=q['epsilon_floor_mm'];stock_max=float(k['floor_z_mm']+p[2]+eps+th);dz=float(p[2]);key=(dz,stock_max);ci=len(cache)
        white,image,_=stock_white(np.array(k['sheet_center_xy'])+p[:2],k['sheet_xy_mm'],np.array(k['image_center_xy'])+p[:2],k['image_xy_mm'],k['floor_z_mm']+p[2]+eps,th,u,v);m.require(white.wkb==m.geom(q['white']).wkb,'PhysicalWHITE changed');occ0=m.geom(q.get('positive_occluder',q.get('paired_positive_occluder')));missing0=m.geom(q['uncovered']);m.require(white.difference(occ0).wkb==missing0.wkb,'Base saved positive/missing semantics changed')
        if key not in cache:
            d=out/('cache-%02d'%ci);d.mkdir();rec=dict(dz_mm=dz,full_stock_maximum_Z_mm=stock_max,strict_floor_nextafter_mm=float(np.nextafter(stock_max,np.inf)),all79_course_rows=[],chunks=[]);chunks=[]
            with open(bank['path'],'rb')as f:
                for row in rows:
                    r=dict(group_id=row['group_id'],positive_commands=row['positive_commands'],command_id_range=row['command_id_range'],command_IDs_sha256=row['command_IDs_sha256'],source_Q32_ink=dict(bank=bank,descriptor=row['geometry_descriptor']))
                    with localcontext()as cx:
                        cx.prec=100;low=Decimal(row['common_actual_bottom_decimal'])+Decimal.from_float(dz);high=Decimal(row['common_actual_top_decimal'])+Decimal.from_float(dz)
                    bottom=max(inward_float(low,True),float(np.nextafter(stock_max,np.inf)));top=inward_float(high,False);r.update(actual_bottom_decimal=str(low),actual_top_decimal=str(high),clipped_bottom_mm=bottom,clipped_top_mm=top)
                    if bottom>=top:r['disposition']='NO_GENUINE_HEIGHT_ABOVE_CASE_STOCK_MAX';rec['all79_course_rows'].append(r);continue
                    desc=row['geometry_descriptor'];f.seek(desc['offset']);raw=gzip.decompress(f.read(desc['length']));m.require(hashlib.sha256(raw).hexdigest()==desc['raw_sha256'],'Actual Q32 ink descriptor hash');ink=shapely.from_wkb(raw);m.require(ink.is_valid,'Invalid actualink STOP');projected=project_slab(ink,bottom,top,u,v,stock_max);r['projected_actual_clipped_prism']=m.save(d,'COURSE-%02d'%row['group_id'],projected);m.require(projected.is_valid,'Invalid actualprism projection STOP');r['disposition']='CONTRIBUTED_GENUINE_CASE_CEILING_HEIGHT_SUBSET';chunks.append(projected);rec['all79_course_rows'].append(r)
                    if len(chunks)==16:
                        g=shapely.union_all(chunks);m.require(g.is_valid,'Invalid chunk');rec['chunks'].append(m.save(d,'CHUNK-%02d'%len(rec['chunks']),g));chunks.clear()
                    del raw,ink,projected;m.atom(d/'PREFIX.json',rec)
            if chunks:
                g=shapely.union_all(chunks);m.require(g.is_valid,'Invalid lastchunk');rec['chunks'].append(m.save(d,'CHUNK-%02d'%len(rec['chunks']),g));chunks.clear()
            g=shapely.union_all([m.geom(x)for x in rec['chunks']]);m.require(g.is_valid,'Invalid all79union');rec['genuine_BACK_positive_subset']=m.save(d,'ALL79-GENUINE-ABOVE-STOCK-Z',g);m.require([r['group_id']for r in rec['all79_course_rows']]==list(range(79)),'Complete79 disposition rows');m.atom(d/'REPORT.json',rec);cache[key]=dict(report=m.binding(d/'REPORT.json'),geometry=rec['genuine_BACK_positive_subset'])
        added=m.geom(cache[key]['geometry']);occ=shapely.union_all([occ0,added]);missing=white.difference(occ);m.require(occ.is_valid and missing.is_valid,'Invalid finalpositive/missing');prefix=('CONTROL'if control else'CASE')+'-%02d'%index
        result=dict(**{a:q[a]for a in ['view','elevation','azimuth','thickness_mm','pose_dx_dy_dz_mm','epsilon_floor_mm','control']},white=q['white'],prior_positive_occluder=q.get('positive_occluder',q.get('paired_positive_occluder')),prior_uncovered=q['uncovered'],additional_BACK_cache=cache[key],positive_occluder=m.save(out,prefix+'-POSITIVE',occ),uncovered=m.save(out,prefix+'-UNCOVERED',missing),nominal_white_coverage_complete=missing.is_empty,image_projected_mm2=image.area,image_occluded_mm2=image.intersection(occ).area,image_unoccluded_mm2=image.difference(occ).area)
        return result
    for i,q in enumerate(base['cases']):all_cases.append(evaluate(q,i));m.atom(out/'CASES-PREFIX.json',dict(cases=all_cases))
    for i,q in enumerate(base['controls'][:-1]):all_controls.append(evaluate(q,i,True))
    removed=base['controls'][-1];m.require(removed['exposure_detected']is True,'Removedpositivecontrol');all_controls.append(removed)
    report.update(cases=all_cases,controls=all_controls,cache_reports=[v['report']for v in cache.values()],physical_sufficient=sum(q['nominal_white_coverage_complete']for q in all_cases),physical_cases=len(all_cases),control_scope='Original2epsilon floor+.001/.01 at.0001thickness plus unchanged removed enclosure control. Diagnostic, neverforcedEMPTY.',resource=dict(seconds=time.monotonic()-t,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),decision='FINITE_FULL_WHITE_POSITIVE_SUBSET_SUFFICIENT'if all(q['nominal_white_coverage_complete']for q in all_cases)else'INCOMPLETE_POSITIVE_SUBSET_NOT_SOURCE_PAIR_FAILURE');m.atom(out/'REPORT.json',report)
    m.require(all(not old['nominal_white_coverage_complete']or new['nominal_white_coverage_complete']for old,new in zip(base['cases'],all_cases)),'Unexpected regression');m.require(len(cache)==c['expected_cache_cohorts'],'Unexpectedcasecache cohort count')
    # Exact frozen positive ray is a control only, not a fullWHITE waiver.
    witness=c['known_forward_native_ray'];p=Point(witness['UV']);idx=witness['case_index'];m.require(m.geom(all_cases[idx]['positive_occluder']).covers(p),'Knownactualforwardnative61249 shouldbe represented');m.atom(out/'POST-SAVED-CONTROLS.json',dict(known_native_ray_represented=True,no_physical_regressions=True,all_raw_saved_first=True));print(json.dumps(dict(report=m.binding(out/'REPORT.json'),sufficient=report['physical_sufficient'],cases=report['physical_cases'],resource=report['resource'])))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--contract',required=True,type=Path);p.add_argument('--phase',choices=['preflight','project'],required=True);a=p.parse_args();run(a.contract.resolve(),a.phase)
