import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta
from export import UTC, kiro, minimax, read_minimax, save
from sign import sign
from example import example

NOW = datetime(2026, 12, 27, 12, tzinfo=UTC)


def row():
    return dict(model_name="general", current_interval_status=1, current_weekly_status=2,
                current_interval_used_percent="8.5%", current_interval_total_percent="100%",
                current_weekly_used_percent="100%", current_weekly_total_percent="100%",
                end_time=(NOW.timestamp()+3600)*1000, weekly_end_time=(NOW.timestamp()+86400)*1000)


def result(**extra):
    return dict(base_resp=dict(status_code=0), model_remains=[dict(row(), **extra)])


class Reports(unittest.TestCase):
    def test_kiro_private_daily_usage(self):
        header = "Date,UserId,User_Email,Credits_Used,Overage_Enabled,Overage_Credits_Used\n"
        a = "2026-12-26,user1,alice@example.com,9.1,true,1.1\n"
        b = "2026-12-26,user2,bob@example.com,2,false,\n"
        report = kiro(io.StringIO(header+a+b))
        self.assertNotIn("example", json.dumps(report))
        self.assertNotIn("user1", json.dumps(report))
        self.assertEqual(report["windows"][0]['used'], 11.1)
        self.assertNotIn('total', report['windows'][0])
        self.assertEqual(report["windows"][1]['used'], 1.1)
        for bad in [a, b.replace('26-12-26', '26-12-25'), b.replace(',2,',',NaN,')]:
            with self.assertRaises(ValueError):
                kiro(io.StringIO(header+a+bad))

    def test_read_percent(self):
        report = minimax(result(), NOW)
        self.assertEqual(report["windows"][0]['used'], 8.5)
        self.assertTrue(report['windows'][1]['blocked'])
        self.assertEqual(len(minimax(result(current_interval_status=3), NOW)['windows']), 1)
        for bad in [result(current_interval_status=4), result(end_time=0),
                    result(current_weekly_used_percent='?'), result(current_interval_used_percent='nan%')]:
            with self.assertRaises(ValueError):
                minimax(bad, NOW)

    @patch.dict('os.environ', {'MINIMAX_MPLAN_KEY':'fixture'})
    @patch('export.http.client.HTTPSConnection')
    def test_auth_and_redirect(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 401
        self.assertEqual(read_minimax(NOW)['state'], 'reauth')
        response.status = 302
        with self.assertRaises(ValueError):
            read_minimax(NOW)
        self.assertEqual(connection.return_value.request.call_count, 2)
        self.assertEqual(connection.call_args.args[0], 'api.minimax.io')
        response.status = 200
        response.read.return_value = json.dumps(result()).encode()
        self.assertEqual(read_minimax(NOW)['state'], 'ok')

    def test_publish_atomic(self):
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            save(root,'test','minimax-m-plan','team',minimax(result(),NOW))
            saved = json.loads((root/'test.usage.json').read_bytes())
            self.assertEqual(saved['resource'],'team')
            with self.assertRaises(ValueError):
                save(root,'../test','minimax-m-plan','team',saved)

    def test_grants_count_once(self):
        grants = example(NOW)['resets']
        self.assertEqual(sum(g['count'] for g in grants), 3)
        self.assertEqual(sum(g['count'] for g in grants if g['available']), 2)
        self.assertEqual(grants[1]['covers'], ['daily', 'rolling'])

    def test_forbid_unknown_capabilities(self):
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            spec = json.loads(Path('providers/subscriptions/kiro-report.json').read_text())
            bad = root/'bad.json'
            for extra in [{'kind':'script'}, {'capability':'login'}]:
                bad.write_text(json.dumps(dict(spec, **extra)))
                with self.assertRaises(ValueError):
                    sign(bad, root/'not-used.pem', root)

    def test_signed_envelopes(self):
        with tempfile.TemporaryDirectory() as path:
            root, key = Path(path), Path(path, 'temporary.pem')
            subprocess.run(['openssl','genpkey','-algorithm','ED25519','-out',str(key)],check=True)
            for manifest in Path('providers/subscriptions').glob('*.json'):
                sign(manifest,key,root)
                env = json.loads((root/(manifest.stem+'.tollarch.json')).read_bytes())
                self.assertEqual(set(env),{'payload','signature'})
                self.assertNotIn("PRIVATE",str(env))

class SnapshotBoundaries(unittest.TestCase):
    def test_mixed_overage_and_missing_individual_cap(self):
        data = ('Date,UserId,Client_Type,Credits_Used,Usage_Limit,Overage_Enabled,Overage_Credits_Used\n'
                '2026-12-26,one,KIRO_CLI,4,999999,true,1\n'
                '2026-12-26,two,KIRO_CLI,6,120,false,\n')
        report = kiro(io.StringIO(data))
        self.assertEqual(report['overage'], 'unknown')
        self.assertNotIn('999999', json.dumps(report))
        self.assertEqual(report['observed_at'], '2026-12-27T00:00:00Z')
        self.assertEqual(report['windows'][0]['used'], 10)
        with self.assertRaises(ValueError):
            kiro(io.StringIO(data.replace('two,KIRO_CLI', 'two,KIRO_IDE')))

    def test_import_retains_observation_and_never_renews_a_snapshot(self):
        from export import minimax_file
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, 'usage.json')
            path.write_text(json.dumps(result()))
            at = '2026-12-27T19:55:00+08:00'
            read = minimax_file(path, at, NOW)
            self.assertEqual(read['observed_at'], '2026-12-27T11:55:00Z')
            self.assertEqual(read['valid_until'], '2026-12-27T12:05:00Z')
            self.assertEqual(read, minimax_file(path, at, NOW+timedelta(minutes=1)))
            for invalid in [None, '2026-12-27T11:55:00', '2026-12-27T12:01:00Z', '2026-12-27T11:50:00Z']:
                with self.assertRaises(ValueError):
                    minimax_file(path, invalid, NOW)

    def test_report_permissions_are_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            dst = path/'team.usage.json'
            save(path, 'team', 'minimax-m-plan', 'scope', minimax(result(), NOW))
            self.assertEqual(dst.stat().st_mode & 0o777, 0o600)
            save(path, 'team', 'minimax-m-plan', 'scope', minimax(result(), NOW), group_readable=True)
            self.assertEqual(dst.stat().st_mode & 0o777, 0o640)

class AdapterBoundary(unittest.TestCase):
    def test_local_translation_never_probes_or_replays(self):
        from lab_bridge import demo
        self.assertEqual(demo(), [
            ('ready', 200, 0),
            ('unsupported-stream', 400, 0),
            ('unsupported-tools', 400, 0),
            ('inference', 200, 1),
            ('quota-stop', 429, 2),
        ])
