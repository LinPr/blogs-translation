# 下载量突破 3600 万，VictoriaMetrics 跃升至新高度：2021 年度回顾

> 原文标题：With 36M+ Downloads, VictoriaMetrics Skyrockets to New Heights: 2021 in Review
> 原文链接：https://victoriametrics.com/blog/momentum-2021/
> 发布日期：2022-01-06

---


## 核心要点

- 2021 年对 VictoriaMetrics 来说是丰收的一年：3600 万+ 下载量、20+ 次发布、数千名新用户与新客户
- 感谢用户与客户在 2021 年给予的支持——并祝大家 2022 年一切顺利！
- 再次感谢过去一年的支持——祝你 2022 年取得成功！
- 通过为 VictoriaMetrics 及其企业版提供服务实现盈利
- 提供一个开源的时间序列数据库，让它有资格成为现代可观测性栈中的标准组件

## 导读

我们利用假期之间的安静时光回顾了过去这一年，感谢用户与客户在 2021 年给予的支持——并祝大家 2022 年一切顺利！（全文分 5 个小节展开。）

---

正如我们的联合创始人 Roman 最近所说：「你无法改进你没有度量过的东西！」

我们的目标是让监控对每个人都变得简单、快速且可靠：提供一个开源的时间序列数据库，让它有资格成为现代可观测性栈中的标准组件。当我们听到用户说「VictoriaMetrics 就是能用（just works）」时，我们非常开心。

无论你是 VictoriaMetrics 社区的老朋友还是新成员，都请与我们一起分享这一年的成绩——以下是我们的主要亮点与数据。

## 2021 年 VictoriaMetrics 的势头里程碑

