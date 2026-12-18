# VictoriaMetrics 备份组件的最新进展

> 原文标题：Latest updates about backup components of VictoriaMetrics
> 原文链接：https://victoriametrics.com/blog/latest-updates-for-backup-compnents-2023-q1/
> 发布日期：2023-01-09

---


## 核心要点

- 在 1.82.0 中加入对 Azure Blob Storage 的支持
- 在 1.83.0 中引入针对 Kubernetes 与 CLI 模式 的自动化增强
- 在 1.85.3 中改进可观测性并发布官方指标仪表盘
- VictoriaMetrics 很高兴地宣布：自 1.85.3 版本起，我们认为 vmbackup 与 vmbackupmanager 已成为功能完备的解决方案
- 1.85.3 版本新增了指标，使人能获取更多关于 vmbackupmanager 状态的信息

## 导读

VictoriaMetrics 很高兴地宣布：自 [1.85.3](https://docs.victoriametrics.com/victoriametrics/changelog/#v1853) 版本起，我们认为 [vmbackup](https://docs.victoriametrics.com/vmbackup/) 与 [vmbackupmanager](https://docs.victoriametrics.com/vmbackupmanager/) 已成为功能完备的解决方案。这些备份组件对保障数据的安全性与完整性至关重要，我们在最近几个版本中做了大量改进，让它们更可靠、更易用。（全文分 3 个小节展开。）

---

最近几个版本的一些关键更新包括：

- 在 [1.82.0](https://docs.victoriametrics.com/victoriametrics/changelog/#v1820) 中加入对 Azure Blob Storage 的支持
- 在 [1.83.0](https://docs.victoriametrics.com/victoriametrics/changelog/#v1830) 中引入针对 [Kubernetes](https://docs.victoriametrics.com/vmbackupmanager/#how-to-restore-in-kubernetes) 与 [CLI 模式](https://docs.victoriametrics.com/vmbackupmanager/#cli) 的自动化增强
- 在 [1.85.3](https://docs.victoriametrics.com/victoriametrics/changelog/#v1853) 中改进可观测性并发布官方[指标仪表盘](https://github.com/VictoriaMetrics/VictoriaMetrics/blob/master/dashboards/backupmanager.json)

我们希望这些更新能帮助你充分利用这些强大的备份方案，保证数据安全无忧。

> 💡 **译注**：vmbackup 与 vmbackupmanager 的分工容易混淆。vmbackup 是「一次性」工具：把某个时刻的数据快照（实际上是增量上传，由它自己维护 `parts.json` 记录）传到对象存储后即退出；vmbackupmanager 则是常驻服务，按 `-retentionPeriod`、`-dst` 等规则周期性地调起 vmbackup，管理 daily/weekly/monthly 多级备份的保留策略，并提供 API 与 CLI 来查询、恢复备份。下文提到的「smart upload strategy」（先上传变化的分片，再用 server-side copy 拼出完整备份）正是它省带宽的关键。

## 对 Azure Blob Storage 的支持

支持 Azure Blob Storage 是补齐三大主流云厂商的最后一块拼图。Azure 存储后端对 vmbackup 与 vmbackupmanager 都可用。

要使用新支持的存储后端，请以 `azblob://<container>/<path/to/backup>` 的形式提供备份位置的凭据与 URL。Azure Blob 的凭据必须通过环境变量提供。你可以使用 `AZURE_STORAGE_ACCOUNT_NAME` 与 `AZURE_STORAGE_ACCOUNT_KEY`，或者 `AZURE_STORAGE_ACCOUNT_CONNECTION_STRING`。

vmbackupmanager 简化并理顺了定期创建备份的流程。它作为独立服务与[单机版](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/)或[集群](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/)中的 vmstorage 节点一同运行，通过命令行 flag 定义要创建哪些类型的备份、要应用哪些保留策略。

vmbackupmanager 还采用了一种聪明的上传策略，在创建多个备份时节省带宽：先把发生变化的分片上传到最新的备份中，然后用服务端复制（server-side copy）从已上传的分片拼出一个完整备份。

下图示意 smart upload strategy 的过程：

```
   ① 本地数据（vmstorage / single-node）
      ┌────────────────────────────────────────────┐
      │ part A │ part B │ part C │ part D │part E  │
      └────────────────────────────────────────────┘
                          │
                          │ 只有 C、E 发生了变化
                          ▼
   ② 只上传变化的分片到「最新备份」
      object storage: backup-2023-01-09
      ┌────────────────────────────────────────────┐
      │ part A │ part B │ part C'│ part D │part E' │  ← 仅 C'、E' 走网络
      └────────────────────────────────────────────┘
                          │
                          │ server-side copy（云端内部拷贝，
                          │ 不经过本机带宽）
                          ▼
   ③ 由已上传分片拼出完整备份
      object storage: backup-2023-01-10
      ┌────────────────────────────────────────────┐
      │ part A │ part B │ part C'│ part D │part E' │
      └────────────────────────────────────────────┘
```

## 改进 vmbackupmanager 的 Kubernetes 自动化

此前，vmbackupmanager 只负责创建备份。要从备份恢复，必须使用 [vmrestore](https://docs.victoriametrics.com/victoriametrics/vmrestore/) 及其自己的配置 flag（尽管它们很相似）。从 [1.83.0](https://docs.victoriametrics.com/victoriametrics/changelog/#v1830) 起，可以用 vmbackupmanager 覆盖完整的备份生命周期。

在该特性加入之前，要在 k8s 中恢复备份数据需要执行一个相当复杂且容易出错的过程，其中包括：

- 缩容现有的存储节点
- 把 PVC 挂载到运行 vmrestore 的 pod 上并执行恢复
- 把存储节点扩容回原状态

或者一个更简单的选项：

- 把 vmrestore 加为 init container（这一步会触发 pod 重启并恢复数据）
- 再移除该 init container（否则 pod 重启后 vmrestore 会再次恢复备份）

为改进这一过程，我们为 vmbackupmanager 增加了 CLI 模式，它可以：

- 查看当前存储节点上所有可用于恢复的备份
- 配置下次 pod 重启时应恢复哪个备份

现在，假设备份已经由 vmbackupmanager 创建，要执行恢复请按以下步骤操作：

- 为 vmstorage 或单机版 pod 添加一个 init container。
  - 对 [VM Operator](https://docs.victoriametrics.com/operator/)，你只需添加：

    ```
    vmBackup:
      restore:
        onStart:
          enabled: true
    ```
  - 对[官方 Helm chart](https://github.com/VictoriaMetrics/helm-charts) 用户：

    ```
    vmbackupmanager:
      restore:
        onStart:
          enabled: true
    ```
- Exec 进入该 pod
- 运行 `/vmbackupmanager backup list` 并挑出你要恢复的备份

  ```
  $ /vmbackupmanager backup list
  ["daily/2022-10-06","daily/2022-10-10","hourly/2022-10-04:13","hourly/2022-10-06:12","hourly/2022-10-06:13","hourly/2022-10-10:14","hourly/2022-10-10:16","monthly/2022-10","weekly/2022-40","weekly/2022-41"]
  ```
- 运行 `/vmbackupmanager restore create {backup_name}`

  ```
  $ /vmbackupmanager restore create daily/2022-10-10
  ```
- 重启 pod

现在整个流程看起来简单得多，也不那么容易出错。

通过使用 CLI，把备份恢复到另一个独立集群也变得很简单，更多内容见[我们的文档](https://docs.victoriametrics.com/victoriametrics/vmbackupmanager/#restore-cluster-into-another-cluster)。

但这还没完——vmbackupmanager 的 CLI 命令实际上是调用 vmbackupmanager API 来执行操作的。这意味着你可以使用 vmbackupmanager API 构建自定义工作流，以应对更专门化的场景。关于使用 API 的更多信息见[这里](https://docs.victoriametrics.com/victoriametrics/vmbackupmanager/#api-methods)。

## 改进可观测性

最后一步是为备份过程增加更好的可观测性。[1.85.3](https://docs.victoriametrics.com/victoriametrics/changelog/#v1853) 版本新增了指标，使人能获取更多关于 vmbackupmanager 状态的信息。有了这些新数据，我们得以构建 vmbackupmanager 的官方仪表盘。你可以在 [Grafana 网站](https://grafana.com/grafana/dashboards/17798-victoriametrics-backupmanager/)与 [Github](https://github.com/VictoriaMetrics/VictoriaMetrics/blob/master/dashboards/backupmanager.json) 上找到它。

[](https://victoriametrics.com/blog/latest-updates-for-backup-components-2023-q1/grafana-vmbackupmanager-dashboard.webp)vmbackupmanager 的 Grafana 仪表盘

请务必配置 vmbackupmanager 的[监控](https://docs.victoriametrics.com/victoriametrics/vmbackupmanager/#monitoring)，以便查看备份状态。

下图示意三种恢复方式的操作路径差异：

```
   恢复方式 A（1.83.0 之前，复杂）
   ┌──────────────────────────────────────────────────────┐
   │ 缩容 vmstorage → 挂 PVC 到 vmrestore pod → 恢复      │
   │ → 再扩容回原状态                                     │
   └──────────────────────────────────────────────────────┘
   ┌──────────────────────────────────────────────────────┐
   │ 或：加 vmrestore 为 init container → 重启 pod 恢复   │
   │ → 必须手动移除 init container，否则每次重启都重恢复  │
   └──────────────────────────────────────────────────────┘
   恢复方式 B（1.83.0 之后，简单）
   ┌──────────────────────────────────────────────────────┐
   │ ① init container（onStart.enabled=true）             │
   │ ② exec 进 pod                                        │
   │ ③ /vmbackupmanager backup list                       │
   │ ④ /vmbackupmanager restore create daily/2022-10-10   │
   │ ⑤ 重启 pod → 自动恢复                                 │
   └──────────────────────────────────────────────────────┘
```

---

## 总结

**关键结论**

- 在 1.82.0 中加入对 Azure Blob Storage 的支持
- 在 1.83.0 中引入针对 Kubernetes 与 CLI 模式 的自动化增强
- 在 1.85.3 中改进可观测性并发布官方指标仪表盘

**行文脉络**

- 对 Azure Blob Storage 的支持
- 改进 vmbackupmanager 的 Kubernetes 自动化
- 改进可观测性

*（本段由正文结构与核心要点自动整理。）*
