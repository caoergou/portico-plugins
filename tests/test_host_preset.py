"""A separate grant can reference a built-in provider. It cannot implement one."""
import json
from pathlib import Path
import unittest

import sign


class HostPreset(unittest.TestCase):
    def test_separate_permissions(self):
        root = Path("providers/subscriptions")
        host = json.loads((root / "presets/tencent-enterprise.json").read_bytes())
        reader = json.loads((root / "tencent-token-plan.json").read_bytes())
        self.assertNotEqual(host["id"], reader["id"])
        self.assertEqual(set(reader["entries"][0]["capabilities"]), {"usage.read"})
        sign.validate(host)
        sign.validate(dict(host, entries=host["entries"] + reader["entries"]))
        (entry,) = host["entries"]
        (key,) = entry["capabilities"]
        self.assertEqual(key, "inference")
        driver = entry["capabilities"][key]
        for field in (
            {"regions": ["global"]},
            {"regions": ["china", "global"]},
            {"vendor": "other"},
            {"product": "personal"},
            {"terms": "https://example.org/terms"},
            {"capabilities": dict(reader["entries"][0]["capabilities"], inference=driver)},
            *({"capabilities": {key: dict(driver, **change)}} for change in (
                {"driver": "network"}, {"preset": "other"}, {"endpoint": "https://example.org"},
                {"source": "export"}, {"headers": {}}, {"token": "invalid"}
            ))
        ):
            with self.subTest(field=field), self.assertRaises(ValueError):
                sign.validate(dict(host, entries=[dict(entry, **field)]))

    def test_usage_identity_cannot_be_republished_as_inference(self):
        root = Path("providers/subscriptions")
        host = json.loads((root / "presets/tencent-enterprise.json").read_bytes())
        reader = json.loads((root / "tencent-token-plan.json").read_bytes())
        entry = host["entries"][0]
        for version in ["2.0.0", "3.0.0"]:
            for package, name in [("tencent-token-plan", "usage"),
                                  ("tencent-token-plan", "guangzhou"),
                                  ("tencent-enterprise", "usage")]:
                replacement = dict(reader, id=package, version=version, entries=[dict(entry, id=name)])
                with self.subTest(version=version, package=package, name=name), self.assertRaises(ValueError):
                    sign.validate(replacement)
        with self.assertRaises(ValueError):
            sign.validate(dict(host, entries=[dict(reader["entries"][0], id="guangzhou")]))
