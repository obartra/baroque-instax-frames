"""Behavioral tests of spending/uncertainty, using isolated copies only."""
import concurrent.futures
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name('frame_meshy_budget.py')
SLUGS = ['segmental-arch', 'botanical-garland', 'acanthus-gallery', 'floral-corners',
         'cushion-cartouche', 'portrait-oval', 'landscape-oval', 'canted-octagon']


def schema_two(d):
    """Explicit migration fixture, never invoked against the live ledger."""
    d = copy.deepcopy(d)
    d.update(schema_version=2, cap_credits=800,
             per_frame_caps={slug: 100 for slug in SLUGS},
             authorization_update={
                 'user_instruction': 'each gets 100 credits tops per frame',
                 'authorized_local_date': '2026-11-25',
                 'evidence': 'isolated-test-user-authorization',
                 'prior_cap_credits': 200,
                 'existing_spend_counts_toward_per_frame_caps': True})
    return d


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ledger = Path(self.tmp.name) / 'ledger.json'
        self.ledger.write_text(json.dumps({'schema_version': 1, 'cap_credits': 200, 'transactions': []}))

    def run_cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(SCRIPT), '--ledger', str(self.ledger), *args],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return json.loads(result.stdout) if result.returncode == 0 else result.stderr

    def reserve(self, ident, credits, digest=None, ok=True):
        return self.run_cli('reserve', '--id', ident, '--design', 'test-frame',
                            '--operation', 'test-generation', '--credits', str(credits),
                            '--request-sha256', digest or hashlib.sha256(ident.encode()).hexdigest(),
                            '--evidence', 'isolated-test-quote', ok=ok)

    def test_idempotence_and_cap(self):
        self.reserve('a', 125)
        self.reserve('a', 125)
        self.assertEqual(self.run_cli('status')['available'], 75)
        self.reserve('b', 76, ok=False)
        self.assertEqual(len(json.loads(self.ledger.read_text())['transactions']), 1)

    def test_uncertain_task_holds_budget_and_blocks_duplicate(self):
        self.reserve('a', 150)
        self.run_cli('unknown', '--id', 'a', '--evidence', 'timeout-after-click')
        self.reserve('b', 51, ok=False)
        self.reserve('c', 10, hashlib.sha256(b'a').hexdigest(), ok=False)
        self.run_cli('release', '--id', 'a', '--not-submitted', '--evidence', 'assumption', ok=False)
        self.assertEqual(self.run_cli('status')['available'], 50)

    def test_verified_charge_releases_unused_reservation(self):
        self.reserve('a', 25)
        self.run_cli('submitted', '--id', 'a', '--task-id', 'test-task', '--evidence', 'task-visible')
        self.run_cli('settle', '--id', 'a', '--charged', '20', '--evidence', 'actual-charge-20')
        status = self.run_cli('status')
        self.assertEqual((status['confirmed_spent'], status['available']), (20, 180))
        self.reserve('a', 25, ok=False)

    def test_only_unsubmitted_release(self):
        self.reserve('a', 200)
        self.run_cli('release', '--id', 'a', '--evidence', 'no-submit', ok=False)
        self.run_cli('release', '--id', 'a', '--not-submitted', '--evidence', 'observed-no-submit')
        self.assertEqual(self.run_cli('status')['available'], 200)

    def test_overcharge_is_recorded_honestly(self):
        self.reserve('a', 200)
        self.run_cli('submitted', '--id', 'a', '--task-id', 'test-task', '--evidence', 'visible')
        result = self.run_cli('settle', '--id', 'a', '--charged', '201', '--evidence', 'actual-overcharge')
        self.assertTrue(result['over_cap'])
        self.assertEqual(result['confirmed_spent'], 201)
        self.reserve('b', 1, ok=False)

    def test_concurrent_reservations_cannot_overspend(self):
        def call(ident):
            return subprocess.run([sys.executable, str(SCRIPT), '--ledger', str(self.ledger),
                'reserve', '--id', ident, '--design', 'test', '--operation', 'test',
                '--credits', '120', '--request-sha256', hashlib.sha256(ident.encode()).hexdigest(),
                '--evidence', 'isolated-quote'], capture_output=True).returncode
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            codes = list(ex.map(call, ['a', 'b']))
        self.assertEqual(sorted(codes), [0, 2])
        self.assertEqual(self.run_cli('status')['unresolved_reserved'], 120)

    def test_status_is_read_only_and_missing_ledger_not_reset(self):
        before = self.ledger.stat().st_mtime_ns
        self.run_cli('status')
        self.assertEqual(before, self.ledger.stat().st_mtime_ns)
        self.ledger.unlink()
        self.run_cli('status', ok=False)
        self.assertFalse(self.ledger.exists())


