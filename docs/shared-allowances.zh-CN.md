[返回首页](../README.zh-CN.md) · [English](shared-allowances.md)

# 把一份共享额度关联到已批准的账号

可关联的读取器包括腾讯团队套餐和百炼团队共享包。MiniMax 目前的通用用量响应无法核实权益身份，仅供独立查看。StepFun、NanoGPT、Workspace 示例和 Kiro 仅供独立查看，不能绑定额度编号。

1. 使用支持 `origin` 和 `allowance_ref` 的 Tollarch。[先单独导入](reports.zh-CN.md)，账号留空。对照协议核实厂商、组织、产品、地区、费用边界和共用账号。归属不清时继续单独查看。
2. 腾讯云取报告里的 `entitlement_ref`。百炼先按账单核对每份包的周期和余额，再取对应窗口的 `credit-…`。由签约管理员把这个标识写入每个共用账号协议的 `instance.allowances`。个人额度单独记录。
3. 在「供应商 → 订阅管理 → 用量与重置」接入报告时，选择已批准的账号，展开「读取器所需的额度编号」。协议明确共用关系后，才把对应的 `limit_…` 复制到 `ALLOWANCE_REF`。同名不能证明归属。
4. 首次关联或更换资源时换用新的 `--source`。在导入命令末尾加 `--allowance-ref "$ALLOWANCE_REF"`。百炼还要把核实过的 `credit-…` 填入 `WINDOW_ID`，并追加 `--window "$WINDOW_ID"`。每份包单独分配来源和额度编号。换周期后重新核对，旧编号不会自动指向新余额。
5. 同一来源只接入一次，选中所有共用这份额度的已批准账号。核对新读数，再断开旧报告。同一额度只有一份余额和一组重置次数。赠送权益即使覆盖两个窗口也只计一次。

报告不能授予模型权限，也不会消耗重置权益。本地预估无法更新厂商读数。详见 [Tollarch 协议核对规则](https://github.com/caoergou/tollarch/blob/main/docs/api.md#verify-a-shared-allowance)。
