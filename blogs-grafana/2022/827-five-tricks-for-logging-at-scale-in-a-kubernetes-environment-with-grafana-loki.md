# 在 Kubernetes 环境中用 Grafana Loki 大规模记日志的五个技巧

> 原文标题：Five tricks for logging at scale in a Kubernetes environment with Grafana Loki
> 原文链接：https://grafana.com/blog/five-tricks-for-logging-at-scale-in-a-kubernetes-environment-with-grafana-loki/
> 发布日期：2022-01-05

---

## 核心要点

- Civo 是一家能在 90 秒内拉起 Kubernetes 集群的服务商，旧的日志方案撑不住它超融合的区域基础设施，于是换成 Promtail + Grafana Loki + Grafana 看板的组合。
- 采集链路是：Promtail 在 k8s 集群里采集并打标签 → 日志转发进 Grafana Loki 聚合 → 在 Grafana 看板里可视化。
- 现场演示中，从开集群到装好 Promtail、Grafana、Loki 栈并在 10 分钟内看到「日志中平均错误数随时间上升」，只花了十分钟。
- Civo 总结的五条经验：按基础设施拓扑与写入需求调 Loki 配置、用 Tempo 从日志里捞 trace ID、用标签做日志的快捷入口、用 LogQL 的聚合算子替代手工过滤、把 Explore 里的表达式固化成看板。
- 下一步是把日志做成跨区域能力，并补上供应链可观测性与面向租户集群的合成监控。

## 导读

这篇文章来自 ObservabilityCon 2021 的一场分享：Kubernetes 服务商 Civo 的两位工程师讲他们怎么把日志系统换掉、又踩出了哪些门道。核心不在于 Loki 怎么装，而在于「日志规模上来之后，哪些设计决定会立刻反噬」——标签怎么设、配置怎么按拓扑调、查询怎么避免全量扫。读完你能拿到一条可照抄的采集链路，以及五条被生产环境验证过的使用建议。

---

*编者注：在早前的版本中，我们没有正确标注所有讲者。我们已修正这一错误，并向相关方致歉。*

