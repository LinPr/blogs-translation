# 关于用 Loki 做日志聚合：5 个你不容错过的演示

> 原文标题：The lowdown on Loki for log aggregation: 5 demos you don’t want to miss
> 原文链接：https://grafana.com/blog/the-lowdown-on-loki-for-log-aggregation-5-demos-you-dont-want-to-miss/
> 发布日期：2023-06-28

---


## 核心要点

- 观众看完后能理解 Grafana Labs 内部是如何配置与运行 Loki 的（提示：我们的集群相当大，大约有 4,500 个活跃租户）
- 「这种新的索引方式实际上意味着我们可以支撑最高快 4 倍的查询，我们见过每秒处理 400GB 的处理速度，而且可以把索引大小压到过去的一小部分，」Mahmood 说
- 视频类型： GrafanaCON 2023 点播场次
- 作为一个水平可扩展、高可用、多租户的日志聚合系统，Loki 能提供的东西很多——而且随着每个新版本发布，它变得更易用、功能更丰富
- 或者想把自己的日志玩法提升到一个全新、更高级的水平？

## 导读

正打算上手日志聚合？或者想把自己的日志玩法提升到一个全新、更高级的水平？那你来对地方了。（全文分 5 个小节展开。）

---

Grafana Loki 是 Grafana Labs 开放可组合的 Grafana LGTM 栈（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）的关键组件。作为一个水平可扩展、高可用、多租户的日志聚合系统，Loki 能提供的东西很多——而且随着每个新版本发布，它变得更易用、功能更丰富。

