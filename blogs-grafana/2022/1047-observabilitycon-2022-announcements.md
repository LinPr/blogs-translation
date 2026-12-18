# ObservabilityCON 2022：新开源项目、LGTM 栈更新，以及 Grafana Labs 的更多发布

> 原文标题：ObservabilityCON 2022: A guide to new OSS projects, LGTM stack updates, and more from Grafana Labs
> 原文链接：https://grafana.com/blog/observabilitycon-2022-announcements/
> 发布日期：2022-11-03

---

## 核心要点

- 发布 **Grafana Phlare**：持续性能剖析（continuous profiling）后端，水平可扩展、高可用，原生集成 Grafana，并配新的火焰图面板。
- 发布 **Grafana Faro**：前端应用可观测性开源项目，Web SDK 采集 RUM 数据（性能、日志、异常、事件、trace），经 Grafana Agent 转发。
- 宣布与 Isovalent 合作，在 Grafana Cloud 中推出 **Cilium Enterprise 集成**，用 eBPF 观测 Kubernetes 网络的连通性、安全与性能。
- **Loki 2.7** 重写索引，改用基于 Prometheus TSDB 的设计，磁盘占用减少 **75%**，峰值扫描吞吐达 **400GB/秒**，是此前的 **4 倍**。
- **Tempo 2.0** 将引入 **TraceQL**：仿照 PromQL 与 LogQL 设计的 trace 查询语言，取代只能靠 service name 属性或 exemplar 找 trace 的方式。
- **Mimir** 已支持 Influx、Datadog、Graphite 与 OpenTelemetry 指标写入，用一个 PromQL 统一查询；Grafana Cloud 同期推出自适应基数管理（cardinality management）private beta。

## 导读

这是 ObservabilityCON 2022 的一场集中发布：三个新方向（profiling、前端、网络）加一轮 LGTM 栈的常规升级。真正值得记住的是几个数字和几个名字——Phlare 与 Faro 补齐了「性能剖析」和「浏览器」这两块空白，Cilium 集成把 eBPF 的网络可见性接进了 Cloud，而 Loki 索引重写带来 75% 的空间下降和 4 倍扫描速度，则是这一年最硬的一项工程改进。文章按产品线逐段罗列，信息密度高但比较碎，下面保留全部小节，方便按需检索。

---

ObservabilityCON 2022 今天举行，带来了一大批发布：新的开源项目、合作与集成，以及 Grafana LGTM 栈中最新的一批易用特性。

「作为一家开源公司，我们把互操作性放在优先位置。『大帐篷』是我们做一切事情的核心，而 Grafana 处在更广阔生态的核心，」Grafana Labs 联合创始人兼 CEO Raj Dutt 说。「同时，我们在公司内部一直在创新……大帐篷里总有更多东西等着我们发布。」

ObservabilityCON 标志着 Grafana Labs 一个更大可观测性叙事的开端：引入持续性能剖析与前端应用可观测性，并与 Isovalent 建立联合伙伴关系，用以观测网络连通层的健康与性能。我们同时也重申对开源的承诺，并重点展示我们为让核心 Grafana LGTM 栈（Loki 管日志、Grafana 管可视化、Tempo 管 trace、Mimir 管指标）比以往更有效、更高效、更易用而开发的最新特性。

## Grafana Phlare：持续性能剖析

