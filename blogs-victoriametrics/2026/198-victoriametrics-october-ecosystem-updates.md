# VictoriaMetrics 2026 年 10 月生态更新

> 原文标题：VictoriaMetrics October 2026 Ecosystem Updates
> 原文链接：https://victoriametrics.com/blog/victoriametrics-october-ecosystem-updates/
> 发布日期：2026-11-10

---


## 核心要点

- 这个版本还带来 18 个 bug 修复和 3 个安全修复
- 处理更多数据、调查更多结果。 在测试负载中，推理吞吐量最多提升了 25%，具体取决于模型和配置。anomaly-score 仪表盘增加了改进的统计、一致的过滤器和预测分歧趋势
- 它还修复了 v1.154.0 引入的四个严重 bug 中的三个（见 v1.154.0 更新说明）
- 它修复了 v1.31.0 中可能阻塞首次训练、导致无法产出 anomaly score 的问题
- Anomaly Detection v1.31.1 和 v1.31.0

## 导读

十月是「夜里出没的东西」的月份，所以我们花了一整月确保那些东西真的能被你听到。VictoriaMetrics Cloud 现在支持为 VictoriaLogs 和 VictoriaTraces 部署配置告警规则，而不只是 metrics。（全文分 8 个小节展开。）

---

其他方面，vmauth SSO 已脱离 beta，可以上生产了。vmanomaly 学会了识别那个「和别人不一样」的副本。我们还对 VictoriaMetrics 和 vmestimator 做了一些安全方面的整理。没有恶作剧，基本上都是糖果。

本轮发布汇总包括：

