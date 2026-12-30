[返回首页](../README.zh-CN.md) · [English](install-and-verify.md)

# 在 Tollarch 里查看 Workspace 样例

用自己管理的本地 Tollarch 实例操作。未配置签名包目录的演示站另有一个仅在当前标签页生效的样例。以下步骤只用合成数据，不调用模型。

## 1. 给报告包签名

准备 Linux、Python 3.10 或更高版本、支持 Ed25519 的 OpenSSL 3，以及支持目录锁和原子替换的本地文件系统。从仓库根目录运行。先确认测试私钥路径未占用，已有测试私钥时跳过生成密钥那一行。

```sh
umask 077
mkdir -p local/bundles/reports
openssl genpkey -algorithm ED25519 -out local/signing.pem
python3 tools/sign.py --key local/signing.pem --out local/bundles providers/subscriptions/*.json
```

通配符选中七个报告包。腾讯云预设在子目录中，需单独签名。只有在管理台安装的条目才会启用。

## 2. 把目录和公钥交给网关

```sh
export TOLLARCH_EXTENSION_DIR="$PWD/local/bundles"
export TOLLARCH_EXTENSION_PUBLIC_KEY="$(openssl pkey -in local/signing.pem -pubout -outform DER | openssl base64 -A)"
python3 tools/example.py --out local/bundles/reports
```

把两个环境变量传给 Tollarch 服务进程。公钥是用 Base64 编码的 DER SubjectPublicKeyInfo。确认服务进程能读取目录中的 `*.tollarch.json` 和 `reports/sample.usage.json`。这次本机试用可用同一用户运行。

用本地演示实例最快。在 [Tollarch](https://github.com/caoergou/tollarch) 源码目录中，用同一个终端运行以下命令，服务进程即可继承这两个变量。构建需要 Go 和 Node.js 22.12 或更高版本。

```sh
make web build
bin/tollarch-server --demo -listen 127.0.0.1:8080
```

打开 [localhost:8080](http://localhost:8080)，以管理员 **Alice** 登录。停止演示后，数据会一并删除。

## 3. 核对读数

1. 打开「插件」，把「类型」设为「供应商」，搜索 Workspace，展开「查看并安装」。核对发布者、地区、条款和「仅读用量」权限。签名密钥指纹和插件摘要在「查看签名详情」中。测试密钥的指纹应与 `openssl pkey -in local/signing.pem -pubout -outform DER | sha256sum` 的输出一致。信任前先审查源码。Tollarch 无法保证插件安全、操作合规或账号不受限。
2. 勾选确认后点「安装」，再点「接入用量报告」。在打开的页面展开「接入报告」，「来源名称」填 `sample`，点「接入报告」。如果列出了账号，不要勾选。安装不会新增账号或模型，也不会发送请求或产生调用费用。
3. 在「供应商 → 订阅管理 → 用量与重置」核对每日请求（已用 72/100，剩余 28）和滚动积分（已用 240/500，剩余 260）。展开「重置次数」，有一份暂不可用的赠送权益覆盖两个窗口，只计一次。样例两小时后过期，在本仓库重新运行样例命令并刷新页面即可更新。

生产私钥离线保存在独立签名机上。所有副本使用相同公钥，只读挂载相同的签名包和报告。只有受信任的采集任务能写报告。详见[运行说明](runtime.zh-CN.md)。

## 可选的腾讯云预设

只看报告可跳过。先查阅[广州 Token 套餐](https://cloud.tencent.com/document/product/1823/130659)，核实合同允许的组织、产品、地区、目标地址、使用对象和额外费用限制。

```sh
python3 tools/sign.py --key local/signing.pem --out local/bundles providers/subscriptions/presets/tencent-enterprise.json
```

单独安装 `tencent-enterprise.guangzhou`。地址、协议和计费方式由 Tollarch 的 `tencent-token-plan` 预设决定。安装不会读取密钥或开通分发。选择接入订阅后，先核验账号并[审核协议](https://github.com/caoergou/tollarch/blob/main/docs/guide/connect-provider.md)，再批准调用。
