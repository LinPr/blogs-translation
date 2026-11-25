# 开放标准、更低成本、集中式可观测性：FalconX 为何迁到 Grafana Cloud

> 原文标题：Open standards, lower costs, and centralized observability: Why FalconX moved to Grafana Cloud
> 原文链接：https://grafana.com/blog/open-standards-lower-costs-and-centralized-observability-why-falconx-moved-to-grafana-cloud/
> 发布日期：2024-12-28

---


## 核心要点

- 可以实话说，我们立刻省了 40%
- 我甚至觉得它连整体 metrics 的 5% 或 10% 都砍不掉，但现在我看到它砍掉了 40% 甚至更多
- 除 Kubernetes 之外，我们还需要一个平台，能支持跨集群的其他工具与插件，提供各种插件支持，并为一切提供单一视图（single pane of glass）
- 但 Grafana 团队一路支持我们，并设计了渐进式路径——逐步迁移工作负载、逐月看到结果——这让大家有了全面切换的信心
- 他觉得开源工具与 FalconX 的理念契合，也看到了统一到一个平台上所能节省的时间与金钱

## 导读

当在美国、欧洲和亚洲都设有办公室的加密资产主经纪商 [FalconX](https://www.falconx.io/) 需要从专有可观测性服务商迁走时，DevOps 经理 Vaibhav Krishna 清楚地知道该找谁。

---

在上一份工作中，Vaibhav 在 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 的早期就用过 Grafana，此后他一直关注 Grafana Labs 产品线的成长。他觉得开源工具与 FalconX 的理念契合，也看到了统一到一个平台上所能节省的时间与金钱。他想要一个能随业务扩展的平台（他们每月摄入 15 TB 日志，而且还在增长），能在安全与合规上帮到他们，能适配现代软件开发流程——同时把他们团队从「自己维护这套东西」的负担中解放出来。

Vaibhav 最近与 Grafana Labs 聊了谈 FalconX 为什么迁到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)——这个过程在一个月内完成，并立刻换来 40% 的成本节省——以及这个全托管平台如何满足了他们的全部要求。

**首先，请讲讲你为什么决定用 Grafana Cloud。**

原因很多。第一，我们当时的方案非常贵。第二，我们想扩大规模。我们做加密交易与融资——这是个不断演进的市场，需求会变化、增长是指数级的，但我们的监控基础设施无法随之扩展。我们想要更「即插即用」、易维护的东西。我们不想承担自己管理可观测性方案的麻烦。

我们的目标是找到能与我们大部分应用所在的 Kubernetes 无缝集成的方案。除 Kubernetes 之外，我们还需要一个平台，能支持跨集群的其他工具与插件，提供各种插件支持，并为一切提供单一视图（single pane of glass）。

**开放标准在你们的决策中也很重要吗？**

是的，这对我和我们团队都很重要。我们不接受封闭式方案，因为我们希望对数据和安全性有实时可见性。

而且从工程/DevOps 的角度看，开放标准领域正在发生很多非常好的事情。不只是 Grafana，而是整个开源工具生态——以我的经验，开源技术更有成果。如果你用的是闭源工具、集成又不好，那必然会成为痛点。考虑到我们对组织和部门的成长有明确的方向性愿景，我们非常专注于开源方案。

**你在上一份工作中用过 Grafana，但其他人都同样愿意跟进吗？**

迁移到新技术栈从来不容易。我们做了不少调研，也花时间争取内部支持，尤其是外面有那么多传统的名牌工具。向 C-level 高管推销也是个挑战，因为有些人来自 Google 这类公司，习惯了完全不同的方案。除此之外，有时投资伙伴或其他方也会提出替代方案。但 Grafana 团队一路支持我们，并设计了渐进式路径——逐步迁移工作负载、逐月看到结果——这让大家有了全面切换的信心。

**那你最终是怎么说服他们的？**

我想是 Grafana 功能集的演进——它已经不是我早期用的那个 Grafana 了。演进很大，成熟度很高。如果你看路线图，会发现它不只盯着 metrics，而是对可观测性采取整体性方法。

**换成 Grafana Cloud 后你们省到钱了吗？**

可以实话说，我们立刻省了 40%。

**那功能呢？有时候你换到便宜 40% 的地方，产品体验也差了 40%。**

我们没看到任何性能下降。我认为这笔成本很大一部分是靠日志砍下来的。日志是降本的关键。相比 Loki，OpenSearch 非常贵。我们的 metrics 还在 Datadog 上，如果全量切换过去，用 Grafana Cloud 肯定还能再省一些。但我认为在 Loki 上能省更多，因为它的索引方式和数据存储方式。