在主题演讲最后，Grafana Labs 团队把 [Grafana Phlare](https://github.com/grafana/phlare) 的仓库公开了：一个用于持续性能剖析数据的新开源后端。我们很高兴分享这个水平可扩展、高可用的数据库——以及一个用于在 [Grafana](https://grafana.com/oss/grafana) 中可视化剖析数据的新火焰图面板——帮助开源社区用持续性能剖析理解应用性能、优化基础设施开销。[Grafana Phlare](https://grafana.com/oss/phlare/) 与 Grafana 原生集成，让你可以把剖析数据和指标、日志、trace 放在一起看，得到整个栈的完整视图。

想了解更多，请阅读我们的 [Grafana Phlare 发布博客](https://grafana.com/blog/2022/11/02/announcing-grafana-phlare-oss-continuous-profiling-database)。

## Grafana Faro：前端应用可观测性

假设你运营一个电商站点，希望顾客在黑色星期五这类大型活动期间能正常访问——那时流量可能暴涨 100 倍。你已经在用 Grafana 监控基础设施，用 [OpenTelemetry](https://grafana.com/oss/opentelemetry) 监控 API。但前端呢？也就是顾客真正在用的那部分系统？

这就是 [Grafana Faro](https://grafana.com/oss/faro/) 的用武之地。你可以用我们[新的开源 Web SDK](https://github.com/grafana/faro-web-sdk) 给前端 JavaScript 应用插桩，收集真实用户监控（RUM）数据：性能指标、日志、异常、事件与 trace。Faro 可以配置为把数据转发给 [Grafana Agent](https://grafana.com/docs/agent/latest/)（需启用 app agent receiver 集成），随后前端遥测数据就能与后端、基础设施数据关联，在 Grafana 中构成无缝的全栈可观测性。

上手 Grafana Faro 最简单的方式，是使用 Grafana Cloud 中新的全托管 Frontend Application Observability 服务。我们目前以 [private beta 计划](https://forms.gle/L22wZCpHnyQoFMgj8)的形式提供访问，之后会在未来几个月内向所有 Grafana Cloud 用户开放。

想了解更多，请阅读我们的 [Grafana Faro 发布文章](https://grafana.com/blog/2022/11/02/introducing-grafana-faro-oss-application-observability)。

## Grafana Cloud 中的 Cilium 集成

紧接在[底特律的 KubeCon + CloudNativeCon 北美站](https://grafana.com/blog/2022/10/21/kubecon-na-2022-preview/)之后——Grafana Labs 在那次大会上宣布了[与 Isovalent 的战略合作](https://grafana.com/about/press/2022/10/24/grafana-labs-partners-with-isovalent-to-bring-best-in-class-grafana-observability-to-ciliums-service-connectivity-on-kubernetes/)——[Cilium](https://cilium.io/) 的创造者与 Grafana Labs 团队自豪地宣布推出 Grafana Cloud 的 Cilium Enterprise 集成，内置开箱即用的指标与 dashboard，让你轻松监控 Cilium 部署的健康状况。

这次合作的目标，是让平台团队与应用团队能借助 Grafana 可观测性栈，深入理解运行在 Kubernetes 上的应用的连通性、安全与性能。Grafana Labs 与 Isovalent 的这次协作才进行了几个月，虽然这个新集成对双方团队都是重大一步，但我们才刚触到可能性的一点表层。

想了解更多，请阅读我们的 [Cilium + Grafana 合作博客](https://grafana.com/blog/2022/10/24/grafana-and-cilium-deep-ebpf-powered-observability-for-kubernetes-and-cloud-native-infrastructure/)。

## Grafana LGTM 栈：全部最新更新

### Grafana Loki 日志侧的新东西

**Grafana Loki 2.7 带来更好的日志存储与查询性能：**我们重新设计了 Grafana Loki 的索引，用一个基于 Prometheus TSDB 的设计替换了原来的自研格式。这个新格式将随即将发布的 Grafana Loki 2.7 提供，磁盘占用减少 75%，访问更高效，并能把查询执行进一步并行化。Loki 现在峰值可扫描日志行达 400GB/秒——比此前快 4 倍。

这些改进也会在 Grafana Enterprise Logs（GEL）1.6 与 Grafana Cloud Logs 中推出，两者都由 Grafana Loki 驱动。

**从 Grafana Cloud 导出日志：** 一些 Grafana Cloud 用户需要在日志生成后保留数年，通常出于合规原因。在 ObservabilityCON 上，我们预览了 Grafana Cloud 一项即将推出的能力：把日志投递到你自己在 AWS、Microsoft Azure 或 Google Cloud Platform 上的对象存储桶做长期保存，然后用 LogCLI 查询，或运行你自己的 Grafana Loki 实例来查询，且把数据重新导入 Grafana Cloud 不产生额外费用。

我们邀请客户参加[从 Grafana Cloud 导出日志的 private beta 计划](https://forms.gle/bxnEa776cgxYELmM8)。

### Grafana Tempo trace 侧的新东西

**TraceQL 随 Tempo 2.0 到来：**在主题演讲中，我们介绍了 TraceQL——这门用于 trace 的新查询语言将随即将发布的 Tempo 2.0 推出。Tempo 此前只能借助日志与 exemplar 这类工具，或按 service name 之类属性来查找 trace。有了 TraceQL，你会获得一种更强大、更灵活的方式，精确找到回答系统问题所需的 trace。此外 TraceQL 仿照 PromQL 与 LogQL 设计，如果你已经熟悉那两门语言，上手会更容易。

**Grafana k6 性能测试与 Grafana Tempo 的新集成（k6 x Tempo）：** 性能测试能从外部给出系统行为的高层洞察，但由于缺乏系统内部可见性，很难进一步理解测试结果、排查失败的测试。k6 x Tempo 原生构建于 Grafana Cloud 中，弥补了这一缺口：从你的 tracing 数据生成有用的聚合，并与 Grafana k6 测试运行数据关联，帮助你理解性能测试结果、降低 MTTR，最终避免可靠性问题影响到终端用户。

k6 x Tempo 最初以 [private beta](https://forms.gle/SRizDyPinq3bTvn9A) 形式向现有 Grafana Cloud Traces 与 Grafana k6 Cloud 客户开放，以从社区获得更多反馈。在两个月的 beta 期间，用户将在 Grafana Labs 团队的动手支持下完成一次针对该集成的概念验证。

### Grafana Mimir 指标侧的新东西

**一个后端容纳所有指标：**[Grafana Mimir](https://grafana.com/oss/mimir/) 在 [2022 年 3 月发布](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/)时就原生支持 Prometheus 指标，现在还能[接收 Influx、Datadog、Graphite](https://grafana.com/blog/2022/07/25/new-in-grafana-mimir-ingest-graphite-datadog-influx-and-prometheus-metrics-into-a-single-storage-backend/)与 [OpenTelemetry 指标](https://grafana.com/docs/mimir/latest/operators-guide/configure/configure-otel-collector/)。有了这项进展，Grafana Labs 践行「大帐篷」理念：提供一个与 agent 无关的后端，让组织能从尽可能多的来源摄取数据，同时只用一个查询语言 PromQL。

**指标基数管理：** 随着业务扩张、向云原生架构迁移、采用 Prometheus 与 Kubernetes，SRE 与集中式可观测性团队看到指标时间序列以惊人的速度增长。Grafana Cloud 用一项新的指标服务应对这个问题，当时处于 private beta：它可以帮助管理指标与基数的增长。这种数据驱动的自适应方法会在摄取时把低价值指标聚合成基数更低的版本，只留下在你的环境中真正有价值的指标。

如果想进一步了解，请填写[指标基数管理 private beta 表单](https://forms.gle/XwcR9t6mXF7dHiEV7)。

> 💡 **译注**：为什么「基数管理」要放在**摄取时**做，而不是在查询时下采样？因为真正的成本大头不是存储字节，而是索引里的时间序列条目：每新增一个 label 组合，就要在倒排索引里维护一条 series，内存与查询扇出都会随之膨胀，而且旧数据不会被查询侧的下采样「瘦身」——一旦写进去就永远占着索引。摄取时聚合的直接代价是丢失原始维度（事后无法再按那个 label 下钻），所以它必须「数据驱动」：先观测哪些 label 实际被查询、哪些从未被用，再决定聚合哪些。这也解释了为什么这类功能最先出现在托管服务里——它需要全平台的查询行为统计，单机看不到。

### Grafana Incident Response and Management（IRM）的新东西

你现在可以用 [Grafana Cloud Incident Response and Management（IRM）套件](https://grafana.com/irm/)来做事件的检测、响应与复盘，其中包含 [Grafana Alerting](https://grafana.com/products/alerting/)、[Grafana OnCall](https://grafana.com/products/oncall/) 与 [Grafana Incident](https://grafana.com/products/incident/)。

[Grafana Incident 已在 9 月 GA](https://grafana.com/blog/2022/09/13/grafana-incident-for-incident-management-is-now-generally-available-in-grafana-cloud/)，我们也很高兴揭示一个新的搜索功能，让你可以搜索历史事件。与 Incident 紧密配合的是 Grafana OnCall，一个易用的值班管理工具，现在支持邮件通知与新的基于 Web 的排班 UI。在 Grafana Alerting 中——它让你在单一合并视图里创建、管理告警并对其采取动作——现在有了更易用的开箱模板，我们还推出了通过 Terraform 创建告警的能力。

总而言之，Grafana Cloud IRM 中的这些工具致力于简化事件工作流，让你专注于管理事件，而*不是*管理工具。

*关于 ObservabilityCON 2022 的全部最新更新，请关注 [Grafana Labs 的 Twitter](https://twitter.com/grafana)，或加入 [Grafana Labs Community Slack](https://slack.grafana.com/)。*

---

## 总结

- **三条新战线同时展开**：Phlare 补性能剖析、Faro 补前端、Cilium 集成补网络层，LGTM 的「四件套」在 2022 年底被扩成了更宽的矩阵。
- **Loki 2.7 是这一年最实在的工程改进**：索引换成 Prometheus TSDB 设计后磁盘省 75%、扫描快 4 倍（峰值 400GB/秒），且同步进入 GEL 1.6 与 Grafana Cloud Logs。
- **TraceQL 是 Tempo 2.0 的分水岭**：从「按 service name 或 exemplar 猜」变成「像写 PromQL 一样写 trace 查询」，代价是要等 2.0 正式发布。
- **Mimir 的定位是「一个后端 + 一门 PromQL」**：Influx、Datadog、Graphite、OTel 都能写进来，这是「大帐篷」策略在存储层的具体落地。
- **多项能力当时都是 private beta**（Frontend Application Observability、k6 x Tempo、日志导出、基数管理），记住这一点再去看后续是否 GA，能避免照着一篇 2022 年的公告去找一个还不存在的功能。
