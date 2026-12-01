"""Adversarial contract tests. Synthetic judgments below are not real approvals."""
import copy,hashlib,tempfile,unittest
from pathlib import Path
from check_frame_quality_gates import CRITERIA,ORIGINAL_CRITERIA,DIGITAL_ARTIFACTS,bundle_digest,evaluate
class GateTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
  artifacts={}
  for key in DIGITAL_ARTIFACTS:
   p=self.root/(key+'.fixture');p.write_text('Synthetic test evidence: '+key);artifacts[key]={'path':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
  self.m={'schema_version':1,'design_id':'SYNTHETIC-TEST-ONLY','revision':'test','author_id':'maker','claim_level':'period_inspired','historical_target':{'region':'test','date_range':'test','rationale':'test'},'modern_adaptations':['test'],'artifacts':artifacts,'references':[{'id':str(i),'institution':'test','object_id':'object-'+str(i),'date':'test','url':'https://example.test/'+str(i),'detail_inspected':'fixture','source_image_artifact':'reference_comparison','primary_source_verified':True} for i in range(2)],'features':[{'id':'fixture','description':'fixture','baseline_artifact':'sculptural_master','preservation_rules':['fixture'],'tolerances_and_basis':'fixture','reference_ids':['0']}],'feature_contract_frozen':True,'reviews':{},'user_approval':{}}
  digest=bundle_digest(self.m)
  for key,criteria in CRITERIA.items():
   if key.startswith('physical:'):continue
   self.m['reviews'][key]={'reviewer_id':'reviewer-'+key.split(':')[1],'bundle_sha256':digest,'decision':'pass','inspected_artifacts':list(DIGITAL_ARTIFACTS),'controls_passed':True,'calibration_artifact':'calibration_report','strongest_rejection_case':'Synthetic fixture only','least_certain_region':'Synthetic fixture only','findings':[],'uncertainties':[],'criteria':{c:{'decision':'pass','observation':'fixture','comparison':'fixture','reasoning':'fixture','failure_search':'fixture','evidence':[{'artifact_id':'front_clay','region':'Synthetic upper-left test region'}]} for c in criteria}}
  self.m['user_approval']['prototype']={'approved':True,'bundle_sha256':digest,'recorded_user_message':'Synthetic test approval only'}
 def check(self,m=None,target='prototype'):return evaluate(m or self.m,self.root,target)
 def test_complete_synthetic_contract(self):self.assertEqual(self.check()['blockers'],[])
 def test_missing_evidence_fails_closed(self):self.assertTrue(evaluate({},self.root)['blockers'])
 def test_changed_project_is_not_covered_by_old_review(self):
  (self.root/'print_project.fixture').write_text('different mesh');self.assertTrue(any('Stale artifact hash: print_project' in x for x in self.check()['blockers']))
 def test_revision_hash_update_does_not_refresh_reviews(self):
  self.m['artifacts']['print_project']['sha256']='a'*64;self.assertTrue(any('Stale review' in x for x in self.check()['blockers']))
 def test_one_failed_criterion_cannot_be_averaged_away(self):
  self.m['aggregate_score']=100;self.m['reviews']['geometry:sculptor']['criteria']['three_dimensional_anatomy']['decision']='insufficient_evidence';self.assertTrue(any('three_dimensional_anatomy' in x for x in self.check()['blockers']))
 def test_author_cannot_be_own_critic(self):
  self.m['reviews']['concept:historian']['reviewer_id']='maker';self.assertTrue(any('Author or unidentified' in x for x in self.check()['blockers']))
 def test_unknown_severity_finding_blocks(self):
  self.m['reviews']['geometry:sculptor']['findings']=[{'description':'Unresolved altered form'}];self.assertTrue(any('Unresolved/missing findings' in x for x in self.check()['blockers']))
 def test_prototype_approval_does_not_approve_publication(self):
  blocked=self.check(target='publish')['blockers'];self.assertTrue(any('physical_front' in x for x in blocked));self.assertTrue(any('physical:sculptor' in x for x in blocked));self.assertTrue(any('publish scope' in x for x in blocked))
 def test_missing_opposite_view_cannot_pass(self):
  del self.m['artifacts']['oblique_left'];self.assertTrue(any('Missing artifact: oblique_left' in x for x in self.check()['blockers']))
 def test_two_listings_of_the_same_period_object_are_not_two_references(self):
  self.m['references'][1]['object_id']=self.m['references'][0]['object_id']
  self.m['references'][1]['institution']='another listing'
  self.assertIn('Two distinct identified period objects/designs are required',self.check()['blockers'])
class OriginalGateTests(unittest.TestCase):
 def setUp(self):
  helper=GateTests();helper.setUp();self.addCleanup(helper.doCleanups)
  self.root=helper.root;self.m=copy.deepcopy(helper.m)
  self.m.update(claim_level='original_design',design_target={'design_intent':'Synthetic planar geometric frame; no ornament or period claim','rationale':'Synthetic fixture only'})
  del self.m['historical_target']
  for r in self.m['references']:
   r['creator']=r.pop('institution')
  for f in self.m['features']:f['evidence_kind']='observed'
  self.refresh_reviews()
 def refresh_reviews(self):
  h=bundle_digest(self.m);self.m['reviews']={}
  for key,criteria in ORIGINAL_CRITERIA.items():
   if key.startswith('physical:'):continue
   self.m['reviews'][key]={'reviewer_id':'reviewer-'+key.split(':')[1],'bundle_sha256':h,'decision':'pass','inspected_artifacts':list(DIGITAL_ARTIFACTS),'controls_passed':True,'calibration_artifact':'calibration_report','strongest_rejection_case':'Synthetic fixture only','least_certain_region':'Synthetic fixture only','findings':[],'uncertainties':[],'criteria':{c:{'decision':'pass','observation':'fixture','comparison':'fixture','reasoning':'fixture','failure_search':'fixture','evidence':[{'artifact_id':'front_clay','region':'Synthetic geometric rail'}]} for c in criteria}}
  self.m['user_approval']={'prototype':{'approved':True,'bundle_sha256':h,'recorded_user_message':'Synthetic test only'}}
 def check(self,target='prototype'):return evaluate(self.m,self.root,target)
 def test_original_route_does_not_require_invented_period_or_ornament(self):
  self.assertEqual(self.check()['blockers'],[])
  self.assertNotIn('concept:historian',self.m['reviews'])
  self.assertNotIn('visible_moulding',ORIGINAL_CRITERIA['geometry:sculptor'])
 def test_changed_design_intent_invalidates_reviews_and_approval(self):
  self.m['design_target']['design_intent']='Different synthetic design'
  errors=self.check()['blockers']
  self.assertTrue(any('Stale review' in x for x in errors))
  self.assertTrue(any('Current user approval absent' in x for x in errors))
 def test_historian_renaming_without_original_criteria_cannot_cover_design(self):
  r=self.m['reviews'].pop('concept:design_expert');self.m['reviews']['concept:historian']=r
  self.assertIn('Missing independent review: concept:design_expert',self.check()['blockers'])
 def test_invented_feature_needs_its_own_rationale(self):
  f=self.m['features'][0];f.update(evidence_kind='original_design_choice',reference_ids=[])
  self.refresh_reviews()
  self.assertIn('Original choice lacks rationale: fixture',self.check()['blockers'])
  f['rationale']='Explicit synthetic design choice';self.refresh_reviews()
  self.assertEqual(self.check()['blockers'],[])
  f['reference_ids']=['missing'];self.refresh_reviews()
  self.assertIn('Original choice has unknown reference mapping: fixture',self.check()['blockers'])
 def test_controls_author_independence_and_failed_geometry_still_block(self):
  self.m['reviews']['concept:design_expert']['controls_passed']=False
  self.m['reviews']['geometry:sculptor']['reviewer_id']='maker'
  self.m['reviews']['geometry:sculptor']['criteria']['three_dimensional_form']['decision']='revise'
  errors=self.check()['blockers']
  self.assertTrue(any('control exercise missing' in x for x in errors))
  self.assertTrue(any('Author or unidentified' in x for x in errors))
  self.assertTrue(any('three_dimensional_form' in x for x in errors))
 def test_no_original_publication_without_physical_evidence_or_user_scope(self):
  errors=self.check('publish')['blockers']
  self.assertTrue(any('physical_front' in x for x in errors))
  self.assertTrue(any('physical:sculptor' in x for x in errors))
  self.assertTrue(any('publish scope' in x for x in errors))
 def test_design_revision_author_and_adaptations_invalidate_inherited_evidence(self):
  valid=copy.deepcopy(self.m)
  for key,value in [('design_id','another design'),('revision','another revision'),('author_id','another maker'),('modern_adaptations',['different adaptations'])]:
   with self.subTest(key=key):
    self.m=copy.deepcopy(valid);self.m[key]=value
    errors=self.check()['blockers']
    self.assertTrue(any('Stale review' in x for x in errors))
    self.assertTrue(any('Current user approval absent' in x for x in errors))
 def test_explicit_historian_role_cannot_occupy_design_expert_slot(self):
  self.m['reviews']['concept:design_expert']['role']='historian'
  self.assertIn('Contradictory reviewer role: concept:design_expert',self.check()['blockers'])
 def test_unknown_feature_evidence_kind_does_not_bypass_rationale(self):
  self.m['features'][0]['evidence_kind']='original_design_choice '
  self.refresh_reviews()
  self.assertIn('Unknown original-design feature evidence kind: fixture',self.check()['blockers'])

if __name__=='__main__':unittest.main()
