# Tests

[简体中文](README.zh-CN.md)

The tests use only the standard library, synthetic data and a fixed clock. They make no network calls. Run them from the repository root:

```sh
PYTHONPATH=tools python3 -B -m unittest discover -s tests
```

[`fixtures/`](fixtures/) holds synthetic vendor responses. They contain no usable account or credential. Never add a real export, key or report.
