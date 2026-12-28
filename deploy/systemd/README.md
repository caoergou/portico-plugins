# systemd example

[简体中文](README.zh-CN.md)

An example of one offline collection job on Linux. The timer starts the service once a day. The service converts an authorized Kiro organization CSV into one usage report, with no network access and a read-only system.

Paths, the user and the group in the units are examples. Read [How collection runs](../../docs/runtime.md) before you install them, and change them to match your host.
