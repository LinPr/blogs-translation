# Prometheus 2020 年度回顾

> 原文标题：Prometheus 2020 year in review
> 原文链接：https://grafana.com/blog/prometheus-2020-year-in-review/
> 发布日期：2020-12-23

---

## 核心要点

- 3 月发布的 Grafana Agent 是 Prometheus 的精简子集（复用上游代码），在等价 `remote_write` 配置下内存占用最多降低 40%。
- Prometheus v2.19.0 把 head（内存）block 中已写满的 chunk 从磁盘做内存映射，单这一个版本就把内存占用降低 20%–40%，同时加快重启。
- 收益与序列的 churn 率强相关：高 churn 序列降 10%–20%，低 churn 序列降 30%–40%；v2.20 则带来自 2.6 以来最长的 changelog 与 Docker Swarm、DigitalOcean 原生服务发现。
- backfill 有两条落地路径：`promtool backfill rules` 命令（补算 recording rules）与基于 CSV / OpenMetrics 的批量导入。
- 9 月发布的 Grafana Enterprise Metrics 基于 Cortex，把「Prometheus-as-a-Service」做成了面向大型企业的水平可扩展、多副本方案。
- 年底 Prometheus 团队决定接受 Grafana Agent 代码捐赠，作为高可靠 Prometheus agent 的基础。

## 导读

这篇是 Prometheus 生态的年度复盘，主线是「在不动兼容性的前提下省内存」。2020 年两次降内存的收益来源不同：Grafana Agent 是砍功能（去掉本地存储与查询，只留采集与 `remote_write`），v2.19 是换存取方式（head block 的完整 chunk 走 mmap，不再常驻匿名内存）。除此之外还讲了 backfill 为什么难、Cortex/GME 如何解决大规模查询性能、以及年底 agent 代码捐给 Prometheus 这件事的意义。读完你会知道这几个数字分别是在什么前提下测出来的，以及什么时候该用 agent 而不是完整 Prometheus。

---

