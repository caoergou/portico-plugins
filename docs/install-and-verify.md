[Home](../README.md) · [简体中文](install-and-verify.zh-CN.md)

# See the Workspace sample in Tollarch

Use a local Tollarch instance you administer. The demo without a staged catalog has a separate, tab-only example. This walkthrough uses synthetic data and makes no model calls.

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
export TOLLARCH_EXTENSION_DIR="$PWD/local/bundles"
export TOLLARCH_EXTENSION_PUBLIC_KEY="$(openssl pkey -in local/signing.pem -pubout -outform DER | openssl base64 -A)"
python3 tools/example.py --out local/bundles/reports
```

Pass both variables to the Tollarch service process. Its directory must contain the signed `*.tollarch.json` files and `reports/sample.usage.json`. The public key is base64-encoded DER SubjectPublicKeyInfo. The gateway needs read access to both sets of files. For this private local example use the same user.

The local demo is the quickest instance to use. In a [Tollarch](https://github.com/caoergou/tollarch) source checkout, run these commands in the same shell so the service inherits both variables. The build needs Go and Node.js 22.12 or later.

```sh
make web build
bin/tollarch-server --demo -listen 127.0.0.1:8080
```

Open [localhost:8080](http://localhost:8080) and sign in as **Alice**, the administrator. Stopping the demo deletes its data.

## 3. Verify the reading

1. In **Plugins**, set **Type** to **Provider**, search for **Workspace** and open **Review and install**. Check the publisher, region, terms and **Usage only** permission. The signing key fingerprint and package digest are under **View signature details**. For your test key, `openssl pkey -in local/signing.pem -pubout -outform DER | sha256sum` prints the same fingerprint. Review the code before trusting it. Tollarch cannot guarantee safety, compliance or continued account access.
2. Confirm the checks and choose **Install**, then **Connect a report**. On the page that opens, expand **Connect report**, enter `sample` as the **Source name** and choose **Connect report**. If accounts are listed, leave them unselected. Installation creates no accounts, models, outbound requests or charges.
3. In **Providers → Subscriptions → Usage and resets**, check the daily requests (72 of 100 used, 28 remaining) and rolling credits (240 of 500 used, 260 remaining). Expand **Resets**: one unavailable gift covers both windows and counts once. The sample expires after two hours. Run the sample command again from this repository and refresh the page.

For production keep the private key offline on a separate signing machine. Mount the same bundles and reports read-only on each replica with the same public key. Give only trusted collectors write access to reports. See [runtime](runtime.md).

## Optional Tencent preset

Skip this for reports. Check the [Guangzhou plan](https://cloud.tencent.com/document/product/1823/130659) and written permission for your organization, product, region, destination, callers and extra charges.

```sh
python3 tools/sign.py --key local/signing.pem --out local/bundles providers/subscriptions/presets/tencent-enterprise.json
```

Install `tencent-enterprise.guangzhou` separately. Tollarch supplies the destination, protocol and billing policy through `tencent-token-plan`. Installation reads no credentials and grants no distribution rights. Choose **Connect subscription**, verify the account and [review the agreement](https://github.com/caoergou/tollarch/blob/main/docs/guide/connect-provider.md) before approving access.
