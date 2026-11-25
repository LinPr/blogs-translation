# Kubernetes v1.36：Cloud Controller Manager 新增路由同步指标

> 原文标题：Kubernetes v1.36: New Metric for Route Sync in the Cloud Controller Manager
> 原文链接：https://kubernetes.io/blog/2026/05/15/ccm-new-metric-route-sync-total/
> 发布日期：2026-05-15
> 原文作者：Lukas Metzner（Hetzner）

---

## 核心要点

- v1.36 在 [`k8s.io/cloud-provider`](https://github.com/kubernetes/cloud-provider) 的 CCM 路由控制器中新增 alpha 计数器 `route_controller_route_sync_total`，每与云厂商同步一次路由就加一。
- 这个指标的唯一用途是给 `CloudControllerManagerWatchBasedRoutesReconciliation` 这个 v1.35 引入的特性门控做 A/B 对比。
- 门控关闭（默认）时计数器按固定间隔线性增长：10 分钟 60 次、20 分钟 120 次，与节点是否变化完全无关。
- 门控开启时计数器只在节点真正增删改时才动：稳定期停在 1，新增一个节点变成 2。
- 节点变动稀疏的稳定集群里，两种模式的同步次数能差两个数量级，直接体现为云 API 配额压力的差异。

## 导读

路由控制器要做的事很简单：让云厂商那边的路由表与集群里的节点保持一致。麻烦在于「保持一致」有两种实现路径——按固定周期无脑重算，或者只在 Node 对象真的变了才动手。Kubernetes v1.35 引入了基于 watch 的路径，但运维人员缺少一个能回答「我开了门控到底省了多少」的数值。v1.36 补上了这个计数器。下面说明它的语义、怎么读 A/B 对比的两组数据，以及去哪个 SIG 反馈。

---

Kubernetes v1.36 为 Cloud Controller Manager（CCM）的路由控制器实现（位于 [`k8s.io/cloud-provider`](https://github.com/kubernetes/cloud-provider)）引入了一个新的 alpha 计数器指标 `route_controller_route_sync_total`。每次与云厂商同步路由时，该指标递增。

## A/B 对比基于 watch 的路由调谐

这个指标是为了帮助运维人员验证 [Kubernetes v1.35](/blog/2025/12/30/kubernetes-v1-35-watch-based-route-reconciliation-in-ccm/) 引入的 `CloudControllerManagerWatchBasedRoutesReconciliation` 特性门控而加的。该门控把路由控制器从固定间隔循环切换成基于 watch 的方式，只在节点真正发生变化时才调谐。这减少了对基础设施供应商的不必要 API 调用，降低对被限流 API 的压力，让运维人员能更高效地使用手头的配额。

做 A/B 对比的方法，是比较特性门控关闭（默认）与开启两种情况下 `route_controller_route_sync_total` 的走势。在节点变动不频繁的集群里，开启门控后应当能看到同步频率显著下降。

下图是两种模式在同一段稳定期里的节奏差异：

{{< figure src="/images/posts/kubernetes/735-ccm-new-metric-route-sync-total/01-sync-cadence.svg" caption="固定间隔模式按时间累加，基于 watch 的模式按事件累加；稳定集群里后者的曲线几乎是平的。" >}}

### 示例：预期行为

**特性门控关闭**（默认的固定间隔循环）时，无论节点是否发生过变化，计数器都稳定递增：

```
# 10 分钟后，期间无节点变化
route_controller_route_sync_total 60
# 20 分钟后，仍然无节点变化
route_controller_route_sync_total 120
```

**特性门控开启**（基于 watch 的调谐）时，只有当节点真的被添加、删除或更新时计数器才递增：

```
# 10 分钟后，期间无节点变化
route_controller_route_sync_total 1
# 20 分钟后，仍然无节点变化 —— 计数器不变
route_controller_route_sync_total 1
# 一个新节点加入集群 —— 计数器递增
route_controller_route_sync_total 2
```

在节点很少变动的稳定集群中，这个差异尤其明显。

> 💡 **译注**：为什么值得为「一个计数器」单开一篇博客？因为特性门控的效果是**省掉不必要的调用**，而省掉的东西在监控上天然不可见——没有报错、没有延迟毛刺，只有账单和 API 配额在悄悄变化。要让「优化生效了」这件事被证明，就必须有一个在优化前会单调增长、优化后近乎水平的基线信号。`route_controller_route_sync_total` 就是这个信号：它不是一个健康度指标，而是一把用来比较两种实现成本的尺子。

*本文最初发布时日期有误，后经重新发布，日期订正为 2026 年 5 月 15 日。*

## 我在哪里可以反馈？

如果你有反馈，欢迎通过以下任一渠道联系：

- [Kubernetes Slack](https://slack.k8s.io/) 上的 [#sig-cloud-provider](https://kubernetes.slack.com/messages/sig-cloud-provider) 频道
- GitHub 上的 [KEP-5237 issue](https://kep.k8s.io/5237)
- [SIG Cloud Provider 社区页面](https://github.com/kubernetes/community/tree/05223ecbd2d6f960edb40684dc83d053d49f8b68/sig-cloud-provider)，其中列出了其他沟通渠道

## 我如何了解更多？

更多细节请参考 [KEP-5237](https://kep.k8s.io/5237)。

---

## 总结

- **指标语义很窄**：`route_controller_route_sync_total` 只回答「路由控制器跟云厂商对了几次账」，不与任何健康状态绑定，也不带路由条数之类的维度。
- **它是 A/B 工具，不是 SLO 指标**：判断标准是同一集群在门控开/关两段时间里的斜率差异，而不是某个绝对阈值。
- **读数要看斜率不看绝对值**：计数器是累计值，稳定期应当水平；曲线一路往上爬说明每轮都在做无意义的重算。
- **收益与集群稳定性成正比**：节点频繁增删的集群里，基于 watch 的节省有限；节点几天不动一个的集群里，差距能到两个数量级。
- **alpha 阶段**：指标名与暴露方式在 GA 前仍可能调整，做长期仪表盘前先对齐版本。
- 一句话：v1.36 给「按需同步比定时同步省多少」这件原本只能靠直觉判断的事，提供了一个可画在 dashboard 上的数字。
