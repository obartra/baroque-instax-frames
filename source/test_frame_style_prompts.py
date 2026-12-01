"""New-style drafting must not silently inherit this collection's flower plan."""
import json
from pathlib import Path
import tempfile
import unittest

from frame_factory import digest, init, load, prompts, save


def layout_fixture(image):
    return {'registered_guide': {'path': image.name, 'sha256': digest(image)},
            'coordinate_registration': 'Synthetic shared guide axes; test declarations only.',
            'sight_edge': 'Declared rectangular sight edge.',
            'mat_aperture': 'Declared smaller rectangle.',
            'visible_outer_mat': 'Declared to meet the sight edge; not a visual proof.',
            'mat_width_definition': 'Constant nominal normal width in guide coordinates.',
            'photo_image_region': 'Declared registered image behind the mat.',
            'overlap_targets': []}


class HistoricalPrompts(unittest.TestCase):
    def brief(self, root):
        path = root / 'recipe.json'; init(path, 'test non-floral period style', 'new-style')
        k = load(path); s = k['stage1']
        image = root / 'test-reference.png'; image.write_bytes(b'test fixture, not historical evidence')
        s.update(region='test region', date_range='test period', architecture='plain rectilinear opening',
                 references=[{'id': name, 'institution': 'test institution', 'object_id': name,
                    'date': 'test date', 'url': 'https://example.org/' + name,
                    'inspected_detail': 'test architectural profile',
                    'image': {'path': image.name, 'sha256': digest(image)}} for name in ('A','B')],
                 features=[{'id': 'F1', 'description': 'Documented stepped sight edge',
                    'form': 'architectural', 'reference_ids': ['A'], 'evidence_kind': 'observed',
                    'reverse_description': 'Rear inferred; simple functional stock declared modern',
                    'morphology': {'front_surface': 'Flat stepped face',
                        'edge_section': 'Square architectural step', 'root_or_joint': 'Mitered rail'},
                    'inward_overlap': False}])
        s['composition_layout'] = layout_fixture(image)
        save(path, k); return path, k

    def test_style_specific_prompts_and_explicit_reference_mapping(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); path, k = self.brief(root)
            prompts(path, root / 'nonfloral')
            text = (root / 'nonfloral/CONCEPT-PROMPT.txt').read_text()
            self.assertNotIn('cupped bowls', text)
            self.assertIn('Do not invent inward ornament overlaps', text)
            self.assertIn('not an authenticated antique', text)
            self.assertEqual(load(root / 'nonfloral/PROMPT-INPUTS.json')['features'][0]['reference_ids'], ['A'])
            with self.assertRaisesRegex(ValueError, 'Preserve earlier'):
                prompts(path, root / 'nonfloral')
            k['stage1']['features'][0].update(form='flower', inward_overlap=True,
                description='Complete cupped bowls observed on the specified source',
                morphology={'front_surface': 'Cupped concave bowl', 'edge_section': 'Turned lip',
                            'root_or_joint': 'Narrowing calyx'})
            k['stage1']['composition_layout']['overlap_targets'] = [
                {'feature_id': 'F1', 'mat_overlap': True, 'photo_overlap': False}]
            save(path, k); prompts(path, root / 'floral')
            text = (root / 'floral/CONCEPT-PROMPT.txt').read_text()
            self.assertIn('cupped bowls', text)
            self.assertIn("project inward over the future mat: ['F1']", text)
            k['stage1']['features'][0].update(description='Shallow flat floral rosette',
                inward_overlap=False, reverse_description='Flat rear relief stock',
                morphology={'front_surface': 'Shallow flat relief', 'edge_section': 'Low chamfer',
                            'root_or_joint': 'Integral relief ground'})
            k['stage1']['composition_layout']['overlap_targets'] = []
            save(path, k); prompts(path, root / 'flat-rosette')
            for name in ('CONCEPT-PROMPT.txt', 'MESHY-PROMPT.txt'):
                text = (root / 'flat-rosette' / name).read_text()
                self.assertIn('Flat rear relief stock', text)
                self.assertNotIn('cupped bowls', text)
                self.assertNotIn('plausible convex reverses/rooting', text)
            k['stage1']['features'][0]['reference_ids'] = ['unknown']
            save(path, k)
            with self.assertRaisesRegex(ValueError, 'Invalid feature'):
                prompts(path, root / 'invalid')
            self.assertFalse((root / 'invalid').exists())

    def test_identified_object_claim_and_unmapped_legacy_features_reject(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); path, k = self.brief(root)
            k['stage1']['claim'] = 'identified_object_reproduction'; save(path, k)
            with self.assertRaisesRegex(ValueError, 'primary reference'):
                prompts(path, root / 'missing-primary')
            k['stage1'].update(primary_reference_id='A', adaptations=['Miniature photo hardware'])
            save(path, k); prompts(path, root / 'reproduction')
            text = (root / 'reproduction/CONCEPT-PROMPT.txt').read_text()
            self.assertIn('proposed miniature reproduction of identified reference A', text)
            for i, adaptations in enumerate((None, [''], ['   '], ['valid', 3], 'undisclosed')):
                invalid = json.loads(json.dumps(k))
                invalid['stage1']['adaptations'] = adaptations
                save(path, invalid)
                with self.assertRaisesRegex(ValueError, 'explicit list of nonempty'):
                    prompts(path, root / ('invalid-adaptations-' + str(i)))
                self.assertFalse((root / ('invalid-adaptations-' + str(i))).exists())
            k['stage1']['adaptations'] = []
            save(path, k); prompts(path, root / 'no-adaptations')
            k['stage1']['features'] = ['generic petals']; save(path, k)
            with self.assertRaisesRegex(ValueError, 'Each feature needs'):
                prompts(path, root / 'unmapped')
            self.assertFalse((root / 'unmapped').exists())

    def test_historical_claim_cannot_use_original_choice_to_skip_evidence(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); path, k = self.brief(root)
            k['stage1']['features'][0].update(reference_ids=[], evidence_kind='original_design_choice',
                                             rationale='Invented for this original design')
            save(path, k)
            with self.assertRaisesRegex(ValueError, 'Invalid feature'):
                prompts(path, root / 'not-historical-evidence')
            k['stage1']['features'][0].update(evidence_kind='observed')
            save(path, k)
            with self.assertRaisesRegex(ValueError, 'need reference bindings'):
                prompts(path, root / 'unbound-observation')


