"""Adverse identity/scope/cache controls; all reviews below are test fixtures."""
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
import sys

from frame_factory import audit, canonical, digest, init, load, prompts, run_stage, save
from frame_factory_master_intake import validate_intake


class MasterIntake(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.recipe = self.base / 'recipe.json'
        init(self.recipe, 'fixture style', 'fixture-frame')
        d = load(self.recipe)
        concept = self.base / 'concept.png'; concept.write_bytes(b'fixture, not an image approval')
        master = self.base / 'master.stl'; master.write_bytes(b'fixture, not real geometry')
        features = self.base / 'features.json'
        d['stage1'].update(region='fixture region', date_range='fixture period',
            architecture='fixture stepped rail', design_intent='fixture original design intent')
        d['stage1']['features'] = [{'id': 'fixture-feature', 'description': 'fixture only',
            'form': 'architectural', 'reference_ids': ['A'], 'evidence_kind': 'observed',
            'reverse_description': 'fixture rear stock', 'inward_overlap': False,
            'morphology': {'front_surface': 'fixture planar face',
                'edge_section': 'fixture square step', 'root_or_joint': 'fixture rail joint'}}]
        d['stage1']['concept_images'] = [self.bind(concept)]
        reference = self.base / 'reference.png'; reference.write_bytes(b'fixture reference, not real research')
        d['stage1']['references'] = [{'id': code, 'institution': 'fixture institution',
            'creator': 'fixture designer', 'object_id': code, 'date': 'fixture date',
            'url': 'https://example.org/' + code, 'inspected_detail': 'fixture detail',
            'image': self.bind(reference)} for code in ('A', 'B')]
        d['source'] = self.bind(master)
        save(features, {'features': d['stage1']['features']})
        self.intake = self.base / 'intake.json'
        self.k = {'schema': 'frame-reviewed-master-intake/v1',
            'design_id': d['design_id'], 'claim': d['stage1']['claim'],
            'style_brief_sha256': canonical(d['stage1']), 'artifact_author_id': 'fixture-maker',
            'concept': self.bind(concept), 'master': self.bind(master),
            'feature_contract': self.bind(features), 'reviews': {},
            'print_authorized': False, 'publication_authorized': False}
        self.subjects = {key: self.k[key]['sha256'] for key in ('concept', 'master', 'feature_contract')}
        self.subjects['style_brief'] = self.k['style_brief_sha256']
        for role in ('historian', 'sculpture'):
            p = self.base / (role + '.json')
            save(p, {'design_id': d['design_id'], 'claim': self.k['claim'], 'role': role,
                'criterion': 'concept_and_sculptural_master', 'reviewer_id': 'fixture-' + role,
                'decision': 'PASS', 'blockers': [], 'subjects': self.subjects,
                'observations': [{'observation': 'Fixture only', 'comparison': 'Fixture only',
                                  'reasoning': 'Fixture only'}],
                'counterexample_search': 'Fixture only', 'evidence': [self.bind(concept)]})
            self.k['reviews'][role] = self.bind(p)
        save(self.intake, self.k)
        d['master_intake'] = self.bind(self.intake); save(self.recipe, d)

    def bind(self, p):
        return {'path': str(p), 'sha256': digest(p)}

    def refresh(self):
        save(self.intake, self.k)
        d = load(self.recipe); d['master_intake'] = self.bind(self.intake); save(self.recipe, d)

    def change_review(self, name, **changes):
        p = Path(self.k['reviews'][name]['path'])
        r = load(p); r.update(changes); save(p, r)
        self.k['reviews'][name] = self.bind(p); self.refresh()

    def refresh_brief(self, recipe):
        """Rebind all subjects, so adverse schema cases cannot fail as stale."""
        features = Path(self.k['feature_contract']['path'])
        save(features, {'features': recipe['stage1']['features']})
        self.k['feature_contract'] = self.bind(features)
        self.k.update(claim=recipe['stage1']['claim'],
                      style_brief_sha256=canonical(recipe['stage1']))
        self.subjects = {key: self.k[key]['sha256'] for key in ('concept', 'master', 'feature_contract')}
        self.subjects['style_brief'] = self.k['style_brief_sha256']
        save(self.recipe, recipe)
        for role in tuple(self.k['reviews']):
            self.change_review(role, claim=self.k['claim'], subjects=self.subjects)
        self.refresh()

    def test_bound_records_do_not_grant_quality_or_dispatch_approval(self):
        r = validate_intake(self.recipe)
        self.assertEqual(r['status'], 'MASTER_INTAKE_EVIDENCE_COMPLETE_NOT_QUALITY_APPROVAL')
        self.assertFalse(r['print_authorized'])
        self.assertFalse(r['publication_authorized'])

    def test_different_actual_master_and_changed_brief_reject(self):
        d = load(self.recipe); original = d['source']
        other = self.base / 'other.stl'; other.write_bytes(b'different source')
        d['source'] = self.bind(other); save(self.recipe, d)
        with self.assertRaisesRegex(ValueError, 'actual recipe source'): validate_intake(self.recipe)
        d['source'] = original; d['stage1']['style'] = 'changed'; save(self.recipe, d)
        with self.assertRaisesRegex(ValueError, 'Style brief changed'): validate_intake(self.recipe)

    def test_pending_blocked_wrong_scope_and_author_reviews_reject(self):
        self.change_review('historian', decision='PASS_PENDING')
        with self.assertRaisesRegex(ValueError, 'incomplete'): validate_intake(self.recipe)
        self.change_review('historian', decision='PASS', blockers=['actual blocker'])
        with self.assertRaisesRegex(ValueError, 'incomplete'): validate_intake(self.recipe)
        self.change_review('historian', blockers=[], subjects={**self.subjects, 'master': '0' * 64})
        with self.assertRaisesRegex(ValueError, 'different subjects'): validate_intake(self.recipe)
        self.change_review('historian', subjects=self.subjects, reviewer_id='fixture-maker')
        with self.assertRaisesRegex(ValueError, 'distinct'): validate_intake(self.recipe)

    def test_stale_review_evidence_and_empty_reasoning_reject(self):
        self.change_review('historian', observations=[])
        with self.assertRaisesRegex(ValueError, 'located observation'): validate_intake(self.recipe)
        self.change_review('historian', observations=[{'observation': 'x', 'comparison': 'x', 'reasoning': 'x'}])
        Path(self.k['concept']['path']).write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError, 'Stale'): validate_intake(self.recipe)

    def test_changed_reference_file_invalidates_intake_without_recipe_change(self):
        (self.base / 'reference.png').write_bytes(b'tampered source image')
        with self.assertRaisesRegex(ValueError, 'Stale'): validate_intake(self.recipe)

    def test_matching_malformed_feature_contract_does_not_satisfy_intake(self):
        valid = load(self.recipe)
        invalid_record = deepcopy(valid['stage1']['features'][0])
        del invalid_record['morphology']
        for n, (features, reason) in enumerate([
                ('not a feature list', 'nonempty list'), ([], 'nonempty list'),
                (['generic petals'], 'Each feature needs'),
                ([invalid_record], 'morphology')]):
            with self.subTest(features=features):
                changed = deepcopy(valid); changed['stage1']['features'] = features
                self.refresh_brief(changed)
                with self.assertRaisesRegex(ValueError, reason): validate_intake(self.recipe)
                out = self.base / ('invalid-features-' + str(n))
                with self.assertRaisesRegex(ValueError, reason): prompts(self.recipe, out)
                self.assertFalse(out.exists())

    def test_reproduction_intake_requires_primary_reference_and_adaptations(self):
        d = load(self.recipe); d['stage1']['claim'] = 'identified_object_reproduction'
        for fields in ({}, {'primary_reference_id': 'A'},
                       {'primary_reference_id': 'unknown', 'adaptations': []}):
            with self.subTest(fields=fields):
                changed = deepcopy(d); changed['stage1'].update(fields)
                self.refresh_brief(changed)
                with self.assertRaisesRegex(ValueError, 'primary reference'): validate_intake(self.recipe)
        d['stage1'].update(primary_reference_id='A', adaptations=['fixture miniature hardware'])
        self.refresh_brief(d)
        self.assertEqual(validate_intake(self.recipe)['claim'], 'identified_object_reproduction')

    def test_reproduction_observed_feature_cannot_bind_another_primary(self):
        d = load(self.recipe)
        d['stage1'].update(claim='identified_object_reproduction', primary_reference_id='B',
                           adaptations=['fixture miniature hardware'])
        self.refresh_brief(d)
        with self.assertRaisesRegex(ValueError, 'Observed reproduction features must bind the primary'):
            validate_intake(self.recipe)
        out = self.base / 'wrong-primary'
        with self.assertRaisesRegex(ValueError, 'Observed reproduction features must bind the primary'):
            prompts(self.recipe, out)
        self.assertFalse(out.exists())
        d['stage1']['features'][0]['reference_ids'] = ['B']
        self.refresh_brief(d)
        self.assertEqual(validate_intake(self.recipe)['claim'], 'identified_object_reproduction')

    def test_original_choice_rationale_is_required_by_intake(self):
        d = load(self.recipe); d['stage1']['claim'] = 'original_design'
        d['stage1']['features'][0].update(evidence_kind='original_design_choice', reference_ids=[])
        self.refresh_brief(d)
        with self.assertRaisesRegex(ValueError, 'rationale'): validate_intake(self.recipe)

    def test_original_design_requires_design_expert_instead_of_historian(self):
        d = load(self.recipe); d['stage1']['claim'] = 'original_design'; save(self.recipe, d)
        self.k.update(claim='original_design', style_brief_sha256=canonical(d['stage1']))
        self.refresh()
        with self.assertRaisesRegex(ValueError, 'claim-appropriate'): validate_intake(self.recipe)
        self.k['reviews']['design_expert'] = self.k['reviews'].pop('historian')
        self.subjects['style_brief'] = self.k['style_brief_sha256']
        for role in ('design_expert', 'sculpture'):
            self.change_review(role, role=role, claim='original_design', subjects=self.subjects)
        self.assertEqual(validate_intake(self.recipe)['claim'], 'original_design')

    def local_stage(self, **fields):
        script = self.base / 'process.py'
        script.write_text("from pathlib import Path\nPath('result.txt').write_text('fixture')\n")
        d = load(self.recipe)
        d['stages'] = [{'id': 'build', 'kind': 'local_processing',
            'script': self.bind(script), 'argv': [sys.executable, str(script)],
            'inputs': [], 'outputs': ['result.txt'], 'code_dependencies': [], 'packages': [],
            'no_printer_or_network_actions': True, **fields}]
        save(self.recipe, d)

    def test_production_stage_false_cannot_run_or_hit_cache_without_current_intake(self):
        self.local_stage(requires_master_intake=False)
        self.assertEqual(run_stage(self.recipe, 'build')['status'], 'COMPLETE')
        cached = run_stage(self.recipe, 'build')
        self.assertEqual(cached['status'], 'CACHE_HIT')
        self.assertTrue(cached['production_master_intake_checked'])
        self.assertFalse(cached['approval_granted'])
        output_hash = digest(self.base / 'result.txt')
        self.change_review('historian', decision='REVISE')
        with self.assertRaisesRegex(ValueError, 'incomplete'): run_stage(self.recipe, 'build')
        self.assertEqual(digest(self.base / 'result.txt'), output_hash)
        d = load(self.recipe); d['master_intake'] = None; save(self.recipe, d)
        with self.assertRaisesRegex(ValueError, 'requires an explicit'): run_stage(self.recipe, 'build')

    def test_omitted_stage_flag_requires_intake_before_any_process(self):
        self.local_stage()
        d = load(self.recipe); d['master_intake'] = None; save(self.recipe, d)
        with self.assertRaisesRegex(ValueError, 'requires an explicit'): run_stage(self.recipe, 'build')
        self.assertFalse((self.base / 'result.txt').exists())
        self.assertFalse((self.base / '.factory-cache/build.json').exists())

    def test_rebound_different_actual_source_cannot_reuse_production_cache(self):
        self.local_stage()
        run_stage(self.recipe, 'build')
        other = self.base / 'other.stl'; other.write_bytes(b'another real source identity')
        d = load(self.recipe); d['source'] = self.bind(other); save(self.recipe, d)
        with self.assertRaisesRegex(ValueError, 'actual recipe source'): run_stage(self.recipe, 'build')

    def test_removing_scope_cannot_weaken_new_recipe_at_cache_lookup(self):
        self.local_stage()
        run_stage(self.recipe, 'build')
        d = load(self.recipe); del d['execution_scope']; save(self.recipe, d)
        with self.assertRaisesRegex(ValueError, 'explicit production or diagnostic'): run_stage(self.recipe, 'build')

    def test_production_handoff_revalidates_intake_and_source(self):
        # Missing final reports keep this package incomplete; test only the
        # separate intake proposition, never a real product approval.
        d = load(self.recipe)
        handoff = self.base / 'handoff.json'
        record = {'schema_version': 2, 'execution_scope': 'production',
            'design_id': d['design_id'], 'revision': d['revision'], 'claim': d['stage1']['claim'],
            'recipe': self.bind(self.recipe), 'source': d['source'], 'print_authorized': False}
        save(handoff, record)
        checked = audit(handoff)
        self.assertTrue(checked['new_production_intake_current'])
        self.assertFalse(checked['approval_granted'])
        self.assertEqual(checked['status'], 'INCOMPLETE')
        other = self.base / 'wrong-handoff-source.stl'; other.write_bytes(b'different handoff master')
        record['source'] = self.bind(other); save(handoff, record)
        checked = audit(handoff)
        self.assertFalse(checked['new_production_intake_current'])
        self.assertTrue(any('source differs' in x for x in checked['blockers']))
        record['source'] = d['source']
        self.change_review('historian', decision='REVISE')
        record['recipe'] = self.bind(self.recipe); save(handoff, record)
        checked = audit(handoff)
        self.assertFalse(checked['new_production_intake_current'])
        self.assertTrue(any('Production intake/scope:' in x for x in checked['blockers']))


if __name__ == '__main__':
    unittest.main()
