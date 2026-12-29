[Home](../README.md) · [简体中文](reports.zh-CN.md)

# Read a subscription report

Use only authorized data. Review the provider’s terms, region and organization approval before collecting. Some links below describe API fields only. A reported balance cannot establish forwarding rights or overage policy. Never infer it from gateway requests.

Run commands from the repository root after [setup](install-and-verify.md). Store inputs in a restricted directory. In **Plugins**, install the matching reader and choose **Connect a report**. On the page that opens, expand **Connect report** and enter the `--source` value as the source name. Leave accounts blank unless you [verify a shared allowance](shared-allowances.md).

- `source` is the filename prefix. `resource` is a stable alias for one upstream allowance. Start each with a lowercase English letter. Use only lowercase English letters, digits and hyphens, up to 64 characters. Use separate names per plan and organization. Keep out emails, real identifiers and secrets. Never commit inputs, private keys, reports or signed output.
- Set `CAPTURED_AT` or `CAPTURE_TIME` where shown to the original capture time in ISO 8601 with a time zone. Saved JSON expires ten minutes after capture. Future, stale or unzoned times fail. Re-export stale data. Reprocessing cannot extend validity.
- Imports use `import`, live reads `provider_api` and the sample `local_estimate`. Unknown overage and reset grants stay unknown. Usage percentage, billing period and reset time are independent. Without a start time, skip pace estimates. Never automate calls, purchases or resets from a reading.

## Kiro

Use a complete [organization CSV](https://kiro.dev/docs/enterprise/monitor-and-track/user-activity/csv/) for one client and one UTC day, one row per user. Never concatenate duplicate rows. Only totals survive. `Credits_Used` and enabled overage credits appear separately. Mixed overage settings give an unknown status. `Usage_Limit=999999` means no individual cap. There is no current balance. The report expires 36 hours after the day ends.

```sh
python3 tools/export.py kiro-report --input local/daily.csv --out local/bundles/reports --source team --resource team-credits
```

## MiniMax M Plan

Save the [usage response](https://platform.minimax.io/docs/m-plan/usage-rules) for `general`. Five-hour and weekly percentages appear separately. The response cannot establish entitlement identity.

```sh
python3 tools/export.py minimax-m-plan --input local/usage.json --observed-at "$CAPTURED_AT" --out local/bundles/reports --source coding --resource coding-plan
```

For a live read omit `--input` and `--observed-at`. Set `MINIMAX_MPLAN_KEY` only in the isolated collector. It queries `api.minimax.io` once without redirects or retries. Both live readers publish `reauth` on HTTP 401 or 403 and exit nonzero. Renew access with the vendor. Other transport failures leave the previous file until expiry.

## StepFun Token Plan

StepFun and NanoGPT require support for `expiring`, `resetting`, `images` and `input-tokens`. Upgrade older hosts first. Use only your own data where permitted. Confirm every administrator may read it before deploying in a shared environment. Neither reader grants distribution rights.

Follow the [usage guide](https://platform.stepfun.com/docs/zh/step-plan/usage) and [Step Plan terms](https://platform.stepfun.com/docs/zh/agreement/step-plan) on account and client restrictions. Import raw JSON for one subscription bucket. Legacy per-request plans and add-ons are unsupported. Used credits equal total minus remaining. The report omits account and subscription IDs and shows restrictions and the next reset or expiry. Expiry promises no refill. A scheduled reset grants no extra reset rights.

```sh
python3 tools/export.py stepfun-token --input local/step.json --out local/bundles/reports --source step --resource step-credits
```

Normal responses use `observed_at_ms` with no override. Validity ends after ten minutes or at subscription expiry, whichever comes first. For an official 401 `invalid_api_key` JSON only, append `--observed-at` with the actual error time to publish `reauth`. Without a trusted time the previous reading remains until expiry.

## NanoGPT

[Terms](https://nano-gpt.com/legal/terms-of-service) restrict subscriptions to personal, noncommercial use. Save your own [Management API](https://docs.nano-gpt.com/api-reference/management-api) response. Daily and weekly input tokens and daily images reset independently. Unconfigured windows are omitted. Trial or degraded data publishes an unavailable state that supersedes the previous reading.

```sh
python3 tools/export.py nanogpt-usage --input local/nano.json --observed-at "$CAPTURED_AT" --out local/bundles/reports --source nano --resource nano-quota
```

For a live read omit `--input` and `--observed-at`. Set `NANOGPT_MANAGEMENT_TOKEN` only in the isolated collector to your own **Usage only** management token. The collector checks token type only. Verify scope yourself. It sends one GET to `nano-gpt.com/api/management/v1/subscription/usage`. Inference keys, other destinations and redirects are rejected. Revoke the token at NanoGPT when stopping.

## Tencent Cloud Token Plan Enterprise

Tencent and Bailian accept authorized plan files only and never connect to the network. Disabled or frozen plans are unavailable. Keep personal seats separate from shared balances.

Use [DescribeTokenPlan](https://cloud.tencent.com/document/product/1823/132270) for the plan. Single-key details are rejected. The current shared pool and usage follow the [field definitions](https://cloud.tencent.com/document/product/1823/132279). Pro uses credits and Light uses tokens. Exclusive allocations, renewal status and lifetime usage are excluded. A reset appears only if coverage continues into the next cycle. The last cycle shows expiry.

```sh
python3 tools/export.py tencent-token-plan --input local/tencent.json --observed-at "$CAPTURE_TIME" \
  --source tencent-team --resource tencent-shared --out local/bundles/reports
```

## Bailian Token Plan Team

Use one complete [ListSubscriptionSharedPackages](https://help.aliyun.com/zh/model-studio/list-subscription-shared-packages) page. Each active cycle shows its own remaining credits and expiry, earliest first. Up to 32 entitlements may include fractional credits. Creating, stopped, overdue, released or refunded packages disappear from the next report. No active packages means unavailable. Missing pages, duplicate entitlements, invalid dates, precision loss or unknown units prevent publication. The old report expires on schedule.

```sh
python3 tools/export.py bailian-team --input local/bailian.json --observed-at "$CAPTURE_TIME" \
  --source bailian-office --resource bailian-credits --out local/bundles/reports
```

`PYTHONPATH=tools python3 -B -m unittest discover -q -s tests -p test_team_readers.py` uses synthetic `tests/fixtures/` and a fixed clock to check imports, deactivation and out-of-order updates. The fixtures contain no usable accounts or credentials.

## Workspace

Use your own standard report or the [synthetic example](install-and-verify.md). It shows fixed and rolling limits and available and unavailable reset grants. It has no vendor account.
