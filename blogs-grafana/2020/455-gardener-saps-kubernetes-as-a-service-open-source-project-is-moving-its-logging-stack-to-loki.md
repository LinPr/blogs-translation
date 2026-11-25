# SAP 的 Kubernetes-as-a-service 开源项目 Gardener，正在把日志栈迁移到 Loki

> 原文标题：Gardener, SAP’s Kubernetes-as-a-service open source project, is moving its logging stack to Loki
> 原文链接：https://grafana.com/blog/gardener-saps-kubernetes-as-a-service-open-source-project-is-moving-its-logging-stack-to-loki/
> 发布日期：2020-07-16

---

## 核心要点

- Gardener 是 SAP 主导的 Kubernetes-as-a-service 开源项目，管理着全球数千个集群，每个集群的控制面日志都由一套自动创建的日志栈收集，并通过 Grafana dashboard 暴露给终端用户。
- 旧架构是典型的 EFFK 组合（Elasticsearch + Fluentd + Fluent Bit + Kibana）加两个中间层组件，问题集中在四点：链路太长难以定位故障、Elasticsearch 这类 JVM 应用垂直扩容困难、Fluentd 资源消耗高、Grafana 与 Kibana 两套 UI 割裂。
- 新方案为每个集群的控制面单独起一个 Loki 实例，每个实例 30 GB 存储、保留两周；作者本地实测单个控制面两周日志约 10 GB，说明 30 GB 留有余量。
- 新架构用 Fluent Bit 的 Golang 插件替换 Fluentd，由插件把日志消息动态路由到正确的 Loki 实例，资源消耗相比旧的 EFFK 栈显著下降。
- 已知短板：Loki 当时没有基于容量的保留策略，30 GB 写满后即便日志只有一周也会停止摄入甚至崩溃；对应 issue 是 grafana/loki#162，尚未解决。

## 导读

这篇回答的是「一个要同时托管几千个 Kubernetes 集群的平台，为什么把日志栈从 Elasticsearch 换成 Loki」。答案不是「Loki 更新更酷」，而是四条硬约束：资源效率、安全可靠、按集群隔离的多租户、以及能动态垂直扩容——Elasticsearch 恰好在这四条上都不好办，尤其是 JVM 堆带来的垂直扩容难题。作者的方案很直接：每个集群的控制面配一个独立的 Loki 实例、30 GB 容量、两周保留，采集端用 Fluent Bit 的 Golang 插件按集群把日志路由到对应实例。读完你能拿到一份真实的迁移评估——包括他们踩到的那个坑：当时 Loki 不支持按容量淘汰旧日志，写满即停止摄入。这篇文章写于新栈即将上生产之际，属于「迁移进行中」的一手报告，不是最终复盘。

---

