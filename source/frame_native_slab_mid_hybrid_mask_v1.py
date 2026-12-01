#!/usr/bin/env python3
"""Union existing proven-positive front slab and paired MID projections only."""
from pathlib import Path
import argparse,json
import shapely
import frame_native_full_slab_conservative_subset_v1 as slab
import frame_native_full_slab_subset_validation_v1 as slab_validation
import frame_native_combined_positive_mid_subset_v1 as mid

SCHEMA='FRONT_CONSERVATIVE_SLAB_PLUS_PAIRED_POSITIVE_MID_HYBRID_V1'

def context(contract_path):
    c=json.loads(contract_path.read_text());mid.require(mid.binding(__file__)==c['hybrid_producer'],'Hybrid producer binding')
    for b in c['dependencies']:mid.checked(b)
    cohort=mid.read(c['saved_all10_MID_cohort']);mid.checked(cohort['producer']);mid.checked(cohort['run_contract']);mid.checked(cohort['method_contract'])
    mid.require(cohort['all2170_plane_rows_reconciled'] and cohort['case_rows']==300 and cohort['control_rows']==30,'Incomplete MID cohort')
    k,j,summary,lookup,omitted=slab.context(Path(c['config']['path']),Path(c['bank']['path']),Path(c['affine_map']['path']))
    mid.require(summary['config']==c['config'] and summary['bank']==c['bank'],'Hybrid config/bank binding');return c,cohort,k,j,lookup,omitted

def validate_pair(c,cohort,k,j,lookup,omitted,vi,front_path):
    mid.require(vi in range(2,10),'Only frozen continuation views2..9')
    fr=json.loads(front_path.read_text());mid.require(front_path.resolve()==Path(c['jobs'][vi-2]['front_report']).resolve(),'Unexpected front report path')
    slab_validation.validate_subset_report(Path(c['config']['path']),Path(c['bank']['path']),Path(c['affine_map']['path']),k,j,lookup,omitted,fr,mid.binding(slab.__file__))
    slab_validation.validate_case_reports(k,c['config'],c['bank'],[fr],mid.binding(slab.__file__))
    mb=cohort['view_reports'][vi];mid.checked(mb);mr=mid.validate_saved_view(Path(mb['path']),k);mid.require(mr['view_index']==vi and fr['view_index']==vi,'Wrong fixed view index')
    mid.require({key:fr['view'][key] for key in ('name','eye','u','v')}==mr['view'],'Different view cameras')
    for a,b in zip(fr['cases']+fr['controls'][:-1],mr['cases']+mr['controls'][:-1]):
        for key in ['view','elevation','azimuth','thickness_mm','pose_dx_dy_dz_mm','epsilon_floor_mm','control']:mid.require(a[key]==b[key],'Slab/MID tuple mismatch')
        mid.require(mid.geom(a['white']).wkb==mid.geom(b['white']).wkb,'Slab/MID white mismatch')
    a,b=fr['controls'][-1],mr['controls'][-1];mid.require(a['view']==b['view'] and a['control']==b['control']=='enclosure_removed_expected_exposure' and a['exposure_detected']==b['exposure_detected'] and mid.geom(a['white']).wkb==mid.geom(b['white']).wkb,'Removed control mismatch')
    return fr,mr,mb

def validate_hybrid(path,k,c,contract_path,cohort,vi):
    r=json.loads(path.read_text());mid.require(r['schema']==SCHEMA and r['producer']==c['hybrid_producer'],'Hybrid producer/schema');mid.require(r['contract']==mid.binding(contract_path) and r['view_index']==vi,'Hybrid contract/view mismatch');mid.require(r['inputs']['front_slab_report']['path']==c['jobs'][vi-2]['front_report'] and r['inputs']['paired_MID_report']==cohort['view_reports'][vi] and r['inputs']['paired_MID_cohort']==c['saved_all10_MID_cohort'],'Hybrid source scope mismatch')
    mid.require(r['config']==c['config'] and r['bank']==c['bank'],'Hybrid config/bank');view=dict(r['view']);view['full_eligible_slab_projection']=r['hybrid_positive_occluder'];alias={**r,'view':view}
    slab_validation.validate_case_reports(k,c['config'],c['bank'],[alias],c['hybrid_producer'])
    fr=mid.read(r['inputs']['front_slab_report']);mr=mid.read(r['inputs']['paired_MID_report']);a=mid.geom(fr['view']['full_eligible_slab_projection']);b=mid.geom(mr['positive_MID_subset_occluder']);actual=mid.geom(r['hybrid_positive_occluder']);mid.require(shapely.union_all([a,b]).wkb==actual.wkb,'Hybrid is not exact union of loaded proven-positive occluders')
    for saved,prior in zip(r['cases']+r['controls'][:-1],fr['cases']+fr['controls'][:-1]):mid.require(mid.geom(saved['white']).wkb==mid.geom(prior['white']).wkb,'Hybrid baseline white changed')
    return r

