[返回首页](../README.zh-CN.md) · [English](declarations.md)

# 编写声明

从 `providers/subscriptions/workspace-grants.json` 开始。给包分配独立标识和版本，包内各条目标识保持唯一、稳定。报告用 `<package>.<entry>` 标识，例如 `kiro-report.usage`。

1. 填写 `schema: 2`、`kind: provider`、`subtype: subscription` 和 `contract: 1`。每包含 1 至 32 个条目。按产品和地区核实 HTTPS 条款链接及审核日期。区域为 `standalone` 时只能单独填写，报告不能关联账号。声明中禁止放脚本、密钥、请求头和额外地址。
2. 每个条目只申请一种能力。只读报告使用 `usage.read`、`local-report-v1`，来源选 `api` 或 `export`。另写独立转换器和离线测试。按 `tools/example.py` 组织报告。重置权益未知时省略 `resets`，确认为零时填 `[]`，`covers` 引用本报告内的窗口。
3. `inference` 单独声明和安装。签名器只允许 `tencent-enterprise.guangzhou` 使用 `host-preset` 引用 `tencent-token-plan`。换版本也不能复用 `tencent-token-plan.usage`。未知预设会被拒绝。
4. 提交前运行 `PYTHONPATH=tools python3 -m unittest discover -s tests`。用 `tests/test_host_preset.py` 检查合法声明、区域不符、权限升级和未知实现。
5. [签名](install-and-verify.zh-CN.md)时，签名器用 Ed25519 签署整个包的原始字节，最多 24,000 字节。`<id>.tollarch.json` 中的 `payload` 和 `signature` 分别用 Base64 编码，外层文件不得超过 32 KiB。Tollarch 验证整包，固定公钥和内容的 SHA-256 指纹。各条目独立安装。

新增类型时先在主程序定义契约、权限和执行边界，再给签名器增加校验和测试。仓库根目录按类型分组，下设子类型目录。未支持的类型会被拒绝。
