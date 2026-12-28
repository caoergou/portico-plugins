# 测试

[English](README.md)

测试只用标准库、合成数据和固定时钟，不访问网络。从仓库根目录运行：

```sh
PYTHONPATH=tools python3 -B -m unittest discover -s tests
```

[`fixtures/`](fixtures/) 里是合成的厂商响应，不含可用的账号或凭据。不要提交真实的导出文件、密钥或报告。
