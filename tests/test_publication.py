import io
import json
from pathlib import Path
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

import export
from example import example

NOW = datetime(2026, 12, 27, 12, tzinfo=export.UTC)
REF = 'limit_' + '9' * 32


class PublishAllowance(unittest.TestCase):
    def test_observation_origin(self):
        report = dict(state='ok', windows=[dict(kind='fixed')], entitlement_ref='package-' + '4' * 32)
        self.assertEqual(export.publication(report, live=True)['origin'], 'provider_api')
        published = export.publication(report, live=False, allowance_ref=REF)
        self.assertEqual((published['allowance_ref'], published['origin']), (REF, 'import'))
        self.assertNotIn('allowance_ref', report)
        for value in ('', 'limit_1234', 'acct_' + 'a' * 32, 'limit_' + 'A' * 32):
            with self.assertRaises(ValueError):
                export.publication(report, live=False, allowance_ref=value)

    def test_daily_export_stays_usage_only(self):
        report = export.kiro(io.StringIO('Date,UserId,Credits_Used,Overage_Enabled\n2026-12-25,a,2,false\n'))
        with self.assertRaises(ValueError):
            export.publication(report, live=False, allowance_ref=REF)
        self.assertEqual(export.publication(report, live=False)['windows'][0]['start'], '2026-12-25T00:00:00Z')

    def test_reauthorization_retains_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            report = dict(example(NOW), allowance_ref=REF, entitlement_ref='package-' + '4' * 32)
            export.save(folder, 'one', 'workspace-grants', 'team', report)
            later = NOW + timedelta(minutes=1)
            error = dict(state='reauth', entitlement_ref='package-' + '4' * 32, overage='unknown', observed_at=export.iso(later),
                         valid_until=export.iso(later + timedelta(minutes=1)), windows=[])
            other = 'limit_' + '1' * 32
            with self.assertRaises(ValueError):
                export.save(folder, 'one', 'workspace-grants', 'team', export.publication(error, live=True, allowance_ref=other))
            export.save(folder, 'one', 'workspace-grants', 'team', export.publication(error, live=True, allowance_ref=REF))
            self.assertEqual(json.loads((folder / 'one.usage.json').read_text())['state'], 'reauth')

    def test_reject_wrong_scope_before_live_read(self):
        args = ['export.py', 'minimax-m-plan', '--source', 'one', '--resource', 'team',
                '--out', '.', '--allowance-ref', 'unknown']
        with patch('sys.argv', args), patch('sys.stderr', io.StringIO()), patch('export.read_api') as live:
            with self.assertRaises(SystemExit):
                export.main()
            live.assert_not_called()