下图对比了迁移前后的变化：

```
       迁移前                              迁移后
 ┌──────────────────┐              ┌──────────────────────────┐
 │ 专有可观测性平台 │              │ Grafana Cloud            │
 │ （昂贵、难扩展） │              │ ┌────────┐ ┌───────────┐ │
 ├──────────────────┤              │ │ Loki   │ │ Mimir     │ │
 │ OpenSearch       │  ──迁移──▶   │ │ 日志   │ │ metrics   │ │
 │ （日志，很贵）   │   1 个月     │ └────────┘ └───────────┘ │
 ├──────────────────┤              │ ┌────────┐ ┌───────────┐ │
 │ Datadog          │              │ │ Tempo  │ │Alerting + │ │
 │ （部分 metrics） │              │ │ trace  │ │ IRM       │ │
 └──────────────────┘              │ └────────┘ └───────────┘ │
                                   │ 单一数据源、单一运维面   │
 成本基准 100%                     └──────────────────────────┘
                                         成本 ≈ 60%
```

**我了解到你们还用了 [Adaptive Metrics](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/metrics-costs/control-metrics-usage-via-adaptive-metrics/?pg=blog&plcmt=body-txt)——我们用于识别并消除未使用时间序列的基数优化功能。**

我一开始对 Adaptive Metrics 的效果非常怀疑。那次销售电话里，不管给的是什么合同，我对里面的 metrics 估算都没信心，因为 Adaptive Metrics 的收益也是在那边算出来的。当他说「Adaptive Metrics 能砍掉这么多」时，我完全不信。我甚至觉得它连整体 metrics 的 5% 或 10% 都砍不掉，但现在我看到它砍掉了 40% 甚至更多。现在我对 Adaptive Metrics 的表现非常满意。

**那你试过 [Adaptive Logs](https://grafana.com/blog/2024/09/24/introducing-adaptive-logs/?pg=blog&plcmt=body-txt) 了吗？**

现在我特别期待用 Adaptive Logs。

**你现在的体验和在上一家公司用的 Grafana 相比如何？**

我喜欢 Grafana 成熟起来的样子。从最终用户角度看，我很喜欢它的产品与方向。它从 metrics 开始，然后是 logs，再到 traces；接着你可以加入其他指标、把所有 signal 都纳进来。后来有了 Grafana Alerting、IRM，现在是 Frontend Observability。

我很期待 Sift 会怎么演进，因为 Grafana 掌握着我们全部的数据，所以我猜随着时间推移它会越来越成熟，给我们非常精准的、真正能解决问题的建议——比如，为什么某个东西坏了？

**这种集中化如何支撑你的工作？**

它让我们的生活更简单。无论我在内部构建什么工具，我都少了很多头疼事，因为我只需要管理一套栈。

配置多个工具非常痛苦，而且需要频繁的上下文切换。对精简团队来说，管理更多工具非常困难。即便对成熟团队也一样困难，而且相当没必要。从管理角度讲，这很简单，因为我已经搭好了在各处安装 Grafana 的 pipeline。每当我想扩展到更多 metrics 或更多 signal，只要改这些现有 pipeline 就行。如果我要管理多个工具，我就得把这些内部工作再做一遍，也就意味着我还要再损失带宽。

> 💡 **译注**：这篇文章里最有说服力的一处细节是「他最初不相信 Adaptive Metrics 能省超过 5%–10%，实际砍掉 40% 以上」。这个落差本身就说明了可观测性支出的典型形态：绝大部分时间序列来自少数几个高基数指标（例如带 `pod`、`path`、`user_id` 标签的请求指标），而这些序列中的大多数从未被任何 dashboard 或告警查询过。Adaptive Metrics 的做法不是丢弃数据，而是把长期未被查询的标签维度聚合掉，写成一个更低基数的替代序列，因此「省钱」和「精度下降」只发生在确实没人看的那部分上。另外值得留意的是他提到 Loki 比 OpenSearch 省钱的原因是「索引方式」——Loki 只索引标签而非全文，日志正文压缩后分块存储，这个设计取舍正是它成本结构的根源。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

---

## 总结

**关键结论**

- 可以实话说，我们立刻省了 40%
- 我甚至觉得它连整体 metrics 的 5% 或 10% 都砍不掉，但现在我看到它砍掉了 40% 甚至更多
- 除 Kubernetes 之外，我们还需要一个平台，能支持跨集群的其他工具与插件，提供各种插件支持，并为一切提供单一视图（single pane of glass）

*（本段由正文结构与核心要点自动整理。）*
