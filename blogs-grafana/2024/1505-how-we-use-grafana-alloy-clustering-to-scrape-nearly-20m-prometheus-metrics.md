# 我们如何用 Grafana Alloy 聚类抓取近 2000 万条 Prometheus 指标

> 原文标题：How we use Grafana Alloy clustering to scrape nearly 20M Prometheus metrics
> 原文链接：https://grafana.com/blog/how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics/
> 发布日期：2024-06-06

---


## 核心要点

- 这个系统就是基于 Alloy 集群构建的，截至本文写作时，它在我们 Grafana Cloud 提供的所有 region 里承载了高达 1950 万条活跃 series（指标）
- 3. 实现了迁移工具，可以把成组的任务通过新路径提供给 Alloy，随后再删除那些跑在 Grafana Agent scraping service 上的副本
- 1. 我们确保迁移之前 API 已被配置为把所有新建任务提供给已部署的 Alloy 节点
- 2. 零个或多个受支持的 Alloy 组件被配置为启用聚类，详见下面链接
- 2. 运维那份额外的持久化层 etcd 绝非易事，而任何配置与交互复杂的软件系统，都会承担相应的导致故障的配置错误与交互错误

## 导读

如果你有兴趣为自己的高可用或水平扩展运行一个 Grafana Alloy 集群，那你来对地方了。因为我们已经用自家的 agentless exporters 系统这么做了——它让你无需在自有基础设施上运行任何应用，就能从 Amazon CloudWatch 等提供方抓取数据。这个系统就是基于 Alloy 集群构建的，截至本文写作时，它在我们 [Grafana Cloud 提供的所有 region](https://grafana.com/docs/grafana-cloud/account-management/regional-availability/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text) 里承载了高达 1950 万条[活跃 series](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/understand-your-invoice/metrics-invoice/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text#active-series)（指标）。（全文分 6 个小节展开。）

---

我们对它满足扩展需求的方式相当满意，所以想分享一点经验。本文中，我们细看 Alloy 聚类如何工作、如何与 agentless exporters 配合使用（本例中用于查询 Amazon CloudWatch），以及它如何简化 Grafana Cloud 中的抓取任务。

下图示意 agentless exporters 的整体拓扑：

```
  ┌──────────────────────────────┐
  │ Grafana Cloud API            │
  │  · 持久化抓取任务配置        │
  │  · 以 Alloy 配置格式暴露     │
  └──────────────┬───────────────┘
                 │ HTTP（各节点周期性拉取）
     ┌───────────┼───────────┐
     ▼           ▼           ▼
  ┌───────┐  ┌───────┐  ┌───────┐
  │Alloy 1│  │Alloy 2│  │Alloy N│   ← gossip 协议协调成员与任务归属
  └───┬───┘  └───┬───┘  └───┬───┘
      │          │          │
      └──────────┼──────────┘
                 ▼
        ┌────────────────────┐
        │ agentless exporter │  查询 CloudWatch（含元数据关联、聚合）
        └─────────┬──────────┘
                  ▼
        ┌────────────────────┐
        │ Grafana Cloud      │
        │ Metrics (Prometheus)│
        └────────────────────┘
```

## 什么是 Grafana Alloy 聚类？

[Grafana Alloy](https://github.com/grafana/alloy) 是我们的开源 OpenTelemetry Collector 发行版，内置 Prometheus pipeline，并支持指标、日志、trace 与 profiling。它的一大出色特性是聚类能力：你可以用它把一组 [Prometheus 抓取任务](https://prometheus.io/docs/concepts/jobs_instances/)配置并分发到一个 Alloy 节点集群上。这个集群随后能通过[基于 gossip 的协议](https://en.wikipedia.org/wiki/Gossip_protocol)协调集群成员与任务归属，与我们其他以分布式系统实现、[此前也这么做](https://grafana.com/blog/2020/03/25/how-were-using-gossip-to-improve-cortex-and-loki-availability/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text)过的 Grafana Cloud 产品类似。

Grafana Cloud 的 agentless exporters 是为 Grafana Cloud 基础设施开发、并在其上运行的[特殊集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/?pg=blog&plcmt=body-txt)。这些集成直接在 Grafana Cloud 上配置，运行在我们自己托管的 Alloy 集群上，因此你无需在自己的基础设施上部署 Alloy 或 exporter 就能使用它们。目前，agentless exporters 已覆盖 [AWS Observability CloudWatch 指标](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/aws/cloudwatch-metrics/?pg=blog&plcmt=body-txt)、[Confluent Cloud](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-confluent-cloud/?pg=blog&plcmt=body-txt) 与 [Metrics Endpoint](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-metrics-endpoint/?pg=blog&plcmt=body-txt)。

## Alloy 聚类如何工作

本节聚焦于启用聚类、并向集群提供可操作组件所需的 Alloy 配置。

以最基本的形式启用聚类有两部分：

1. Alloy 二进制需要以 `cluster.enabled` 标志为 true 运行。这可以在 [CLI 参数](https://grafana.com/docs/alloy/latest/reference/cli/run/?pg=blog&plcmt=body-txt)中完成，也可以通过 [Kubernetes Helm chart](https://grafana.com/docs/alloy/latest/tasks/configure-alloy-clustering/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text#configure-alloy-clustering-with-helm-chart/?pg=blog&plcmt=body-txt)完成，取决于你在什么基础设施上运行 Alloy。CLI 参数文档还描述了另外几个集群相关标志，如果你想自定义集群网络设置可能需要用到。这一部分把集群建立到基础状态，以便任何集群化组件能在 Alloy 节点之间被分发。
2. 零个或多个受支持的 Alloy [组件](https://grafana.com/docs/alloy/latest/concepts/components/?pg=blog&plcmt=body-txt)被[配置为启用聚类](https://grafana.com/docs/alloy/latest/concepts/clustering/?pg=blog&plcmt=body-txt#target-auto-distribution)，详见下面链接。这一部分才真正让工作在 Alloy 节点之间被分发。

- [loki.source.kubernetes](https://grafana.com/docs/alloy/latest/reference/components/loki.source.kubernetes/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text#clustering-block)
- [loki.source.podlogs](https://grafana.com/docs/alloy/latest/reference/components/loki.source.podlogs/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text)
- [prometheus.operator.podmonitors](https://grafana.com/docs/alloy/latest/reference/components/prometheus.operator.podmonitors/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text)
- [prometheus.operator.servicemonitors](https://grafana.com/docs/alloy/latest/reference/components/prometheus.operator.servicemonitors/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text)
- [prometheus.scrape](https://grafana.com/docs/alloy/latest/reference/components/prometheus.scrape/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text)
- [pyroscope.scrape](https://grafana.com/docs/alloy/latest/reference/components/pyroscope.scrape/?pg=blog&plcmt=body-txt)

下面是我们基础 Alloy 配置大致的样子的一个小例子，使用 [UTF-8 文本文件格式](https://grafana.com/docs/agent/latest/flow/concepts/config-language/files/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text)：

```hcl
import.http "pipelines" {
  url = "https://api/pipelines"
  // 通常希望把它设得比 poll_timeout 更大
  poll_frequency = "120s"
  // 设为提供配置的 HTTP 服务器的写超时
  poll_timeout = "90s"
  arguments {
    api_url_base = "https://api"
  }
}
```

基础配置中的这个块告诉 Alloy 从 HTTP 服务器获取并执行动态生成的配置块。API 的纯文本响应体大致长这样：

```hcl
argument "api_url_base" {}

discovery.http "cloudwatch" {
  url = format("%s/targets/cloudwatch", argument.api_url_base.value)
}

prometheus.scrape "cloudwatch" {
  clustering {
    enabled = true
  }
  targets = discovery.http.cloudwatch.targets
  forward_to = [prometheus.remote_write.cloudwatch.receiver]
  // 我们使用抓取指标时的时间戳，
  // 而不是指标自身报告的时间戳。
  // 这有助于告警查询。
  honor_timestamps = false
}

prometheus.remote_write "cloudwatch" {
  endpoint {
    url = "https://grafana-cloud-metrics/api/prom/push"
  }
}

// 这个哈希由 API 生成，可帮助排查问题，
// 例如判断每个 Alloy 实例是否都使用了同一版配置。
output "pipelines_hash" {
  value = "c06d59a8dc5629d7457a9aa7cff36f46"
}
```

每个 Alloy 集群节点必须收敛到完全相同的配置，集群才能在彼此之间分发 [prometheus.scrape](https://grafana.com/docs/alloy/latest/reference/components/prometheus.scrape/?pg=blog&plcmt=body-txt) 组件。抓取组件会被分配到某个特定集群节点，并通过 [discovery.http](https://grafana.com/docs/alloy/latest/reference/components/prometheus.scrape/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text#set-up-scrape-jobs-for-blackbox-exporter-targets/?pg=blog&plcmt=body-txt) 块检索到的 exporter 配置 JSON 数组，周期性地从 agentless exporter 采集指标。我们让 API 计算前述其余配置块的哈希，这样就可以通过 [debug UI](https://grafana.com/docs/alloy/latest/tasks/debug/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text) 比较 API 提供的内容与各 Alloy 实例中配置的内容，从而发现配置传播问题。

## 深入看看 Grafana Cloud agentless exporters

接下来，我们以 [AWS Observability app](https://grafana.com/solutions/cloud-monitoring-aws/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text) 为例，深入看看 agentless exporter 是什么。把指标数据从 AWS 送进 Grafana Cloud [有多种可选方式](https://grafana.com/blog/2024/05/22/how-to-visualize-amazon-cloudwatch-metrics-in-grafana/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text)，而 AWS Observability 运行在 Grafana Labs 运营的 Alloy 集群上。如果我们看用当前 Alloy 集群系统创建 CloudWatch 指标抓取任务的高层流程，大致是这样：

一切从 Grafana Cloud API 开始，它帮你管理与持久化托管的抓取任务配置，并以 Alloy 的配置格式通过 HTTP 提供这些配置。然后是 Grafana Alloy 集群，其中每个节点周期性地从 API 拉取任务集，并与其他节点通信和/或使用通信结果，决定自己该运行哪些抓取任务。每个抓取任务按固定时间间隔运行：以特定的查询时间范围、要拉取的指标，以及要在这些指标上执行的聚合函数调用 exporter。

exporter 可能负责执行复杂的元数据操作，例如确定近期数据中实际存在哪些指标，或把特定时间序列与厂商专有的资源标识符关联起来。关于元数据关联的更多内容，请阅读[近期博客中关于 CloudWatch 数据保真度的章节](https://grafana.com/blog/2024/05/22/how-to-visualize-amazon-cloudwatch-metrics-in-grafana/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text#data-fidelity)。

## Alloy 聚类如何改进 Grafana Agent 的 scraping service

如今「Alloy 集群从 Grafana Cloud API 异步拉取抓取任务配置」这件事，过去是 Grafana Cloud API 向所谓的 [Grafana Agent scraping service](https://grafana.com/docs/agent/latest/static/configuration/scraping-service/?pg=blog&plcmt=body-txt) 做有状态推送，并依赖一个 etcd 集群。

Grafana Agent scraping service 要求把集群成员状态以及抓取配置本身都存到 etcd 或 Consul 这样的分布式 KV 存储中。结果就是，Grafana Cloud API 除了自己的持久化层之外，还必须以 Agent 的 YAML 配置格式，通过 [Grafana Agent 的 Config Management API](https://grafana.com/docs/agent/latest/static/api/?pg=blog&plcmt=body-txt#config-management-api-beta) 把每一份配置持久化一遍。

这种做法有两大缺点：

1. 额外的持久化层会让系统暴露在数据一致性方面的复杂故障模式中，也就是所谓的[双写问题（dual write problem）](https://medium.com/@the_nick_morgan/event-driven-design-the-dual-write-problem-07bbef584376)。
2. 运维那份额外的持久化层 etcd [绝非易事](https://etcd.io/docs/latest/op-guide/)，而任何配置与交互复杂的软件系统，都会承担相应的[导致故障的配置错误与交互错误](https://grafana.com/blog/2020/04/07/how-a-production-outage-in-grafana-clouds-hosted-prometheus-service-was-caused-by-a-bad-etcd-client-setup/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text)。

Alloy 的聚类特性通过其 import 配置组件彻底消除了这两个问题——这些组件让动态 Alloy 配置可以从远端来源获取。具体来说，我们主要使用 [import.http](https://grafana.com/docs/alloy/latest/reference/config-blocks/import.http/?pg=blog&plcmt=body-txt) 组件，它让我们把 Alloy 节点配置为调用 Grafana Cloud API，以生成最新的一组抓取任务配置。

下图对比新旧两套架构：

```
  旧：Agent scraping service              新：Alloy clustering
  ┌──────────────┐                        ┌──────────────┐
  │Cloud API     │                        │Cloud API     │
  │ (双写)       │                        │ (仅自身持久化)│
  └──┬────────┬──┘                        └──────┬───────┘
     │        │ push                            │ HTTP 拉取
     ▼        ▼                                 ▼
  ┌──────────────┐                        ┌──────────────┐
  │ etcd / Consul│                        │ Alloy 集群   │
  │ 成员+配置    │                        │ gossip 协调  │
  └──────┬───────┘                        └──────┬───────┘
         ▼                                       ▼
  ┌──────────────┐                        ┌──────────────┐
  │ Agent 节点   │                        │ Alloy 节点   │
  └──────────────┘                        └──────────────┘
  额外持久化层 + 双写风险                 无额外持久化层
```

## 迁移到 Alloy 聚类

为了把 Alloy Clustering 作为唯一为客户抓取指标的系统，我们必须从 Grafana Agent 及其 scraping service 特性上迁走。现在 scraping service 特性在 Grafana Agent 中处于 beta 阶段，而 Agent 本身已废弃，所以我们预计不会有很多人需要走一遍完全相同的操作。不过我们还是想给出一个总体概览，让你感受一下从 Grafana Agent 迁移到 Alloy 是什么样子。

在高层面上，我们必须改造 Grafana Cloud API，让它不再把抓取任务配置写进 Agent scraping service 的 etcd 存储，而是把这些配置提供给 Alloy 拉取。

迁移的准备工作大致如下：

1. 为 Grafana Cloud API 插桩了新的路径，以便把 [prometheus.scrape](https://grafana.com/docs/alloy/latest/reference/components/prometheus.scrape/?pg=blog&plcmt=body-txt) 与 [prometheus.remote_write](https://grafana.com/docs/alloy/latest/reference/components/prometheus.remote_write/?pg=blog&plcmt=body-txt) 组件作为 Alloy [module](https://grafana.com/docs/alloy/latest/concepts/modules/?pg=blog&plcmt=body-txt) 提供，从而让 Alloy 能获取并运行它们。
2. 为 API 与持久化的抓取任务数据加了标志位，用于判断某个任务是否应通过新路径提供。
3. 实现了迁移工具，可以把成组的任务通过新路径提供给 Alloy，随后再删除那些跑在 Grafana Agent scraping service 上的副本。
4. 部署新的 Alloy 节点以匹配目标容量。

   - 这些 Alloy 节点配置了指向相关 Grafana Cloud API 路径的 [import.http](https://grafana.com/docs/alloy/latest/reference/config-blocks/import.http/?pg=blog&plcmt=body-txt) 块，并设置了 `cluster.enabled` 运行标志。
   - 通过一些初步测试，我们发现在相同的抓取任务负载下，Alloy 聚类节点的资源需求与 Agent scraping service 节点大致相同。

实际迁移大致如下：

1. 我们确保迁移之前 API 已被配置为把所有新建任务提供给已部署的 Alloy 节点。
2. 然后运行迁移工具：先迁移小批量的小任务（按总活跃 series 判定），接着对剩余小任务做越来越大的批量。最后，我们小心翼翼地一点点啃掉最大的任务，直到全部完成。
3. 迁移后立刻见效，不过为了保险，我们仍给每一批迁移留了至少几天的观察期（bake time）。之后拆掉旧基础设施、移除已无用 Agent 节点，就结束了。

## 今天就开始用 Alloy

上手 Alloy 的聚类特性很容易，把全部生产抓取任务迁过来也不难。借助 gossip 协议，Alloy 让我们可以为自己的服务需求选择存储层组件，而无需担心额外的持久化要求。我们只需要以 Alloy 的文本文件格式输出配置，用 [Go 的 template 包](https://pkg.go.dev/text/template)实现起来很直接。

希望你们用 Alloy 用得和我们一样开心！可以从这些博客与文档入手：

- 阅读[这篇近期博客](https://grafana.com/blog/2024/05/22/how-to-visualize-amazon-cloudwatch-metrics-in-grafana/?pg=how-we-use-grafana-alloy-clustering-to-scrape-nearly-20m-prometheus-metrics&plcmt=in-text)，了解在 Grafana 中可视化 Amazon CloudWatch 指标的各种方案。
- 关于上手与日常使用 Alloy 的最新信息，请参阅[我们的文档](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)。
- 如果你特别关注 Alloy 聚类，可以在[这个文档页](https://grafana.com/docs/alloy/latest/concepts/clustering/?pg=blog&plcmt=body-txt)找到最新内容。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：Alloy 聚类与 Prometheus 的 `hashmod` 分片有本质区别：`hashmod` 在配置文件里静态写死「第几片抓哪些 target」，扩缩容时必须重新生成配置并 reload；而 Alloy 用 gossip 协议在运行时完成成员发现与 target 归属协商，新节点加入后自动接管一部分 target，无需改动配置。前提是所有节点必须运行完全相同的配置——这正是文末用 `pipelines_hash` 做校验的原因。

---

## 总结

**关键结论**

- 这个系统就是基于 Alloy 集群构建的，截至本文写作时，它在我们 Grafana Cloud 提供的所有 region 里承载了高达 1950 万条活跃 series（指标）
- 3. 实现了迁移工具，可以把成组的任务通过新路径提供给 Alloy，随后再删除那些跑在 Grafana Agent scraping service 上的副本
- 1. 我们确保迁移之前 API 已被配置为把所有新建任务提供给已部署的 Alloy 节点

**行文脉络**

- 什么是 Grafana Alloy 聚类？
- Alloy 聚类如何工作
- 深入看看 Grafana Cloud agentless exporters
- Alloy 聚类如何改进 Grafana Agent 的 scraping service
- 迁移到 Alloy 聚类
- 今天就开始用 Alloy

*（本段由正文结构与核心要点自动整理。）*