- 3600 万+ Docker Pulls
- 80 万+ GitHub Downloads
- VictoriaMetrics 时间序列数据库获 5K+ GitHub Stars
- [VictoriaMetrics 整体](https://coderstats.net/github/#victoriametrics)获 7K+ GitHub Stars
- 新增[客户与用户案例](https://victoriametrics.com/case-studies/)，包括 Grammarly、DFKI、GrooveX、WiX、CERN 等
- 上线新版 [victoriametrics.com](/)

2021 年对 VictoriaMetrics 来说是丰收的一年：3600 万+ 下载量、20+ 次发布、数千名新用户与新客户。在社区的支持下，我们计划在 2022 年进一步加速这一势头。

VictoriaMetrics 是高性能的开源时间序列数据库与监控方案，快速、易用，并针对 high cardinality 做了优化；在云端、Kubernetes 或本地部署环境中都具备很强的可扩展性。

> 💡 **译注**：high cardinality（高基数）指 label 取值的组合数量极大，例如把 `user_id`、`request_id` 这类高动态值放进 label，会让 time series 的数量呈爆炸式增长。series 数量直接决定索引大小、内存占用与查询成本，是 TSDB 最核心的成本来源；VictoriaMetrics 的存储与索引结构正是围绕这一点设计的。

我们很高兴看到产品被广泛采用，也看到围绕它自发组织起来的活跃用户社区。

我们是一家自筹资金的初创公司，通过为 VictoriaMetrics 及其[企业版](https://victoriametrics.com/products/enterprise/)提供[服务](https://victoriametrics.com/support/)实现盈利。团队专注于解决客户与社区用户的需求，同时持续打磨和增强软件。

我们的发布周期很短且高产，可在 GitHub 页面关注：<https://github.com/VictoriaMetrics>

本文总结了这一年我们的主要成果，包括最重要的特性、博客与演讲。

[](https://victoriametrics.com)

## 五大新特性

- [vmoperator](https://docs.victoriametrics.com/guides/getting-started-with-vm-operator.html?highlight=vmoperator)

  - 这是一个用于自动化部署、扩缩容与管理的 Kubernetes operator。该特性极受欢迎，目前是我们下载量最高的组件。
- [VictoriaMetrics 的 UI](https://github.com/VictoriaMetrics/vmui)

  - vmui 顾名思义，是 VictoriaMetrics 的用户界面，让上手与管理监控方案变得更加容易。
- [vmagent 中的集群能力](https://docs.victoriametrics.com/victoriametrics/vmagent/#scraping-big-number-of-targets)

  - 单个 vmagent 实例可以 scrape 数万个目标，但受 CPU、网络、RAM 等限制，这并不总是够用。借助该特性，scrape 目标可以拆分到多个 vmagent 实例上（也就是 vmagent 的水平扩缩容、分片与集群化）。
- [extra\_labels](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#prometheus-querying-api-enhancements)

  - 用于对用户查询强制施加过滤条件。该特性尤为强大，因为它让单机部署也能实现多租户（无需集群化）。
- [vmalert replay](https://docs.victoriametrics.com/victoriametrics/vmalert/#rules-backfilling)

  - 允许用户对历史时段的 recording rule 与 alerting rule 进行求值，并把结果回填到数据库中。

## 企业版三大新特性

- [Downsampling](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#downsampling)

  - 也称 Rollups：用可配置的、更低的采样率重写旧数据，帮助显著降低存储成本。
- [Graphite Query API](https://docs.victoriametrics.com/victoriametrics/integrations/graphite/#graphite-api-usage)

  - 在现有支持的 MetricsQL 与 PromQL 之外，还可以用 Graphite Query Language 查询数据。
- [Kafka 集成](https://docs.victoriametrics.com/victoriametrics/integrations/kafka/)

  - 支持从 Kafka 读取（consumer）与写入（producer），让用户能够构建跨多个区域的高可靠数据管道。

完整细节请阅读 Aliaksandr Valialkin 的 [2021 VictoriaMetrics 特性汇总](https://victoriametrics.com/blog/features-roundup-2021/)！

下图示意 2021 年新增能力在 VictoriaMetrics 体系中的位置：

```
                         ┌──────────────────────────────────────────┐
                         │      VictoriaMetrics 2021 能力版图       │
                         └────────────────────┬─────────────────────┘
                                              │
        ┌──────────────────┬──────────────────┼──────────────────┬──────────────────┐
        │                  │                  │                  │                  │
   ┌────▼─────┐      ┌─────▼────┐      ┌──────▼─────┐     ┌──────▼─────┐     ┌──────▼──────┐
   │ vmoperator│      │   vmui   │      │  vmagent   │     │extra_labels│     │vmalert replay│
   │ K8s 编排  │      │  Web UI  │      │  集群化    │     │ 单机多租户 │     │  历史回填   │
   └──────────┘      └──────────┘      └────────────┘     └────────────┘     └─────────────┘
        │                  │                  │                  │                  │
        └──────────────────┴──────────────────┼──────────────────┴──────────────────┘
                                              │
                         ┌────────────────────▼─────────────────────┐
                         │        Enterprise 能力（付费）           │
                         │  ┌────────────┐ ┌──────────┐ ┌────────┐  │
                         │  │Downsampling│ │ Graphite │ │ Kafka  │  │
                         │  │  降采样    │ │ Query API│ │ 集成   │  │
                         │  └────────────┘ └──────────┘ └────────┘  │
                         └──────────────────────────────────────────┘
```

## 三大博客

- [VictoriaMetrics：PromQL 兼容性](https://medium.com/@romanhavronenko/victoriametrics-promql-compliance-d4318203f51e)，作者 Roman Khavronenko

  - 这篇博客是为了回应网上的讨论：VictoriaMetrics 是否与 PromQL 完全兼容。我们的 MetricsQL 在「以 Prometheus 为数据源的 Grafana 面板在切换到 VictoriaMetrics 后应当表现一致」这个意义上向后兼容 PromQL；但 VictoriaMetrics 整体并不是 100% 兼容 PromQL，我们认为这正是它的优势所在。[请继续阅读](https://medium.com/@romanhavronenko/victoriametrics-promql-compliance-d4318203f51e)，了解 Roman 的论证。
- [如何优化 PromQL 与 MetricsQL 查询](https://valyala.medium.com/how-to-optimize-promql-and-metricsql-queries-85a1b75bf986)，作者 Aliaksandr Valialkin

  - PromQL 与 MetricsQL 是强大的查询语言，既能写出简单的查询来绘制漂亮的时间序列图表，也能写出复杂的查询用于 SLI / SLO 计算与告警，但优化 PromQL 查询可能并不容易。本文介绍如何找出慢查询、如何理解查询成本，以及如何优化这些查询，使它们执行更快、消耗更少的 CPU 和 RAM。[阅读博客](https://valyala.medium.com/how-to-optimize-promql-and-metricsql-queries-85a1b75bf986)了解全部细节。
- [如何用 VictoriaMetrics 监控 Go 应用](https://victoriametrics.medium.com/how-to-monitor-go-applications-with-victoriametrics-c04703110870)，作者 Roman Khavronenko

  - 监控很有趣！有趣到一旦上手，你就再也不会让你的应用缺少精致的指标。但初学者有时不敢碰这个领域，主要是因为其余的技术细节看起来充满了复杂性、标准与约定。在本文中，Roman 展示了开始使用指标、把指标存入 VictoriaMetrics TSDB 并通过 Grafana 可视化可以有多简单。[阅读博客](https://victoriametrics.medium.com/how-to-monitor-go-applications-with-victoriametrics-c04703110870)了解全部细节。

## 三大演讲

- [VictoriaMetrics 的开源策略](https://www.youtube.com/watch?v=-DbbIZzFHIY)，作者 Roman Khavronenko

  - 围绕一款自由软件产品创建公司并不新鲜，比较少见的是「为了打造一款自由软件产品而创建公司」。Roman 的这次演讲讲述了我们创建时间序列数据库的故事、学到的经验与犯过的错误。尽管自由软件世界在过去几年发生了变化，但有一件事始终关键：社区的重要性，也就是使用产品的人。[点此观看演讲。](https://www.youtube.com/watch?v=-DbbIZzFHIY)
- [Percona PMM 从 Prometheus 迁移到 VictoriaMetrics](https://www.youtube.com/watch?v=kB8SXNpET14)，作者 Aliaksandr Valialkin 与 Roma Novikov

  - 最近 PMM 用 VictoriaMetrics 替换了 Prometheus。本次演讲覆盖这次迁移的动机、PMM 的架构与内部实现，以及替换的技术细节。演讲者来自参与迁移的两个组织：Percona 与 VictoriaMetrics。[点此观看演讲。](https://www.youtube.com/watch?v=kB8SXNpET14)
- [ClickHouse 如何启发我们构建高性能时间序列数据库](https://www.youtube.com/watch?v=p9qjb_yoBro)，作者 Aliaksandr Valialkin

  - 在 OSACon 2021 上，Aliaksandr Valialkin 带你走过 VictoriaMetrics 时间序列数据库内部的 processing pipeline、所做的架构决策，以及为了获得尽可能高的性能而采用的优化。[点此观看演讲。](https://www.youtube.com/watch?v=p9qjb_yoBro)

再次感谢过去一年的支持——祝你 2022 年取得成功！

VictoriaMetrics 全体成员祝你新年快乐！让我们继续改进与创新！

PS：如果你有兴趣进一步了解企业版特性或获得更个性化的支持，[请点此](https://victoriametrics.com/products/)。

---

## 总结

**关键结论**

- 2021 年对 VictoriaMetrics 来说是丰收的一年：3600 万+ 下载量、20+ 次发布、数千名新用户与新客户
- 感谢用户与客户在 2021 年给予的支持——并祝大家 2022 年一切顺利！
- 再次感谢过去一年的支持——祝你 2022 年取得成功！

**行文脉络**

- 2021 年 VictoriaMetrics 的势头里程碑
- 五大新特性
- 企业版三大新特性
- 三大博客
- 三大演讲

*（本段由正文结构与核心要点自动整理。）*
