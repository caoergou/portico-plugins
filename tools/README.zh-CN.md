# 工具

[English](README.md)

四个脚本，只用 Python 标准库。在 Linux 上用 Python 3.10 或更高版本，从仓库根目录运行。

| 脚本 | 谁来运行 | 做什么 |
|---|---|---|
| [`sign.py`](sign.py) | 包的发布者 | 校验声明并用 Ed25519 密钥签名，需要 OpenSSL 3。见[安装与验证](../docs/install-and-verify.zh-CN.md) |
| [`export.py`](export.py) | 采集任务的运维方 | 把已授权的厂商导出文件，或对厂商用量接口的一次读取，转换成用量报告文件。见[各厂商的用量报告](../docs/reports.zh-CN.md) |
| [`example.py`](example.py) | 想了解格式的人 | 生成一份合成报告，不需要厂商账号。 |
| [`lab_bridge.py`](lab_bridge.py) | 开发者 | 拟议协议适配器的本地实验，两端都是合成的，只监听本机回环地址。见[采集任务如何运行](../docs/runtime.zh-CN.md) |

```sh
python3 tools/example.py --out local/bundles/reports
python3 tools/export.py --help
```
