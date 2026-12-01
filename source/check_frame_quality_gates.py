"""Fail-closed evidence/decision checker, not an automated judge of historical truth."""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path

CRITERIA={
 'concept:historian':['documented_references','period_coherence','composition_and_architecture','adaptations_and_claims'],
 'concept:sculptor':['whole_composition','integrated_ornament','plausible_carved_forms','miniature_readability'],
 'geometry:historian':['period_coherence_survives','architecture_survives','motif_relationships_survive','whole_object_reassessment'],
 'geometry:sculptor':['master_fidelity','three_dimensional_anatomy','overlap_and_negative_space','visible_moulding','junctions_and_transitions','no_artificial_mass','whole_object_reassessment'],
 'manufacturing:manufacturing':['functional_fit','resolved_toolpaths','calibrated_detail_limits','support_removal_cost','visible_form_preserved'],
 'physical:sculptor':['target_to_print_fidelity','carved_form_and_voids','cleaned_surface_quality','assembled_composition','actual_size_readability'],
}
# Original work retains the same evidence/independence/physical gates without
# inventing a period, carved anatomy or moulding that its design never specified.
ORIGINAL_CRITERIA={
 'concept:design_expert':['documented_design_references','design_intent_coherence','composition_and_architecture','original_choices_and_adaptations'],
 'concept:sculptor':['whole_composition','integrated_features','plausible_three_dimensional_forms','miniature_readability'],
 'geometry:design_expert':['design_intent_survives','architecture_survives','feature_relationships_survive','whole_object_reassessment'],
 'geometry:sculptor':['master_fidelity','three_dimensional_form','overlap_and_negative_space','visible_architecture','junctions_and_transitions','no_artificial_mass','whole_object_reassessment'],
 'manufacturing:manufacturing':CRITERIA['manufacturing:manufacturing'],
 'physical:sculptor':['target_to_print_fidelity','form_and_voids','cleaned_surface_quality','assembled_composition','actual_size_readability'],
}
DIGITAL_ARTIFACTS={'concept','sculptural_master','feature_contract','print_project','sliced_project','gcode','reference_comparison','front_clay','front_material','oblique_left','oblique_right','bottom_oblique','bottom_edges','raking_left','raking_right','principal_details','critical_sections','turntable','toolpath_critical','calibration_report'}
PHYSICAL_ARTIFACTS={'physical_front','physical_oblique_left','physical_oblique_right','physical_raking','physical_comparison'}
INSPECTION={
 'concept':{'concept','reference_comparison','feature_contract'},
 'geometry':{'sculptural_master','front_clay','front_material','oblique_left','oblique_right','bottom_oblique','bottom_edges','raking_left','raking_right','principal_details','critical_sections','turntable'},
 'manufacturing':{'print_project','sliced_project','gcode','toolpath_critical','calibration_report','principal_details'},
 'physical':PHYSICAL_ARTIFACTS|{'front_material','principal_details'},
}


