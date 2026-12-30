[Home](../README.md) · [简体中文](declarations.zh-CN.md)

# Write a declaration

Start with `providers/subscriptions/workspace-grants.json`. Give the package a distinct ID and version and each entry a stable ID unique within the package. `kiro-report.usage` is an example of `<package>.<entry>`.

1. Use `schema: 2`, `kind: provider`, `subtype: subscription` and `contract: 1`. Include 1–32 entries. Verify product and region, HTTPS terms and review date. Use `standalone` alone for reports that cannot link accounts. Keep scripts, keys, headers and extra destinations out.
2. Request exactly one capability per entry. Readers use `usage.read` with `local-report-v1` and `api` or `export`. Write an independent converter and offline tests. Follow `tools/example.py`. Omit `resets` when unknown, use `[]` for confirmed zero and point `covers` at windows in the same report.
3. Declare and install `inference` separately. The signer reserves `tencent-enterprise.guangzhou` for `host-preset` with `tencent-token-plan`. Never reuse `tencent-token-plan.usage`, even across versions. Unknown presets are rejected.
4. Run `PYTHONPATH=tools python3 -m unittest discover -s tests` before submitting. Check valid declarations, wrong regions, extra permissions and unknown implementations in `tests/test_host_preset.py`.
5. [Sign the declaration](install-and-verify.md). The signer signs the exact package bytes (up to 24,000) with Ed25519. The `<id>.tollarch.json` envelope holds separately base64-encoded `payload` and `signature`. Keep it within 32 KiB. Tollarch validates the entire package and pins SHA-256 fingerprints of the public key and payload. Each entry installs independently.

For a new kind, define the host contract, permissions and execution limits first. Add signer validation and tests, then group files by kind and subtype. Unsupported kinds fail validation.
