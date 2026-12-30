# tollarch-plugins

这里提供 [Tollarch](https://github.com/caoergou/tollarch) 的可选签名包，目前有七种只读订阅用量报告和一个供应商预设。

Tollarch 自带的模型、网页搜索清单，以及实验性的 MCP 和图片生成清单，都在[主仓库](https://github.com/caoergou/tollarch/tree/main/plugins)。这里的条目按需另行安装。

> **项目还在早期，变化很快。** 不装这些包也能用 Tollarch。

[English](README.md)

已在用 Portico？[升级网关时一起迁移已安装的插件](docs/upgrade-and-withdrawal.zh-CN.md)，可以保留原签名。

## 有哪些包

| 供应商 | 需要提供 | 能看到什么 |
|---|---|---|
| Kiro | 组织导出的 CSV | 单个客户端每天消耗的积分和超额积分 |
| MiniMax M Plan | 用量 JSON 或授权查询 | 五小时和每周的用量百分比 |
| StepFun Token Plan | 本人用量 JSON | 积分、受限状态、下次重置或到期时间 |
| NanoGPT | 用量 JSON 或 Usage only 令牌 | 每日和每周输入 Token、每日图片数 |
| 腾讯云 Token Plan 企业版 | 套餐 JSON | 当期共享池总量与用量，按版本显示积分或 Token |
| 百炼 Token Plan 团队版 | 共享包 JSON | 每份积分包的余额和到期时间 |
| Workspace | 自有系统的本地报告或样例 | 固定和滚动窗口、重置权益 |
| 腾讯云广州套餐预设 | 签名预设声明 | 组织 API 的接入表单 |

> **使用真实账号前请核对授权。** 使用账号、转发 API、共享订阅或自动采集可能违反厂商条款，导致限流、停用、封号或额外费用，影响整个组织。签名只能验证来源和完整性。请另行确认厂商和组织是否允许这样使用。

## 离线试读样例

在 Linux 上用 Python 3.10 或更高版本，从仓库根目录运行下面的命令。无需厂商密钥，也不用启动网关。

```sh
python3 tools/example.py --out local/bundles/reports
```

打开 `local/bundles/reports/sample.usage.json`。每日 100 次请求已用 72 次，滚动窗口的 500 积分已用 240。[在 Tollarch 中查看样例](docs/install-and-verify.zh-CN.md)。

## 目录结构

| 目录 | 内容 |
|---|---|
| [`providers/subscriptions/`](providers/subscriptions/README.zh-CN.md) | 声明文件，一个 JSON 对应一个包 |
| [`tools/`](tools/README.zh-CN.md) | 给包签名、把厂商导出转成报告的脚本 |
| [`tests/`](tests/README.zh-CN.md) | 用合成数据的离线测试 |
| [`deploy/systemd/`](deploy/systemd/README.zh-CN.md) | 每日采集任务的示例 |
| [`docs/`](docs/) | 下面列出的各篇指南 |

## 文档

- [各厂商的用量报告](docs/reports.zh-CN.md) · [关联共享额度](docs/shared-allowances.zh-CN.md)
- [升级与撤回授权](docs/upgrade-and-withdrawal.zh-CN.md) · [采集任务如何运行](docs/runtime.zh-CN.md)
- [编写声明](docs/declarations.zh-CN.md)

采用 [Apache-2.0 许可](LICENSE)。

发现安全问题，请按 [Tollarch 安全指引](https://github.com/caoergou/tollarch/blob/main/SECURITY.md)私下报告。请勿附上密钥或提示词内容。
