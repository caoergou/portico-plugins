[Home](../README.md) · [简体中文](shared-allowances.zh-CN.md)

# Link one allowance to approved accounts

Only Tencent Cloud and Bailian support this workflow. MiniMax’s general response cannot identify the entitlement. Kiro, Workspace, StepFun and NanoGPT are standalone. None of these five accepts an allowance reference through the supplied commands.

1. Use Tollarch with `origin` and `allowance_ref` support. [Import a report](reports.md) with no accounts selected. Verify the supplier, organization, plan, region, fee limits and covered accounts against the agreement. If uncertain, keep it standalone.
2. Find Tencent’s `entitlement_ref` or the Bailian window’s `credit-…` ID. Compare each Bailian cycle and balance with the bill. Have the signing administrator record the opaque ID in `instance.allowances` for every covered account. Keep personal and shared balances separate.
3. Under **Providers → Subscriptions → Usage and resets**, select the approved account in **Connect report**. Copy its **Allowance reference** (`limit_…`) into `ALLOWANCE_REF` only after confirming the agreement. A matching name proves nothing.
4. Use a new `--source` for the first link or a changed resource. Append `--allowance-ref "$ALLOWANCE_REF"` to the import command. For Bailian also set `WINDOW_ID` to the verified `credit-…` and append `--window "$WINDOW_ID"`. Use a separate source and reference per package. Verify again each cycle. Old IDs never follow a new balance.
5. Connect the new source once for all approved accounts sharing it. Check the reading before disconnecting the old one. Each allowance has one balance and one set of resets. A grant spanning two windows counts once.

Reports grant no model access and spend no resets. Local estimates cannot update a vendor reading. See [Tollarch’s agreement checks](https://github.com/caoergou/tollarch/blob/main/docs/api.md#verify-a-shared-allowance).
