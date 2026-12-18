# VictoriaMetrics 长期支持（LTS）：2025 下半年更新

> 原文标题：VictoriaMetrics Long-Term Support (LTS): H2 2025 Update
> 原文链接：https://victoriametrics.com/blog/victoriametrics-long-term-support-h2-2025-update/
> 发布日期：2025-09-26

---


## 核心要点

- 每一条 LTS 线在首次发布后的 12 个月内持续获得 bug 修复与安全修复
- 新的 LTS 线每 6 个月发布一次，也就是说任一时刻都有最近的两条 LTS 线处于支持状态
- 该版本将在 12 个月内持续获得 bug 修复与安全补丁，为生产环境提供最大程度的稳定性保障
- 这为 VictoriaMetrics Enterprise 用户留出了最多 6 个月的时间来迁移到新的 LTS 线
- S v1.122.1，它开启了一条全新的长期支持发布线

## 导读

每一条 LTS 线在首次发布后的 12 个月内持续获得 bug 修复与安全修复；新的 LTS 线每 6 个月发布一次，也就是说任一时刻都有最近的两条 LTS 线处于支持状态；该版本将在 12 个月内持续获得 bug 修复与安全补丁，为生产环境提供最大程度的稳定性保障。全文分 6 个小节展开。

---

VictoriaMetrics LTS 发布时间线

时间已进入下半年，我们想借此机会，说明一下长期支持（Long-Term Support，LTS）版本最近有哪些变化。

LTS 版本面向 VictoriaMetrics 的 Enterprise 版本发布，专为有 SLA 约束的生产负载设计，为 VictoriaMetrics 客户提供长期支持的发布线。

