# 如何用 Grafana Cloud 的 Kubernetes Monitoring 优化资源利用率

> 原文标题：How to optimize resource utilization with Kubernetes Monitoring for Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-optimize-resource-utilization-with-kubernetes-monitoring-for-grafana-cloud/
> 发布日期：2023-03-04

---

## 核心要点

- 2022 年各组织在云资源上花费近 5000 亿美元，据估算其中约 30% 被浪费；过度供给（overprovisioning）和供给不足（underprovisioning）都会侵蚀预算或应用性能。
- Grafana Cloud Kubernetes Monitoring 新增「资源利用效率（resource utilization efficiency）」，用来度量「资源分配」与「实际使用」之间的差距。
- 内嵌阈值只有三档：利用率 60%–90% 为绿色（刚好），低于 60% 为黄色（过度供给），高于 90% 为红色（供给不足）。
- 除了「未使用资源」，还要看「滞留资源」：节点上 CPU 抢占导致有 RAM 也用不上，Pod 仍会被驱逐。
- 提供 **6h Max CPU and Memory** 指标与开箱即用 dashboard，把平均使用与峰值使用关联起来，并用「创建 vs. 驱逐 Pod」暴露放置问题。

## 导读

资源浪费和性能事故其实是同一个问题的两面：分配得太多，账单变厚；分配得太少，Pod 被驱逐。这篇文章介绍 Grafana Cloud 的 Kubernetes Monitoring 如何把「分配了多少、实际用了多少、差在哪里」变成可直接观测的指标，并给出 Cluster / Deployment / Pod 三个层级的排查入口。读完你会知道三色阈值怎么判读、未使用资源与滞留资源有什么区别，以及为什么「平均使用率」不足以解释用户抱怨的卡顿。

---

为 Kubernetes 资源做过度供给或供给不足，都会对预算和应用性能产生显著影响。

