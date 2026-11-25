# 每个 Grafana 用户都该知道的 Prometheus 核心概念

> 原文标题：Key Prometheus concepts every Grafana user should know
> 原文链接：https://grafana.com/blog/key-prometheus-concepts-every-grafana-user-should-know/
> 发布日期：2024-10-12

---


## 核心要点

- 这本书 2018 年首次出版，去年出了第二版，它为我打开眼界，让我看到 Prometheus 丰富的生态，揭示了远超「一个简单数据库」的能力
- 希望能激发你去读原书——本文无法替代原书提供的深度与细节
- Prometheus 已成为监控与可观测性领域的关键技术
- 身为 Grafanista，我觉得自己该更深入地钻一钻 Prometheus——我知道它能提供的东西远不止「扔性能测试结果的地方」
- 对使用 Prometheus 数据与 Kubernetes 的 Grafana 用户来说，这些经验尤为重要，他们会从这本书提供的一切中获益良多

## 导读

Prometheus 已成为监控与可观测性领域的关键技术。我早就知道它重要，但作为一名性能工程师，我与 Prometheus 的接触一直局限于用它存一些指标、在 Grafana 里做可视化。身为 Grafanista，我觉得自己该更深入地钻一钻 Prometheus——我知道它能提供的东西远不止「扔性能测试结果的地方」。（全文分 7 个小节展开。）

---

