# Kubernetes 中的自动伸缩

> 原文标题：Autoscaling in Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/11/autoscaling-in-kubernetes/
> 发布日期：2017-11-17

---

## 核心要点

- Kubernetes 能根据当前流量与负载自动调整集群规模与 Pod 副本数，减少闲置节点，从而省钱省资源。
- 这篇是 Google 的 Marcin Wielgus 在 KubeCon 上的演讲视频，主题覆盖 Pod 级与节点级自动伸缩的现状：它怎么工作、怎么用。
- 讲的是 Pod 与节点两个层面的伸缩：前者调副本数、后者调机器数，配套给出生产环境部署的最佳实践。
- 文章发布于 2017 年 11 月，文末顺带预告了 12 月 6–8 日在 Austin 举办的 KubeCon，以及另一场关于公有云上自动化与测试生产级集群的分享。

## 导读

这是一篇视频帖，正文几乎是空的——真正的信息在演讲视频里。保留它的价值在于两点：一是它把 Pod 伸缩与节点伸缩放在同一条链路上讲，而不是当成两个孤立的话题；二是它明确指出自动伸缩不是单一组件，而是「指标来源 → 副本决策 → 节点供给」三段耦合的系统，任何一段卡住整体都动不了。读这篇时建议把视频当正文，把下方的要点与总结当作提纲：先知道 2017 年这个问题被切成几层，再回去看每一层当时的实现边界。

---

Kubernetes 允许开发者根据当前流量与负载自动调整集群规模与 Pod 副本数量。这些调整减少了闲置节点的数量，从而节省成本与资源。在这场演讲中，Google 的 Marcin Wielgus 会带你过一遍 Kubernetes 中 Pod 与节点自动伸缩的现状：它如何工作、如何使用，以及在面向生产应用部署时的最佳实践。

演讲视频：[Autoscaling in Kubernetes [I] - Marcin Wielgus, Google](https://www.youtube.com/watch?v=m3Ma3G14dJ0)

> 💡 **译注**：这里值得先厘清一层关系，否则后面的内容容易混。**HPA（HorizontalPodAutoscaler）** 调整的是「副本数」——它从 metrics 源（2017 年主要是 Heapster，后来是 metrics-server）读 CPU/内存用量，算出期望副本数写回 Deployment/ReplicaSet；**Cluster Autoscaler** 调整的是「节点数」——当有 Pod 因为资源不足调度不出去时，它向云厂商申请新节点，节点长期空闲时再回收。两者没有直接调用关系，是一条松耦合的链路：HPA 增加副本 → 调度器发现放不下 → Cluster Autoscaler 扩容节点。正因为解耦，任何一环的延迟都会让另一环「看起来失灵」。

这场演讲看得不过瘾？欢迎来 KubeCon 参加更多关于 Kubernetes 集群伸缩与自动化的精彩议程，12 月 6–8 日在 Austin 举办。
~~[立即注册](https://www.eventbrite.com/e/kubecon-cloudnativecon-north-america-registration-37824050754)。~~

也别忘了看看 [Automating and Testing Production Ready Kubernetes Clusters in the Public Cloud](http://sched.co/CU64)，演讲者是 Ron Lipke——Gannet/USA Today Network 平台即服务团队的高级开发者。

---

## 总结

1. **这是一篇视频帖，正文信息量在视频里**。本页只提供了标题、一句摘要和两段推广文案，任何「读了这篇就懂了」的期待都不现实。
2. **自动伸缩是两层而不是一层**。Pod 层（HPA）决定副本数，节点层（Cluster Autoscaler）决定机器数；前者依据指标，后者依据「是否有 Pod 调度不出去」，触发条件完全不同。
3. **2017 年的技术栈要按当时读**。指标链路还在 Heapster 时代，metrics-server 尚未成为标准，这也是后来 HPA 演进（自定义指标、外部指标）的起点。
4. **「省钱」是结果，不是机制**。缩容之所以省钱，是因为它把闲置节点真正回收掉；只缩副本不缩节点，资源账单不会明显下降——这也是为什么两层的配合在生产里必须同时调好。
5. **最佳实践部分建议直接看视频**。本文没有展开具体参数（如 `--horizontal-pod-autoscaler-sync-period`、扩容阈值），任何具体数值都应以演讲内容或官方文档为准，不要从这篇摘要里推断。