供给不足的 Kubernetes 基础设施，最终会表现为响应迟缓、性能低下、不稳定，甚至完全不可用。而另一端，过度供给是一个成本问题：2022 年各组织在云资源上的花费接近 5000 亿美元，但据估算其中约 [30% 被浪费掉了](https://www.cloudzero.com/blog/cloud-waste)。

随着云投入持续增长，账单也跟着涨，组织既要缓解基础设施不稳定的威胁，又要以高效的方式优化资源利用率。为此，我们在 Grafana Cloud Kubernetes Monitoring 解决方案中引入了[资源利用效率（resource utilization efficiency）](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/navigate-k8s-monitoring/?pg=how-to-optimize-resource-utilization-with-kubernetes-monitoring-for-grafana-cloud&plcmt=in-text#resource-utilization-efficiency)，帮助识别并缩小「资源分配」与「实际资源使用」之间的差距。

## 为什么 Kubernetes 里的资源利用效率很重要

管理整个 Kubernetes 集群里的 CPU、RAM 和存储，是成功的几个关键之一。确保分配了足够的资源，可以降低 Pod/容器被驱逐，以及微服务和应用程序出现意外性能问题的风险。

同时，闲置或滞留的资源在持续消耗你的账户余额，推高软件成本。你可以用 autoscaler 来弥补分配策略的不完美，但它会不断「买」更多资源。可又有多少组织拥有无限预算，能把浪费当成一种良好实践呢？

借助 Kubernetes Monitoring 中的资源利用效率，用户可以轻松发现未使用和滞留的资源、改进 Pod 的 limits 与资源放置，并暴露资源管理策略中的缺陷。

通过控制 Kubernetes 成本，你的组织可以获得这些机会：

- **提升开发生产力**：把腾出来的云资源用于开发。
- **提升测试容量**：允许创建更多测试环境。
- **增强人才投入**：把节省下来的成本重新分配到团队建设上。

### 什么是未使用资源？

指在一段时间内始终未被触碰的 CPU、RAM 和存储的平均百分比。

在统计未使用资源时，我们不把资源使用的瞬时峰值（有时会高于预期）考虑在内。我们假定你的 Kubernetes 环境中的资源 limits 是[按最佳实践](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/)设置的。

### 什么是滞留资源？

滞留资源是指由于 Pod 放置不当而变得无法使用的资源。例如，把太多 CPU 密集型 Pod 放到同一个节点上，会造成大量 RAM 滞留：即使 RAM 可用且未被使用，由于节点上 CPU 不足，Pod 也不会被调度上去。

看下面这个例子：

该团队：

- 为 10 GB RAM 和 10 CPU 付了钱（每种资源类型每节点 5 个）
- 实际需要 8 GB RAM 和 9 CPU
- 只用了 5 GB RAM 和 8 CPU
- 但他们的 Pod 仍然被驱逐了

![滞留资源是怎么产生的：两个节点分别在一个维度上打满，空闲的 RAM 与空闲的 CPU 分处两端，调度器无从落脚，新 Pod 只能 Pending 或被驱逐。](/images/posts/grafana/1131-how-to-optimize-resource-utilization-with-kubernetes-monitoring-for-grafana-cloud/01-stranded-resources.svg)

> 💡 **译注**：这就是为什么「看平均利用率」不够。Kubernetes 调度器是按 Pod 的 requests 逐个资源维度判定的，节点上只要 CPU 被占满，哪怕还有空闲 RAM，这个节点也接不了新 Pod——空闲的 RAM 成了「看得见、用不上」的滞留资源。所以资源利用效率要同时看两类浪费：一类是压根没被使用（unused），另一类是用了却用不出去（stranded）。

### 什么是资源 limits？

Kubernetes 中为 Pod 或容器提供资源约束的最小值与最大值的配置。

*注意：务必确保配置了 resource limits，这样才能解锁 K8s Monitoring 解决方案提供的全套功能。*

## 如何用 Kubernetes Monitoring 发现资源低效

在 Kubernetes Monitoring 解决方案里，借助 Grafana Cloud 提供的开箱即用工具，定位 Kubernetes 资源低效的原因变得更容易。

**Cluster** 概览页给你资源管理策略的鸟瞰视图。

**Deployment** 和 **Pod** 落地页让你深入 Kubernetes 集群内部，理解资源使用的峰值。

在每一层概览里，都内嵌了资源利用效率功能的阈值：

- **绿色表示资源使用恰到好处**：资源利用率在 60% 到 90% 之间。
- **黄色表示过度供给**：资源利用率低于 60%，说明这些资源你不用却仍在付费。
- **红色表示供给不足**：资源利用率超过 90%，提示可能存在性能问题。

## Kubernetes Monitoring 如何解决资源利用率问题

1. **关联平均使用与峰值使用，避免性能退化**

理想情况下，集群的平均资源使用应保持相对稳定。但在某些时间窗口，你可能收到用户投诉，说他们在用的应用响应变慢。

一种可能正在发生的情况是：集群资源使用出现了峰值。这时 **6h Max CPU and Memory** 指标就派上用场了。它为排障、定位用户所遇问题的根因提供了一个「北极星」。

2. **提升对资源利用率的认知与问责**

了解每个集群、每个云厂商的资源利用率，有助于在团队和组织内建立问责与认知。

如果你的组织管理多个集群和多个云厂商，就需要围绕基础设施资源利用率做出有依据的决策。这是它唯一能够做到下面几点的途径：

- **提升性能**
- **提高稳定性**
- **优化成本**

Kubernetes Monitoring 还提供一个开箱即用的 dashboard，展示最有价值的效率信号，例如：

- **已创建 Pod vs. 已驱逐 Pod**，用于指示 Pod 放置问题和节点规格的调整方向
- **平均 vs. 最大 CPU、内存和存储趋势**，帮你一键解决性能问题

## 进一步了解 Grafana Cloud 中的 Kubernetes Monitoring

想进一步了解 Grafana Cloud 中的资源利用效率，请查阅 [Kubernetes Monitoring 文档](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/navigate-k8s-monitoring/?pg=how-to-optimize-resource-utilization-with-kubernetes-monitoring-for-grafana-cloud&plcmt=in-text#resource-utilization-efficiency)，或访问 [Kubernetes Monitoring 解决方案页](https://grafana.com/solutions/kubernetes/?pg=how-to-optimize-resource-utilization-with-kubernetes-monitoring-for-grafana-cloud&plcmt=in-text)。

*如果你还没用上 Grafana Cloud——上手 Kubernetes Monitoring 最简单的方式——[现在注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，享受无限量的 metrics、logs、traces 与用户数、长期保留，以及一个 Enterprise 插件的使用权。*

## 总结

- **两种浪费要分开看**：未使用资源是分配了没人用，滞留资源是节点被某一种资源占满导致其他资源用不上；后者的账单痛感更强，因为它同时伴随驱逐。
- **三色阈值是入口而非结论**：60%–90% 的绿色区间只是起点，真正的判断要靠 Cluster / Deployment / Pod 三个层级逐级下钻。
- **平均值的盲区用 6h Max 补上**：用户抱怨卡顿时，先对比平均使用与 6 小时峰值，往往能直接定位是瞬时打满而非长期不足。
- **前提是配好 requests/limits**：没有 limits，资源利用效率功能的整套能力都无法解锁。
- 一句话：把「分配 - 使用」的差值变成一块随时能看的仪表盘，成本优化和性能排障就成了同一件事。
