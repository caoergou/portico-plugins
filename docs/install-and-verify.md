[Home](../README.md) · [简体中文](install-and-verify.zh-CN.md)

# See the Workspace sample in Portico

Use a local Portico instance you administer. The demo without a staged catalog has a separate, tab-only example. This walkthrough uses synthetic data and makes no model calls.

## 1. Sign the report packages

Use Linux, Python 3.10 or later, OpenSSL 3 with Ed25519 and a local filesystem with directory locking and atomic replacement. Start in the repository root with a fresh test key path. Skip key generation if you already have the test key.

```sh
umask 077
mkdir -p local/bundles/reports
openssl genpkey -algorithm ED25519 -out local/signing.pem
python3 tools/sign.py --key local/signing.pem --out local/bundles providers/subscriptions/*.json
```

The wildcard covers the seven readers. The Tencent preset lives in a subdirectory. Only the entry you install becomes active.

## 2. Give the gateway the public key and directory

```sh
export PORTICO_EXTENSION_DIR="$PWD/local/bundles"
export PORTICO_EXTENSION_PUBLIC_KEY="$(openssl pkey -in local/signing.pem -pubout -outform DER | openssl base64 -A)"
python3 tools/example.py --out local/bundles/reports
```

Pass both variables to the Portico service process. Its directory must contain the signed `*.portico.json` files and `reports/sample.usage.json`. The public key is base64-encoded DER SubjectPublicKeyInfo. The gateway needs read access to both sets of files. For this private local example use the same user.

## 3. Verify the reading

1. In **Plugins → Provider**, search for **Workspace**. Check the publisher, signing key fingerprint, digest, region, terms and **Usage only** permission. Review the code before trusting it. Portico cannot guarantee safety, compliance or continued account access.
2. Install the entry. Choose **Connect a report**, enter `sample` and leave accounts empty. Installation creates no accounts, models, outbound requests or charges.
3. In **Providers → Subscriptions → Usage and resets**, check the daily requests (72/100) and rolling credits (240/500). One unavailable gift covers both windows and counts once. The sample expires after two hours. Run the sample command again to refresh it.

For production keep the private key offline on a separate signing machine. Mount the same bundles and reports read-only on each replica with the same public key. Give only trusted collectors write access to reports. See [runtime](runtime.md).

## Optional Tencent preset

Skip this for reports. Check the [Guangzhou plan](https://cloud.tencent.com/document/product/1823/130659) and written permission for your organization, product, region, destination, callers and extra charges.

```sh
python3 tools/sign.py --key local/signing.pem --out local/bundles providers/subscriptions/presets/tencent-enterprise.json
```

Install `tencent-enterprise.guangzhou` separately. Portico supplies the destination, protocol and billing policy through `tencent-token-plan`. Installation reads no credentials and grants no distribution rights. Choose **Connect subscription**, verify the account and [review the agreement](https://github.com/caoergou/portico/blob/main/docs/guide/connect-provider.md) before approving access.
