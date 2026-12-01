"""Small temporary-ledger/input identity controls; no real service or spend."""
import copy,json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

import frame_factory as f
import frame_meshy_prepaid_request as gate
import frame_meshy_budget as budget
from frame_factory_layout_stage import run as layout_run
import test_frame_factory_master_intake as intake_fixtures

POLICY={'schema':'frame-meshy-prepaid-policy/v1','required':True}


class Prepaid(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)
        self.fixture=intake_fixtures.MasterIntake();self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        self.recipe=self.fixture.recipe;data=f.load(self.recipe);data['design_id']='botanical-garland';f.save(self.recipe,data)
        self.concept=gate.binding(data['stage1']['concept_images'][0]['path'])
        f.prompts(self.recipe,self.p/'prompts')
        self.arch=self.write('architecture.json',{'type':'approximate rectangle','boundary_wkt':'POLYGON ((-36 -28,36 -28,36 28,-36 28,-36 -28))'})
        lc=self.write('layout-config.json',dict(room_xy=[86.3,54.3],scale=1,architecture=self.arch['path'],image_center_xy=[0,0],image_xy=[62,46],mat_border_mm=10))
        layout_run(Path(lc['path']),self.p/'layout-report.json')
        self.witness={'schema':'frame-concept-layout-witness/v1','selected_concept':self.concept,'basis':'APPROXIMATE_CONCEPT_LAYOUT_NOT_MEASURED_FIT','pixels_establish_mm':False,
         'units_and_scale_assumption':'Assumed concept scale, not measured pixels or geometry','ornament_overlap_disclosure':'Approximate inward leaves require later actual-mesh masking','overlay_image':self.write('overlay.png','synthetic overlay fixture'),
         'layout_config':lc,'layout_report':gate.binding(self.p/'layout-report.json')}
        self.wb=self.write('witness.json',self.witness)
        self.payload={'design_id':'botanical-garland','stage':'master','operation':'single-image-to-3d','model':'fixture-model','route':'single-image-only','settings':{'multi_view':False,'texture':False},'images':[self.concept],'models':[],'actual_text_prompt':None}
        self.quote={'schema':'frame-meshy-observed-quote/v1','credits':25,'observed_payload':self.payload,'payload_sha256':f.canonical(self.payload),'observation':self.write('quote-observation.txt','Synthetic UI quote fixture25')}
        self.qb=self.write('quote.json',self.quote)
        self.review={'design_id':'botanical-garland','criterion':'selected_concept_layout_and_paid_request','reviewer_id':'fixture-reviewer','decision':'PASS','blockers':[],
         'subjects':self.subjects(),'observations':[{'observation':'Fixture aperture','comparison':'Fixture mat overlay','reasoning':'Fixture crop accepted'}],'counterexample_search':'Fixture inspected inward overlap','evidence':[self.wb,self.concept]}
        self.rb=self.write('review.json',self.review)
        self.request={'schema':'frame-meshy-prepaid-request/v1','request_preparer_id':'fixture-preparer','recipe':gate.binding(self.recipe),'selected_concept':self.concept,'selected_master':None,
         'prompt_inputs':gate.binding(self.p/'prompts/PROMPT-INPUTS.json'),'layout_witness':self.wb,'payload':self.payload,'quote':self.qb,'review':self.rb,'consumed_text':None,'print_authorized':False,'publication_authorized':False}
        self.rpath=self.p/'request.json';self.save_request()

    def write(self,name,value):
        p=self.p/name;p.write_text(json.dumps(value)if isinstance(value,(dict,list))else value);return gate.binding(p)
    def subjects(self):return dict(style_brief=f.canonical(f.load(self.recipe)['stage1']),concept=self.concept['sha256'],layout=self.wb['sha256'],payload=f.canonical(self.payload),quote=self.qb['sha256'])
    def save_request(self):self.rpath.write_text(json.dumps(self.request))
    def refresh_review(self):
        self.review['subjects']=self.subjects();self.rb=self.write('review.json',self.review);self.request['review']=self.rb
    def refresh_quote(self):
        self.quote.update(observed_payload=copy.deepcopy(self.payload),payload_sha256=f.canonical(self.payload));self.qb=self.write('quote.json',self.quote);self.request['quote']=self.qb
    def check(self):self.save_request();return gate.validate_request(self.rpath)
    def reservation(self,ident='new',**kw):
        data=dict(command='reserve',id=ident,design='botanical-garland',operation='single-image-to-3d',credits=25,request_sha256=gate.binding(self.rpath)['sha256'],evidence='temporary test quote',prepaid_request=self.rpath);data.update(kw);return SimpleNamespace(**data)

    def test_valid_image_only_and_no_hard70percent_rule(self):
        r=self.check();self.assertIsNone(r['payload']['actual_text_prompt']);self.assertLess(r['nominal_image_fraction_estimate'],.7);self.assertFalse(r['print_authorized'])

    def test_stale_selected_concept_and_wrong_witness(self):
        Path(self.concept['path']).write_text('changed concept')
        with self.assertRaisesRegex(ValueError,'Stale'):self.check()

    def test_model_settings_operation_and_extra_view_payload_mismatch(self):
        for key,value in [('model','changed-model'),('operation','different-operation'),('settings',{'multi_view':False,'texture':True})]:
            old=copy.deepcopy(self.payload);self.payload[key]=value
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'quote payload'):self.check()
            self.payload.clear();self.payload.update(old)
        self.payload['images'].append(self.write('extra.png','extra fixture'))
        with self.assertRaises(ValueError):self.check()

    def test_image_only_text_and_false_consumed_draft_reject(self):
        self.payload['actual_text_prompt']='invented consumed draft'
        with self.assertRaises(ValueError):self.check()
        self.payload['actual_text_prompt']=None;self.request['consumed_text']=gate.binding(self.p/'prompts/MESHY-PROMPT.txt')
        with self.assertRaisesRegex(ValueError,'cannot claim'):self.check()

    def test_changed_quote_and_rebound_payload_need_new_review(self):
        self.quote['credits']=30;self.qb=self.write('quote.json',self.quote);self.request['quote']=self.qb
        with self.assertRaisesRegex(ValueError,'wrong-subject'):self.check()
        self.quote['credits']=25;self.refresh_quote();self.payload['model']='different';self.refresh_quote()
        with self.assertRaisesRegex(ValueError,'wrong-subject'):self.check()

    def test_missing_wrong_subject_or_self_review_reject(self):
        for key,value in [('subjects',{}),('decision','INSUFFICIENT EVIDENCE'),('reviewer_id','fixture-preparer'),('observations',[])]:
            original=copy.deepcopy(self.review);self.review[key]=value;self.request['review']=self.write('review.json',self.review)
            with self.subTest(key=key),self.assertRaises(ValueError):self.check()
            self.review.clear();self.review.update(original)

    def test_wrong_concept_witness_and_false_mm_claim_reject(self):
        for key,value in [('selected_concept',self.write('other.png','wrong concept')),('pixels_establish_mm',True),('basis','MEASURED_PHYSICAL_FIT')]:
            w=copy.deepcopy(self.witness);w[key]=value;self.request['layout_witness']=self.write('wrong-witness.json',w)
            with self.subTest(key=key),self.assertRaises(ValueError):self.check()

    def test_text_route_requires_exact_bound_geometry_prompt(self):
        prompt=gate.binding(self.p/'prompts/MESHY-PROMPT.txt');self.payload.update(route='images-and-text',actual_text_prompt=Path(prompt['path']).read_text());self.request['consumed_text']=prompt
        self.refresh_quote();self.refresh_review();self.assertEqual(self.check()['payload']['actual_text_prompt'],Path(prompt['path']).read_text())
        self.payload['actual_text_prompt']+='invented';self.refresh_quote();self.refresh_review()
        with self.assertRaisesRegex(ValueError,'Consumed text differs'):self.check()

    def test_repair_requires_exact_selected_model(self):
        model=self.write('selected.npz','model fixture');self.payload.update(stage='repair',operation='repair-existing-model',models=[model]);self.request['selected_master']=model
        self.refresh_quote();self.refresh_review();self.assertEqual(self.check()['stage'],'repair')
        self.request['selected_master']=self.write('other.npz','other model')
        with self.assertRaisesRegex(ValueError,'Repair model differs'):self.check()

    def test_receipt_rejects_false_text_views_settings_and_preserves_overcharge(self):
        self.check();receipt={'schema':'frame-meshy-consumed-receipt/v1','request_sha256':gate.binding(self.rpath)['sha256'],'task_id':'fixture-task','consumed_payload':copy.deepcopy(self.payload),'charged_credits':30}
        p=self.p/'receipt.json';p.write_text(json.dumps(receipt));r=gate.validate_consumed(self.rpath,p);self.assertTrue(r['quote_exceeded']);self.assertEqual(r['charged_credits'],30)
        for key,value in [('actual_text_prompt','not-consumed'),('model','other-model'),('images',[self.concept,self.write('extra.png','extra')])]:
            bad=copy.deepcopy(receipt);bad['consumed_payload'][key]=value;p.write_text(json.dumps(bad))
            with self.subTest(key=key),self.assertRaises(ValueError):gate.validate_consumed(self.rpath,p)

    def test_prospective_policy_temporary_ledger_only(self):
        self.check();d={'schema_version':1,'cap_credits':200,'transactions':[],'new_reservation_policy':POLICY};budget.validate(d)
        with self.assertRaises(ValueError):budget.operate(d,self.reservation(prepaid_request=None))
        r=budget.operate(d,self.reservation());self.assertEqual(r['unresolved_reserved'],25);self.assertIn('prepaid_request_gate',r['transaction'])
        before=copy.deepcopy(d);self.assertIn('idempotent_existing_reservation',budget.operate(d,self.reservation(prepaid_request=None)));self.assertEqual(d,before)

    def test_optin_request_quote_identity_and_caps_not_overridden(self):
        self.check()
        for key,value in [('credits',26),('design','other'),('operation','different'),('request_sha256','0'*64)]:
            d={'schema_version':1,'cap_credits':200,'transactions':[],'new_reservation_policy':POLICY}
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'Reservation differs'):budget.operate(d,self.reservation(**{key:value}))
            self.assertEqual(d['transactions'],[])
        d={'schema_version':1,'cap_credits':200,'transactions':[{'id':'old','design':'botanical-garland','operation':'old','reserved_credits':190,'charged_credits':190,'state':'settled','request_sha256':'1'*64,'events':[]}],'new_reservation_policy':POLICY}
        before=copy.deepcopy(d['transactions']);budget.validate(d)
        with self.assertRaisesRegex(ValueError,'Insufficient campaign'):budget.operate(d,self.reservation())
        self.assertEqual(d['transactions'],before)

    def test_old_idempotent_history_and_settlement_not_retroactively_gated(self):
        old={'id':'legacy','design':'botanical-garland','operation':'single-image-to-3d','reserved_credits':25,'request_sha256':'a'*64,'state':'reserved','events':[]}
        d={'schema_version':1,'cap_credits':200,'transactions':[copy.deepcopy(old)],'new_reservation_policy':POLICY}
        self.assertIn('idempotent_existing_reservation',budget.operate(d,self.reservation('legacy',request_sha256='a'*64,prepaid_request=None)))
        self.assertEqual(d['transactions'],[old])
        budget.operate(d,SimpleNamespace(command='submitted',id='legacy',task_id='old-task',evidence='verified old submission'))
        result=budget.operate(d,SimpleNamespace(command='settle',id='legacy',charged=30,evidence='verified old overcharge'))
        self.assertTrue(result['transaction']['quote_exceeded']);self.assertNotIn('prepaid_request_gate',result['transaction'])

    def test_policy_absent_preserves_old_new_reservation_path(self):
        d={'schema_version':1,'cap_credits':200,'transactions':[]}
        result=budget.operate(d,self.reservation(prepaid_request=None))
        self.assertNotIn('prepaid_request_gate',result['transaction']);self.assertEqual(result['unresolved_reserved'],25)
        d['new_reservation_policy']={'required':False}
        with self.assertRaises(ValueError):budget.validate(d)


if __name__=='__main__':unittest.main()
