# Kubernetes v1.35：Cloud Controller Manager 中基于 watch 的路由协调

> 原文标题：Kubernetes v1.35: Watch Based Route Reconciliation in the Cloud Controller Manager
> 原文链接：https://kubernetes.io/blog/2025/12/30/kubernetes-v1-35-watch-based-route-reconciliation-in-ccm/
> 发布日期：2025-12-30
> 原文作者：Lukas Metzner (Hetzner)

---

## 核心要点

- 直到 Kubernetes v1.34（含），基于 `k8s.io/cloud-provider` 库实现的 CCM route controller 都按**固定间隔**协调路由，即使路由毫无变化也会持续请求云厂商 API。
- v1.35 引入 Alpha 特性门控 `CloudControllerManagerWatchBasedRoutesReconciliation`，把触发方式换成 watch 驱动的 informer。
- 触发条件：node 被添加、删除，或 `.spec.podCIDRs`、`.status.addresses` 字段发生变化。
- 另有每 **12h–24h** 一次的随机兜底 reconcile，具体间隔在控制器启动时随机选定。
- 该门控**不修改** reconcile 循环内部逻辑，因此已有的路由配置行为不会发生变化。
- 启用方式：在所用的 CCM 实现上设置 `--feature-gate=CloudControllerManagerWatchBasedRoutesReconciliation=true`。

## 导读

这是一篇很短的特性通告，但它修的是一个典型的云上成本问题：集群里节点数量一多，route controller 就按固定周期反复调用云厂商 API，而这些调用绝大多数时候什么都不会改变。v1.35 让它和同一个库里其他控制器一样改用 informer，只在真正相关的事件到达时才干活。下面讲触发条件、兜底机制，以及为什么升级后你基本不会察觉路由行为有变化。

---

截至 Kubernetes v1.34（含），使用 [k8s.io/cloud-provider](https://github.com/kubernetes/cloud-provider) 库实现的 Cloud Controller Manager（CCM）中的 route controller 会按固定间隔协调路由。这导致在路由没有任何变化时，仍会产生不必要的、发往云厂商的 API 请求。同一个库里实现的其他控制器早已改用基于 watch 的机制，借助 informer 避免无谓的 API 调用。v1.35 引入一个新的特性门控，允许把 route controller 的行为切换为基于 watch 的 informer。

下图对比两种触发方式：

{{< figure src="/images/posts/kubernetes/694-kubernetes-v1-35-watch-based-route-reconciliation-in-ccm/01-poll-vs-watch.svg"
    caption="变化只发生在触发层：左侧按固定周期无差别轮询，右侧由 node 事件驱动，并保留 12h–24h 的随机兜底；reconcile 循环本身没有改动。" >}}

## 有什么新东西？

特性门控 `CloudControllerManagerWatchBasedRoutesReconciliation` 由 [SIG Cloud Provider](https://github.com/kubernetes/community/blob/master/sig-cloud-provider/README.md) 以 Alpha 阶段引入 [k8s.io/cloud-provider](https://github.com/kubernetes/cloud-provider)。要启用该特性，可以在你使用的 CCM 实现中加上 `--feature-gate=CloudControllerManagerWatchBasedRoutesReconciliation=true`。

> 💡 **译注**：为什么改成 watch 反而要保留一个 12–24 小时的随机兜底？因为 watch 依赖 informer 缓存与 API server 的事件流，事件丢失、relist 异常或云侧路由被带外修改（比如有人在云控制台手工删了一条路由）时，纯事件驱动就会永久错过这次偏差。固定间隔轮询虽然浪费，但它的「盲目」恰好提供了最终一致性；兜底 reconcile 就是在保留这层保险的同时去掉绝大部分无效调用——这也是 Kubernetes 里各类控制器普遍采用「事件驱动 + 周期 resync」组合的原因。

## 关于该特性门控

该特性门控会在以下情况触发路由协调循环：node 被添加、被删除，或 `.spec.podCIDRs`、`.status.addresses` 字段被更新。

此外还会执行一次额外的 reconcile，间隔为 12h 到 24h 之间的一个随机值，该值在控制器启动时选定。

该特性门控不改变协调循环内部的逻辑。因此，使用某个 CCM 实现的用户不应感受到现有路由配置出现明显变化。

## 如何进一步了解？

更多细节参见 [KEP-5237](https://kep.k8s.io/5237)。

---

## 总结

- **改的是触发，不是算法**：reconcile 循环体一行未动，所以升级后路由计算结果与之前一致；这也是它敢以 Alpha 门控形式交付的原因——风险集中在「什么时候跑」，而非「跑出什么」。
- **收益随节点规模放大**：固定间隔轮询的成本与节点数、周期长度成正比，而 watch 驱动的调用次数与「真实变化次数」成正比；集群越大、路由越稳定，节省越明显。
- **兜底 reap 不能省**：12h–24h 的随机 reconcile 负责修复事件丢失和带外修改造成的不一致，随机化则避免同一云账户下大量集群在同一时刻打向 API。
- **启用前提**：只对使用 `k8s.io/cloud-provider` 库、且暴露了该 feature gate 的 CCM 实现有效；托管云厂商的 CCM 是否透出这个开关，需要看各自发行说明。
- **触发字段要记牢**：`node` 增删、`.spec.podCIDRs`、`.status.addresses` 三类事件——如果你的路由逻辑依赖其他字段的变化，它不会主动触发协调。