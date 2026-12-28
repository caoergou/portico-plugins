"""Contract cases use entirely synthetic usage and mock HTTPS, never live accounts."""
from datetime import timedelta
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import export
from test_export import NOW


def ms(minutes):
    return int((NOW + timedelta(minutes=minutes)).timestamp() * 1000)


def step_sample():
    return dict(schema_version=1, observed_at_ms=ms(-3), scope='personal_account',
                account=dict(id='private-account'),
                plan=dict(state='known', family='token',
                          subscription=dict(id='private-plan', expires_at_ms=ms(580))),
                quota=dict(state='known', allowed=True, reason=None, windows=[],
                           credit_buckets=[dict(type='subscription', total='1600000000',
                                                remaining='983000000', used_percent=38.5625,
                                                resets_at_ms=None, expires_at_ms=ms(480))]))


def nano_sample():
    return dict(active=True, state='active',
                limits=dict(dailyInputTokens=1000000, weeklyInputTokens=6000000, dailyImages=10),
                dailyInputTokens=dict(used=250000, remaining=750000, percentUsed=.25, resetAt=ms(400)),
                weeklyInputTokens=dict(used=1500000, remaining=4500000, percentUsed=.25, resetAt=ms(2400)),
                dailyImages=dict(used=2, remaining=8, percentUsed=.2, resetAt=ms(380)),
                period=dict(currentPeriodEnd='2027-01-31T00:00:00.000Z'))