class PerFrameBudgetTests(BudgetTests):
    # Reuse only CLI helpers, not the historical-schema assertions.
    test_idempotence_and_cap = None
    test_uncertain_task_holds_budget_and_blocks_duplicate = None
    test_verified_charge_releases_unused_reservation = None
    test_only_unsubmitted_release = None
    test_overcharge_is_recorded_honestly = None
    test_concurrent_reservations_cannot_overspend = None

    def setUp(self):
        super().setUp()
        self.ledger.write_text(json.dumps(schema_two(json.loads(self.ledger.read_text()))))

    def reserve(self, ident, credits, digest=None, ok=True, design='segmental-arch'):
        return self.run_cli('reserve', '--id', ident, '--design', design,
                            '--operation', 'test-generation', '--credits', str(credits),
                            '--request-sha256', digest or hashlib.sha256(ident.encode()).hexdigest(),
                            '--evidence', 'isolated-test-quote', ok=ok)

    def test_no_borrowing_unknown_or_duplicate_requests(self):
        self.reserve('a', 75)
        self.reserve('a', 75)  # Idempotence does not reserve twice.
        self.reserve('a', 75, design='portrait-oval', ok=False)
        self.reserve('b', 26, ok=False)
        self.reserve('typo', 1, design='Segmental-Arch', ok=False)
        self.reserve('same-request', 1, hashlib.sha256(b'a').hexdigest(),
                     design='portrait-oval', ok=False)
        status = self.run_cli('status')
        self.assertEqual(status['available'], 725)
        self.assertEqual(status['per_frame']['segmental-arch']['available'], 25)
        self.assertEqual(status['per_frame']['portrait-oval']['available'], 100)

    def test_unknown_submission_keeps_its_frame_hold(self):
        self.reserve('a', 100)
        self.run_cli('unknown', '--id', 'a', '--evidence', 'uncertain-timeout')
        self.reserve('b', 1, ok=False)
        self.reserve('c', 100, design='portrait-oval')
        self.run_cli('release', '--id', 'a', '--not-submitted', '--evidence', 'guess', ok=False)
        status = self.run_cli('status')
        self.assertEqual(status['per_frame']['segmental-arch']['unresolved_reserved'], 100)
        self.assertEqual(status['unresolved_reserved'], 200)

    def test_actual_overage_preserved_and_blocks_new_reservations(self):
        self.reserve('a', 90)
        self.run_cli('submitted', '--id', 'a', '--task-id', 'verified-task', '--evidence', 'submitted')
        self.run_cli('submitted', '--id', 'a', '--task-id', 'verified-task', '--evidence', 'retry')
        self.run_cli('submitted', '--id', 'a', '--task-id', 'wrong-task', '--evidence', 'wrong', ok=False)
        result = self.run_cli('settle', '--id', 'a', '--charged', '101', '--evidence', 'verified-charge')
        self.assertFalse(result['over_cap'])
        self.assertTrue(result['any_frame_over_cap'])
        self.assertTrue(result['transaction']['quote_exceeded'])
        self.assertEqual(result['per_frame']['segmental-arch']['available'], -1)
        before = self.ledger.read_text()
        result = self.run_cli('settle', '--id', 'a', '--charged', '101', '--evidence', 'verified-retry')
        self.assertIn('idempotent_existing_settlement', result)
        self.assertEqual(before, self.ledger.read_text())
        self.run_cli('settle', '--id', 'a', '--charged', '90', '--evidence', 'rewrite', ok=False)
        self.reserve('b', 0, ok=False)
        self.reserve('c', 1, design='portrait-oval', ok=False)
        self.assertEqual(self.run_cli('status')['confirmed_spent'], 101)

    def test_quote_overrun_below_cap_is_not_lost(self):
        self.reserve('a', 20)
        self.run_cli('unknown', '--id', 'a', '--evidence', 'uncertain')
        result = self.run_cli('settle', '--id', 'a', '--charged', '30', '--evidence', 'actual-charge')
        self.assertEqual(result['per_frame']['segmental-arch']['available'], 70)
        self.assertTrue(result['transaction']['quote_exceeded'])
        self.assertFalse(result['any_frame_over_cap'])
        self.reserve('b', 70)

    def competing_processes(self, designs):
        def call(pair):
            ident, design = pair
            return subprocess.run([sys.executable, str(SCRIPT), '--ledger', str(self.ledger),
                'reserve', '--id', ident, '--design', design, '--operation', 'test',
                '--credits', '60', '--request-sha256', hashlib.sha256(ident.encode()).hexdigest(),
                '--evidence', 'isolated-test-quote'], capture_output=True).returncode
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            return list(ex.map(call, zip(['a', 'b'], designs)))

    def test_same_frame_competing_processes_cannot_overspend(self):
        self.assertEqual(sorted(self.competing_processes(['segmental-arch'] * 2)), [0, 2])
        self.assertEqual(self.run_cli('status')['per_frame']['segmental-arch']['unresolved_reserved'], 60)

    def test_different_frame_competing_processes_keep_both_reservations(self):
        self.assertEqual(self.competing_processes(['segmental-arch', 'portrait-oval']), [0, 0])
        status = self.run_cli('status')
        self.assertEqual(status['unresolved_reserved'], 120)
        self.assertEqual(status['per_frame']['segmental-arch']['available'], 40)
        self.assertEqual(status['per_frame']['portrait-oval']['available'], 40)

    def test_historical_transactions_preserved_during_explicit_copy_migration(self):
        # Fixed legacy fixture: later real campaign spending must not change this test.
        # Neither read nor modify the live ledger to exercise a historical migration.
        prior = {'schema_version':1, 'cap_credits':200,
                 'authorization':'isolated legacy test authorization',
                 'transactions':[{'id':slug+'-legacy', 'design':slug,
                    'operation':'test-generation', 'reserved_credits':25,
                    'charged_credits':25, 'state':'settled',
                    'request_sha256':hashlib.sha256(slug.encode()).hexdigest(),
                    'events':[{'action':'settle','evidence':'isolated test fixture'}]}
                    for slug in SLUGS]}
        self.ledger.write_text(json.dumps(schema_two(prior)))
        before_transactions = copy.deepcopy(prior['transactions'])
        status = self.run_cli('status')
        self.assertEqual(status['confirmed_spent'], 200)
        self.assertEqual(status['available'], 600)
        self.assertEqual([status['per_frame'][slug]['available'] for slug in SLUGS], [75] * 8)
        self.reserve('copy-only-new', 75)
        migrated = json.loads(self.ledger.read_text())
        self.assertEqual(migrated['transactions'][:len(before_transactions)], before_transactions)
        self.assertEqual(migrated['authorization'], prior['authorization'])

    def test_implicit_or_malformed_cap_increase_rejected(self):
        valid = json.loads(self.ledger.read_text())
        cases = []
        for mutator in [lambda d: d.pop('authorization_update'),
                        lambda d: d['authorization_update'].update(existing_spend_counts_toward_per_frame_caps=False),
                        lambda d: d.update(cap_credits=801),
                        lambda d: d['per_frame_caps'].update({'extra-frame': 100}),
                        lambda d: d['per_frame_caps'].update({'segmental-arch': 101}),
                        lambda d: d.update(schema_version=1)]:
            bad = copy.deepcopy(valid)
            mutator(bad)
            cases.append(bad)
        for bad in cases:
            self.ledger.write_text(json.dumps(bad))
            before = self.ledger.read_bytes()
            self.run_cli('status', ok=False)
            self.assertEqual(self.ledger.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