2020 年，[Prometheus](https://grafana.com/oss/prometheus/?pg=prometheus-2020-year-in-review&plcmt=in-text) 的世界相当忙碌。亮点包括一个新的 agent；一批出色新特性的加入；降低内存占用、加快重启时间的新办法；以及对许多旧决策与既有共识的重新审视。

## 新的一年，新的可观测性数据采集器

先从 3 月推出的一样东西说起：[Grafana Agent](https://github.com/grafana/agent) 发布，它是 Prometheus（以及更多东西）的轻量子集，为 [Grafana Cloud](https://grafana.com/products/cloud/?pg=prometheus-2020-year-in-review&plcmt=in-text) 做了优化。它使用 Prometheus 上游代码，从而保证数据完整性、staleness 处理，以及 Prometheus 生态所依赖的其他性质。它让「在哪采集、如何采集、如何传输数据」变得更灵活，已经成为把数据送进存储后端的最受欢迎方式之一。通过 `remote_write`，它可以把数据推给兼容的存储端点，比如直接存进 Cortex。它还内嵌了大量 exporter。Prometheus 那种「许多小而独立的集成与 exporter」的运营模式现在是、将来也仍是从云原生部署中输出数据最灵活的方式，但确实存在一些合理的设计权衡，使得用一个单二进制囊括多个 exporter 更合适——尤其是组织结构、网络安全与合规要求，往往让「一个多用途 agent」更可取，而 Grafana Agent 正好覆盖这一点。此外，它还内嵌了 Promtail 与 OpenTelemetry 追踪，用于云原生日志与链路。

它到底有多好？由于只保留了与 Cortex 交互所需的那部分代码，第一个版本的测试显示：相比等价的 Prometheus `remote-write` 配置，[内存占用最多降低 40%](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote_write-focused-prometheus-agent-that-can-save-40-on-memory-usage/?pg=prometheus-2020-year-in-review&plcmt=in-text)。

你可以在任何支持 Prometheus `remote_write` API 的平台上使用 [Grafana Agent](https://github.com/grafana/agent)。我还知道有几位用户更喜欢用 Grafana Agent 把数据发给 Prometheus 家族之外的后端。

下图对比两种采集部署方式——完整 Prometheus 与 Grafana Agent：

![同样的抓取目标，两条路径：完整 Prometheus 自带 TSDB 与查询层，Grafana Agent 只保留 SD/抓取 + remote_write，把存储和查询交给下游。](/images/posts/grafana/565-prometheus-2020-year-in-review/01-agent-vs-prometheus.svg)

> 💡 **译注**：那 40% 不是「优化」出来的，而是「删掉」出来的。完整 Prometheus 进程里常驻的是 TSDB 的 head block、索引、以及为查询服务的各种缓存；Grafana Agent 不做本地存储也不做查询，只保留服务发现、抓取、WAL 和 `remote_write`，内存曲线因此基本只跟活跃序列数有关。这也解释了它为什么不能替代完整 Prometheus：一旦你需要 `up` 之外的本地查询、需要 recording rules 在本地算、或者需要保留历史数据，agent 就不够了——它是「采集侧」的组件，不是「存储侧」的。另一处容易被忽略的取舍是内嵌多个 exporter：它把部署单元从 N 个 exporter 收缩成 1 个，但代价是升级其中一个 exporter 就得多发布一次 agent。

## 更多改进

6 月，[我们发布了 Prometheus v2.19.0](https://grafana.com/blog/2020/06/10/new-in-prometheus-v2.19.0-memory-mapping-of-full-chunks-of-the-head-block-reduces-memory-usage-by-as-much-as-40/?pg=prometheus-2020-year-in-review&plcmt=in-text)。亮点是新特性：[把 head（内存）block 中写满的 chunk 从磁盘做内存映射](https://github.com/prometheus/prometheus/pull/6679/)，它既降低内存占用，也让重启更快。仅这个版本我们就看到内存占用下降 20% 到 40%。

原文给了两张图展示实际效果，两组数据分别是：

- 高 churn 序列下降低 10–20%
- 低 churn 序列下降低 30–40%

Prometheus 本来就很高效——尤其是在数据完整性相关特性上——但它仍有优化空间。原文引用的另一个例子里，[Prometheus 2.19 把内存占用降低了 50%](https://grafana.com/blog/2020/07/23/the-future-of-prometheus-and-its-ecosystem/?pg=prometheus-2020-year-in-review&plcmt=in-text)。

Prometheus v2.20 拥有自 2.6 以来最长的 changelog（！），其中包含我们对 Docker Swarm 和 DigitalOcean 的原生服务发现。

> 💡 **译注**：v2.19 的做法是把「热数据」和「温数据」分开：head block 里最新写入的 chunk 仍在内存中，而已经写满、不会再变的 chunk 直接由 mmap 指向磁盘文件，内核按需换页。于是这部分内存从进程的匿名内存（无法回收，只能被 OOM killer 盯上）变成了 page cache（内存紧张时可回收，重启时也不用重新构建）。为什么收益随 churn 变化：高 churn 意味着序列频繁出现和消失，head 里的序列活跃集小、写满的 chunk 占比低，能省的自然少；低 churn 的稳定序列写满的 chunk 多，收益就逼近上限。这也提示调优方向——如果你的 Prometheus 内存吃紧且 churn 很高，指望 mmap 救不了你，得先治理标签基数。

## 高效的峰会

差不多同一时间，我们开始重新审视一些长期持有的设计决策。随着用户找到越来越多使用 Prometheus 的方式和领域，他们的需求也在变化，我们希望满足这些需求。为此，我们提高了开发峰会（dev summit）的频次。过去六个月我们开了五场开发峰会，处理了不少大议题，详见这些会议记录：

[Dev Summit 1](https://docs.google.com/document/d/1yuaPKLDvhJNXMF1ubsOOm5kE2_6dvCxHowBQIDs0KdU/edit)

[Dev Summit 2](https://docs.google.com/document/d/1vhXKpCNY0k2cbm0g10uM2msXoMoH8CTwrg_dyqsFUKo/edit)

[Dev Summit 3](https://docs.google.com/document/d/18Jbl5LC_FPLqCqU12qY8XpjVMJLCtGt-ykbyAhYXcIc/edit)

[Dev Summit 4](https://docs.google.com/document/d/1_60pplXWF1R-utJtswJYFf8F9HBAJdDS5x4Lv9CgAJ8/edit)

[Dev Summit 5](https://docs.google.com/document/d/1iO1QHRyABaIpc6xXB1oqu91jYL1QQibEpvQqXfQF-WA/edit)

## backfill 走向前台

这一整年我们都在[改进 backfill 方法，把更早的数据补进 Prometheus](https://grafana.com/blog/2020/09/02/how-were-improving-backfill-methods-to-get-older-data-into-prometheus/?pg=prometheus-2020-year-in-review&plcmt=in-text)——这也是 [Goutham Veeramachaneni](https://grafana.com/author/goutham?pg=prometheus-2020-year-in-review&plcmt=in-text) 在 8 月的 [KubeCon + CloudNativeCon EU](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 上参与分享的主题。

目前有两种进行中的 backfill 实现：recording rules 与简单的批量导入。recording rules 在 Prometheus 中被大量使用，是最受欢迎的特性之一，但它一直只能前瞻：从进来的数据生成新数据。改进之后，你可以回溯性地应用规则，从而让你的 dashboard、告警和昂贵的查询跑得更快。

我们的 CommunityBridge 受指导者 [Jessica Greben](https://github.com/JessicaGreben) 想出了修复这个问题的办法，见这份[设计文档](https://docs.google.com/document/d/16s_-RxYwQYcb4G4mvpmjPolEbD24o54a1LPqJ538Vhc/edit#)与[进行中的 PR](https://github.com/prometheus/prometheus/pull/7675)。思路是给 promtool 加一个命令 `promtool backfill rules`，让你指定要补算的 recording rules 以及要补算的时间范围。这也保证了 Prometheus 本身不会被拖慢，因此永远不会影响你的告警。

批量导入则在 7 月的 Prometheus 开发峰会上讨论过，我们决定支持 CSV 与 OpenMetrics 两种格式。

> 💡 **译注**：backfill 之所以在 Prometheus 里一直很别扭，是因为 TSDB 是「只追加」的：数据按时间顺序写入 block，压缩（compaction）也假设 block 内部时间不重叠。要补一段历史数据，就不能让运行中的实例直接去写，否则会破坏这种单调假设。`promtool backfill rules` 的思路是绕开在线实例——在离线进程里算出结果、生成独立 block，再让 Prometheus 通过标准的 block 加载流程把它们纳入（配合 `--storage.tsdb.allow-overlapping-blocks` 之类的开关）。这解释了为什么它必须是独立命令而不是一个 API：既要避免改动在线写入路径，也要保证不影响告警求值的延迟。

## 令人兴奋的发布

到了 9 月，又到了 Grafana Labs 的[另一个重大宣布](https://grafana.com/blog/2020/09/17/introducing-grafana-metrics-enterprise-a-prometheus-as-a-service-solution-for-enterprise-scale/?pg=prometheus-2020-year-in-review&plcmt=in-text)时刻：[Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=prometheus-2020-year-in-review&plcmt=in-text) 发布——一个可扩展、兼容 Prometheus 的服务，面向大型组织，使用无缝、维护简单。Grafana Enterprise Metrics 构建在 Cortex 之上，并扩展了那些能力，为客户提供集中式、水平可扩展、多副本的架构，让他们可以专注于使用 Prometheus 风格的指标，而不只是操心运维。

这是同类中的第一个：一个为大型企业设计的 Prometheus-as-a-Service 方案。除了运维，他们的痛点通常是跨巨大数据集的查询性能，而 Cortex 与 GME 正好解决这个问题。

## 回到原点

我们以 agent 开始这一年，也以 agent 结束。就在上周四，Prometheus 团队决定接受 Grafana Agent 代码的捐赠，作为高可靠 Prometheus agent 的基础，同时保留那些让 Prometheus 兼容指标真正与 Prometheus 兼容的所有性质。这会让更广的生态能够协作开发一个性质已知的标准 agent。

而这只是 2021 年即将发生的事情的基础。;)

### Prometheus 资源

**演讲与网络研讨会**

[KubeCon + CloudNativeCon EU：我们如何让 Prometheus 用更少内存、重启更快](https://grafana.com/blog/2020/10/15/were-making-prometheus-use-less-memory-and-restart-faster/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[KubeCon + CloudNativeCon EU：关于 OpenMetrics 你需要知道的事](https://grafana.com/blog/2020/09/01/kubecon--cloudnativecon-eu-recap-what-you-need-to-know-about-openmetrics/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[KubeCon + CloudNativeCon EU：为 Prometheus 做更好的 histogram](https://grafana.com/blog/2020/08/24/kubecon--cloudnativecon-eu-recap-better-histograms-for-prometheus/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[PromCon Online：Prometheus 存储引擎 TSDB 近期的优化将在未来带来什么](https://grafana.com/blog/2020/07/27/what-recent-optimizations-in-the-prometheus-storage-engine-tsdb-will-enable-in-the-future/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[PromCon Online：Prometheus 及其生态的未来](https://grafana.com/blog/2020/07/23/the-future-of-prometheus-and-its-ecosystem/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[GrafanaCONline 2020：Grafana 里的 Prometheus rate 查询](https://grafana.com/go/grafanaconline/prometheus-rate-queries-in-grafana/?isource=blog&pg=prometheus-2020-year-in-review&plcmt=in-text)

[histogram 如何改变了用 Prometheus 监控时间序列这件事](https://grafana.com/blog/2020/04/14/how-histograms-changed-the-game-for-monitoring-time-series-with-prometheus/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[GopherCon UK：Prometheus histogram 的无锁观测](https://grafana.com/blog/2020/01/08/lock-free-observations-for-prometheus-histograms/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[PromCon EU 2020：「修复」remote write](https://grafana.com/blog/2020/01/07/promcon-eu-recap-fixing-remote-write/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[ObservabilityCON：Prometheus 可观测性的演进](https://grafana.com/go/observabilitycon/2020/the-evolution-of-prometheus-observability/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[ObservabilityCON：在 LastPass 用 Prometheus 与 Jaeger 构建基于 Istio 的可观测性基础设施](https://grafana.com/go/observabilitycon/2020/building-observability-infrastructure-on-istio-using-prometheus-and-jaeger-at-lastpass/?pg=blog&plcmt=body-txt)

[ObservabilityCON：ConProf——生产级 Prometheus 持续 profiling](https://grafana.com/go/observabilitycon/2020/conprof-production-grade-prometheus-for-continuous-profiling/?pg=blog&plcmt=body-txt)

[ObservabilityCON：用 Loki、Prometheus 与 Grafana 做常开监控](https://grafana.com/go/observabilitycon/2020/always-enabled-monitoring-with-loki-prometheus-and-grafana/?pg=blog&plcmt=body-txt)

**博客文章**

[对 Grafana Agent 做元监控的最佳实践](https://grafana.com/blog/2020/11/18/best-practices-for-meta-monitoring-the-grafana-cloud-agent/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[小技巧：Prometheus 如何让噪声数据的可视化更容易](https://grafana.com/blog/2020/10/20/quick-tip-how-prometheus-can-make-visualizing-noisy-data-easier/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[Introducing Grafana Metrics Enterprise：面向企业规模的 Prometheus-as-a-service 方案](https://grafana.com/blog/2020/09/17/introducing-grafana-metrics-enterprise-a-prometheus-as-a-service-solution-for-enterprise-scale/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[为 Grafana Cloud 引入 Prometheus 风格的告警](https://grafana.com/blog/2020/09/15/introducing-prometheus-style-alerting-for-grafana-cloud/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[我们如何改进 backfill 方法把更早的数据补进 Prometheus](https://grafana.com/blog/2020/09/02/how-were-improving-backfill-methods-to-get-older-data-into-prometheus/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[我们如何用「dogfooding」为 Grafana Cloud 提供更好的告警](https://grafana.com/blog/2020/07/28/how-were-using-dogfooding-to-serve-up-better-alerting-for-grafana-cloud/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[Grafana Agent 上手：一个专注于 remote\_write 的 Prometheus agent](https://grafana.com/blog/2020/07/02/getting-started-with-the-grafana-cloud-agent-a-remote_write-focused-prometheus-agent/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[如何在 Grafana 中可视化 Prometheus histogram](https://grafana.com/blog/2020/06/23/how-to-visualize-prometheus-histograms-in-grafana/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[我们如何用 Grafana Explore 视图里的指标元数据让 Prometheus 更好用](https://grafana.com/blog/2020/06/15/how-we-made-working-with-prometheus-easier-with-metric-metadata-in-grafanas-explore-view/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[Prometheus v2.19.0 新增：head block 完整 chunk 的内存映射把内存占用降低多达 40%](https://grafana.com/blog/2020/06/10/new-in-prometheus-v2.19.0-memory-mapping-of-full-chunks-of-the-head-block-reduces-memory-usage-by-as-much-as-40/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[隔离（isolation）如何改进 Prometheus 2.17 的查询](https://grafana.com/blog/2020/05/05/how-isolation-improves-queries-in-prometheus-2.17/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[Grafana Cloud Hosted Prometheus 服务的一次生产故障，起因是一个错误的 etcd 客户端配置](https://grafana.com/blog/2020/04/07/how-a-production-outage-in-grafana-clouds-hosted-prometheus-service-was-caused-by-a-bad-etcd-client-setup/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[Introducing Grafana Agent：一个专注 remote\_write、可省 40% 内存的 Prometheus agent](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote_write-focused-prometheus-agent-that-can-save-40-on-memory-usage/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[专业提示：如何用 Prometheus 监控客户端证书过期](https://grafana.com/blog/2020/03/04/pro-tip-how-to-monitor-client-certificate-expirations-with-prometheus/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[配置 Prometheus Alertmanager 连接 Slack、PagerDuty 与 Gmail 的分步指南](https://grafana.com/blog/2020/02/25/step-by-step-guide-to-setting-up-prometheus-alertmanager-with-slack-pagerduty-and-gmail/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[把 Prometheus-Ksonnet 接到 Grafana Cloud](https://grafana.com/blog/2020/02/24/connecting-prometheus-ksonnet-to-grafana-cloud/?pg=prometheus-2020-year-in-review&plcmt=in-text)

[PromQL 入门：Prometheus 查询语言](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=prometheus-2020-year-in-review&plcmt=in-text)

---

## 总结

- **两次降内存，原理完全不同**：Grafana Agent 靠「不做本地存储与查询」把进程裁小；v2.19 靠 mmap 把写满的 chunk 移出匿名内存。前者是部署形态的选择，后者是存储引擎内部的改进，可以叠加使用。
- **别把 40% 当成普适数字**：v2.19 的收益随序列 churn 率在 10%–40% 之间浮动，原文引用的 50% 是特定负载下的观测。评估升级收益前先看自己的 churn 特征。
- **agent 不是「轻量版 Prometheus」的同义词**：它没有查询能力，也不能本地执行 recording rules。需要本地查询或告警求值时，正确的做法是完整 Prometheus 或 Cortex/Mimir 这类后端，而不是硬上 agent。
- **backfill 的关键是「离线生成 block」**：绕开在线写入路径既能保住 TSDB 的单调追加假设，也避免补数据拖慢告警求值。批量导入则固定支持 CSV 与 OpenMetrics 两种格式。
- **生态层面的信号是年底那次代码捐赠**：Grafana Agent 成为上游标准 agent 的基础，意味着「采集侧」与「存储侧」在 Prometheus 项目内部正式分家。
- 一句话：2020 年 Prometheus 生态最重要的进展不是新功能，而是「省内存」和「补历史数据」这两件长期欠账开始被系统性偿还。
