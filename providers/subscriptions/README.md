# Subscription declarations

[简体中文](README.zh-CN.md)

One JSON file declares one package. A package holds one or more entries, and each entry asks for exactly one capability. `tools/sign.py` turns a declaration into a signed `*.tollarch.json` package that Tollarch can verify.

| File | Report or preset ID | Name | Capability | Regions | Terms reviewed |
|---|---|---|---|---|---|
| [`bailian-team.json`](bailian-team.json) | `bailian-team.usage` | Bailian Token Plan | `usage.read` | china | 2026-12-28 |
| [`kiro-report.json`](kiro-report.json) | `kiro-report.usage` | Kiro | `usage.read` | standalone | 2026-12-27 |
| [`minimax-m-plan.json`](minimax-m-plan.json) | `minimax-m-plan.usage` | MiniMax | `usage.read` | global | 2026-12-27 |
| [`nanogpt-usage.json`](nanogpt-usage.json) | `nanogpt-usage.usage` | NanoGPT | `usage.read` | standalone | 2026-12-27 |
| [`stepfun-token.json`](stepfun-token.json) | `stepfun-token.usage` | StepFun | `usage.read` | standalone | 2026-12-27 |
| [`tencent-token-plan.json`](tencent-token-plan.json) | `tencent-token-plan.usage` | Tencent Token Plan | `usage.read` | china | 2026-12-28 |
| [`workspace-grants.json`](workspace-grants.json) | `workspace-grants.usage` | Workspace | `usage.read` | standalone | 2026-12-27 |
| [`presets/tencent-enterprise.json`](presets/tencent-enterprise.json) | `tencent-enterprise.guangzhou` | Tencent TokenHub · Enterprise | `inference` | china | 2026-12-28 |

- `usage.read` entries only read a usage report. They cannot call a model.
- [`presets/`](presets/) holds `inference` entries. A preset points at a provider preset that the gateway already ships. Sign it separately.
- `regions: standalone` means the report is shown by itself and cannot be linked to an account.

To add a package, read [Writing a declaration](../../docs/declarations.md). What each report shows and its limits are in [Usage reports by vendor](../../docs/reports.md).