*Kristian Zhelyazkov 是 SAP 的开发者，参与 [Gardener](https://gardener.cloud/) 这个由 SAP 主导的 Kubernetes-as-a-service 开源项目。在这篇客座博客里，他解释了项目为什么要把日志栈迁移到 [Loki](/oss/loki?pg=gardener-saps-kubernetes-as-a-service-open-source-project-is-moving-its-logging-stack-to-loki&plcmt=in-text)。*

## 关于 Gardener

Gardener 以服务形式交付完全托管的 Kubernetes 集群，并提供一套经过完整验证的扩展框架，可适配任何可编程的云或基础设施提供商。

Gardener 的核心原则是用 Kubernetes 自身的概念来完成它的所有任务。

本质上，Gardener 是一个[扩展 API server](https://kubernetes.io/docs/tasks/access-kubernetes-api/setup-extension-api-server)，搭配一组自定义控制器。它在一个已有的 Kubernetes 集群（称为 **garden** 集群）中引入新的 API 对象，用来管理终端用户的 Kubernetes 集群（称为 **shoot** 集群）。

这些 shoot 集群通过[声明式集群规格](https://github.com/gardener/gardener/blob/master/example/90-shoot.yaml)来描述，由控制器监听；它们的控制面托管在专用的 **seed** 集群上。控制器负责把这些集群拉起来、调谐其状态、执行自动更新，并保证它们始终可用。

> 💡 **译注**：garden / seed / shoot 这三级是理解 Gardener 的关键，也是它和「一键创建集群」脚本的根本区别。garden 集群只存「期望状态」——每个 shoot 长什么样写在 API 对象里；seed 集群是真正跑控制面的地方（`kube-apiserver`、`etcd` 等 Pod 都落在这里）；shoot 是用户拿到的那一层，用户看不到自己的控制面在哪台机器上。这样分层的收益是控制面与工作负载解耦：用户集群可以缩到零、可以跨云，控制面始终由平台方统一升级和备份。代价也很直接——日志、指标、审计这些控制面数据天然产生在 seed 上，而使用者却在 shoot 那一侧看，所以每个集群都必须自带一套采集与查询链路，这正是本文要换掉的那套日志栈的由来。

## 挑战

Gardener 为 SAP 全部的开发、质量以及内部和外部生产需求，在全球管理着数千个 Kubernetes 集群。它同时也服务于其他[社区成员](https://gardener.cloud/adopter/)（[PingCAP](https://pingcap.com/blog)、[FI-TS](https://www.f-i-ts.de/blog/) 等），作为他们首选的多云编排工具。

Gardener 为每个集群提供一套自动创建并配置好的日志栈。终端用户可以通过自动创建的 Grafana dashboard 访问 `kube-apiserver`、`kube-controller-manager`、`kube-scheduler` 这类控制面组件的日志。

Gardener 集群自带针对这些集群控制面的监控与日志栈。监控栈比较直接，日志栈则更棘手，因为它必须满足这些要求：

1. 资源高效（CPU、内存）
2. 安全可靠
3. 多租户（按集群隔离）
4. 支持动态垂直扩容

## 旧的日志架构

### 局限性

1. 两个中间层组件（[Fluentd](https://www.fluentd.org/) 和 Elasticsearch）让问题追踪变得困难。
2. Elasticsearch 是一个重量级的 Java 应用，对它做动态垂直扩容非常困难。
3. Fluentd 资源消耗高。
4. 用 Grafana 做监控 UI、用 Kibana 做日志 UI，从可用性角度看并不理想。

## 我们如何用 Loki 找到更好的方案

两年前，Gardener 团队的同事参加了 KubeCon 北美站，看到了一场关于 Loki 的演讲。他们很喜欢看到的内容，并把印象带回团队。经过更多讨论和调研，我们决定开始在 Gardener 中使用 Loki。

对每个 Kubernetes 集群，Gardener 把其控制面的日志保存在一个独立的 Loki 实例里。每个 Loki 实例有 30 GB 存储，保留策略为两周。我们需要这 30 GB 足以保存控制面两周的日志。

过去一个月我用本地环境测试了 Loki，它保存一个控制面（一个 Loki 实例）的日志，运行良好。两周的日志存储大约占用 10 GB。

未来我希望 Loki 能支持基于容量的保留策略。目前，如果卷（30 GB）被写满而日志才只有一周，Loki 会崩溃，因为它无法继续摄入更多日志。如果达到这个上限时能触发最旧日志的删除会更好。（编者注：有一个[未关闭的 issue](https://github.com/grafana/loki/issues/162) 正在处理这件事。）

## Gardener 的新日志栈架构

### 改进点

1. Fluentd 被 [Fluent Bit](https://fluentbit.io/) 的 Golang 插件替代，该插件动态地把日志消息投递到正确的 Loki 实例。
2. Loki 的垂直扩容非常容易。
3. 只有一套统一的监控与日志 UI（Grafana），指标和日志都在同一个地方。我们有一个 Prometheus，它从 Loki 抓取指标。目前我们只有一条告警，用于 Up/Down。
4. 相比之前的（EFFK）栈，这套栈需要的资源（CPU、内存）少得多。

{{< figure src="/images/posts/grafana/455-gardener-saps-kubernetes-as-a-service-open-source-project-is-moving-its-logging-stack-to-loki/01-compare.svg" caption="旧 EFFK 栈与新 Loki 栈的对照：前者要经过 Fluentd 与 Elasticsearch 两层中间件才能到 Kibana，后者由 Fluent Bit 插件直接按集群路由到各自的 Loki 实例，UI 统一回 Grafana。" >}}

{{< figure src="/images/posts/grafana/455-gardener-saps-kubernetes-as-a-service-open-source-project-is-moving-its-logging-stack-to-loki/02-flow.svg" caption="新栈的日志路径：seed 集群上的控制面组件写日志，Fluent Bit 插件按 shoot 归属路由到对应 Loki 实例，Grafana 同时作为查询入口，Prometheus 反向抓取 Loki 自身的指标。" >}}

## 结论

有一个[未合并的 pull request](https://github.com/gardener/gardener/pull/2515)，用于把新的日志栈加入 Gardener 仓库。我最近在 [Gardener 的社区会议](https://youtu.be/345b8xCcB-U?t=1167)上介绍了它，大家对这些初步结果都很满意。现在我们只是在等它部署到生产环境。

## 总结

- **换栈的驱动力是运维成本，不是查询功能**：四条需求里没有一条是「更好的查询语言」，全部指向资源占用、可靠性、隔离与扩容。Elasticsearch 的 JVM 堆与集群状态让「垂直扩容」这件事在几千个集群的规模下无法线性重复，这才是真正的分水岭。
- **「每集群一个 Loki 实例」是把多租户做成了部署拓扑**：隔离靠实例边界而不是靠标签过滤，好处是故障域清晰、配额好算（30 GB / 两周），代价是实例数量随集群数量线性增长，运维上必须完全自动化。
- **容量规划要用真实数据校准**：作者本地实测单个控制面两周约 10 GB，而生产配置给到 30 GB，留了三倍余量——这个数字比任何「够用」的判断都可靠，因为它来自同一套组件与同一类日志。
- **当时的 Loki 没有按容量驱逐的能力**：卷写满即停止摄入，需要人工介入。原文提到 issue #162，说明这是个已知缺口；如果你要在今天做类似方案，先确认所用版本的 retention 配置是否已支持 `retention_period` 与容量阈值的组合。
- **UI 统一的价值常被低估**：旧栈里 Grafana 看指标、Kibana 看日志，排一次故障要在两个系统间对照时间戳；新栈把两者放在同一个时间轴上，这也是「减少一个中间层」之外最直接的体验收益。
- 一句话：这是把「按集群隔离的日志」当成纯运维问题、用更轻的组件重新解一遍的案例。
