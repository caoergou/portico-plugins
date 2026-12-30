[返回首页](../README.zh-CN.md) · [English](upgrade-and-withdrawal.md)

# 升级与撤回授权

## 把已安装的插件迁到 Tollarch

首次切换时，保留原来的签名包。网关按条目标识、签名公钥和包内容摘要核对已安装的条目。文件名不参与签名，可以只改副本的后缀。新版声明里的发布者等内容有变化，用它重新签包需要另行审核。

1. 按[网关升级步骤](https://github.com/caoergou/tollarch/blob/main/docs/guide/upgrade-and-backup.zh-CN.md)暂停采集并停掉旧网关。如果使用 Kiro 示例，记录旧定时器的开机启用状态和运行状态。执行 `systemctl disable --now portico-kiro-report.timer`，等正在运行的采集任务结束。保留旧目录、报告和配置，供回退时使用。
2. 在 Linux 上，把下面的路径改成实际路径，在原 `bundles` 目录的上一级运行。脚本会新建目录，逐个复制签名包并核对内容。任一步失败都先沿用旧配置，换一个新目录重试。

```sh
(
  set -eu
  old=./bundles
  new=./tollarch-bundles
  mkdir -m 0750 -- "$new"
  for src in "$old"/*.portico.json; do
    test -f "$src" && test ! -L "$src" || exit 1
    name=${src##*/}
    dst="$new/${name%.portico.json}.tollarch.json"
    cp -p -- "$src" "$dst"
    cmp -- "$src" "$dst"
  done
  mkdir -m 0750 -- "$new/reports"
)
```

3. 把原报告目录只读挂载到新目录下的 `reports/`，保留来源名和权限，检查每个网关副本都能读取。将 `TOLLARCH_EXTENSION_DIR` 设为网关内的新目录，`TOLLARCH_EXTENSION_PUBLIC_KEY` 沿用原公钥。使用 Compose 时，将 `TOLLARCH_EXTENSION_HOST_DIR` 指向宿主机上的新目录。签名私钥留在离线环境。
4. 恢复流量前核对已安装条目、发布者、公钥指纹、包摘要、报告关联和最新读数。原包仍会显示发布者 **Portico**。发现包内容有变，先暂停该条目，单独审核。同一来源只保留一个采集任务。使用 Kiro 时，确认 `ConditionPathExists` 和 `--input` 都指向同步任务投递的 CSV 文件。把[新采集服务](runtime.zh-CN.md)的 `--out` 和 `ReadWritePaths` 都指向上述报告挂载对应的宿主机目录。确认采集账号能写入，网关能读取新报告。手动运行一次，核对报告时间已更新。旧定时器已设为开机启用且正在运行时，执行 `systemctl enable --now tollarch-kiro-report.timer`。其他情况沿用原调度安排。
5. 回退时，如使用 Kiro，执行 `systemctl disable --now tollarch-kiro-report.timer`，等采集任务结束。按网关升级指南配套恢复旧网关与数据库，接回原目录和报告挂载。核对读数后恢复原调度安排。若旧定时器原先已设为开机启用且正在运行，执行 `systemctl enable --now portico-kiro-report.timer`。

## 暂停或移除读取器

关闭自动读取后，打开用量页仍会读文件。停用条目才会暂停两种读取，并保留关联。移除前先断开报告。停用和移除都不会修改报告文件。[外部采集任务需单独停止](runtime.zh-CN.md)。

包缺失或被替换时，读取暂停。升级时先断开报告、移除旧读取器，再核对新包的签名、差异、依赖、条款和权限，审核安装后重新接入。即使内容相同，换签名密钥也要重审。更换账号密钥、供应商或目标地址会断开该账号的关联，需要重新核对并接入。

## 停止调用或更换预设

1. 核对依赖该预设的账号。停用预设会停止经它发起的新调用。停用期间不要新增账号。已受理的请求仍可能完成并消耗额度。
2. 撤销调用授权时，在「供应商 → 订阅管理 → 分发权限」选择账号，单独撤回。移除预设前先撤回依赖它的审批。替换签名文件不会授予或撤回模型权限。
3. 更换版本时保持标识和权限不变，重新核对目标和条款，按[更换预设流程](https://github.com/caoergou/tollarch/blob/main/docs/api.md#author-a-provider-preset)操作。回退时放回原签名包，重新审核。
4. 更换版本或重新启用预设会生成新的激活标识。更新协议中的引用并重新审批。回退也无法恢复已撤销的授权。
