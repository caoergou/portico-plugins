# Tools

[简体中文](README.zh-CN.md)

Four scripts with no dependencies outside the Python standard library. Run them from the repository root with Python 3.10 or later on Linux.

| Script | Who runs it | What it does |
|---|---|---|
| [`sign.py`](sign.py) | The publisher of a package | Checks declarations and signs them with an Ed25519 key. Needs OpenSSL 3. [Install and verify](../docs/install-and-verify.md) |
| [`export.py`](export.py) | The operator of a collection job | Converts an authorized vendor export, or one read of a vendor usage API, into a usage report file. [Usage reports by vendor](../docs/reports.md) |
| [`example.py`](example.py) | Anyone trying the format | Writes a synthetic report. It needs no vendor account. |
| [`lab_bridge.py`](lab_bridge.py) | A developer | A local lab for the proposed protocol adapter. Both ends are synthetic and bind to loopback. [How collection runs](../docs/runtime.md) |

```sh
python3 tools/example.py --out local/bundles/reports
python3 tools/export.py --help
```