在寻找优秀学习资源时，几乎每个人都推荐了 Prometheus server maintainer Julien Pivotto 与核心开发者 Brian Brazil 合著的《[Prometheus Up & Running](https://www.oreilly.com/library/view/prometheus-up/9781098131135/?_gl=1*1rg7fvd*_ga*NzUzMDc3ODI2LjE3Mjg0MzQ2Njg0LjE3Mjg0MzQ2Njg0)*》——包括我们内部众多该领域专家之一的 [Richard "RichiH" Hartmann](https://grafana.com/author/richih/?pg=key-prometheus-concepts-every-grafana-user-should-know&plcmt=in-text)。

这本书 2018 年首次出版，去年出了第二版，它为我打开眼界，让我看到 Prometheus 丰富的生态，揭示了远超「一个简单数据库」的能力。对那些想加深对 Prometheus 理解的人，这些洞见至关重要，尤其是像我这样最初只是一知半解的工程师。对使用 Prometheus 数据与 Kubernetes 的 Grafana 用户来说，这些经验尤为重要，他们会从这本书提供的一切中获益良多。

本文分享我从书里得到的、对使用 Grafana 的工程师尤其相关的若干关键收获。希望能激发你去读原书——本文无法替代原书提供的深度与细节。那么就让我们看看《Prometheus Up & Running》里那些宝贵经验，如何改善你管理和可视化指标的方式。

## Prometheus 不只是一个数据库

读这本书之前，我以为 Prometheus 就是个时序数据库。但《Prometheus Up & Running》击碎了这个误解，揭示了 Prometheus 是一个健壮的监控框架。是的，它擅长指标存储，但它还提供更多能力，包括：

- 从多种来源抓取并获取指标的机制
- 强大的查询能力
- 创建规则并据此生成告警的能力
- 动态服务发现

我们需要把 Prometheus 当作一个多功能框架，而不是仅仅一个数据库。这个视角转变让我们能充分利用它，发挥它全面的组件与特性来改善可观测性实践。

我们来看看 Prometheus 里打包的一些组件与特性。

## 你该知道的 Prometheus 组件

当然，Prometheus 中基于时间的数据库组件很强大，以高效存取时序数据著称。它针对处理高基数指标做了优化，在高负载与海量数据下性能出色，非常适合实时监控与可观测性。

但如上图所示，Prometheus 远不止这些。接下来快速概览 Prometheus 的其他要素。

下图概括 Prometheus 各组件之间的关系：

```
                        ┌───────────────────────────────┐
                        │ 被监控目标                     │
                        │ ┌───────────┐ ┌─────────────┐ │
                        │ │ 应用进程   │ │ node        │ │
                        │ │ (client   │ │ exporter    │ │
                        │ │  library) │ │ (OS 指标)   │ │
                        │ └───────────┘ └─────────────┘ │
                        │ ┌───────────┐ ┌─────────────┐ │
                        │ │ blackbox  │ │ 通用 exporter│ │
                        │ │ exporter  │ │ (DB/MQ/…)   │ │
                        │ └───────────┘ └─────────────┘ │
                        └───────────────┬───────────────┘
                                        │ pull (/metrics)
                        ┌───────────────▼───────────────┐
                        │ service discovery             │
                        │ (K8s / Consul / DNS / HTTP SD)│
                        └───────────────┬───────────────┘
                                        ▼
                        ┌───────────────────────────────┐
                        │ Prometheus server             │
                        │  ├─ TSDB（时序存储）           │
                        │  ├─ PromQL 引擎                │
                        │  ├─ recording rules → 新序列   │
                        │  └─ alerting rules → 告警      │
                        └───────────────┬───────────────┘
                                        │
                        ┌───────────────▼───────────────┐
                        │ Alertmanager → email/Slack/PD │
                        └───────────────────────────────┘
                                        │ 查询
                        ┌───────────────▼───────────────┐
                        │ Grafana（可视化 + 告警统一入口）│
                        └───────────────────────────────┘
```

### 埋点与客户端库

Prometheus 的一个关键方面是埋点（instrumentation）——提取指标的机制。Prometheus 提供了多种方式。它为多种编程语言提供了[客户端库](https://prometheus.io/docs/instrumenting/clientlibs/)，让你能无缝地为代码埋点。这简化了暴露指标的过程，使 Prometheus 能轻松抓取。

### Node exporter

需要操作系统层面的指标？Prometheus 用 [node exporter](https://github.com/prometheus/node_exporter) 来救场，提供对 CPU、内存、磁盘使用的可视性。它是硬件级监控的常用工具，确保你能清楚看到系统健康状况。

### 服务发现

在当今动态的云环境中，无论你用 Kubernetes、Consul 还是纯 DNS，[服务发现](https://prometheus.io/docs/prometheus/latest/http_sd/)都能在新实例上线时自动检测并监控它们。这让 Prometheus 对不断变化的环境有很强的适应力。

### 通用 exporter

我们已经看到客户端库与 node exporter 带来的便捷埋点，但对于其他一切，通用 exporter 来救场。当无法直接埋点时，通用 exporter 从数据库、消息中间件等各种来源暴露指标，甚至还有 [blackbox exporter](https://github.com/prometheus/blackbox_exporter)，让你能从外部视角监控服务。

### PromQL

[PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/) 是 Prometheus 查询能力的核心。它是一门强大的查询语言，让你用函数、运算符与聚合来检索、处理和分析指标。对你最复杂的查询需求，它都能给出多面的解法。

### Recording rules

[Recording rules](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/) 是我读这本书时发现的最棒的要素之一。这些规则会预计算昂贵的查询或频繁需要的数据，把结果存成新的时序数据。使用 recording rules 可以加速查询、预处理数据、让结果更轻，在用量高峰期尤其有用。

### 告警

Prometheus 自带强大的[告警能力](https://prometheus.io/docs/alerting/latest/overview/)。使用 alerting rules——很像 recording rules——你可以设置条件来触发通知。这些告警可以通过 Alertmanager 路由到你已有的任何告警系统，例如邮件、Slack 或 PagerDuty。

## Grafana：默认推荐！

Prometheus 在 Web 前端里自带可视化功能，你既可以用它执行 PromQL 查询，也可以可视化结果。不过书里在这个话题上有个有趣的观察：尽管 Prometheus 支持可视化，其能力并不出众。

这正是 Grafana 登场之处。在我这个（诚然有偏见的）看法里，《Prometheus Up & Running》最突出的建议之一，是把 Grafana 作为 Prometheus 指标的首要可视化平台。书中赞扬了 Grafana 连接 Prometheus 的多面性、创建并执行 PromQL 查询的便捷，以及它把复杂原始数据转化为直观漂亮仪表盘的能力。

## Push 与 pull

读书时让我意外的一个发现，是了解到监控系统中不同的数据模型：push 与 pull。在我的职业生涯里，一直在用「你提交数据、查询、命令」这类数据库，尤其是在存指标时，我以前做的就是把指标发给数据库。

但 Prometheus 不一样。Prometheus 被设计为从它监控的目标上拉取数据。

想一想——如果你监控很多对象，很容易把数据库压垮；但如果你让数据库以可控的节奏去拉信息，你就获得了更高的可靠性与灵活性！

一个关键点是：被监控实体必须以 Prometheus 能发现、访问并拉取的方式发布指标。这正是通过前面讲的客户端库、node exporter、服务发现与通用 exporter 等机制做到的。借助这些组件，Prometheus 高效采集数据而不会压垮系统，从而维持其健壮性能。

最后补充一点：Prometheus 也能按传统的 push 机制工作，为此你需要调几个配置项。虽然可以那样跑，但 Prometheus 并非为此设计，书中建议不要这么做。

> 💡 **译注**：pull 模型的关键收益是「谁活着」由 Prometheus 自己判断——抓取失败即目标失联，无需目标主动上报心跳；同时抓取的节奏、并发、超时都掌握在服务端，天然抗压。代价是网络可达性要求更高，所以跨网络边界（例如边缘节点、短生命周期批处理任务）时才会用到 Pushgateway，而 Pushgateway 只适合「任务结束后推一次」这类场景，不能当作常规写入通道。

## PromQL：不只是查询

虽然 PromQL 以其强大（对某些人而言是复杂）的查询能力著称，但它的内涵远不止查询。PromQL 包含大量函数与运算符，能简化复杂计算、聚合、数据变换等等。

此外，PromQL 支持 recording rules，可以预计算常用查询，从而优化性能。这也为存储与展示指标相关的常见问题带来了多种解法。下一节会进一步展开。

最后，PromQL 对 Prometheus 的告警系统至关重要。你必须用 PromQL 查询来定义触发告警与通知的规则。可能性是无穷的！

## 一些好用的解法

如前所述，发现 PromQL 支持 recording rules，为过去我面对的许多问题打开了各种解法。

第一，当数据的粒度随时间变得没那么重要时，保留每一条指标会很贵。有了 recording rules，你可以创建一条定期运行的 PromQL 查询来合并数据。例如，你可能并不关心去年夏天逐分钟的温度——你可能只想存每天的最大值、最小值、平均值或方差。recording rules 可以把这些指标聚合成一条新序列，让你把旧周期里过度细粒度的数据丢掉。

我在用 Grafana 可视化 Prometheus 数据时遇到的另一个常见问题，是要处理太多超细粒度指标。这会给 Grafana 前端带来过载、增加数据加载时间，甚至因为数据点量太大而让用户浏览器失去响应。使用 recording rules，你可以创建一条粒度更低的平行时序，这样就能够在 Grafana 中更高效地加载、刷新与展示数据，同时把超细粒度数据保留给细节放大查看。

自从了解到 recording rules，它就成了我向许多我见过的、因指标数量庞大而性能不佳的 Grafana 用户提供的特别有用的建议。他们在找各种最优方式避免 Grafana 因展示太多数据而崩溃或无响应，recording rules 帮了大忙！

## 去读这本书——认真的

如果你此前并不精通 Prometheus，我希望本文让你对它的真实力量与深度有所领悟。它确实是一个与 Grafana 集成得很漂亮的可观测性平台。

了解并理解它的全部长处，会让你成为一个超级可观测性工程师！我强烈建议你去看看《[Prometheus Up & Running](https://www.oreilly.com/library/view/prometheus-up/9781098131135/?_gl=1*1rg7fvd*_ga*NzUzMDc3ODI2LjE3Mjg0MzQ2Njg0LjE3Mjg0MzQ2Njg0)*》。虽然本文的目标是照亮这些精彩细节，但要真正学会并掌握 Prometheus，没什么比得上书里提供的笔记、练习与示例。它是任何 Grafana 爱好者书架上的绝佳补充。去看吧！

---

## 总结

**关键结论**

- 这本书 2018 年首次出版，去年出了第二版，它为我打开眼界，让我看到 Prometheus 丰富的生态，揭示了远超「一个简单数据库」的能力
- 希望能激发你去读原书——本文无法替代原书提供的深度与细节
- Prometheus 已成为监控与可观测性领域的关键技术

**行文脉络**

- Prometheus 不只是一个数据库
- 你该知道的 Prometheus 组件
- Grafana：默认推荐！
- Push 与 pull
- PromQL：不只是查询
- 一些好用的解法
- 去读这本书——认真的

*（本段由正文结构与核心要点自动整理。）*
