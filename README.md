# tollarch-plugins

This repository holds optional signed packages for [Tollarch](https://github.com/caoergou/tollarch), currently seven read-only subscription usage reports and one provider preset.

Tollarch ships its own [manifests](https://github.com/caoergou/tollarch/tree/main/plugins) for models and web search, plus experimental MCP and image generation. You install entries from this repository separately.

> **Early and changing quickly.** Tollarch works without these packages.

[简体中文](README.zh-CN.md)

Already running Portico? [Move the installed packages with your gateway](docs/upgrade-and-withdrawal.md) and keep their signatures.

## Packages

| Provider | Input | What you get |
|---|---|---|
| Kiro | Organization CSV | Daily credits and overage by client |
| MiniMax M Plan | Usage JSON or authorized query | Five-hour and weekly percentages |
| StepFun Token Plan | Personal usage JSON | Credits, restrictions and next reset or expiry |
| NanoGPT | Usage JSON or Usage only token | Daily and weekly input tokens, daily images |
| Tencent Cloud Token Plan Enterprise | Plan JSON | Current shared pool and usage in credits or tokens |
| Bailian Token Plan Team | Shared package JSON | Balance and expiry per credit package |
| Workspace | Your local report or sample | Fixed and rolling limits, reset grants |
| Tencent Cloud Guangzhou preset | Signed preset declaration | A connection form for the organization API |

> **Before using a real account.** Account use, API forwarding, subscription sharing or automated collection can violate provider terms. Limits, suspension, bans or extra charges can affect your whole organization. A signature verifies origin and integrity. Check permission separately with the provider and your organization.

## Try the sample offline

From the repository root on Linux with Python 3.10 or later, run this without a provider key or gateway.

```sh
python3 tools/example.py --out local/bundles/reports
```

Open `local/bundles/reports/sample.usage.json`. Look for 72 of 100 daily requests and 240 of 500 rolling credits. [Show the sample in Tollarch](docs/install-and-verify.md).

## Repository layout

| Folder | Contents |
|---|---|
| [`providers/subscriptions/`](providers/subscriptions/README.md) | The declarations, one JSON file per package |
| [`tools/`](tools/README.md) | Scripts to sign packages and to convert vendor exports into reports |
| [`tests/`](tests/README.md) | Offline tests with synthetic data |
| [`deploy/systemd/`](deploy/systemd/README.md) | An example of a daily collection job |
| [`docs/`](docs/) | The guides listed below |

## Documentation

- [Reports by provider](docs/reports.md) · [Link a shared allowance](docs/shared-allowances.md)
- [Upgrade or withdraw access](docs/upgrade-and-withdrawal.md) · [How collection runs](docs/runtime.md)
- [Write a declaration](docs/declarations.md)

Licensed under [Apache-2.0](LICENSE).

Report security problems privately using [Tollarch’s security instructions](https://github.com/caoergou/tollarch/blob/main/SECURITY.md). Omit secrets and prompt contents.