- [VictoriaMetrics Cloud](#cloud)
- VictoriaMetrics [v1.155.0](#vm11550) 和 [v1.154.0](#vm11540)
- Anomaly Detection [v1.31.1](#vmanomaly1311) 和 [v1.31.0](#vmanomaly1310)
- vmestimator [v0.1.18](#vmestimator0118) 和 [v0.1.17](#vmestimator0117)

## VictoriaMetrics Cloud 更新

**重点**

- **Logs 和 traces 的告警**：你现在可以在 VictoriaLogs 和 VictoriaTraces 部署上配置告警规则，而不只是在 metrics 上。关联一个 metrics 部署是可选的。如果关联了，它用于存储记录规则的结果；如果不关联，告警规则本身照样工作。
- [单节点部署的 stream aggregation](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/stream-aggregation/)：单节点部署现在支持 stream aggregation，位于 Advanced settings 下的新标签页中。你可以在数据写入的同时做聚合，从而降低存储和查询成本。
- **告警状态一眼可见**：Alertmanager 和 Alerting rules 页面现在显示一个合并后的告警健康状态。它使用与部署状态相同的徽章，所以你能快速看出告警是否健康。
- **翻新的规则预设**：现成的告警规则集有了新的 integrations 页面。你也可以直接在 Alerting rules 设置页浏览它们，添加一个预设少点几下。
- **VictoriaTraces agent 集成（vtagent）**：新的 [vtagent Helm chart 集成](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/vtagent/)加入了已有的 vmagent 和 vlagent 指南。往 Cloud 发 traces 现在和发 metrics、logs 是同样的方式。

**改进**

- **集成上手更快**：如果你还没有部署、API key 或访问 token，可以直接从集成下拉框里创建。
- **集群更新更快**：不涉及存储节点的变更现在走更快的更新路径。
- **单节点更多可调项**：[`maxConcurrentInserts` flag](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#list-of-command-line-flags)现在可配置。
- **实时 tail 更可靠**：日志实时 tail 在长会话期间保持连接存活。

**修复**

- 在 GB 和 TB 之间切换时，存储推荐值现在是正确的。
- 从 integrations 向单节点部署添加规则集不再失败。
- 公开的 integration 页面已修复。
- 为 logs 和 traces 部署创建记录规则的问题已修复。

下图示意本月 Cloud 告警能力的形态变化——metrics 不再是唯一能触发告警的信号：

```
         改动前                              改动后
  ┌───────────────────┐            ┌───────────────────────────┐
  │ VictoriaMetrics   │            │ VictoriaMetrics           │
  │  └─ vmalert ✓告警  │            │  └─ vmalert ✓              │
  └───────────────────┘            ├───────────────────────────┤
  ┌───────────────────┐            │ VictoriaLogs              │
  │ VictoriaLogs      │            │  └─ vmalert ✓告警          │
  │  └─ ✗ 无法告警     │            ├───────────────────────────┤
  └───────────────────┘            │ VictoriaTraces            │
  ┌───────────────────┐            │  └─ vmalert ✓告警          │
  │ VictoriaTraces    │            └───────────────────────────┘
  │  └─ ✗ 无法告警     │                        │
  └───────────────────┘                        │ 可选关联
                                    ┌──────────▼──────────┐
                                    │ VictoriaMetrics     │
                                    │ (存记录规则结果/状态) │
                                    └─────────────────────┘
```

> 💡 **译注**：为什么「关联 metrics 部署」是可选的？因为纯告警规则只需要 `vmalert` 在内存里维护 `pending`/`firing` 状态并推送通知，不需要持久化。而记录规则会把计算结果写回成一个 time series 供后续查询，必须有个支持 MetricsQL 的存储接收它。

## VictoriaMetrics 1.155.0 发布：安全修复与更安全的默认行为

这个版本包含针对近期发现的漏洞的安全修复，包括 [eMudhra 私钥泄露事件](https://bugzilla.mozilla.org/show_bug.cgi?id=2083449)。它还修复了 v1.154.0 引入的四个严重 bug 中的三个（见 [v1.154.0 更新说明](https://docs.victoriametrics.com/victoriametrics/changelog/#v11540)）。剩下的那个只影响设置了 [`-search.skipSlowReplicas` flag](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#list-of-command-line-flags-for-vmselect) 的用户（详情见 [#11771](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/11771)）。

- **潜在破坏性变更**：在 [VictoriaMetrics 集群](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/)里，不带 `start` 和 `end` 查询参数的 `/admin/tenants` 请求现在只返回当天的 tenant，而不是搜索整个 retention 周期。要取回所有 tenant，请设置 `start` 和 `end`，让时间范围完整覆盖 `-retentionPeriod`。[vmctl](https://docs.victoriametrics.com/victoriametrics/vmctl/victoriametrics/) 在迁移数据时会在底层调用 `/admin/tenants`，所以务必用 `*-filter-time-start` 和 `*-filter-time-end` 两个参数运行它。详见更新后的 [URL 格式](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#url-format)。
- v1.152.0 仍然是最稳定的版本。

[阅读 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11550)

## VictoriaMetrics 1.154.0 发布：vmauth 的 SSO 可上生产

- **vmauth 单点登录（SSO）可上生产**：[Single Sign-On](https://docs.victoriametrics.com/victoriametrics/vmauth/#single-sign-on-sso) 现在功能完整，可以推荐在生产使用。
- **客户端断连时取消查询**：vmselect 和单节点 VictoriaMetrics 现在会在客户端断连以及优雅关闭期间取消查询请求。CPU 和内存不再浪费在计算没人会读的结果上。
- **修复 v1.153.0 引入的纯 Go zstd panic**：vmsingle 和 vmstorage 在 `darwin`、`windows`、`freebsd`、`openbsd`、`linux/arm`、`linux/ppc64le`、`linux/386`、`linux/s390x` 和 `-pure` 构建上不再以 `cannot decompress zstd data...` panic 崩溃。`linux/amd64` 和 `linux/arm64` 构建不受影响。详见 [v1.153.0 更新说明](https://docs.victoriametrics.com/victoriametrics/changelog/#v11530)。
- 这个版本还带来 18 个 bug 修复和 3 个安全修复。

## vmanomaly 1.31.1 发布：Peer-group 模型不再卡在首次训练

使用 [periodic scheduler](https://docs.victoriametrics.com/anomaly-detection/components/scheduler/#periodic-scheduler) 做 peer-group 检测时请使用 v1.31.1 或更新版本。它修复了 v1.31.0 中可能阻塞首次训练、导致无法产出 anomaly score 的问题。

[阅读 changelog](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1311)

## vmanomaly 1.31.0 发布：找出异常副本，并用你自己的样例调优检测

十月加入了 peer-group 检测和一个专门用于调查的 UI。新的[模型选择指南](https://docs.victoriametrics.com/anomaly-detection/guides/model-selection/)帮你在这套方法、已有的单变量和多变量模型之间做选择，并附带六份可直接运行的配方。

**检测 metrics 中异常行为的三种方式**

Peer-group —— 十月新增
Univariate
Multivariate

[](https://docs.victoriametrics.com/anomaly-detection/guides/model-selection/peer-group-comparison.webp)

**某个副本的行为和可比的同伴不一样吗？**
一个副本的 CPU 稳定在 84% 附近，而七个可比的同伴在 50% 附近。它自己的信号很平稳，但它从群体里凸显出来了。

[](https://docs.victoriametrics.com/anomaly-detection/guides/model-selection/univariate-comparison.webp)

**这个 metric 相比它自己的历史出现了意料之外的变化吗？**
CPU 使用率升到了从该实例更早的观测中学到的范围之上。

[](https://docs.victoriametrics.com/anomaly-detection/guides/model-selection/multivariate-comparison.webp)

**相关的信号在一起表现得异常吗？**
CPU 保持低位而 RAM 保持高位。每个值单独看都很熟悉，但它们的组合不寻常。

点击图片可查看大图。

下图示意这三类模型各自「看什么」，它们的差别在于比较对象不同：

```
  Peer-group  →  横向比较：本副本 vs 同类同伴
     ┌───┐ ┌───┐ ┌───┐ ┌───┐ ┌───┐ ┌───┐ ┌───┐ ┌───┐
     │50%│ │50%│ │50%│ │84%│ │50%│ │50%│ │50%│ │50%│
     └───┘ └───┘ └───┘ └─▲─┘ └───┘ └───┘ └───┘ └───┘
                          └── 它离群了（自身很平稳）

  Univariate  →  纵向比较：本 series 的今天 vs 它自己的历史
     历史区间 ░░░░░░░░░░░░░░░░░░░░
     当前值                       ▓▓▓  ← 超出学到的范围

  Multivariate →  组合比较：多个指标之间的关系是否偏离
     CPU ▁▁▁▁▁▁▁▁▁▁  （低位，正常）
     RAM ████████████（高位，正常）
     单独正常 + 单独正常 ≠ 组合正常  ← 这才是异常
```

- **找出那个不寻常的副本。** 新的 [peer-group 模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#peer-outlier)在同伴加入或离开时分别对每个成员打分。[调查视图](https://docs.victoriametrics.com/anomaly-detection/ui/#peer-group-investigation)会高亮受影响的同伴及其行为。
- **用你自己的样例调优检测。** 实验性的 [Tune 工作流](https://docs.victoriametrics.com/anomaly-detection/ui/#tune-a-model)让你标注已知的异常，或指定期望的异常率，然后审阅并在单变量、多变量和 peer-group 模型上应用建议的设置。
- **部署前估算资源。** 实验性的[容量测算工具](https://docs.victoriametrics.com/anomaly-detection/components/server/#deployment-sizing)可以估算 CPU、内存、磁盘和输出需求——或者在给定的资源预算内能装下多少推理工作。也可以通过 [vmanomaly MCP server v0.5.0](https://github.com/VictoriaMetrics/mcp-vmanomaly/releases/tag/v0.5.0) 使用。请用你的实际负载验证估算值并留出额外余量，peer-group 模型尤其如此。
- **处理更多数据、调查更多结果。** 在测试负载中，推理吞吐量最多提升了 25%，具体取决于模型和配置。[anomaly-score 仪表盘](https://docs.victoriametrics.com/anomaly-detection/presets/#grafana-dashboard)增加了改进的统计、一致的过滤器和预测分歧趋势。

在做有状态升级或回滚之前，请先查看[兼容性矩阵](https://docs.victoriametrics.com/anomaly-detection/migration/#compatibility-matrix)并运行 [`--dryRun`](https://docs.victoriametrics.com/anomaly-detection/migration/#dry-run)，以预览持久化状态的迁移。

[阅读 vmanomaly changelog](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1310) 和 [UI v1.10.0 changelog](https://docs.victoriametrics.com/anomaly-detection/ui/#v1100)

## vmestimator 0.1.18 发布：Go 和 Alpine 安全更新

如果你是从 v0.1.16 或更早版本升级，请先看 [v0.1.17 更新说明](https://github.com/VictoriaMetrics/vmestimator/releases/tag/v0.1.17)。当 `-config` 文件包含重复的 stream 时，vmestimator 现在会拒绝启动。`churn_interval` stream 选项已被 `calculate_churn: true` 取代，仍使用 `churn_interval` 的配置会加载失败。

- **安全修复**：这个版本只包含安全更新，没有新功能或 bug 修复。我们建议升级以获取最新的上游修复。
- **Go builder 升级到 Go 1.27.3**：[vmestimator](https://docs.victoriametrics.com/victoriametrics/vmestimator/) 现在用 Go 1.27.3 而不是 Go 1.27.2 构建，从而带上 [Go 1.27.3 中修复的问题](https://github.com/golang/go/issues?q=milestone%3AGo1.27.3%20label%3ACherryPickApproved)。
- **基础 Docker 镜像升级到 Alpine 3.24.3**：基础 Docker 镜像从 Alpine 3.24.2 升到 3.24.3，包含最新的安全补丁。详见 [Alpine 3.24.3 发布说明](https://alpinelinux.org/posts/Alpine-3.21.9-3.22.7-3.23.7-3.24.3-released.html)。

[阅读 changelog](https://github.com/VictoriaMetrics/vmestimator/blob/main/docs/vmestimator/CHANGELOG.md#v0118)

## vmestimator 0.1.17 发布：不重启即可热加载配置

**更新说明**：`churn_interval` stream 配置项被 `calculate_churn: true` 取代。Churn 现在始终按 stream 的 `interval` 计算，`churn_interval` label 也从 `cardinality_churn_ratio` metrics 中移除了。请相应更新你的 stream 配置、仪表盘和告警。

- **支持配置热加载**：vmestimator 现在可以不重启就重新加载 `-config` 文件，所以你可以在不中断 cardinality 估算的情况下修改 stream。重新加载由 `SIGHUP` 信号、对 `/-/reload` endpoint 的请求（由 `-reloadAuthKey` 保护）触发，或者按 `-configCheckInterval` 自动触发。详见[配置重载文档](https://docs.victoriametrics.com/victoriametrics/vmestimator/#config-reload)。
- **支持按 stream 设置最小 cardinality**：新的 `min_cardinality` stream 配置字段可以覆盖全局的 `-cardinalityMetrics.minCardinality` flag。这让你能更精细地控制每个 stream 上报哪些 series。字段未设置或为 `0` 时，使用全局 flag 的值。配置细节见 [vmestimator 文档](https://docs.victoriametrics.com/victoriametrics/vmestimator/)。
- **拒绝重复的 stream 定义**：vmestimator 现在会在启动时校验配置，当两个 stream 实际相同时拒绝启动。这防止了重复工作和相互冲突的 metrics。
- **简化 churn 计算**：`calculate_churn: true` 选项取代了 `churn_interval`。Churn 始终按 stream 自身的 `interval` 度量，这让配置更简单、结果更一致。

[阅读 changelog](https://github.com/VictoriaMetrics/vmestimator/blob/main/docs/vmestimator/CHANGELOG.md#v0117)

## 下月见

我们不能保证你有一个安静的值班夜。我们能保证的是：如果哪里出了问题，你会更早发现，也会更快找到原因。拿点糖果，享受这个诡异季节。下个月我们会带着更多内容回来。

- [cloud](https://victoriametrics.com/blog/tags/cloud/)
- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [vmestimator](https://victoriametrics.com/blog/tags/vmestimator/)
- [vmanomaly](https://victoriametrics.com/blog/tags/vmanomaly/)
- [new features](https://victoriametrics.com/blog/tags/new-features/)

---

## 总结

**关键结论**

- 这个版本还带来 18 个 bug 修复和 3 个安全修复
- 处理更多数据、调查更多结果。 在测试负载中，推理吞吐量最多提升了 25%，具体取决于模型和配置。anomaly-score 仪表盘增加了改进的统计、一致的过滤器和预测分歧趋势
- 它还修复了 v1.154.0 引入的四个严重 bug 中的三个（见 v1.154.0 更新说明）

**行文脉络**

- VictoriaMetrics Cloud 更新
- VictoriaMetrics 1.155.0 发布：安全修复与更安全的默认行为
- VictoriaMetrics 1.154.0 发布：vmauth 的 SSO 可上生产
- vmanomaly 1.31.1 发布：Peer-group 模型不再卡在首次训练
- vmanomaly 1.31.0 发布：找出异常副本，并用你自己的样例调优检测
- vmestimator 0.1.18 发布：Go 和 Alpine 安全更新
- vmestimator 0.1.17 发布：不重启即可热加载配置
- 下月见

*（本段由正文结构与核心要点自动整理。）*
