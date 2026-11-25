# CERN 如何用 Grafana 和 Mimir 监控全球最大的计算网格

> 原文标题：How CERN uses Grafana and Mimir to monitor the world's largest computer grid
> 原文链接：https://grafana.com/blog/how-cern-uses-grafana-and-mimir-to-monitor-the-worlds-largest-computer-grid/
> 发布日期：2025-01-03

---


## 核心要点

- WLCG 延伸到 42 个国家的 170 个研究所和大学，合计基础设施达到 140 万个计算核心、1.5 EB 可用存储，每天运行 200 万个任务，全球传输速率达 260 GB/s
- 70 个组织里有 5,000 多位 Grafana 用户，创建了 2,700 多个 dashboard 和 680 条告警规则，可以说，「我们的用户很喜欢它，」Tsvetkov 说
- 在有 8000 万个活跃序列的情况下，他们发现 Mimir 能够扩展以满足需求
- 按他们的估算，这些租户本可以容纳 1.5 亿个活跃序列，每秒处理约 2,000 次查询
- 2016 年，CERN 采用 Grafana 作为其主要监控界面，以解决这个问题

## 导读

欧洲核子研究组织（CERN）以运营[全球最大的粒子加速器](https://home.web.cern.ch/science/accelerators/large-hadron-collider)闻名，但你知道 CERN 同时也是全球最大计算网格的核心吗？而这种前所未有的计算需求，也带来了相当可观的可观测性需求。（全文分 2 个小节展开。）

---

CERN 在瑞士日内瓦附近的园区运营着两个数据中心，包括 11,000 台服务器、470,000 个核心和 380 PB 归档数据。但 CERN 还想让全世界的科学家都能分析这些数据，这就是他们协调全球大型强子对撞机计算网格（WLCG）的原因。WLCG 延伸到 42 个国家的 170 个研究所和大学，合计基础设施达到 140 万个计算核心、1.5 EB 可用存储，每天运行 200 万个任务，全球传输速率达 260 GB/s。

换句话说，这是*非常*多的数据。

「当然，这样的基础设施需要监控，这就轮到监控服务出场了，我们的主要职责是监控数据中心、WLCG，以及我们 IT 部门运行的服务，」CERN 资深计算工程师 Nikolay Tsvetkov 说。

CERN 使用 Grafana 和 Grafana Mimir 作为可扩展、容错栈的一部分，确保依赖 WLCG 的 12,000 位物理学家都能拿到他们需要的数据。

「Grafana 对 CERN 的监控服务至关重要，它提供了非常多有用的 dashboard，也提供了告警功能，」Tsvetkov 说，并指出最近加入的 Grafana Mimir「补上了」他们 Prometheus 架构中缺失的那一块。

Tsvetkov 在 CERN 的 IT 监控与数据流服务团队工作，同时担任其监控可视化工具的服务经理。他[在 GrafanaCON 2024 上分享了自己的经验](https://grafana.com/events/grafanacon/2024/cern-monitors-largest-computing-grid-with-grafana-and-mimir/?pg=blog&plcmt=body-txt)，重点讲述 Grafana 与 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 如何帮助 CERN 和 WLCG 在真正巨大的规模上运行。

> 想在 GrafanaCON——我们全年最大的社区大会——上讲你的故事吗？我们正在[寻找讲者，分享](https://pretalx.com/grafanacon-2025/)他们使用 Grafana、自建插件、精彩 dashboard 等的真实经验。这是一个由社区驱动的会议，聚焦于你最爱的可视化工具、它的数据源插件大帐篷，以及周边的开源生态——Prometheus、Loki、OpenTelemetry、Mimir 等等。

## CERN 如何用 Grafana 可视化数据

Tsvetkov 的团队监控约 15,000 台主机，每秒接收约 85,000 条文档，相当于每天存储 3.3 TB 数据。

「要监控的服务如此之多，当然给我们带来了一些挑战，」Tsvetkov 说。「第一个挑战是我们从异构数据源获取数据。我们必须统一获取这些数据的方式，才能应对。」

2016 年，CERN 采用 Grafana 作为其主要监控界面，以解决这个问题。如今，70 个组织里有 5,000 多位 Grafana 用户，创建了 2,700 多个 dashboard 和 680 条告警规则，可以说，「我们的用户很喜欢它，」Tsvetkov 说。「当然，他们创建了很多 dashboard，但我们发现 Grafana 作为统一数据源相当有用。」

这是因为 Grafana 提供了一个代理层，CERN 的一些系统通过 Grafana API 访问 Grafana 数据源中的数据。「它实际上隐藏了数据源背后各种数据库的复杂度，」Tsvetkov 说。

下图示意 Grafana 在这个架构中扮演的「统一入口」角色：

```
   CERN 各类系统 / 脚本 / 用户的自动化
              │  （统一走 Grafana API）
              ▼
   ┌────────────────────────────────────────┐
   │           Grafana（代理层）            │
   │  dashboard · 告警 · 数据源 API         │
   └───┬──────────┬──────────┬──────────┬───┘
       ▼          ▼          ▼          ▼
  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
  │Promethe│ │ Mimir  │ │InfluxDB│ │ 其他   │
  │us      │ │长期存储│ │        │ │ 数据源 │
  └────────┘ └────────┘ └────────┘ └────────┘
       ▲
       │ 异构后端对上层不可见
       └─ 上层只需认识 Grafana 数据源模型
```

他们的 Grafana 部署分为两部分：一个是任何人都能访问的公共实例（部署在两个 VM 上，位于不同可用区的负载均衡器之后），另一个是位于 CERN SSO 之后的私有实例（多组织，六台服务器位于 DNS 负载均衡器之后，VM 分布在三个可用区）。

管理这么多 dashboard 会带来运维挑战，所以他们依赖 Grafana 的[组织（organizations）](https://grafana.com/docs/grafana/latest/administration/organization-management/?pg=blog&plcmt=body-txt)功能。公共组织需要对所有 Grafana 用户可用，因此 Tsvetkov 的团队跑一些脚本定期同步。私有组织主要供服务经理使用，这些经理可以灵活决定谁应该有访问权限。

连插件管理都变简单了：虽然物理学家过去常为 Grafana 编写自定义插件，但近几年这已不成问题。「Grafana 变成了一个越来越完整的产品，我们需要的几乎都能开箱即用，」Tsvetkov 说。

## Grafana Mimir：缺失的那一块

从一开始，团队就意识到他们的栈缺少一项能力：为希望集成 Prometheus 指标长期存储的用户提供支持。他们在 2020 年开始做方案，用 InfluxDB 作后端，但很快就清楚它未来难以扩展，Tsvetkov 说。他们最终把注意力转向 Mimir——我们用于长期存储的水平可扩展、高可用、多租户 TSDB——并开始测试它是否适合自己的用例。

在有 8000 万个活跃序列的情况下，他们发现 Mimir 能够扩展以满足需求。

「我们还喜欢的一点是，你可以在不同组件上分别扩展——要么在摄入端，要么在查询端，」Tsvetkov 说。「Mimir 还提供了很大的灵活性，多租户、能从不同用户获取数据，这让我们可以把所有数据整合到单一存储中。」

他们在 2023 年启动了一个试点服务，运行在 Kubernetes 部署上，共 49 个节点，其中 46 个工作节点提供超过 1.2 TB 内存和 730 个 CPU 核心，还针对不同硬件需求配置了不同节点组。他们还用 Amazon S3 作为对象存储，默认保留 40 天。

在 Mimir 中，他们运行着 29 个租户，产生 3000 万个活跃序列。按他们的估算，这些租户本可以容纳 1.5 亿个活跃序列，每秒处理约 2,000 次查询。

结果是，「现在 Mimir 已经很好地集成进流水线了，」Tsvetkov 说。

```
   Prometheus 抓取（15,000 台主机 / 85,000 文档每秒）
              │ remote_write
              ▼
   ┌─────────────────────────────────────────────┐
   │ Grafana Mimir（K8s，49 节点）               │
   │ ┌─────────┐  ┌─────────┐  ┌──────────────┐  │
   │ │distribu-│─▶│ingester │─▶│ store-gateway│  │
   │ │tor      │  │         │  │              │  │
   │ └─────────┘  └────┬────┘  └──────┬───────┘  │
   │                   ▼              ▼          │
   │             ┌──────────────────────────┐    │
   │             │ Amazon S3（40 天保留）   │    │
   │             └──────────────────────────┘    │
   │  29 租户 · 3,000 万活跃序列                 │
   │  容量上限约 1.5 亿序列 / 2,000 QPS          │
   └──────────────────────┬──────────────────────┘
                          │ PromQL
                          ▼
                   ┌──────────────┐
                   │   Grafana    │  dashboard + 告警
                   └──────────────┘
```

展望未来，CERN 还在考虑更多开源工具，包括 OpenTelemetry 和用于 tracing 的 Grafana Tempo。

但无论计算网格变得多大，他们基础设施的地基都牢牢扎在 Grafana 上。

「它从架构之初就和我们在一起，」Tsvetkov 说，「而且我们一直都很乐意用 Grafana。」

> 💡 **译注**：CERN 这个案例有两个数字特别值得琢磨。一是「29 个租户产生 3,000 万活跃序列，但估算可容纳 1.5 亿」，也就是当前负载只有容量的 20%——这说明他们按峰值预留了大量余量，对科研基础设施而言是合理的（不能因为监控系统自身OOM 而丢失实验数据）。二是「分别扩展摄入端和查询端」这个能力，它正是 Mimir 相比单机 Prometheus 的核心差异：Prometheus 的抓取与查询是同一个进程紧耦合的，而 Mimir 把 distributor/ingester/store-gateway 拆开，于是负载特征完全不同的两种操作（写入持久、查询突发）可以各自扩容。另外注意他们用 InfluxDB 作后端的早期尝试——问题不在 InfluxDB 本身，而在于 Prometheus remote_write 的序列基数模式（每条序列一个独立的时间线，而非按标签共享列）与 InfluxDB 的数据模型并不吻合，规模一上来就会撞墙。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

---

## 总结

**关键结论**

- WLCG 延伸到 42 个国家的 170 个研究所和大学，合计基础设施达到 140 万个计算核心、1.5 EB 可用存储，每天运行 200 万个任务，全球传输速率达 260 GB/s
- 70 个组织里有 5,000 多位 Grafana 用户，创建了 2,700 多个 dashboard 和 680 条告警规则，可以说，「我们的用户很喜欢它，」Tsvetkov 说
- 在有 8000 万个活跃序列的情况下，他们发现 Mimir 能够扩展以满足需求

**行文脉络**

- CERN 如何用 Grafana 可视化数据
- Grafana Mimir：缺失的那一块

*（本段由正文结构与核心要点自动整理。）*
