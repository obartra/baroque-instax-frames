"""Claim routing controls only; every artifact/review here is a fake fixture."""
import tempfile
import unittest
from pathlib import Path

from frame_factory import ARTIFACTS, CHECKS, REPORT_SUBJECTS, audit, load, save
from frame_factory_collect_attestations import collect
from frame_factory_handoff_draft import build


class ClaimRoutes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.evidence = self.base / 'fixture.txt'
        self.evidence.write_text('Not a real model, image, review or approval.\n')

    def draft(self, claim=None):
        inventory = self.base / 'inventory.json'
        data = {'design_id': 'fixture', 'revision': 'r01',
            'source': str(self.evidence), 'config': str(self.evidence),
            'artifacts': {key: str(self.evidence) for key in ARTIFACTS},
            'nominal_mat': {'borders_mm': [5] * 4, 'tolerance_mm': .01,
                            'basis': 'fixture only'}}
        if claim is not None:
            data['claim'] = claim
        save(inventory, data)
        draft = self.base / 'draft.json'
        build(inventory, draft)
        return draft

    def reports(self, draft):
        data = load(draft)
        subjects = {**data['artifacts'], 'source': data['source'], 'config': data['config']}
        paths = []
        for key in (*CHECKS, *data['reviews']):
            p = self.base / (key + '.json')
            save(p, {'design_id': 'fixture', 'revision': 'r01', 'claim': data['claim'],
                'criterion': key, 'decision': 'PASS', 'blockers': [],
                'subjects': {name: subjects[name]['sha256'] for name in REPORT_SUBJECTS[key]}})
            paths.append(p)
        return paths

    def test_original_design_routes_through_draft_collect_audit(self):
        draft = self.draft('original_design')
        data = load(draft)
        self.assertEqual(set(data['reviews']), {'design_expert', 'sculpture', 'manufacturing'})
        self.assertTrue(all(x['decision'] == 'INSUFFICIENT EVIDENCE' for x in data['reviews'].values()))
        out = self.base / 'collected.json'
        result = collect(draft, self.reports(draft), out)
        self.assertEqual(result['missing_criteria'], [])
        self.assertEqual(audit(out)['status'], 'EVIDENCE_PACKAGE_COMPLETE_NOT_QUALITY_APPROVAL')
        self.assertFalse(load(out)['print_authorized'])
        self.assertFalse(load(out)['publication_authorized'])

    def test_original_design_rejects_historical_or_claimless_reports(self):
        draft = self.draft('original_design')
        paths = self.reports(draft)
        report = self.base / 'design_expert.json'
        valid = load(report)
        for claim in (None, 'period_inspired'):
            changed = dict(valid)
            if claim is None:
                del changed['claim']
            else:
                changed['claim'] = claim
            save(report, changed)
            with self.assertRaisesRegex(ValueError, 'report claim'):
                collect(draft, paths, self.base / 'rejected.json')
        save(report, valid)
        out = self.base / 'collected.json'
        collect(draft, paths, out)
        data = load(out); data['claim'] = 'period_inspired'; save(out, data)
        result = audit(out)
        self.assertEqual(result['status'], 'INCOMPLETE')
        self.assertIn('Independent historian review pending', result['blockers'])
        self.assertTrue(any('current claim' in x for x in result['blockers']))

    def test_legacy_historical_inventory_still_uses_historian(self):
        draft = self.draft()
        self.assertIn('historian', load(draft)['reviews'])
        paths = self.reports(draft)
        # Existing historical attestations predate the explicit claim field.
        for p in paths:
            r = load(p); del r['claim']; save(p, r)
        out = self.base / 'collected.json'
        self.assertEqual(collect(draft, paths, out)['missing_criteria'], [])
        self.assertEqual(audit(out)['status'], 'EVIDENCE_PACKAGE_COMPLETE_NOT_QUALITY_APPROVAL')

    def test_unknown_claim_and_wrong_role_do_not_create_a_handoff(self):
        with self.assertRaisesRegex(ValueError, 'Unsupported frame claim'):
            self.draft('invented-approval-route')
        draft = self.draft('original_design')
        paths = self.reports(draft)
        p = self.base / 'design_expert.json'; r = load(p); r['criterion'] = 'historian'; save(p, r)
        with self.assertRaisesRegex(ValueError, 'Unknown or duplicate'):
            collect(draft, paths, self.base / 'rejected.json')
        self.assertFalse((self.base / 'rejected.json').exists())

    def test_explicit_contradictory_role_rejected_by_collector_and_audit(self):
        draft = self.draft('original_design'); paths = self.reports(draft)
        p = self.base / 'design_expert.json'; r = load(p); r['role'] = 'historian'; save(p, r)
        with self.assertRaisesRegex(ValueError, 'Contradictory reviewer role'):
            collect(draft, paths, self.base / 'rejected.json')
        r['role'] = 'design_expert'; save(p, r)
        out = self.base / 'collected.json'; collect(draft, paths, out)
        r['role'] = 'historian'; save(p, r)
        # Refresh the hash so rejection cannot be attributed only to stale bytes.
        from frame_factory import digest
        data = load(out); data['reviews']['design_expert']['report']['sha256'] = digest(p); save(out, data)
        self.assertIn('Report design_expert declares a contradictory reviewer role', audit(out)['blockers'])

    def test_legacy_reports_cannot_be_relabelled_as_an_identified_reproduction(self):
        draft = self.draft('identified_object_reproduction'); paths = self.reports(draft)
        for p in paths:
            r = load(p); del r['claim']; save(p, r)
        with self.assertRaisesRegex(ValueError, 'report claim'):
            collect(draft, paths, self.base / 'rejected.json')


if __name__ == '__main__':
    unittest.main()