def run(contract_path,vi,out):
    mid.require(not out.exists(),'Preserve previous hybrid output');c,cohort,k,j,lookup,omitted=context(contract_path);front_path=Path(c['jobs'][vi-2]['front_report']);fr,mr,mb=validate_pair(c,cohort,k,j,lookup,omitted,vi,front_path)
    out.mkdir();a=mid.geom(fr['view']['full_eligible_slab_projection']);b=mid.geom(mr['positive_MID_subset_occluder']);occ=shapely.union_all([a,b]);mid.require(occ.is_valid,'Invalid hybrid union');hybrid=mid.save(out,'FRONT-SLAB-SUBSET-PLUS-PAIRED-POSITIVE-MIDS',occ)
    prefix=dict(schema=SCHEMA,producer=mid.binding(__file__),contract=mid.binding(contract_path),config=c['config'],bank=c['bank'],affine_map=c['affine_map'],view_index=vi,view=mr['view'],inputs=dict(front_slab_report=mid.binding(front_path),paired_MID_report=mb,paired_MID_cohort=c['saved_all10_MID_cohort']),hybrid_positive_occluder=hybrid,front_slab_group_reconciliation=fr['group_reconciliation'],paired_MID_plane_dispositions=dict(__import__('collections').Counter(x['disposition'] for x in mr['planes'])),projection_method='EXACT_UNION_OF_TWO_EXISTING_PROVEN_POSITIVE_SUBSETS_NOT_FULL_PROJECTION',limits='Finite nominal commanded Q12frontslabs+paired Q12/Q32MIDplanes. Nonempty remainsINCOMPLETE; not physical opacity/allangle/pair manufacturing approval.',print_authorized=False)
    mid.atom(out/'PREFIX.json',prefix)
    _,cases,controls=slab.evaluate_cases(k,vi,out,occ);prefix.update(cases=cases,controls=controls,thickness_summary=[dict(thickness_mm=th,empty=sum(x['nominal_white_coverage_complete'] for x in cases if x['thickness_mm']==th),cases=10) for th in k['thickness_probes_mm']]);prefix['decision']='FINITE_NOMINAL_POSITIVE_HYBRID_SUFFICIENT' if all(x['nominal_white_coverage_complete'] for x in cases[:10]) else 'INCOMPLETE_POSITIVE_HYBRID_NOT_PAIR_FAILURE';mid.atom(out/'REPORT.json',prefix);validate_hybrid(out/'REPORT.json',k,c,contract_path,cohort,vi);print(json.dumps(dict(report=mid.binding(out/'REPORT.json'),decision=prefix['decision'],summary=prefix['thickness_summary'])),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract',required=True,type=Path);p.add_argument('--view-index',type=int,choices=range(2,10),required=True);p.add_argument('--output',required=True,type=Path);p.add_argument('--validate-existing',action='store_true');a=p.parse_args()
    if a.validate_existing:
        c,cohort,k,j,lookup,omitted=context(a.contract);validate_pair(c,cohort,k,j,lookup,omitted,a.view_index,Path(c['jobs'][a.view_index-2]['front_report']));validate_hybrid(a.output/'REPORT.json',k,c,a.contract,cohort,a.view_index)
    else:run(a.contract.resolve(),a.view_index,a.output.resolve())
if __name__=='__main__':main()
