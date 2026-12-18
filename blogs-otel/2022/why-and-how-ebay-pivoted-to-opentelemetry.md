# eBay 为何以及如何转向 OpenTelemetry

> 原文标题：Why and How eBay Pivoted to OpenTelemetry
> 原文链接：<https://opentelemetry.io/blog/2022/why-and-how-ebay-pivoted-to-opentelemetry/>
> 发布日期：文中未注明

---

## 核心要点

- 指标采集规模：每分钟抓取 150 万 Prometheus 端点，每秒摄取 4000 万样本
- 存储规模：Prometheus 集群存储 30 亿活跃时间序列
- 资源碎片化：每个节点独立运行 agent，固定开销累积（如 3000 节点 × 50MB = 150GB）
- 资源浪费：单节点 200MB 内存 + 0.6 CPU，集群总计 570GB + 1700 CPU

## 导读

eBay 做出转向 OpenTelemetry 的关键决策，以更好地与可观测性的行业标准对齐。（全文分 10 个小节展开。）

---

![header](<https://opentelemetry.io/blog/2022/why-and-how-ebay-pivoted-to-opentelemetry/header.jpeg)

## 引言

可观测性（Observability）为任何组织提供 "耳目"。它的一大价值在于：通过高效地暴露关键工作流中正在发生、可能影响客户体验的问题，避免收入损失。可观测性领域瞬息万变，OpenTelemetry 世界的最新发展促使我们重新思考战略，转而采用它。eBay 的可观测性平台 Sherlock.io 为开发者和站点可靠性工程师（SRE）提供了一套健壮的云原生产品，用于观察支撑 eBay 生态的各类应用。Sherlock.io 支持可观测性的三大支柱——metrics（指标）、logs（日志）和 traces（追踪）。平台的指标存储是 Prometheus 存储引擎的集群化、分片化实现。我们使用 Metricbeat agent 每分钟抓取约 150 万个 Prometheus 端点，并将其 ingest（摄入）到指标存储中。这些端点加上 recording rules（记录规则），每秒摄入约 4000 万个样本。摄入的样本在 Prometheus 中形成了 30 亿条活跃序列。因此，eBay 的可观测性平台运行在异乎寻常的巨大规模上，这也带来了新的挑战。

作为可观测性平台提供方，eBay 是最早使用 agent 抓取指标端点并 tail（尾随读取）日志文件的公司之一。正如我们在[此前博客](https://tech.ebayinc.com/engineering/beats-ebay-collectbeat-a-journey-where-company-and-community-come-together/)中所讨论的，我们曾严重依赖 [Elastic Beats](https://github.com/elastic/beats) 来接入信号。Beats 是一个轻量级的运营数据（metrics 和 logs）shipper（推送器）。从 2016 年到 2020 年的五年间，我们在所有 Kubernetes 集群上以 DaemonSet 形式同时运行 Filebeat 和 Metricbeat。DaemonSet 允许用户将某个工作负载部署到 Kubernetes 集群的每个节点上。然而，一次内部 hack week 期间的实验给出了一些出人意料的结论，促使我们重新审视对 DaemonSet 的使用。在这篇博文中，我们将讨论遇到的一些问题（尤其是 metrics 抓取方面），以及我们如何演进出自有方案。我们也会详细介绍如何在不断变化的开源许可 landscape 中前行，以及我们打算如何将 OpenTelemetry 作为一项倡议与之对齐。

> 💡 **译注**：可观测性的 "三大支柱" 指 metrics、logs、traces 三类信号。Prometheus 是 CNCF 的指标系统；"活跃序列（active series）" 指当前被索引、可查询的时间序列数量，是衡量规模与成本的关键指标。

## 指标插桩

eBay 的指标插桩（metrics instrumentation）已或多或少标准化到 Prometheus 端点上。各应用通过多种插桩实践暴露端点，例如（但不限于）：

- 官方 Prometheus 客户端（包括 Java、Go、Python 等）
- [Micrometer](https://micrometer.io/)
- OTel SDK 配合 Prometheus exporter
- 自定义代码，按需暴露 Prometheus 端点

eBay 平台工程团队提供的框架内置了插桩客户端，并暴露多种代表服务端、客户端和 DB 客户端指标的端点。应用按其性质可暴露需要抓取的 Prometheus 端点。应用所有者也可暴露自己的端点，以插桩其业务 KPI。

> 💡 **译注**：插桩（instrumentation）指在代码中埋点以产生遥测数据。Exporter 是 OTel SDK 中把数据发送到后端的组件。

## 自动发现

支撑 eBay 生态的大多数应用都运行在 Tess——eBay 内部的 Kubernetes 实现之上。eBay 运行数百个基于 Tess 的 Kubernetes 集群，一个应用可运行在任意数量、任意组合的集群上。应用所有者可选择让其应用指标随框架级插桩提供的免费指标一起接入。我们的 agent 需要确切知道当前运行的 Kubernetes Pod 暴露了哪些端点。为向 agent 提供这一信息，我们帮助丰富了 Beats 平台，使其能执行一项名为 "[基于提示的自动发现（hints based autodiscover）](https://www.elastic.co/guide/en/beats/filebeat/current/configuration-autodiscover-hints.html)" 的任务。Autodiscover 是 Beats 的一种构造，允许像 Kubernetes API server 这样的动态源向 agent 传递以下信息：

- 需要抓取的端点是什么？
- 端点是什么类型——Dropwizard、Prometheus、Foobar，还是其他？
- 抓取频率如何？
- agent 是否还需知道其他附加信息，如 SSL 证书？

随着所需发现模式日益复杂，我们与 Beats 开源社区合作，针对自身需求增强了 autodiscover 的能力。我们贡献的部分功能包括：

- [发现多组配置](https://github.com/elastic/beats/pull/18883)：传统的基于注解的抓取非常局限，只允许用户为抓取管理器提供简单配置以定位目标。鉴于每个端点可能有动态需求（如不同的处理与抓取间隔），我们增强了 autodiscover，使其能接受多于一组配置。
- [从 namespace 注解中发现目标](https://github.com/elastic/beats/pull/16321)：宣布抓取目标的既定方法是在 Pod spec 上加注解。但加在那里意味着变更会触发 Pod 重启。如果变更针对的是框架上插桩、且每个部署应用都可用的指标，重启所有 Pod 就不可取。为避免重启所有 Pod，我们让 autodiscover 额外查看 namespace 级注解。

这些功能使 Beats Autodiscover 成为识别部署在 Kubernetes 集群上的目标的、最通用且功能丰富的发现机制之一。

## 通过 DaemonSet 抓取指标的局限

我们首次大规模运行 Metricbeat 的尝试，是在每个 Kubernetes 集群上以 DaemonSet 形式运行。每个 Pod 分配 1 个 CPU 和 1GB 内存，以处理该节点上暴露的所有指标。Metricbeat 启动时，会向 API server 请求其运行集群的所有 namespace，以及部署在其节点上的 Pod。基于这些信息，它为每个 Pod 综合 Pod 与其 namespace 上的注解来创建配置。我们由此观察到的一些现象包括：

- 资源碎片化：鉴于我们在 N 节点集群上运行 N 个 beat，如果单个 Beat pipeline 的 bootstrap 成本为 50MB，我们实质上浪费了 50\*N MB 资源。在 3000 节点的 Kubernetes 集群上，这累计高达 150GB！
- 抓取大端点时的 OOM：我们见过客户暴露每个端点多达 150,000 条数据的大端点。像 "kube-state-metrics" 这类巨型端点可达 300 万条数据，每次抓取产生 600MB 数据。当这类用例落到某个节点上时，抓取变得不可靠。

下图示意当 Beats 实例（如 Metricbeat、Filebeat、Auditbeat）以 DaemonSet 部署时，如何与 Sherlock.io 平台交互：

```
   每个 Node 上 1 个 Beat (DaemonSet)                Sherlock.io 平台
  ┌─────────────┐                                   ┌──────────────┐
  │  Metricbeat │── scrape Pod endpoints ───────────▶│  Metric Store│
  │  (per node) │                                   │  (Prometheus) │
  └─────────────┘                                   └──────────────┘
         │
         ▼  注解解析 + 配置生成  →  N 节点 × 50MB bootstrap = 大量浪费
```

<!-- prettier-ignore -->
![daemonset](<https://opentelemetry.io/blog/2022/why-and-how-ebay-pivoted-to-opentelemetry/daemonset.jpeg)
{.border-0}

## 转向集群本地抓取

在一个不相关项目的工作中，我们走了个捷径：把 Metricbeat 作为整个集群所有目标的单一实例运行。当我们观察运行 Metricbeat 的总 CPU + 内存占用时，数字令人震惊。部署期间我们观察到：

- Kubernetes 节点数：2851
- CPU 占用：29 核
- 内存占用：57GB
- 摄入速率：每秒 238K 样本
- 每节点监控的端点数：4
- 每被监控节点的平均内存：20MB
- 每被监控节点的平均 CPU：0.01 核

相比之下，DaemonSet 模式下监控类似数量端点的单个 metricbeat 实例，约消耗 200MB（10 倍）和约 0.6 核（60 倍）。全集群累计将达 570GB 和约 1700 核。转向集群本地实例后，总体节省约 90%。

这迫使我们重新思考抓取的处理方式。为整个集群运行单个实例意味着，该实例升级或故障时，100% 的抓取会同时中断。为缓解故障，我们以 statefulset 形式部署 N 个副本的 Metricbeat。完整 Pod 列表按 Metricbeat 实例数量 N 路分片，每个实例只监控其被分配的分片：

`xxHash(pod uid) % statefulset_size == instance number`

每个实例都对 API server 做全量扫描，但只保留应由它单独监控的内容。这种模型对 Metricbeat 很合适，因为它主要抓取 Prometheus 端点，而该活动可在 Tess 节点之外进行。一个 3000 节点的大型 Kubernetes 集群最多有 30 个实例，配备更多 CPU 和内存，能够抓取比作为节点上的 daemon 大得多的端点。如果某个 Metricbeat 实例重启，仅该实例监控的端点会出现抓取中断，故障率降至总实例数的 1/N。

新部署模式可可视化如下：

```
   集群本地：N 个 Metricbeat (StatefulSet，按 Pod uid 分片)
  ┌──────────┐  ┌──────────┐  ┌──────────┐         ┌──────────────┐
  │ Beat #1  │  │ Beat #2  │  │ Beat #N  │  ingest ▶│ Metric Store │
  │ shard 0  │  │ shard 1  │  │ shard N-1│─────────▶│ (Prometheus) │
  └────┬─────┘  └────┬─────┘  └────┬─────┘         └──────────────┘
       │  各自只抓自己分片的 Pod（xxHash(pod uid) % N == i）
       └──────────────► API server WATCH
```

<!-- prettier-ignore -->
![clusterlocal](<https://opentelemetry.io/blog/2022/why-and-how-ebay-pivoted-to-opentelemetry/cluster-local.jpeg)
{.border-0}

## 解耦 Autodiscover

转向集群本地抓取虽让我们比 DaemonSet 扩展得多，但模型仍有改进空间。在 Pod 密度更高的较大集群上，出现了一组新问题。鉴于每个 Metricbeat 实例都必须扫描所有 Pod 并挑出需监控的，根据集群中 Pod 数量的多少，初始扫描可能耗时极长。在 roll-out 时这变得极为棘手：新的 Metricbeat Pod 重启后要等长达 10 分钟才能恢复抓取。根据实例数量，这种技术还对 API server 造成不当压力，因为对 Metricbeat 请求的各类资源有大量 WATCH。

经进一步评估，我们决定把 Autodiscover 从 agent 中剥离，放入其自己的控制循环。该控制循环会：

- 实现与 Beats autodiscover 逻辑类似的解析器；
- 发现所有能执行抓取工作的 agent；
- 挑选其中一个 agent；
- 并将配置传递给被选中的 agent，令其监控目标。

控制循环还会在 agent 崩溃、agent 过载分配及其他故障场景下做出重排工作负载等重要决策。鉴于解析注解的逻辑已与 agent 解耦，只要 Beats 暴露的特性与新 agent 之间存在映射关系，为任何 agent 生成配置都非常简单。

## OpenTelemetry 的到来

2019 年，Open Tracing 与 Open Census 社区同意合并力量，催生了 OpenTelemetry。OpenTelemetry 倡议以提供厂商中立的 API、SDK 和工具为目标，用于摄入、转换并向任意可观测性后端发送数据。投资这样一项倡议与我们 eBay 消费开源的方式天然契合——我们选择了 Kubernetes，它同样提供厂商中立的 API 来管理云上容器。2021 年，我们开始试验分布式追踪，探索它对我们的开发者可能有何用处。

当时审视 OpenTelemetry Collector 代码库时，我们看到其部分功能的巨大潜力，包括为 metrics、logs、traces 定义的类型，以及使用 Prometheus 抓取管理器从 OpenMetrics 端点采集指标。我们选择 OpenTelemetry Collector 与 OpenTelemetry SDK 来采纳分布式追踪。顺理成章，我们随后应弄清如何把 metrics 与 logs 采集迁移到 OpenTelemetry Collector。这并非易事：我们需要填补所有特性空白、与新的开源社区建立关系，并在无停机的前提下替换庞大的指标采集基础设施。2022 年初，我们开始了将 metrics 抓取迁移到 OpenTelemetry Collector 的艰难工作。

## 迁移

鉴于我们已将发现逻辑与 agent 解耦，实际迁移仅仅意味着：我们需要生成 OpenTelemetry Collector 能理解的配置。这些配置需在每次新 Pod 启动时推送，并在该 Pod 销毁时清理。然而，OpenTelemetry Collector 存在一个关键缺口：它无法动态重载配置。OpenTelemetry Collector 有 "pipeline（管道）" 的概念，定义一个 metric 如何被 receive（接收）、process（处理）和 export（导出）。为实现 pipeline 的动态重载，我们提出了一个 "filereloadreceiver"，它能查看一个由描述 "部分 pipeline" 的文件组成的目录，这些部分 pipeline 插入到 collector 的整体 pipeline 中。每个需要抓取指标的 Pod 都有一个由 autodiscover 控制器生成并推送到 collector 的部分 pipeline。此过程中另一项复杂的练习，是建立 Beats 平台上我们依赖的每个特性与 OpenTelemetry Collector 之间的映射表。例如，Beats 中的字段会映射为 OpenTelemetry 的 attribute processor。凭借这些映射和 filereloadreceiver，我们能够为 OpenTelemetry Collector 生成新配置，如下图所示。

> 💡 **译注**：Collector pipeline 是数据从 receiver 流经 processor 到 exporter 的处理链。filereloadreceiver 是 eBay 自研的扩展，使 Collector 能在不重启主进程的前提下，通过文件监听动态加载子管道配置——把 "配置即代码" 变成 "配置即文件流"。

```
   Pod/Namespace 注解 (不变)                   OpenTelemetry Collector
   ┌───────────────────────┐                   ┌──────────────────────────┐
   │ annotations:          │   autodiscover     │  filereloadreceiver      │
   │  prometheus.io/scrape │── 控制循环 ───────▶│   ↓ 动态加载部分 pipeline│
   │  prometheus.io/port   │   生成部分 pipeline│  → processor (attr 等)   │
   │  ...                  │   文件             │  → exporter (Prometheus) │
   └───────────────────────┘                   └──────────────────────────┘
   终端用户契约保持不变，仅底层 agent 被替换
```

<!-- prettier-ignore -->
![config](<https://opentelemetry.io/blog/2022/why-and-how-ebay-pivoted-to-opentelemetry/config.jpeg)
{.border-0}

如上所示，我们保持了 Pod/Namespace 注解这一终端用户契约不变，仅在底层替换 agent。这极大简化了推出新 agent 的实际工作。最后的障碍是 Elastic Beats、OpenTelemetry，乃至 Prometheus 抓取管理器之间的语义差异。我们在这里花了好几个月，才最终在生产中全面替换 Metricbeat。我们看到并帮助修补 OpenTelemetry Collector 项目的部分差异包括：

- [将对以 "\_" 开头的 label 和 metric 名称的清理与 Prometheus 对齐](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/7112)
- [支持禁用 label 清理](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/8270)
- [正确处理以 ":" 开头的 metric 名称](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/14158)
- [支持用正则提取 pod label](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/9525)

这些问题难以发现，有时只有在我们尝试升级某个 Kubernetes 集群以使用 OpenTelemetry Collector 时才暴露。一旦命中此类问题，回滚是唯一选择，只能回到原点重来。一种部分解决方案是编写一个对比脚本：用 Metricbeat 和 OpenTelemetry Collector 同时抓取一个端点，将二者同时摄入指标存储，并对比 metric 名称与 label，以确认两边抓取结果一致。这极大提升了我们推进的信心。

有时推进仅仅意味着放弃对某些特性的支持。我们对 Dropwizard metrics 就是这样做的，并让用户从该格式迁移走。除语义差异外，我们也在积极添加我们认为对项目至关重要的特性，例如[支持 Exemplars](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/14132)。

> 💡 **译注**：Exemplar（范例）是 Prometheus 的一种机制，允许在指标数据点中附带一条 trace ID，从而把指标与追踪关联起来，便于从异常指标下钻到具体调用链。

经过数月努力与社区支持，我们很高兴地宣布：我们已完全下线 Metricbeat，并以 OpenTelemetry Collector 取而代之。我们目前正忙着对 Filebeat 做同样的事，早期性能基准非常乐观。我们迄今已向项目贡献 10 余项改进，但这只是一段富有成效合作的起点。

## 结论

过去五年里，我们 eBay 遇到过几次需求激增，迫使我们重新审视常规做法。我们从 DaemonSet 起步，发现其在规模上既昂贵又不可靠。我们转向集群本地模型，将 agent 成本降低约 90%，但在 API server 和 agent 自身的工作上仍有冗余。我们解耦了发现逻辑，将其移入一个执行调度的控制循环，并使 agent 成为可接受抓取目标的无状态进程。鉴于 OpenTelemetry 日渐成熟，我们转向用 OpenTelemetry Collector 处理 metrics，并积极推进 logs 的同样迁移。我们将持续从大规模运行 agent 中学习，并按需转向。我们将继续与 OpenTelemetry 社区合作，因为它持续为可观测性生态的标准化铺路。既然我们已在使用 OpenTelemetry，就能为开发者提供一个业界认可的开放标准，将遥测发送到 Sherlock.io。随着社区逐渐支持 profiling 等更新特性，我们会将其采纳到平台上，惠及我们的开发者社区。

> 💡 **译注**：Profiling 是 OTel 正在标准化的第四类信号，持续采集程序运行时栈采样，把 "函数级 CPU/内存开销" 与 traces/metrics 关联，定位热点代码。

## 致谢

这些优化与方向性调整若无众多思想领袖的参与将无法实现：

- [Premendra Singh](https://github.com/premendrasingh)
- [Peter Deng](https://github.com/newly12)
- [Aishwarya Yandapalli](https://github.com/aishyandapalli)
- [Santanu Bhattacharya](https://www.linkedin.com/in/santanubayarea)
- [John Feldmeier](https://www.linkedin.com/in/johnfeldmeier)
- [Rami El-Charif](https://www.linkedin.com/in/ramielcharif)

我们极为感激过去的 Elastic Beats 社区与现在的 OpenTelemetry 社区，感谢他们在我们为 eBay 开发者社区打造世界级可观测性产品的过程中给予的支持与合作。

Elastic 社区：

- [Monica Sarbu](https://twitter.com/monicasarbu)
- [Tudor Golubenco](https://twitter.com/tudor_g)
- [Nicolas Ruflin](https://twitter.com/ruflin)
- [Steffen Siering](https://twitter.com/ursobln)
- [Carlos Pérez-Aradros](https://twitter.com/exekias)
- [Andrew Kroh](https://twitter.com/Krohbird)
- [Christos Markou](https://www.linkedin.com/in/christos-markou-a6542ab4)
- [Jaime Soriano Pastor](https://www.linkedin.com/in/jaimesorianopastor/)

OpenTelemetry Collector 社区：

- [Tigran Nigaryan](https://github.com/tigrannajaryan)
- [Bogdan Drutu](https://github.com/bogdandrutu)
- [David Ashpole](https://github.com/dashpole)
- [Anthony Mirabella](https://github.com/Aneurysm9)
- [Juraci Paixão Kröhling](https://github.com/jpkrohling)
- [Albert Teoh](https://github.com/albertteoh)

_本文的一个版本[原载于][originally posted] eBay Tech Blog。_

[originally posted]: <https://tech.ebayinc.com/engineering/why-and-how-ebay-pivoted-to-opentelemetry/>

---

## 总结

**关键结论**

- 指标采集规模：每分钟抓取 150 万 Prometheus 端点，每秒摄取 4000 万样本
- 存储规模：Prometheus 集群存储 30 亿活跃时间序列
- 资源碎片化：每个节点独立运行 agent，固定开销累积（如 3000 节点 × 50MB = 150GB）

**行文脉络**

- 引言
- 指标插桩
- 自动发现
- 通过 DaemonSet 抓取指标的局限
- 转向集群本地抓取
- 解耦 Autodiscover
- OpenTelemetry 的到来
- 迁移

*（本段由正文结构与核心要点自动整理。）*
