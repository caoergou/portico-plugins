# 订阅声明

[English](README.md)

一个 JSON 文件声明一个包。一个包有一个或多个条目，每个条目只申请一种能力。`tools/sign.py` 把声明签成 Tollarch 可以校验的 `*.tollarch.json` 包。

| 文件 | 报告或预设标识 | 名称 | 能力 | 适用区域 | 条款核对日期 |
|---|---|---|---|---|---|
| [`bailian-team.json`](bailian-team.json) | `bailian-team.usage` | Bailian Token Plan | `usage.read` | china | 2026-12-28 |
| [`kiro-report.json`](kiro-report.json) | `kiro-report.usage` | Kiro | `usage.read` | standalone | 2026-12-27 |
| [`minimax-m-plan.json`](minimax-m-plan.json) | `minimax-m-plan.usage` | MiniMax | `usage.read` | global | 2026-12-27 |
| [`nanogpt-usage.json`](nanogpt-usage.json) | `nanogpt-usage.usage` | NanoGPT | `usage.read` | standalone | 2026-12-27 |
| [`stepfun-token.json`](stepfun-token.json) | `stepfun-token.usage` | StepFun | `usage.read` | standalone | 2026-12-27 |
| [`tencent-token-plan.json`](tencent-token-plan.json) | `tencent-token-plan.usage` | Tencent Token Plan | `usage.read` | china | 2026-12-28 |
| [`workspace-grants.json`](workspace-grants.json) | `workspace-grants.usage` | Workspace | `usage.read` | standalone | 2026-12-27 |
| [`presets/tencent-enterprise.json`](presets/tencent-enterprise.json) | `tencent-enterprise.guangzhou` | Tencent TokenHub · Enterprise | `inference` | china | 2026-12-28 |

- `usage.read` 条目只读用量报告，不能调用模型。
- [`presets/`](presets/) 里是 `inference` 条目。预设引用网关自带的供应商预设，需要单独签名。
- `regions` 为 `standalone` 的报告只能单独查看，不能关联账号。

要新增一个包，见[编写声明](../../docs/declarations.zh-CN.md)。每份报告能看到什么、有哪些限制，见[各厂商的用量报告](../../docs/reports.zh-CN.md)。