[Civo](https://www.civo.com/) 是一家让用户能在 90 秒内启动 k8s 集群的 Kubernetes 服务商，它那套复杂、超融合的区域基础设施，是传统日志方案根本跟不上节奏的。

「随着我们的基础设施和应用部署变得越来越复杂、越来越分散，我们的日志方案乃至整个可观测性栈都必须跟着需求一起扩容，」Civo 的站点可靠性工程师 Anaïs Urlichs 说。

在最近一场 ObservabilityCon 2021 的分享中——标题是「[学习 Grafana Loki 的技巧：在 Kubernetes 环境中做大规模分布式日志](https://grafana.com/go/observabilitycon/2021/loki-logging-at-scale-civo/?pg=blog&plcmt=in-text)」——Urlichs 和她的同事、首席工程师 Alex Jones 介绍了 Civo 如何把 [Promtail](https://grafana.com/docs/loki/latest/clients/promtail/?pg=five-tricks-for-logging-at-scale-in-a-kubernetes-environment-with-grafana-loki&plcmt=in-text) 与 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text)、[Grafana 看板](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=in-text)配合使用，在整个基础设施范围内采集并可视化日志。他们还顺带分享了沿途总结出的五条成功经验。

## 用 Grafana Loki 做分布式日志的起步

这场分享先给了 Civo 可观测性栈的整体视图，以及 Loki 是如何无缝嵌进去的。团队用 Promtail 在 k8s 集群里采集和读取日志，再把日志转发进 Grafana Loki 做[聚合](https://grafana.com/blog/2021/01/11/how-to-use-logql-range-aggregations-in-loki/?pg=five-tricks-for-logging-at-scale-in-a-kubernetes-environment-with-grafana-loki&plcmt=in-text)；日志最终在 Grafana 看板里可视化，为 Civo 各团队提供洞察。

![Civo 的采集链路：Promtail 以 DaemonSet 形式跑在每个节点上，采集容器日志并打上标签后推给 Loki；Loki 只对标签建索引、把日志正文压成 chunk 落对象存储，查询时再由 Grafana 用 LogQL 拉取。](/images/posts/grafana/827-five-tricks-for-logging-at-scale-in-a-kubernetes-environment-with-grafana-loki/01-log-pipeline.svg)

*上图：Civo 使用 Promtail、Grafana Loki 和 Grafana 看板，在 Kubernetes 环境中实现大规模日志。*

接着，分享对 Civo 的 Loki 配置做了更细致的拆解，勾勒出成功处理、存储与查询日志所必需的组件。

Civo 的工程师随后做了一段简短演示，展示了如何上手 Grafana Loki 的完整过程：开一个 Civo 集群，装上 Promtail、Grafana 和 Loki 这套栈，几分钟内就具备集群级日志能力。

接下来他们演示了如何可视化关键指标，比如随时间变化的平均错误数，并在 Grafana 里新建一块看板。「十分钟之内，我就能给团队带来价值，因为我可以告诉他们『嘿，我们的日志数据显示，日志里的平均错误数正在随时间的推移上升』，」Jones 说。

## 用好 Grafana Loki 的 5 条建议

随后团队分享了五条把 Grafana Loki 用到极致的方法：

1. **按你的基础设施拓扑和写入需求来配置 Grafana Loki。** 在扩缩容、KV store、缓存这些方面调整 Grafana Loki 配置，其实相当直接。
2. **把 Grafana Loki 与 Grafana Tempo 结合起来，从日志里提取 trace。** 借助 Grafana Tempo，你可以把 trace ID 从日志中抽出来，在 Explore 里做出并排对照视图。
3. **善用标签——它们是通往日志的强力快捷方式。** 建立一套标准的标签与字段，你就能快速把条件拖进这些标签，更快拿到需要的信息。
4. **用 LogQL 把查询提升一个层次。** 求平均、算速率以及其他算子都可以直接用，于是从日志里直接产出有用信息、搭建看板都变得简单，不必再去做费时的链式过滤。
5. **用 Grafana 做出有力的可视化。** 看板能立刻给团队带来价值。Civo 内部有句话：当你用 Explore 把一条表达式放进看板时，「你实际上是掉进了一个成功陷阱」。

> 💡 **译注**：第 3 条为什么强调「标签」而不是「全文检索」，得从 Loki 的存储模型说起。Loki 只对标签建立索引，日志正文被打包成 chunk 存进对象存储，查询时靠标签先把候选 chunk 缩小，再在 chunk 内做 grep 式的过滤。这意味着标签设计直接决定查询成本：标签取值基数低、区分度高（namespace、app、level 之类），候选集就小；而把请求 ID、用户 ID 这类高基数字段当标签，会炸掉索引和 ingester 内存——这类字段应该留在日志正文里，用 LogQL 的 filter 表达式筛。所以「标签是快捷方式」的前提是标签本身设计得克制。

## 接下来做什么？

Civo 团队已经在自己的 Kubernetes 环境里把大规模日志玩明白了，接下来他们计划实现跨区域的日志能力、交付供应链可观测性，并为租户集群部署更多的合成监控。

*想看到完整演示、了解更多 Civo 团队用 Grafana Loki 做大规模日志的心得，可以* *[观看这场分享的完整录像](https://grafana.com/go/observabilitycon/2021/loki-logging-at-scale-civo/?pg=five-tricks-for-logging-at-scale-in-a-kubernetes-environment-with-grafana-loki&plcmt=in-text)**。ObservabilityCON 2021 的所有场次现已提供点播。*

*想在 Kubernetes 上更快地扩展日志能力，可以用* *[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)**：通过* *[永久免费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=five-tricks-for-logging-at-scale-in-a-kubernetes-environment-with-grafana-loki&plcmt=in-text)* *最多可获 50GB 免费日志存储，也可以看这份把日志送进 Grafana Cloud 的* *[快速入门指南](https://grafana.com/docs/grafana-cloud/kubernetes/agent-k8s/k8s_agent_logs/?pg=blog&plcmt=in-text)**。*

---

## 总结

- **先定链路，再调参数**：Promtail 负责采集打标、Loki 负责聚合存储、Grafana 负责查询展示，这条分工是后面所有优化的前提；跳出来抱怨「Loki 查得慢」多半是链路定位错了环节。
- **配置要跟着拓扑走**：share 里明确提到扩缩容、KV store、缓存三处是必须按自身基础设施调的地方，Civo 之所以能扛住超融合多区域，靠的是这几处而非默认值。
- **标签即成本模型**：Loki 只索引标签，标签基数低则查询快、写放大可控；把高基数字段留在正文里用 LogQL filter 过滤，是这套系统最容易踩反的地方。
- **Explore 到看板是价值转化点**：Civo 的原话是「掉进成功陷阱」——把一次性的探索表达式固化成看板，团队才会持续消费这些日志数据，否则日志只是躺在存储里。
- **日志与 trace 要互链**：从日志里抽 trace ID 再跳 Tempo，是把「知道出错了」变成「知道错在哪一跳」的最低成本手段，也是第 2 条建议真正的价值所在。