def bundle_digest(m):
 target=m.get('design_target',{}) if m.get('claim_level')=='original_design' else m.get('historical_target',{})
 payload={'artifacts':m.get('artifacts',{}),'references':m.get('references',[]),'features':m.get('features',[]),'target':target,'claim':m.get('claim_level')}
 if m.get('claim_level')=='original_design':
  payload.update({key:m.get(key) for key in ['design_id','revision','author_id','modern_adaptations']})
 return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def evaluate(m,root=Path('.'),target='prototype'):
 errors=[]
 def need(condition,message):
  if not condition:errors.append(message)
 need(m.get('schema_version')==1,'Unsupported or missing schema_version')
 for field in ['design_id','revision','author_id','modern_adaptations']:
  need(bool(m.get(field)),f'Missing {field}')
 claim=m.get('claim_level');original=claim=='original_design'
 need(claim in ['period_inspired','identified_object_reproduction','original_design'],'State the design claim level')
 if original:
  dt=m.get('design_target',{})
  need(all(isinstance(dt.get(x),str) and dt[x].strip() for x in ['design_intent','rationale']),'Original design target needs intent and rationale')
 else:
  ht=m.get('historical_target',{})
  need(all(ht.get(x) for x in ['region','date_range','rationale']),'Historical target needs region, date range and rationale')
 refs=m.get('references',[]);refids={r.get('id') for r in refs}
 owner='creator' if original else 'institution'
 distinct_refs=({(r.get(owner),r.get('object_id')) for r in refs if r.get(owner) and r.get('object_id')}
                if original else {r.get('object_id') for r in refs if r.get('object_id')})
 need(len(distinct_refs)>=2,
      'Two distinct inspected design references are required' if original else 'Two distinct identified period objects/designs are required')
 artifacts=m.get('artifacts',{});required=DIGITAL_ARTIFACTS|(PHYSICAL_ARTIFACTS if target=='publish' else set())
 for key in sorted(required):need(key in artifacts,f'Missing artifact: {key}')
 for key,a in artifacts.items():
  p=Path(a.get('path',''));p=p if p.is_absolute() else root/p
  need(p.is_file(),f'Missing artifact file: {key}')
  if p.is_file():need(a.get('sha256')==hashlib.sha256(p.read_bytes()).hexdigest(),f'Stale artifact hash: {key}')
 for r in refs:
  need(all(r.get(x) for x in ['id',owner,'object_id','date','url','detail_inspected']),f'Incomplete reference: {r.get("id")}')
  need(r.get('source_image_artifact') in artifacts,f'Reference image/detail evidence missing: {r.get("id")}')
  need(r.get('primary_source_verified') is True,f'Primary source not verified: {r.get("id")}')
 features=m.get('features',[])
 need(bool(features),'No frozen illustrated feature contract')
 for feature in features:
  fid=feature.get('id','?');need(all(feature.get(x) for x in ['id','description','baseline_artifact','preservation_rules','tolerances_and_basis']),f'Incomplete feature contract: {fid}')
  need(feature.get('baseline_artifact') in artifacts,f'Missing feature baseline: {fid}')
  if original:
   need(feature.get('evidence_kind') in ['observed','inferred','modern_adaptation','original_design_choice'],f'Unknown original-design feature evidence kind: {fid}')
  if original and feature.get('evidence_kind')=='original_design_choice':
   need(isinstance(feature.get('rationale'),str) and bool(feature['rationale'].strip()),f'Original choice lacks rationale: {fid}')
   need(all(x in refids for x in feature.get('reference_ids',[])),f'Original choice has unknown reference mapping: {fid}')
  else:
   need(bool(feature.get('reference_ids')) and all(x in refids for x in feature.get('reference_ids',[])),f'Feature lacks object-level reference mapping: {fid}')
 need(m.get('feature_contract_frozen') is True,'Feature contract is not frozen')
 if m.get('claim_level')=='identified_object_reproduction':need(m.get('reproduced_object_id') in {r.get('object_id') for r in refs},'Reproduction claim must identify its object')
 digest=bundle_digest(m);reviews=m.get('reviews',{})
 criteria=ORIGINAL_CRITERIA if original else CRITERIA
 stages=[k for k in criteria if not k.startswith('physical:') or target=='publish']
 reviewer_roles={}
 for key in stages:
  report=reviews.get(key)
  if not report:errors.append(f'Missing independent review: {key}');continue
  who=report.get('reviewer_id');need(bool(who) and who!=m.get('author_id'),f'Author or unidentified reviewer: {key}')
  if original and 'role' in report:
   need(report['role']==key.split(':')[1],f'Contradictory reviewer role: {key}')
  if who:reviewer_roles.setdefault(key.split(':')[1],set()).add(who)
  need(report.get('bundle_sha256')==digest,f'Stale review: {key}')
  need(report.get('decision')=='pass',f'Review not passed: {key}')
  inspected=set(report.get('inspected_artifacts',[]));need(INSPECTION[key.split(':')[0]]<=inspected,f'Required views not inspected: {key}')
  if key.startswith('concept:'):need(all(r.get('source_image_artifact') in inspected for r in refs),f'Reference images not inspected: {key}')
  need(report.get('controls_passed') is True and report.get('calibration_artifact')=='calibration_report',f'Reviewer control exercise missing: {key}')
  need(bool(report.get('strongest_rejection_case')) and bool(report.get('least_certain_region')),f'Adversarial whole-object assessment missing: {key}')
  need(isinstance(report.get('findings'),list) and not any(x.get('blocking',True) for x in report.get('findings',[])),f'Unresolved/missing findings record: {key}')
  need(isinstance(report.get('uncertainties'),list) and not any(x.get('blocking',True) for x in report.get('uncertainties',[])),f'Unresolved/missing uncertainty record: {key}')
  assessments=report.get('criteria',{})
  for cid in criteria[key]:
   c=assessments.get(cid,{})
   need(c.get('decision')=='pass',f'Criterion not passed: {key}/{cid}')
   need(all(c.get(x) for x in ['observation','comparison','reasoning','failure_search']),f'Unsupported criterion judgment: {key}/{cid}')
   need(bool(c.get('evidence')) and all(isinstance(x,dict) and x.get('artifact_id') in artifacts and x.get('region') for x in c.get('evidence',[])),f'Unbound/unlocated criterion evidence: {key}/{cid}')
 # Multiple reviewer roles must not be renamed copies of the same maker/reviewer.
 roles=list(reviewer_roles)
 for i,role in enumerate(roles):
  for other in roles[i+1:]:need(not (reviewer_roles[role]&reviewer_roles[other]),f'Review roles share the same reviewer: {role}/{other}')
 approval=m.get('user_approval',{}).get(target,{})
 need(approval.get('bundle_sha256')==digest and approval.get('approved') is True and bool(approval.get('recorded_user_message')),f'Current user approval absent for {target} scope')
 return {'target':target,'status':'blocked' if errors else 'evidence_contract_satisfied','bundle_sha256':digest,'blockers':errors,'checker_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'meaning':'Evidence and decision consistency only; not historical authentication or a visual-quality guarantee'}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest',type=Path);p.add_argument('--target',choices=['prototype','publish'],default='prototype');p.add_argument('--output',type=Path);args=p.parse_args()
 report=evaluate(json.loads(args.manifest.read_text()),args.manifest.parent,args.target);raw=json.dumps(report,indent=2)+'\n'
 if args.output:args.output.write_text(raw)
 print(raw,end='');raise SystemExit(1 if report['blockers'] else 0)
if __name__=='__main__':main()