class OriginalDesignPrompts(unittest.TestCase):
    def brief(self, root, method='direct_cad'):
        path = root / 'recipe.json'
        init(path, 'original restrained geometric design', 'geometric-frame',
             claim='original_design', master_method=method)
        k = load(path); s = k['stage1']
        image = root / 'design-reference.png'
        image.write_bytes(b'test fixture, not real design research')
        s.update(design_intent='Quiet stepped rails with one original corner joint.',
                 architecture='Rectangular aperture and four rectilinear rails',
                 references=[{'id': name, 'creator': 'fixture designer', 'object_id': name,
                     'date': 'undated fixture', 'url': 'https://example.org/' + name,
                     'inspected_detail': 'Fixture rail proportion',
                     'image': {'path': image.name, 'sha256': digest(image)}} for name in ('A', 'B')],
                 features=[{'id': 'G1', 'description': 'Integral stepped rail', 'form': 'geometric',
                     'reference_ids': [], 'evidence_kind': 'original_design_choice',
                     'rationale': 'Designed to give the opening a quiet visual boundary',
                     'reverse_description': 'Plain editable rail underside',
                     'morphology': {'front_surface': 'Two planar steps',
                         'edge_section': 'Square-edged profile', 'root_or_joint': 'Integral corner joint'},
                     'inward_overlap': False}])
        s['composition_layout'] = layout_fixture(image)
        save(path, k); return path, k

    def test_missing_layout_keeps_concept_but_blocks_new_master(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); path, k = self.brief(root, method='meshy')
            del k['stage1']['composition_layout']; save(path, k)
            unchanged = digest(path)
            result = prompts(path, root / 'unresolved')
            self.assertEqual(result['layout_status'], 'BLOCKED_LAYOUT_UNRESOLVED')
            self.assertTrue((root / 'unresolved/CONCEPT-PROMPT.txt').exists())
            self.assertFalse((root / 'unresolved/MESHY-PROMPT.txt').exists())
            self.assertIn('do not submit', (root / 'unresolved/MESHY-PROMPT-BLOCKED.txt').read_text())
            self.assertEqual(digest(path), unchanged)

    def test_original_direct_route_has_no_period_or_flower_defaults(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); path, k = self.brief(root)
            prompts(path, root / 'draft')
            text = (root / 'draft/CONCEPT-PROMPT.txt').read_text()
            self.assertIn('original modern design', text)
            self.assertIn('no historical attribution', text)
            self.assertNotIn('flower', text)
            self.assertNotIn('petal', text)
            self.assertFalse((root / 'draft/MESHY-PROMPT.txt').exists())
            self.assertFalse((root / 'draft/MESHY-OPERATOR-CHECKLIST.txt').exists())
            self.assertIn('No Meshy task or credit spending',
                          (root / 'draft/DIRECT-CAD-BRIEF.txt').read_text())
            manifest = load(root / 'draft/PROMPT-INPUTS.json')
            self.assertEqual(manifest['master_method'], 'direct_cad')
            self.assertEqual(manifest['master_brief']['sha256'],
                             digest(root / 'draft/DIRECT-CAD-BRIEF.txt'))
            self.assertFalse(manifest['paid_action'])
            self.assertFalse(k['print_authorized'])

    def test_original_meshy_route_records_actual_method_and_requires_research(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); path, k = self.brief(root, method='meshy')
            prompts(path, root / 'meshy')
            self.assertTrue((root / 'meshy/MESHY-PROMPT.txt').is_file())
            self.assertFalse((root / 'meshy/DIRECT-CAD-BRIEF.txt').exists())
            k['stage1']['references'][1] = k['stage1']['references'][0]
            save(path, k)
            with self.assertRaisesRegex(ValueError, 'two distinct inspected design references'):
                prompts(path, root / 'duplicate-reference')

    def test_meshy_model_brief_is_separate_from_paid_operator_instructions(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); path, _ = self.brief(root, method='meshy')
            prompts(path, root / 'meshy')
            manifest = load(root / 'meshy/PROMPT-INPUTS.json')
            model = (root / 'meshy/MESHY-PROMPT.txt').read_text()
            operator_binding = manifest['meshy_operator_checklist']
            operator_path = root / 'meshy' / operator_binding['path']
            self.assertEqual(operator_binding['sha256'], digest(operator_path))
            self.assertEqual(manifest['master_brief']['sha256'], digest(root / 'meshy/MESHY-PROMPT.txt'))
            self.assertNotEqual(operator_binding['sha256'], manifest['master_brief']['sha256'])
            self.assertIn('Integral stepped rail', model)
            self.assertNotIn('credit ledger', model)
            self.assertNotIn('paid-action approval', model)
            self.assertIn('image-only operation', operator_path.read_text())
            self.assertEqual(manifest['status'], 'DRAFT_NOT_SUBMITTED_NOT_REVIEWED')
            self.assertFalse(manifest['paid_action'])

    def test_intent_rationale_bindings_and_image_hash_are_not_optional(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); path, k = self.brief(root)
            for field, value, expected in (
                    ('design_intent', '', 'design_intent'),
                    ('master_method', 'unimplemented', 'Unsupported')):
                changed = json.loads(json.dumps(k)); changed['stage1'][field] = value
                save(path, changed)
                with self.assertRaisesRegex(ValueError, expected):
                    prompts(path, root / field)
            changed = json.loads(json.dumps(k)); changed['stage1']['features'][0]['rationale'] = ''
            save(path, changed)
            with self.assertRaisesRegex(ValueError, 'rationale'):
                prompts(path, root / 'no-rationale')
            changed = json.loads(json.dumps(k)); changed['stage1']['features'][0]['evidence_kind'] = 'observed'
            save(path, changed)
            with self.assertRaisesRegex(ValueError, 'need reference bindings'):
                prompts(path, root / 'fake-observation')
            changed = json.loads(json.dumps(k)); changed['stage1']['references'][0]['image']['sha256'] = '0' * 64
            save(path, changed)
            with self.assertRaisesRegex(ValueError, 'Stale'):
                prompts(path, root / 'stale-image')


if __name__ == '__main__':
    unittest.main()