class OfficialReports(unittest.TestCase):
    def test_stepfun_balance_and_expiry(self):
        data = step_sample()
        report = export.stepfun(data, NOW)
        self.assertEqual(report['observed_at'], '2026-12-27T11:57:00Z')
        self.assertEqual(report['valid_until'], '2026-12-27T12:07:00Z')
        self.assertNotIn('private-', json.dumps(report))
        self.assertNotIn('resets', report)
        self.assertEqual(report['overage'], 'unknown')
        self.assertEqual(report['windows'], [dict(id='subscription', kind='expiring', unit='credits',
                                                 used=617000000, total=1600000000,
                                                 end='2026-12-27T20:00:00Z', blocked=False)])
        data['quota']['allowed'] = False
        data['quota']['credit_buckets'][0]['resets_at_ms'] = ms(60)
        w, = export.stepfun(data, NOW)['windows']
        self.assertTrue(w['blocked'])
        self.assertEqual(w['kind'], 'resetting')
        self.assertEqual(w['end'], '2026-12-27T13:00:00Z')
        self.assertNotIn('start', w)

    def test_stepfun_scope_and_observation(self):
        for change in [dict(scope='group'), dict(schema_version=True), dict(observed_at_ms=ms(-10)),
                       dict(observed_at_ms=ms(1))]:
            with self.subTest(change), self.assertRaises(ValueError):
                export.stepfun(dict(step_sample(), **change), NOW)
        for change in [dict(remaining='1600000001'), dict(total='1e9'), dict(type='gift'),
                       dict(expires_at_ms=ms(-1)), dict(resets_at_ms=ms(-1))]:
            data = step_sample()
            data['quota']['credit_buckets'][0].update(change)
            with self.subTest(change), self.assertRaises(ValueError):
                export.stepfun(data, NOW)
        data = step_sample()
        data['quota']['credit_buckets'] *= 2
        with self.assertRaises(ValueError):
            export.stepfun(data, NOW)

    def test_nano_independent_quotas_not_billing_period(self):
        sample = nano_sample()
        report = export.nanogpt(sample, NOW)
        self.assertEqual([(w['id'], w['kind'], w['unit'], w['used'], w['total']) for w in report['windows']],
                         [('daily', 'resetting', 'input-tokens', 250000, 1000000),
                          ('weekly', 'resetting', 'input-tokens', 1500000, 6000000),
                          ('daily-images', 'resetting', 'images', 2, 10)])
        self.assertEqual(report['windows'][2]['end'], '2026-12-27T18:20:00Z')
        self.assertNotIn('start', report['windows'][1])
        self.assertNotIn('resets', report)
        sample['dailyInputTokens'] = sample['limits']['dailyInputTokens'] = None
        sample['dailyImages'].update(used=11, remaining=0, percentUsed=1.1)
        report = export.nanogpt(sample, NOW)
        self.assertEqual(len(report['windows']), 2)
        self.assertEqual(report['windows'][1]['used'], 11)

    def test_unavailable_or_degraded_never_becomes_free_capacity(self):
        for fields in [dict(active=False), dict(degraded=True), dict(usageUnits='tokens')]:
            self.assertEqual(export.nanogpt(dict(nano_sample(), **fields), NOW)['state'], 'unavailable')
        sample = nano_sample()
        sample['weeklyInputTokens'].update(degraded=True, used=None, remaining=None)
        report = export.nanogpt(sample, NOW)
        self.assertEqual((report['state'], report['windows']), ('unavailable', []))
        for change in [dict(remaining=400), dict(used=True), dict(used=-1), dict(used=0.2),
                       dict(used=10**16), dict(resetAt=ms(-1))]:
            data = nano_sample()
            data['dailyImages'].update(change)
            with self.subTest(change), self.assertRaises(ValueError):
                export.nanogpt(data, NOW)

    def test_nano_offline_time_and_duplicate_fields(self):
        with tempfile.TemporaryDirectory() as d:
            file = Path(d, 'usage.json')
            file.write_text(json.dumps(nano_sample()))
            report = export.read_file('nanogpt-usage', file, '2026-12-27T11:56:00Z', NOW)
            self.assertEqual(report['valid_until'], '2026-12-27T12:06:00Z')
            with self.assertRaises(ValueError):
                export.read_file('nanogpt-usage', file, None, NOW)
            for text in ['{"used": 0, "used": 1}', ' ' * 65537]:
                file.write_text(text)
                with self.assertRaises(ValueError):
                    export.read_file('nanogpt-usage', file, '2026-12-27T11:56:00Z', NOW)

    @patch.dict('os.environ', {'NANOGPT_MANAGEMENT_TOKEN': 'sk-nano-mgmt-fixture'})
    @patch('export.http.client.HTTPSConnection')
    def test_nano_only_contacts_usage_and_rejects_redirect(self, connection):
        client = connection.return_value
        response = client.getresponse.return_value
        response.status = 200
        response.read.return_value = json.dumps(nano_sample()).encode()
        r = export.read_api('nanogpt-usage', NOW)
        self.assertEqual(r['state'], 'ok')
        self.assertNotIn('fixture', str(r))
        self.assertEqual(connection.call_args.args[0], 'nano-gpt.com')
        self.assertEqual(client.request.call_args.args, ('GET', '/api/management/v1/subscription/usage'))
        for code in (401, 403):
            response.status = code
            self.assertEqual(export.read_api('nanogpt-usage', NOW)['state'], 'reauth')
        for code in (301, 429, 503):
            response.status = code
            with self.assertRaises(ValueError):
                export.read_api('nanogpt-usage', NOW)
        self.assertEqual(client.request.call_count, 6)
        self.assertEqual(client.close.call_count, 6)
        with self.assertRaises(ValueError):
            export.read_api('stepfun-token', NOW)
        self.assertEqual(client.request.call_count, 6)

    def test_401_event_needs_its_own_time_and_cannot_override_valid_samples(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root, 'step.json')
            path.write_text(json.dumps({'error': {'type':'invalid_api_key', 'message':'not public'}}))
            at = '2026-12-27T11:57:23.123Z'
            result = export.read_file('stepfun-token', path, at, NOW)
            self.assertEqual(result['state'], 'reauth')
            self.assertEqual(result['observed_at'], at)
            self.assertEqual(result['valid_until'], '2026-12-27T12:07:23.123Z')
            self.assertNotIn('not public', str(result))
            for bad in [None, '2026-12-27T11:00:00Z']:
                with self.assertRaises(ValueError):
                    export.read_file('stepfun-token', path, bad, NOW)
            path.write_text(json.dumps(step_sample()))
            with self.assertRaises(ValueError):
                export.read_file('stepfun-token', path, at, NOW)

    def test_subsecond_expiry_does_not_collapse(self):
        data = step_sample()
        data['observed_at_ms'] = ms(0)+100
        data['plan']['subscription']['expires_at_ms'] = ms(0)+900
        report = export.stepfun(data, NOW+timedelta(milliseconds=200))
        self.assertEqual(report['observed_at'], '2026-12-27T12:00:00.100Z')
        self.assertEqual(report['valid_until'], '2026-12-27T12:00:00.900Z')

    def test_explicit_inapplicable_window_preserves_other_quotas(self):
        for limit in (False, True):
            data = nano_sample()
            (data['limits'] if limit else data)['dailyImages'] = None
            self.assertEqual([w['id'] for w in export.nanogpt(data, NOW)['windows']], ['daily', 'weekly'])

    def test_publish_never_rolls_a_newer_state_back(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            args = directory, 'step', 'stepfun-token', 'credits'
            def saved():
                return json.loads((directory/'step.usage.json').read_text())
            old = export.stepfun(step_sample(), NOW)
            revoked = export.snapshot(NOW - timedelta(minutes=1), [], 'reauth')
            export.save(*args, revoked)
            with self.assertRaises(ValueError):
                export.save(*args, old)
            self.assertEqual(saved()['state'], 'reauth')
            recovered = export.stepfun(dict(step_sample(), observed_at_ms=ms(0)), NOW)
            export.save(*args, recovered)
            for stale in [revoked, export.snapshot(NOW, [], 'reauth')]:
                with self.assertRaises(ValueError):
                    export.save(*args, stale)
            self.assertEqual(saved()['state'], 'ok')
            with self.assertRaises(ValueError):
                export.save(directory, 'step', 'stepfun-token', 'another-tenant', recovered)

    def test_concurrent_publication_keeps_latest_timestamp(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            barrier = Barrier(10)
            def publish(i):
                sample = export.snapshot(NOW - timedelta(seconds=i), [], 'reauth' if i == 0 else 'unavailable')
                barrier.wait(timeout=10)
                try:
                    export.save(directory, 'nano', 'nanogpt-usage', 'limits', sample)
                except ValueError:
                    if i == 0:
                        raise
            with ThreadPoolExecutor(max_workers=10) as pool:
                list(pool.map(publish, range(10)))
            self.assertEqual(json.loads((directory/'nano.usage.json').read_text())['state'], 'reauth')
            self.assertEqual(len(list(directory.iterdir())), 1)

    def test_stepfun_inactive_plan_supersedes_working_report(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            args = directory, 'step', 'stepfun-token', 'credits'
            export.save(*args, export.stepfun(step_sample(), NOW))
            data = dict(step_sample(), observed_at_ms=ms(-1),
                        plan=dict(state='known', family='none', subscription=None),
                        quota=dict(state='known', allowed=False, reason='no_active_subscription',
                                   credit_buckets=[], windows=[]))
            export.save(*args, export.stepfun(data, NOW))
            report = json.loads((directory/'step.usage.json').read_text())
            self.assertEqual((report['state'], report['windows']), ('unavailable', []))
            data['quota']['allowed'] = True
            with self.assertRaises(ValueError):
                export.stepfun(data, NOW)
            data['plan']['family'] = 'coding'
            with self.assertRaises(ValueError):
                export.stepfun(data, NOW)