重要的是，Loki 代表可观测性三大支柱之一。这些支柱包括指标（metrics），告诉你环境中**正在发生什么**；trace，告诉你它**发生在哪里**；以及日志，告诉你它**为什么会发生**。（我们也相信[持续 profiling 是可观测性的下一根支柱](https://grafana.com/blog/2023/03/15/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/?pg=the-lowdown-on-loki-for-log-aggregation-5-demos-you-dont-want-to-miss&plcmt=in-text)。）

除了我们的 [Loki 技术文档](https://grafana.com/docs/loki/latest//?pg=blog&plcmt=body-txt)，Grafana Labs 还提供了许多演示视频——包括[网络研讨会](https://grafana.com/videos//?pg=blog&plcmt=body-txt)与 [GrafanaCON 2023 点播场次](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)中的内容——既深入讲解 Loki 特性的基础与用例，也涉及更高级的话题，例如为高可用配置 Loki 或优化查询性能。

我们把其中一些由专家主讲的资源整理成了五个必看的视频。所以无论你是资深的 Loki 用户，还是刚刚上手这个日志聚合系统的人，放心——这份清单里总有适合你的一集。

> 💡 **译注**：这里「三大支柱 → 第四支柱」的叙述值得留意其背后的分工逻辑，它决定了你排障时的**检索顺序**：
>
> | 信号 | 回答的问题 | 成本 | 典型起点 |
> |------|-----------|------|---------|
> | Metrics | **有没有问题？**（what） | 最低，长期保留 | 告警触发，看黄金信号 |
> | Traces | **问题在哪一跳？**（where） | 中，通常采样 | 用 exemplar 从指标跳进来 |
> | Logs | **为什么错？**（why） | 最高，量大 | 定位到具体服务与时间窗后查 |
> | Profiles | **哪段代码在烧 CPU/内存？**（which code） | 中，火焰图聚合 | 确认到函数级热点 |
>
> 所以「先指标、再 trace、最后日志」不是因为日志不重要，而是因为**日志的查询成本最高**——你应该用前两者把搜索范围收窄到几十秒、一个 pod，再去 Loki 里做全文检索。直接在海量日志上做宽时间窗 grep，是 Loki 使用中最常见的性能陷阱。

## [日志与 Grafana Loki 入门](https://grafana.com/go/webinar/getting-started-with-logging-and-grafana-loki/?pg=blog&plcmt=body-txt)

- **适合谁看：** Loki 新用户——或者任何只想重温 Loki 基础知识的人
- **视频类型：** 网络研讨会
- **演讲者：** Brian Ashburn，Grafana Labs 高级解决方案工程师

在这场研讨会中，Ashburn 完美总结了 Loki 与其他日志聚合系统的区别：「它是为日志量身打造的，」他说，「但也是为开发者和运维人员构建的。」

随后他通过分享上手 Loki 的具体技巧与最佳实践来证明这一点。例如，他完整走了一遍把日志送进 Loki 的流程——无论日志来自 [Kubernetes](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)，还是来自一个十年前的、使用自定义格式的老应用。他讲解了如何存储与搜索日志，以及运行 Loki 的各种选项，包括单二进制/单体模式、微服务模式、在 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/?pg=blog&plcmt=body-txt) 上，或使用 [Grafana Enterprise Logs](https://grafana.com/docs/enterprise-logs/latest/?pg=blog&plcmt=body-txt)。

此外，Ashburn 还演示了 Loki 新增与更新的特性：从日志生成指标，以及用强大的 Prometheus 风格告警规则对日志告警。

## [Grafana Loki 必知配置项](https://grafana.com/go/webinar/logging-with-loki-essential-configuration-settings-emea/?pg=blog&plcmt=body-txt)

- **适合谁看：** 想探索配置选项的中高级 Loki 用户*（注：在看这场研讨会之前，我们强烈建议先看上面那场 Loki 入门）*
- **视频类型：** 网络研讨会
- **演讲者：** Navish Bahl，Grafana Labs 首席解决方案工程师；Kaviraj Kanagaraj，Grafana Labs 软件工程师

这场研讨会直接切入 [Loki 配置项与参数](https://grafana.com/docs/loki/latest/configuration/?pg=blog&plcmt=body-txt)的技术细节。开场先讨论把 Loki 作为单二进制运行（推荐用于较小的测试或演示环境）的配置，然后转向为高可用配置 Loki（过程中分享了大量示例配置文件）。Bahl 与 Kanagaraj 还探讨了三个组件——[共享 ring](https://grafana.com/docs/loki/latest/fundamentals/architecture/rings/?pg=blog&plcmt=body-txt)、正确路由的流量，以及共享存储——如何让 Loki 实现水平扩展。

研讨会还覆盖了如何搭建与配置常用 Loki agent，包括 [Promtail](https://grafana.com/docs/loki/latest/clients/promtail/?pg=blog&plcmt=body-txt) 与 [Docker](https://grafana.com/docs/loki/latest/clients/docker-driver/?pg=blog&plcmt=body-txt)，以及为常见存储后端配置 Loki 存储，例如文件系统存储，以及 Google Cloud Storage、AWS S3、Azure Blob Storage 上的对象存储。Loki 的 limits 与 runtime overrides 也有涉及。

观众看完后能理解 Grafana Labs 内部是如何配置与运行 Loki 的（提示：我们的集群相当大，大约有 4,500 个活跃租户）。

「这只是我们在 Loki 上做了什么的一个思路，也是你可以做什么，以及我们怎么走到那一步的说明，」Bahl 说。

> 💡 **译注**：这里提到的「共享 ring + 正确路由的流量 + 共享存储」三件套，是 Loki（以及 Mimir、Cortex 系）水平扩展的通用骨架：
>
> - **共享 ring（hash ring）** 解决「谁负责哪部分数据」。distributor 按日志流的标签哈希，在 ring 里查出该流应归属哪个 ingester；ingester 扩缩容时 ring 会重新分配 token 区间，数据随 owner 迁移。
> - **正确路由** 指查询必须能找到「当时写入的那个 ingester」，而不是随便挑一个——否则会漏数据。这就是为什么运维上强调让 Loki 各组件通过同一份 ring 配置保持一致。
> - **共享存储** 让所有组件无状态化：任何 querier 都能读到同一份对象存储，于是无状态组件可以随意扩缩容、重启不丢数据。
>
> 理解了这三点，就理解了为什么 Loki 能「水平扩展」：**状态被推进了 ring 与对象存储，组件本身尽量无状态**。

## [用 Grafana Loki 做高级查询](https://grafana.com/go/webinar/advanced-querying-with-grafana-loki-emea/?pg=blog&plcmt=body-txt)

- **适合谁看：** 想优化查询的中高级 Loki 用户
- **视频类型：** 网络研讨会
- **演讲者：** Tulayb Mahmood，Grafana Labs 高级解决方案工程师；Christian Haudum，Grafana Labs 软件工程师

这场研讨会揭示如何尽可能高效地运行 Grafana Loki，并最大化查询性能。演讲者给出了在成本效率与速度两方面优化 Loki 配置的实用建议。具体来说，他们讨论了标签选择器（label selector）、过滤器、解析器以及查询复用对提升查询性能的作用。

「这可能看起来非常显然、非常直观，然而这恰恰是人们一开始常常忽略的事：在最大化日志查询性能方面，你能控制的最大杠杆，其实是先确保你用对了标签选择器，」Mahmood 说。

研讨会还覆盖了生成指标以把日志信息做图形化呈现；即时查询（instant query）与范围查询（range query）的关键区别；以及为什么 TSDB——随 [Loki 2.8 发布](https://grafana.com/blog/2023/04/06/grafana-loki-2.8-release-tsdb-ga-logql-enhancements-and-a-third-target-for-scalable-mode/?pg=the-lowdown-on-loki-for-log-aggregation-5-demos-you-dont-want-to-miss&plcmt=in-text)正式可用（GA）的新 Loki 索引——比它之前的 BoltDB 更高效、更快、更具可扩展性。

「这种新的索引方式实际上意味着我们可以支撑最高快 4 倍的查询，我们见过每秒处理 400GB 的处理速度，而且可以把索引大小压到过去的一小部分，」Mahmood 说。

## [Loki 的新 TSDB 索引与 Grafana 如何共同提升性能、降低成本](https://grafana.com/about/events/grafanacon/2023/session/loki-new-tsdb-improve-performance-lower-costs/?pg=blog&plcmt=body-txt)

- **适合谁看：** 任何想深入 TSDB 索引的人
- **视频类型：** GrafanaCON 2023 点播场次
- **演讲者：** Kaviraj Kanagaraj，Grafana Labs 软件工程师；Travis Patterson，Grafana Labs 高级软件工程师

想搞懂新 TSDB 索引的里里外外？这场就是为你准备的。

来听 Grafana Labs 工程师、Loki 贡献者 Kavi Kanagaraj 与 Travis Patterson 讲述他们把 [Grafana Cloud Logs](https://grafana.com/docs/grafana-cloud/data-configuration/logs/?pg=blog&plcmt=body-txt)——Grafana Labs 全托管的 Loki-as-a-service 产品——切换到 TSDB 索引之后观察到的具体成本与性能改善。

例如，你会了解到受 [Prometheus TSDB 存储格式](https://prometheus.io/docs/prometheus/latest/storage/)启发的 TSDB 索引如何显著降低对象存储占用，从而在查询时消耗更少资源。

「所有索引查找的资源消耗都少了很多，这反过来让所有元数据查询跑得快得多，」Kanagaraj 说。

该场次还重点介绍了近期为 Loki 运维者带来的易用性改进，包括 stream sharding，以及为查询日志者带来的改进，包括 LogQL 表达式校验、更好的自动补全与查询拆分（query splitting）。

> 💡 **译注**：Loki 的查询是「两阶段」的，理解这一点才能理解 TSDB 索引为什么重要：
>
> - **第一阶段：索引查找**。根据标签选择器（如 `{app="api", namespace="prod"}`）在索引里查出一批匹配的**块（chunk）引用**——只查元数据，不碰日志正文。
> - **第二阶段：块扫描 + 过滤**。拿到引用后，从对象存储拉取这些 chunk，解压，再执行 `|= "error"` 这样的行过滤与解析。
>
> 关键在于：`|=`/`|~` 这类**正文过滤器不会减少第一阶段要拉的块数量**，只有标签选择器能。这就是为什么 Mahmood 说「最大的杠杆是用对标签选择器」——选错标签，第二阶段要扫的块就成倍增长。而 TSDB 索引的贡献在 stage 1：它把索引体积压缩到原来的零头（BoltDB 需要为每个流单独维护索引项），并让索引查找能并行、能按时间范围剪枝，于是「每秒 400GB 处理速度」成为可能。

## [NVIDIA 的威胁狩猎流程如何借助 Grafana 与 Loki 做大规模日志分析](https://grafana.com/about/events/grafanacon/2023/session/threat-detection-system-tds-with-loki-stack-at-nvidia/?pg=blog&plcmt=body-txt)

- **适合谁看：** 任何想了解 Loki 在安全领域前沿用例的人
- **视频类型：** GrafanaCON 2023 点播场次
- **演讲者：** Amit Singh Hora，NVIDIA 高级软件工程师；Pradeep Thalasta，NVIDIA 数据科学/ML 高级软件工程师

GPU 与 AI 软硬件领先厂商 [NVIDIA](https://www.nvidia.com/en-us/) 的安全团队开发了一套强大的威胁检测系统（Threat Detection System，TDS），用于大规模分析安全日志以发现恶意活动。这套系统的核心是什么？Grafana 与 Grafana Loki。

具体来说，该团队用 Grafana 与 Grafana Loki 分析不同数据类型，例如把网络日志与访问日志放在一起看，从而识别并快速响应可疑活动。

「我们希望能对未建立索引的安全日志做大规模搜索，让 SOC 团队可以分析、聚合、搜索安全日志，并把来自各种来源的日志做关联，从而狩猎出隐藏的威胁，」Thalasta 说。

演讲者详述了他们最终为什么选择 Grafana Loki 作为日志聚合系统（剧透：他们想要一个成本高效、开源、可扩展，并且足够灵活以集成多种云平台的方案），并分享了为规模与多租户部署及管理 Loki 的最佳实践。

最后，观众还能听到 NVIDIA 威胁狩猎项目的后续规划，包括为安全分析师与事件响应团队构建集中式告警系统。

*去看看我们全部的[网络研讨会与点播会议视频](https://grafana.com/videos/?pg=blog&plcmt=body-txt)，里面有深度演示、深入讨论、实用问答等等！*

---

## 总结

**关键结论**

- 观众看完后能理解 Grafana Labs 内部是如何配置与运行 Loki 的（提示：我们的集群相当大，大约有 4,500 个活跃租户）
- 「这种新的索引方式实际上意味着我们可以支撑最高快 4 倍的查询，我们见过每秒处理 400GB 的处理速度，而且可以把索引大小压到过去的一小部分，」Mahmood 说
- 视频类型： GrafanaCON 2023 点播场次

**行文脉络**

- [日志与 Grafana Loki 入门](https://grafana.com/go/webinar/getting-started-with-logging-and-grafana-loki/?pg=blog&plcmt=body-txt)
- [Grafana Loki 必知配置项](https://grafana.com/go/webinar/logging-with-loki-essential-configuration-settings-emea/?pg=blog&plcmt=body-txt)
- [用 Grafana Loki 做高级查询](https://grafana.com/go/webinar/advanced-querying-with-grafana-loki-emea/?pg=blog&plcmt=body-txt)
- [Loki 的新 TSDB 索引与 Grafana 如何共同提升性能、降低成本](https://grafana.com/about/events/grafanacon/2023/session/loki-new-tsdb-improve-performance-lower-costs/?pg=blog&plcmt=body-txt)
- [NVIDIA 的威胁狩猎流程如何借助 Grafana 与 Loki 做大规模日志分析](https://grafana.com/about/events/grafanacon/2023/session/threat-detection-system-tds-with-loki-stack-at-nvidia/?pg=blog&plcmt=body-txt)

*（本段由正文结构与核心要点自动整理。）*