每一条 LTS 线在首次发布后的 12 个月内持续获得 bug 修复与安全修复。新的 LTS 线每 6 个月发布一次，也就是说任一时刻都有最近的两条 LTS 线处于支持状态。这为 [VictoriaMetrics Enterprise](https://docs.victoriametrics.com/victoriametrics/enterprise/) 用户留出了最多 6 个月的时间来迁移到新的 LTS 线。

下图示意多条 LTS 线的支持窗口如何重叠：

```
  时间轴 ────────────────────────────────────────────────────────▶
             2025-06     2025-09     2026-02     2026-09
                │           │           │           │
  v1.102  ──────┼───── ✕ EOL           │           │
                │           │           │           │
  v1.111  ──────┼───────────┼───────────┤ ✕         │
                │           │           │           │
  v1.122.1 ─────┼───────────┼───────────┼───────────┼────▶ 12 个月
                │           │           │           │
                └─ 新 LTS 线每 6 个月一条，任一时刻支持最近的两条
```

> 💡 **译注**：LTS（Long-Term Support）与「稳定版」不是一回事。VictoriaMetrics 每个小版本都会发布，但只有被挑出来作为 LTS 线的那一版，才会在 12 个月内持续回补 bug 修复与安全补丁；非 LTS 的中间版本只修最新的那条线。因此生产环境应尽量落到 LTS 版本上，避免长期停留在无人维护的旧版本。

## 用户须知

虽然最新的 LTS 版本是 Enterprise 授权特性，但 VictoriaMetrics Enterprise 是构建在开源版本之上的，也就是说 1.122.0 属于开源版本，所有人都可以升级到它。

LTS 版本中包含的所有 bug 修复与安全修复，都能在[最新的开源版本](https://github.com/VictoriaMetrics/VictoriaMetrics/releases/latest)中获得。请定期把 VictoriaMetrics 各产品升级到[当前最新的开源版本](https://docs.victoriametrics.com/victoriametrics/changelog/)。

## 介绍我们最新的 LTS 版本

我们最近发布了 **VictoriaMetrics LTS** [**v1.122.1**](https://docs.victoriametrics.com/victoriametrics/changelog/#v11221)，它开启了一条全新的**长期支持**发布线。该版本将在 **12 个月内持续获得 bug 修复与安全补丁**，为生产环境提供最大程度的稳定性保障。

上一条 LTS 版本 [v1.111](https://docs.victoriametrics.com/victoriametrics/changelog/#v11110) 仍将继续获得 bug 修复，直至 2026 年 2 月。

### 请注意：

**v1.102 LTS** 线已经到达生命周期终点（end-of-life），**不再提供支持**。我们强烈建议升级到 **v1.122.1**，以便继续获得关键更新。

### 关于 LTS 版本的更多信息：

<https://docs.victoriametrics.com/victoriametrics/lts-releases/>

## 版本 1.111–1.122 的更新说明

### VictoriaMetrics 单机版与 VictoriaMetrics 集群中的 vmstorage

`-snapshotsMaxAge` 标志的默认值已改为 `3d`。这会自动删除超过 3 天的快照。如果你希望保留旧行为（永不自动删除快照），请设置 `-snapshotsMaxAge=0`。
[详见 GitHub issue #9344](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/9344)

[v1.122.0 完整 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11220)

### vmagent

`-retryMaxTime` 标志已废弃，请改用 `-retryMaxInterval` 标志。
[详见 GitHub issue #9169](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/9169)

[v1.121.0 完整 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11210)

### Docker 镜像的 stable 标签不再更新

要继续获得更新，你需要为 Docker 镜像使用具体的版本标签。
[详见 GitHub issue #7336](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/7336)

[v1.117.1 完整 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11171)

### TSDB status API 的 RPC 集群协议版本已更新

在 **vmstorage** 与 **vmselect** 都升级到同一版本之前，对 `/api/v1/status/tsdb` 的调用可能会暂时失败。

[v1.116.0 完整 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11160)

### vmagent 的数据分发方式有变

当启用 `-remoteWrite.shardByURL` 时，[vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 的 remote write 数据分发算法由 round-robin（轮询）改为一致性哈希（consistent hashing）。这意味着启用了 `-remoteWrite.shardByURL` 的 **vmagent** 在升级后会重新分片 series，可能导致远端目标出现短时更高的 churn 率与内存占用。
[详见 GitHub issue #8546](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/8546)

[v1.116.0 完整 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11160)

下图示意这一变化对数据落点的影响：

```
  升级前：按轮询把 series 依次发给各远端（每次重启落点会漂移）

    vmagent ──┬──▶ remote-1
              ├──▶ remote-2
              └──▶ remote-3

  升级后：启用 -remoteWrite.shardByURL 时按一致性哈希分片

    series ──hash(label set)──▶ 始终落到同一个 remote 目标
                                （升级瞬间会整体重新分片，
                                 远端 churn 与内存短时升高）
```

### 指标 `vm_mmaped_files` 已重命名

指标 **`vm_mmaped_files`** 已重命名为 **`vm_mmapped_files`**，修正了 mmapped 一词的拼写错误。

[v1.114.0 完整 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11140)

### VictoriaMetrics 单机版与 vmagent 的 IPv6 地址修复

[**VictoriaMetrics 单机版**](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/)与 [**vmagent**](https://docs.victoriametrics.com/victoriametrics/vmagent/)包含一项修复：对通过 [Kubernetes 服务发现](https://docs.victoriametrics.com/victoriametrics/sd_configs/#kubernetes_sd_configs)、且 `role: pods` 但未定义暴露端口的容器，强制对 IPv6 地址做转义。这意味着这些容器的地址将始终被方括号包裹。这可能会影响某些依赖旧行为的 relabeling 规则。

[v1.113.0 完整 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11130)

### vmalert 不再允许使用 time-buckets stats pipe

当以 [VictoriaLogs](https://docs.victoriametrics.com/victorialogs/) 作为数据源时，[**vmalert**](https://docs.victoriametrics.com/victoriametrics/vmalert/) 在告警规则或记录规则中不再允许使用 [time-buckets stats pipe](https://docs.victoriametrics.com/victorialogs/logsql/#stats-by-time-buckets)。与 [stats 查询 API](https://docs.victoriametrics.com/victorialogs/querying/#querying-log-stats)配合使用的时间桶可能给用户带来非预期结果，并引发基数（cardinality）问题。

[v1.113.0 完整 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11130)

### vmalert 不再允许同时指定 eval_offset 与 eval_delay 选项

[vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/) 不允许在同一个 [group](https://docs.victoriametrics.com/victoriametrics/vmalert/#groups) 中同时指定 `eval_offset` 与 `eval_delay` 选项。`eval_offset` 选项保证 group 在 [0…interval] 范围内的精确偏移处求值；但如果同时使用 `eval_delay`，不额外调整求值时间就无法保证这一行为，反而会造成更多困惑。

### 单机版 VictoriaMetrics 与 vmstorage 不再暴露 vm_index_search_duration_seconds 直方图指标

该指标记录在索引中执行搜索操作所花的时间，它从 [v1.56.0](https://github.com/VictoriaMetrics/VictoriaMetrics/releases/tag/v1.56.0) 引入。然而，这个指标既未被用于[仪表盘](https://grafana.com/orgs/victoriametrics/dashboards)，也未被用于[告警规则](https://github.com/VictoriaMetrics/VictoriaMetrics/tree/master/deployment/docker/rules)。同时它具有高基数：索引搜索操作的延迟可能相差 3 个数量级。因此，我们将其作为无用指标移除。

[v1.111.0 完整 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11110)

## VictoriaMetrics Enterprise 的更新说明

### 所有 VictoriaMetrics Enterprise 组件

校验 VictoriaMetrics Enterprise 授权时，会跳过 `-eula` 命令行标志。此时必须使用 `-license` 或 `-licenseFile` 命令行标志来提供有效的 license key。
[配置示例见这些文档](https://docs.victoriametrics.com/victoriametrics/enterprise/)

[v1.122.0 完整 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11220)

## 完整 changelog：

<https://docs.victoriametrics.com/victoriametrics/changelog/>

## 请注意

安全补丁仅在 LTS 线（Enterprise）或[最新的开源版本](https://github.com/VictoriaMetrics/VictoriaMetrics/releases/latest)中得到保证。

如果你使用开源版本，建议定期将 VictoriaMetrics 各产品[升级](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#how-to-upgrade-victoriametrics)到[其当前最新的发布版本](https://docs.victoriametrics.com/victoriametrics/changelog/)。

如需进一步了解 VictoriaMetrics Enterprise 版本的 LTS 发布机制，[请联系我们](https://victoriametrics.com/contact-us/)。

如果你有任何疑问或需要帮助，欢迎在我们的[公共 Slack 频道](https://inviter.co/victoriametrics)联系团队。

---

## 总结

**关键结论**

- 每一条 LTS 线在首次发布后的 12 个月内持续获得 bug 修复与安全修复
- 新的 LTS 线每 6 个月发布一次，也就是说任一时刻都有最近的两条 LTS 线处于支持状态
- 该版本将在 12 个月内持续获得 bug 修复与安全补丁，为生产环境提供最大程度的稳定性保障

**行文脉络**

- 用户须知
- 介绍我们最新的 LTS 版本
- 版本 1.111–1.122 的更新说明
- VictoriaMetrics Enterprise 的更新说明
- 完整 changelog：
- 请注意

*（本段由正文结构与核心要点自动整理。）*
