[返回首页](../README.zh-CN.md) · [English](reports.md)

# 读取订阅用量

采集前核对厂商条款、适用地区和组织授权。部分链接仅说明接口字段。用量报告无法证明组织有权转发请求，也无法确认超额扣费策略。不能用网关请求量推算厂商余额。

完成[安装](install-and-verify.zh-CN.md)后，从仓库根目录运行命令。原始文件放在受限目录。在「插件」中安装对应读取器，接入报告时填 `--source` 后的名称。未[核实共享额度](shared-allowances.zh-CN.md)前，账号留空。

`source` 是报告文件名前缀，`resource` 是同一上游额度的稳定别名。都用小写英文字母开头，只允许小写英文字母、数字、短横线，最多 64 个字符。禁止使用邮箱、真实标识和任何密钥。不得提交原始输入、私钥、报告或签名产物。

不同套餐、不同组织分别命名。下文的 `CAPTURED_AT` 和 `CAPTURE_TIME` 都填最初采样时间，使用带时区的 ISO 8601 格式。保存的 JSON 从采样起十分钟内有效。未来时间、缺少时区或过期都会被拒绝。过期后重新导出，不能改时间或靠重复处理延长有效期。

文件导入标为 `import`，直接查询标为 `provider_api`，样例标为 `local_estimate`。窗口起点未知时不估算匀速进度。消费比例、账单周期和窗口重置时间各自独立。报告缺少超额开关或重置权益时它们保持未知。不要据此自动调用模型、购买额外额度或执行重置。

## Kiro

使用[组织管理员导出的完整 CSV](https://kiro.dev/docs/enterprise/monitor-and-track/user-activity/csv/)。每次只处理一个客户端、一个 UTC 报告日，每人一行，不能拼接重复记录。报告只保留汇总，`Credits_Used` 与启用超额的用户所用的超额积分分列。各人开关不一致时显示未知。`Usage_Limit=999999` 表示没有个人上限。日报不提供当前余额，在报告日结束 36 小时后失效。

```sh
python3 tools/export.py kiro-report --input local/daily.csv --out local/bundles/reports --source team --resource team-credits
```

## MiniMax M Plan

保存[官方用量接口](https://platform.minimax.io/docs/m-plan/usage-rules)返回的 `general` 数据。五小时和每周用量百分比分列。该响应无法核实权益归属。

```sh
python3 tools/export.py minimax-m-plan --input local/usage.json --observed-at "$CAPTURED_AT" --out local/bundles/reports --source coding --resource coding-plan
```

在线查询时去掉 `--input` 和 `--observed-at`，只在独立采集任务中设置 `MINIMAX_MPLAN_KEY`。任务向 `api.minimax.io` 查询一次，不跟随重定向，不重试。两种在线读取器遇到 HTTP 401 或 403 都会发布 `reauth` 并以非零状态退出，请到厂商处重新授权。其他网络读取失败时旧文件保留至过期。

## StepFun Token Plan

两个新包需要 Tollarch 识别 `expiring`、`resetting`、`images` 和 `input-tokens`。若宿主版本较早，请先升级再接入。两者仅用于条款许可的本人用量查看，均不增加分发资格。在任何共享环境部署前，先核对报告是否获准由该环境的所有管理员读取。

按[官方说明](https://platform.stepfun.com/docs/zh/step-plan/usage)获取单个订阅桶的响应，不支持旧版按次套餐或叠加包。[Step Plan 条款](https://platform.stepfun.com/docs/zh/agreement/step-plan)限制使用账户及接入方式。只导入原始用量 JSON。按响应中的 `observed_at_ms` 计算十分钟有效期，最迟在订阅到期时失效。以原始积分相减计算已用量。积分到期不代表会补发，下次重置也不代表获赠重置权益。报告不包含账号或订阅标识。若拿到官方 401 的 `invalid_api_key` JSON，附加 `--observed-at` 及真实错误响应时间以发布需重新授权状态。正常响应不接受时间覆盖。没有可信时间的错误文件不会替换旧报告，旧读数到期即失效。

```sh
python3 tools/export.py stepfun-token --input local/step.json --out local/bundles/reports --source step --resource step-credits
```

## NanoGPT

保存本人 [Management API](https://docs.nano-gpt.com/api-reference/management-api) 的响应。每日和每周输入 Token、每日图片数各自重置。试用模式显示不可用。

[NanoGPT 订阅条款](https://nano-gpt.com/legal/terms-of-service)限制个人非商业使用。使用文件时必须提供真实采样时刻。选择在线方式时只给独立采集任务配置本人生成的 **Usage only** 管理令牌 `NANOGPT_MANAGEMENT_TOKEN`，移除命令里的 `--input` 和 `--observed-at`。采集器只能检查令牌类别，不能验证授权范围。只向官方管理用量接口发起一次 GET，不接受推理密钥、其他目的地或重定向。停用时在官方后台撤销该令牌。未配置的窗口不出现，数据降级时原有快照随不可用状态一并失效。

```sh
python3 tools/export.py nanogpt-usage --input local/nano.json --observed-at "$CAPTURED_AT" --out local/bundles/reports --source nano --resource nano-quota
```

## 腾讯云 Token Plan 企业版

两个转换器只支持授权文件，均不会联网。每个独立套餐或组织使用单独的来源与资源名。不要把共享包余额与个人席位相加。停用或冻结的套餐显示不可用。采集用量不能证明组织有权转发请求，也不能确认超额扣费策略。

腾讯云只读取 [DescribeTokenPlan](https://cloud.tencent.com/document/product/1823/132270) 的当期共享池。按[字段定义](https://cloud.tencent.com/document/product/1823/132279)将企业专业版的积分和企业轻享版的 token 分开。不能使用单个 API Key 的详情。只有套餐覆盖下个周期时才显示重置，最后一期显示到期。独占分配、续费状态、全期用量均不加入共享余额。

```sh
python3 tools/export.py tencent-token-plan --input local/tencent.json --observed-at "$CAPTURE_TIME" \
  --source tencent-team --resource tencent-shared --out local/bundles/reports
```

## 百炼 Token Plan 团队版

百炼只读取 [ListSubscriptionSharedPackages](https://help.aliyun.com/zh/model-studio/list-subscription-shared-packages) 的完整单页响应。按权益周期分开列出仍有效的积分包，先到期的排在前面。最多 32 份权益，积分可以包含小数。创建中、停用、欠费、释放或退款的包立即从新报告移除，全部失效时显示不可用。缺页、重复权益、缺少有效时间、余额精度无法保留或单位不明时拒绝更新，等待原报告过期。

```sh
python3 tools/export.py bailian-team --input local/bailian.json --observed-at "$CAPTURE_TIME" \
  --source bailian-office --resource bailian-credits --out local/bundles/reports
```

运行 `PYTHONPATH=tools python3 -B -m unittest discover -q -s tests -p test_team_readers.py` 会以固定的模拟时间读取 `tests/fixtures/` 中的合成样例，覆盖授权导入、停用和乱序更新。样例不含可用的账号或访问凭据。

## Workspace

使用自有系统的标准报告或[本地样例](install-and-verify.zh-CN.md)，查看固定窗口、滚动窗口，以及可用和暂不可用的重置权益。样例不涉及厂商账号。
