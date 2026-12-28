import json
import unittest
from pathlib import Path

import sign


class PluginCatalog(unittest.TestCase):
    def test_packages_declare_the_provider_and_its_subtype(self):
        files = sorted(Path('providers/subscriptions').glob('*.json'))
        self.assertGreaterEqual(len(files), 7)
        for path in files:
            with self.subTest(path=path):
                package = json.loads(path.read_bytes())
                self.assertEqual(package['schema'], 2)
                self.assertEqual(package['id'], path.stem)
                self.assertNotIn('kind', package)
                sign.validate(package)
                (entry,) = package['entries']
                self.assertEqual((entry['kind'], entry['subtype'], entry['id']),
                                 ('provider', 'subscription', 'usage'))
                self.assertEqual(set(entry['capabilities']), {'usage.read'})
                self.assertEqual(entry['capabilities']['usage.read']['driver'], 'local-report-v1')
                self.assertTrue(entry['regions'])

    def test_multiple_entries_and_rejected_declarations(self):
        package = json.loads(Path('providers/subscriptions/kiro-report.json').read_bytes())
        entry = package['entries'][0]
        sign.validate(dict(package, entries=[entry, dict(entry, id='team')]))
        for change in [dict(kind='subscription'), dict(subtype='script'), dict(contract=2),
                       dict(contract=True), dict(regions=[]), dict(regions=['cn', 'cn']),
                       dict(terms='http://example.org'), dict(reviewed='yesterday'),
                       dict(capabilities={'usage.read': {'driver': 'network'}}),
                       dict(capabilities={'usage.read': {'driver': 'local-report-v1',
                                                        'source': 'export', 'url': 'https://example.org'}}),
                       dict(capabilities=dict(entry['capabilities'], inference={})),
                       dict(command='executable'), dict(vendor='')]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                sign.validate(dict(package, entries=[dict(entry, **change)]))
        for change in [dict(schema=1), dict(entries=[]), dict(entries=[entry, entry]),
                       dict(kind='subscription'), dict(version='latest')]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                sign.validate(dict(package, **change))
