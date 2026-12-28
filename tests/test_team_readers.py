"""Synthetic, offline snapshots for the two organization reporting APIs."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import export


NOW = datetime(2026, 12, 27, 12, tzinfo=timezone.utc)
CAPTURE = '2026-12-27T19:57:00+08:00'
TENCENT, BAILIAN = 'tencent-token-plan', 'bailian-team'
SAMPLES = ((TENCENT, 'tencent-pro'), (TENCENT, 'tencent-light'), (BAILIAN, 'bailian-team'))


def fixture(name):
    path = Path(__file__).parent / 'fixtures' / (name + '.json')
    return json.loads(path.read_text(encoding='utf-8'))


class TeamReaders(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def read(self, plugin, body, when=CAPTURE):
        path = self.root / 'source.json'
        path.write_text(body if isinstance(body, str) else json.dumps(body), encoding='utf-8')
        return export.read_file(plugin, path, when, NOW)

    def test_distinct_bailian_entitlements_cannot_share_one_reference(self):
        data = fixture('bailian-team')
        data['Data']['Items'][0]['EquityList'][0]['CycleSurplusValue'] = 0
        report = self.read(BAILIAN, data)
        ref = 'limit_' + '2' * 32
        self.assertEqual(len(export.publication(report, live=False)['windows']), 2)
        with self.assertRaises(ValueError):
            export.publication(report, live=False, allowance_ref=ref)
        window = next(w for w in report['windows'] if w['used'] < w['total'])
        one = export.publication(report, live=False, allowance_ref=ref, window=window['id'])
        self.assertEqual(one['windows'], [window])
        export.save(self.root, 'linked', BAILIAN, 'plan', one)
        dest = self.root / 'linked.usage.json'
        old = dest.read_bytes()
        with self.assertRaises(ValueError):
            export.save(self.root, 'linked', BAILIAN, 'plan',
                        export.publication(report, live=False, allowance_ref=ref, window='credit-' + '0' * 24))
        other = next(w for w in report['windows'] if w != window)
        switched = dict(one, windows=[other], observed_at='2026-12-27T11:58:00Z')
        with self.assertRaises(ValueError):
            export.save(self.root, 'linked', BAILIAN, 'plan', switched)
        self.assertEqual(dest.read_bytes(), old)

    def test_retired_selected_package_publishes_no_balance_and_preserves_identity(self):
        for explicit in (True, False):
            name = 'explicit' if explicit else 'only'
            data = fixture('bailian-team')
            data['Data']['Items'][1]['Status'] = 'STOP'
            first = self.read(BAILIAN, data)
            code = first['windows'][0]['id']
            def publish(at, choice):
                out = export.publication(self.read(BAILIAN, data, at), live=False,
                                         allowance_ref='limit_' + '3' * 32, window=choice)
                export.save(self.root, name, BAILIAN, 'pool', out)
                return json.loads((self.root / (name + '.usage.json')).read_text())
            with self.assertRaises(ValueError):
                publish(CAPTURE, 'credit-' + '0' * 24)
            link = code if explicit else None
            publish(CAPTURE, link)
            data['Data']['Items'][0]['Status'] = 'REFUNDED'
            withdrawn = publish('2026-12-27T11:58:00Z', link)
            self.assertEqual((withdrawn['state'], withdrawn['windows']), ('unavailable', []))
            data['Data']['Items'][1]['Status'] = 'NORMAL'
            with self.assertRaises(ValueError):
                publish('2026-12-27T11:59:00Z', None)
            data['Data']['Items'][1]['Status'] = 'STOP'
            data['Data']['Items'][0]['Status'] = 'NORMAL'
            self.assertEqual(publish('2026-12-27T12:00:00Z', link)['windows'][0]['id'], code)

    def test_tencent_rejects_a_different_package_with_the_same_local_name(self):
        first = fixture('tencent-pro')
        report = self.read(TENCENT, first)
        ref = 'limit_' + '1' * 32
        linked = export.publication(report, live=False, allowance_ref=ref)
        self.assertNotIn(first['Response']['PrepayResourceID'], json.dumps(linked))
        export.save(self.root, 'saved', TENCENT, 'team', linked)
        first['Response']['PrepayResourceID'] = 'another-package'
        other = export.publication(self.read(TENCENT, first, export.iso(NOW)), live=False, allowance_ref=ref)
        self.assertNotEqual(linked['entitlement_ref'], other['entitlement_ref'])
        with self.assertRaises(ValueError):
            export.save(self.root, 'saved', TENCENT, 'team', other)
        del first['Response']['PrepayResourceID']
        with self.assertRaises(ValueError):
            export.publication(self.read(TENCENT, first), live=False, allowance_ref=ref)

    def test_missing_package_in_another_roster_does_not_confirm_withdrawal(self):
        ref = 'limit_' + '2' * 32
        original = fixture('bailian-team')
        selected = self.read(BAILIAN, original)['windows'][0]['id']
        def check(data, expected):
            out = export.publication(self.read(BAILIAN, data), live=False, allowance_ref=ref, window=selected)
            self.assertEqual(out['state'], 'unavailable')
            self.assertEqual(out['windows'], [])
            self.assertEqual(out.get('withdrawn', False), expected)
        other = fixture('bailian-team')
        for item in other['Data']['Items']:
            item['InstanceCode'] += '-different'
        check(other, False)
        for item in other['Data']['Items']:
            item.update(Status='LIMIT', EquityList=None)
        check(other, False)
        for item in original['Data']['Items']:
            item.update(Status='LIMIT', EquityList=None)
        check(original, True)

    def check_report(self, report):
        self.assertEqual(report['state'], 'ok')
        self.assertEqual(report['observed_at'], '2026-12-27T11:57:00Z')
        self.assertEqual(report['valid_until'], '2026-12-27T12:07:00Z')
        self.assertEqual(report['overage'], 'unknown')
        self.assertIsNone(report.get('resets'))
        self.assertNotIn('private-fixture', json.dumps(report))
        windows = report['windows']
        self.assertEqual(len({w['id'] for w in windows}), len(windows))
        for window in windows:
            self.assertRegex(window['id'], r'^[a-z][a-z0-9-]{0,63}$')
        return windows

    def test_subscription_scope_and_cycles(self):
        for name, unit, scale in [('tencent-pro', 'credits', 1), ('tencent-light', 'tokens', 1000)]:
            with self.subTest(name):
                report = self.read(TENCENT, fixture(name))
                window, = self.check_report(report)
                self.assertEqual(window['unit'], unit)
                self.assertEqual((window['total'], window['used']), (70000 * scale, 17500 * scale))
                self.assertEqual(window['kind'], 'fixed')
                self.assertEqual(window['start'], '2026-12-11T16:00:00Z')
                self.assertEqual(window['end'], '2027-01-11T16:00:00Z')

    def test_inactive_plan_replaces_the_balance(self):
        for reason in ['ISOLATED', 'FROZEN', 'DESTROYED']:
            data = fixture('tencent-pro')
            data['Response'].update(Status='disable', StopReason=reason)
            with self.subTest(reason):
                report = self.read(TENCENT, data)
                self.assertEqual((report['state'], report['windows']), ('unavailable', []))

    def test_exhausted_or_inactive_quota_never_looks_usable(self):
        data = fixture('tencent-pro')
        data['Response'].update(Status='disable', StopReason='EXHAUSTED')
        data['Response']['PackageInfo']['SharedUsed'] = '70000'
        data['Response']['PackageInfo']['ExclusiveUsed'] = '30000'
        data['Response']['PackageInfo']['TotalUsed'] = '157000'
        report = self.read(TENCENT, data)
        if report['state'] == 'ok':
            window, = report['windows']
            self.assertEqual((window['total'], window['used']), (70000, 70000))
        else:
            self.assertEqual((report['state'], report['windows']), ('unavailable', []))
        data = fixture('bailian-team')
        for row in data['Data']['Items']:
            row['Status'] = 'STOP'
        report = self.read(BAILIAN, data)
        self.assertEqual((report['state'], report['windows']), ('unavailable', []))

    def test_no_personal_plan_or_key_details(self):
        for extra in [dict(ProductType='personal'), dict(ProductType='enterprise-v2'),
                      dict(ApiKey={}), dict(Error={'Code': 'InvalidParameter'})]:
            data = fixture('tencent-pro')
            data['Response'].update(extra)
            with self.subTest(extra), self.assertRaises((ValueError, KeyError)):
                self.read(TENCENT, data)
        with self.assertRaises((ValueError, KeyError)):
            self.read(TENCENT, {'Response': {'ApiKey': {}, 'Balance': {}}})

    def test_inconsistent_tencent_quota_or_period(self):
        for changes in [dict(SharedPool=None), dict(SharedPool='280000'),
                        dict(StartTime='2027-04-01T00:00:00Z'), dict(SharedUsed=True), dict(SharedUsed='-1'),
                        dict(SharedUsed='NaN'), dict(SharedUsed='70001'), dict(SharedUsed='1e4')]:
            data = fixture('tencent-pro')
            data['Response']['PackageInfo'].update(changes)
            with self.subTest(changes), self.assertRaises((ValueError, KeyError)):
                self.read(TENCENT, data)
        for changes in [dict(CycleStartTime='2026-12-12T00:00:00'),
                        dict(CycleStartTime='2026-12-29T00:00:00+08:00'),
                        dict(CycleEndTime='2026-12-27T19:57:00+08:00')]:
            data = fixture('tencent-pro')
            data['Response']['TokenSummary'].update(changes)
            with self.subTest(changes), self.assertRaises((ValueError, KeyError)):
                self.read(TENCENT, data)

    def test_separate_expiring_shared_packages(self):
        data = fixture('bailian-team')
        windows = self.check_report(self.read(BAILIAN, data))
        self.assertEqual(sorted((w['end'], w['unit'], w['total'], w['used']) for w in windows),
                         [('2027-01-11T16:00:00Z', 'credits', 100, 75),
                          ('2027-01-21T16:00:00Z', 'credits', 500, 170)])
        self.assertTrue(all(w['kind'] in ('bonus', 'expiring') for w in windows))
        data['Data']['Items'].reverse()
        other = self.read(BAILIAN, data)['windows']
        self.assertEqual({w['id']: w for w in windows}, {w['id']: w for w in other})

    def test_credit_values_are_json_numbers(self):
        for total, left, used in [(500.0, 330.0, 170), (500.5, 330.1, 170.4), (0.3, 0.2, 0.1),
                                  (70000, 0.001, 69999.999)]:
            data = fixture('bailian-team')
            data['Data']['Items'][0]['EquityList'][0].update(CycleTotalValue=total, CycleSurplusValue=left)
            with self.subTest(left):
                last = self.check_report(self.read(BAILIAN, data))[-1]
                self.assertEqual((last['total'], last['used']), (total, used))
        for bad in [False, float('nan'), float('inf'), -0.1, 1.01e15]:
            data = fixture('bailian-team')
            data['Data']['Items'][0]['EquityList'][0]['CycleSurplusValue'] = bad
            with self.subTest(bad), self.assertRaises(ValueError):
                self.read(BAILIAN, data)

    def test_closed_packages_disappear_from_published_report(self):
        for status in ['CREATING', 'STOP', 'LIMIT', 'RELEASE', 'REFUNDED']:
            with self.subTest(status):
                data = fixture('bailian-team')
                name = status.lower()
                export.save(self.root, name, BAILIAN, 'pool', self.read(BAILIAN, data))
                first, second = data['Data']['Items']
                first.update(Status=status, EquityList=None)
                active, = self.check_report(self.read(BAILIAN, data))
                self.assertEqual(active['total'], 100)
                second.update(Status=status)
                export.save(self.root, name, BAILIAN, 'pool', self.read(BAILIAN, data, export.iso(NOW)))
                saved = json.loads((self.root / (name + '.usage.json')).read_text())
                self.assertEqual((saved['state'], saved['windows']), ('unavailable', []))

    def test_no_false_exhaustion_when_precision_is_insufficient(self):
        for left in [0.05, 0.15]:
            data = fixture('bailian-team')
            data['Data']['Items'][0]['EquityList'][0].update(CycleTotalValue=10**15, CycleSurplusValue=left)
            with self.subTest(left), self.assertRaises(ValueError):
                self.read(BAILIAN, data)

    def test_loss_of_consumption_during_json_parsing(self):
        raw = json.dumps(fixture('bailian-team'))
        for total, left in [('1000000000000000', '999999999999999.95'),
                            ('1000000000000000.01', '0'), ('1e-700', '0')]:
            body = raw.replace('"CycleTotalValue": 500', '"CycleTotalValue": ' + total)
            body = body.replace('"CycleSurplusValue": 330', '"CycleSurplusValue": ' + left)
            with self.subTest(left), self.assertRaises(ValueError):
                self.read(BAILIAN, body)

    def test_tencent_last_cycle_is_an_expiry(self):
        for end in ['2026-12-28T00:00:00Z', '2027-01-11T16:00:00Z']:
            data = fixture('tencent-pro')
            data['Response']['PackageInfo']['ExpireTime'] = end
            with self.subTest(end):
                window, = self.check_report(self.read(TENCENT, data))
                self.assertEqual((window['kind'], window['end']), ('expiring', end))
                self.assertNotIn('start', window)

    def test_normal_tencent_response_needs_an_enabled_complete_pool(self):
        for value in ['NORMAL', '', 'none']:
            with self.subTest(value):
                data = fixture('tencent-pro')
                data['Response']['StopReason'] = value
                self.check_report(self.read(TENCENT, data))
                data['Response']['Status'] = 'disable'
                self.assertEqual(self.read(TENCENT, data)['state'], 'unavailable')
                data['Response']['Status'] = 'enable'
                del data['Response']['PackageInfo']['SharedPool']
                with self.assertRaises((ValueError, KeyError)):
                    self.read(TENCENT, data)
        data = fixture('tencent-pro')
        data['Response']['PackageInfo']['CurrentCycle'] += 1
        with self.assertRaises(ValueError):
            self.read(TENCENT, data)

    def test_require_one_complete_successful_page(self):
        for change in [dict(PageNo=2), dict(PageNo=True), dict(PageSize=1), dict(Total=3),
                       dict(Total=1), dict(Items=None)]:
            data = fixture('bailian-team')
            data['Data'].update(change)
            with self.subTest(change), self.assertRaises((ValueError, KeyError, TypeError)):
                self.read(BAILIAN, data)
        data = fixture('bailian-team')
        for bad in [dict(data, Success=False), dict(data, Success=1),
                    dict(Success=True, Data={'Items': [{'SeatType': 'TEAM', 'SeatCredits': 10}],
                                             'PageNo': 1, 'PageSize': 10, 'Total': 1})]:
            with self.assertRaises((ValueError, KeyError)):
                self.read(BAILIAN, bad)

    def test_duplicate_or_conflicting_entitlements(self):
        for conflict in [False, True]:
            data = fixture('bailian-team')
            rows = data['Data']['Items']
            rows[1] = deepcopy(rows[0])
            if conflict:
                rows[1]['EquityList'][0]['CycleSurplusValue'] += 1
            with self.subTest(conflict), self.assertRaises(ValueError):
                self.read(BAILIAN, data)
        data = fixture('bailian-team')
        data['Data']['Items'][0]['EquityList'] *= 2
        with self.assertRaises(ValueError):
            self.read(BAILIAN, data)

    def test_invalid_shared_package_must_not_make_a_partial_total(self):
        for changes in [dict(CycleSurplusValue=501), dict(CycleSurplusValue=-1),
                        dict(CycleSurplusValue=True), dict(CycleTotalValue='500'),
                        dict(EquityType='SPN'), dict(CycleStartTime=1797868800),
                        dict(CycleEndTime=1797004800000), dict(CycleStartTime=1800547200000)]:
            data = fixture('bailian-team')
            data['Data']['Items'][0]['EquityList'][0].update(changes)
            with self.subTest(changes), self.assertRaises((ValueError, KeyError)):
                self.read(BAILIAN, data)

    @patch('export.http.client.HTTPSConnection')
    def test_offline_only_and_original_sample_time(self, network):
        for plugin, name in SAMPLES:
            with self.subTest(name):
                self.assertNotIn(plugin, export.API)
                self.check_report(self.read(plugin, fixture(name)))
                with self.assertRaises(ValueError):
                    export.read_api(plugin, NOW)
                network.assert_not_called()
                for when in [None, '2026-12-27T11:57:00', '2026-12-27T12:00:01Z', '2026-12-27T11:50:00Z']:
                    with self.subTest(when), self.assertRaises(ValueError):
                        self.read(plugin, fixture(name), when)
                body = json.dumps(fixture(name))
                with self.assertRaises(ValueError):
                    self.read(plugin, '{"duplicate":1,"duplicate":2,' + body[1:])

    @patch('export.http.client.HTTPSConnection')
    def test_authorized_file_cli(self, network):
        class Clock(datetime):
            @classmethod
            def now(cls, tz):
                return NOW.astimezone(tz)

        for plugin, name in SAMPLES:
            source = Path(__file__).parent / 'fixtures' / (name + '.json')
            args = ['export.py', plugin, '--input', str(source), '--observed-at', CAPTURE,
                    '--source', name, '--resource', 'pool', '--out', str(self.root)]
            with self.subTest(name), patch('export.datetime', Clock), patch('sys.argv', args):
                export.main()
                saved = json.loads((self.root / (name + '.usage.json')).read_text())
                self.assertEqual((saved['plugin'], saved['resource']), (plugin + '.usage', 'pool'))
                self.check_report(saved)
                network.assert_not_called()

    def test_identical_replay_is_safe_but_no_conflicting_republication(self):
        for plugin, name in SAMPLES:
            with self.subTest(name):
                data = fixture(name)
                current = self.read(plugin, data)
                export.save(self.root, name, plugin, 'team', current)
                export.save(self.root, name, plugin, 'team', self.read(plugin, data))
                path = self.root / (name + '.usage.json')
                original = path.read_bytes()
                if plugin == TENCENT:
                    data['Response']['PackageInfo']['SharedUsed'] = '1'
                else:
                    data['Data']['Items'][0]['EquityList'][0]['CycleSurplusValue'] -= 1
                for when in [CAPTURE, export.iso(NOW - timedelta(minutes=4))]:
                    other = self.read(plugin, data, when)
                    with self.assertRaises(ValueError):
                        export.save(self.root, name, plugin, 'team', other)
                    self.assertEqual(path.read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
