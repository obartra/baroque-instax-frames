"""Resume routing must not reopen an adopted frame through old trial notes."""
import json
import tempfile
import unittest
from pathlib import Path

from frame_factory_status import brief, summarize


class CurrentStatusRoutingTests(unittest.TestCase):
    def render(self, design):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'index.json'
            path.write_text(json.dumps({
                'designs': [dict(design_id='example', **design)],
                'physically_validated_current_pairs': 0,
            }))
            return brief(summarize(path, 'example'))

    def test_adopted_handoff_does_not_repeat_old_trial_work(self):
        output = self.render({
            'digital_factory_complete': True,
            'current_digital_handoff': {'path': '/current/pair.json', 'sha256': 'current-hash'},
            'current_development_front': {'path': '/old/trial.npz'},
            'latest_unadopted_development_trial': {
                'status': 'OLD_TRIAL', 'finding': 'old finding',
                'next': 'Rerun the completed masking assay',
            },
            'remaining': 'Physical validation requires authorization.',
        })
        self.assertIn('/current/pair.json', output)
        self.assertIn('Physical validation requires authorization.', output)
        for stale in ('/old/trial.npz', 'old finding', 'Rerun the completed masking assay'):
            self.assertNotIn(stale, output)

    def test_unadopted_trial_still_exposes_its_next_action(self):
        output = self.render({
            'digital_factory_complete': False,
            'latest_unadopted_development_trial': {
                'status': 'OPEN', 'next': 'Check the changed socket roof',
            },
        })
        self.assertIn('Check the changed socket roof', output)

    def test_legacy_completed_package_uses_existing_handoff(self):
        output = self.render({'digital_factory_complete': True,
                              'handoff': '/existing/complete.json'})
        self.assertIn('/existing/complete.json', output)

    def test_missing_completed_handoff_requests_reconciliation(self):
        output = self.render({'digital_factory_complete': True})
        self.assertIn('reconcile the index', output)


if __name__ == '__main__':
    unittest.main()
