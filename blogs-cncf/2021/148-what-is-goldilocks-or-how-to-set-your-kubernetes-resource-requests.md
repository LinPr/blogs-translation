# 什么是 Goldilocks？（兼谈如何设置 Kubernetes 资源请求）

> 原文标题：What is Goldilocks? (Or how to set your Kubernetes resource requests)
> 原文链接：https://www.cncf.io/blog/2021/09/13/what-is-goldilocks-or-how-to-set-your-kubernetes-resource-requests/
> 发布日期：2021-09-13
> 原文作者：Andrew Suderman

---

## 核心要点

- Goldilocks 于 2019 年 10 月开源，做法是给命名空间里每个 Deployment 自动建一个 VPA 对象，再把 VPA Recommender 的产出汇总成一个看板。
- request 决定 Pod 能被调度到哪个节点，limit 决定容器最多能用多少；两者配合才能既防超卖又给别的 Deployment 留资源。
- 同一份历史数据被折算成两套口径：Guaranteed 档把 `target` 同时当 request 和 limit，Burstable 档把 `lowerBound` 当 request、`upperBound` 当 limit。
- 推荐依据是 Pod 一段时间内的历史用量（来自 Prometheus 与 Metrics API），而不是某一时刻的采样值。
- Goldilocks 的定位是「起点」而非「终点」：它本质上只是 VPA Recommender 的看板外壳，具体取值仍要按环境调。
- BestEffort（request 和 limit 都不设）是作者明确不建议的用法。

## 导读

这篇回答一个几乎所有 Kubernetes 运维都会撞上的问题：requests 和 limits 到底该填多少。作者的答案是别靠拍脑袋，让 Vertical Pod Autoscaler（VPA）的 Recommender 基于历史用量算出建议值，再用 Goldilocks 这个看板一次性看完所有 Deployment 的推荐。文章讲清了两套推荐口径（Guaranteed / Burstable）分别对应什么 QoS 类、这么折算的原因，以及这套方案的边界在哪里。读完你能判断自己的集群适不适合用 Goldilocks 起步，以及看板上的数字该怎么落到 YAML 里。

---

2019 年 10 月我们[把 Goldilocks 开源](https://www.fairwinds.com/blog/introducing-goldilocks-a-tool-for-recommending-resource-requests)时，目标是提供一个看板工具，帮你找到设置 Kubernetes 资源 requests 和 limits 的基线。我们一直在[持续打磨 Goldilocks](https://www.fairwinds.com/blog/new-in-goldilocks)，因为把资源 requests 和 limits 调得刚刚好，对大多数组织来说都是一个长期存在的挑战。

## 为什么要设置资源配置？

Pod 里每个容器都可以设置两类资源配置：requests 和 limits。resource request 定义容器需要的最小资源量，limit 定义容器最多可以使用的资源量。设置这两者能帮你避免资源被过度承诺（over-commit），同时为其他 Deployment 保护好资源。requests 还会影响 Pod 在 Kubernetes 中如何被调度：调度器读取 Pod 中每个容器的 requests，然后找出能容纳这个 Pod 的最佳节点。Kubernetes 利用这些信息来优化资源利用率。

## 把 Kubernetes 资源 requests 调准

我们以推荐模式（recommendation mode）使用 Kubernetes 的 [Vertical Pod Autoscaler](https://github.com/kubernetes/autoscaler/tree/master/vertical-pod-autoscaler)（VPA），来查看每个应用的资源 requests 建议。Goldilocks 会为命名空间中的每个 Deployment 创建一个 VPA，然后向它们查询信息。VPA 本身可以设置资源 requests，但 Goldilocks 的看板让你能轻松查看所有推荐，并基于***你***对自己 Kubernetes 环境的了解来做决策。learnk8s.io 上[有一篇好文章](https://learnk8s.io/setting-cpu-memory-limits-requests)讲如何在 Kubernetes 中设置合适的 requests 和 limits，里面有很多代码、细节和有趣的类比。

等 VPA 就位之后，Goldilocks 看板里的推荐大致就是下面这个样子（原文此处配了一张看板截图）。

## Goldilocks 是如何生成推荐的？

Goldilocks 使用 VPA 中的 [Recommender](https://github.com/kubernetes/autoscaler/blob/master/vertical-pod-autoscaler/pkg/recommender/README.md) 来生成推荐。按照 [VPA 文档](https://github.com/kubernetes/autoscaler/blob/master/vertical-pod-autoscaler/pkg/recommender/README.md#implementation)的说法：

> 「启动二进制之后，recommender 会把运行中 Pod 的历史记录及其用量从 Prometheus 读入模型。随后它进入循环，每一步执行以下动作：
>
> - 用最新的资源信息更新模型（使用基于 watch 的 lister）；
> - 用来自 Metrics API 的最新用量样本更新模型；
> - 为每个 VPA 计算新的推荐；
> - 把发生变化的推荐写回 VPA 资源。」

下图是这条链路的全貌：

{{< figure src="/images/posts/cncf/148-what-is-goldilocks-or-how-to-set-your-kubernetes-resource-requests/01-recommendation-flow.svg" caption="Goldilocks 只为每个 Deployment 创建 VPA 对象，真正的计算由 VPA Recommender 完成，看板只是把 status 里的推荐值汇总展示。" >}}

Goldilocks 生成的推荐基于 Pod 随时间累积的历史用量，所以你的决策依据远不止某一个时间点的快照。

Goldilocks 在看板中展示两类推荐，这两类推荐基于 Kubernetes 的 [Quality of Service（QoS）类](https://kubernetes.io/docs/tasks/configure-pod-container/quality-service-pod/)。QoS 类是 Kubernetes 的一个概念，它决定 Pod 被调度和驱逐的顺序，由 Kubernetes 自己给 Pod 分配。QoS 类共有三种：Guaranteed、Burstable 和 BestEffort。CPU 和内存的 limits 与 requests 完全相同的 Pod 会被归入 Guaranteed 类；CPU 或内存的 request 低于其 limit 的 Pod 会被归入 Burstable 类；BestEffort 类则是给那些容器既没有 requests 也没有 limits 的 Pod 的（我们完全不建议这么做）。

借助 Goldilocks，我们从历史数据中生成两种不同 QoS 档位的推荐：

- **Guaranteed** 档：取推荐中的 `target` 字段，同时作为该容器的 request 和 limit。这保证了容器请求的资源在它被调度时一定可用，通常也会产生最稳定的 Kubernetes 集群。
- **Burstable** 档：把 VPA 对象中的 `lowerBound` 设为 request，把 `upperBound` 设为 limit。调度器用 request 把 Pod 放到节点上，但允许 Pod 使用更多资源，直到触到 limit 才被杀死或限流。这对处理尖峰型负载很有帮助，但如果用得太多，会很快把节点过度供给并压垮它。

{{< figure src="/images/posts/cncf/148-what-is-goldilocks-or-how-to-set-your-kubernetes-resource-requests/02-qos-compare.svg" caption="同一份 VPA 推荐数据，Guaranteed 档取 target 两端夹紧，Burstable 档取 lowerBound / upperBound 留出弹性区间。" >}}

## Goldilocks 有多准？

Goldilocks 这个开源软件完全建立在底层的 VPA 项目之上，具体来说就是 Recommender。以我们的经验，Goldilocks 是设置资源 requests 和 limits 的好起点。但每个环境都不一样，Goldilocks 并不能替代针对你自己的用例来调优应用。

## 参与 Goldilocks 的贡献

[Goldilocks 是开源的，代码在 GitHub 上](https://github.com/FairwindsOps/goldilocks)。我们一直在做大量改动，提升它处理数百个命名空间和 VPA 对象这样的大集群的能力。我们还改变了 Goldilocks 的部署方式，现在它包含一个 [VPA sub-chart](https://github.com/FairwindsOps/charts/tree/master/stable/vpa)，你可以用它同时安装 VPA controller 以及它需要的资源。我们做的很多改动是和 SquareSpace 的 [Harrison Katz](https://github.com/hjkatz) 一起完成的，基于他和该团队提供的宝贵反馈。我们希望持续改进自己的开源项目，也欢迎你的贡献！

Goldilocks 也是我们 [Fairwinds Insights 平台](https://www.fairwinds.com/insights)的一部分，该平台为你的 Kubernetes 集群提供多集群可见性，让你能针对扩展性、可靠性、资源效率和安全性来配置应用。

[加入我们的开源小组](https://www.fairwinds.com/open-source-software-user-group)——并参加我们 9 月 23 日或 12 月 14 日的下一场 meetup！

> 💡 **译注**：Goldilocks 之所以只做看板、不直接改 YAML，是因为 VPA 的默认行为是「自动更新」——它会把 Pod 重建以套用新的 requests，这在生产上风险很高。把 VPA 跑在 recommendation 模式下，它就只写 `status` 里的推荐值而不动 Pod，于是你可以安全地观察一段时间再手工改 Deployment。这也是文中反复强调「看板只是让人做决策」的原因：工具给的是证据，不是判决。

---

## 总结

- **套件关系要理顺**：Goldilocks = 自动建 VPA 的脚手架 + 一个看板；推荐值来自 `vertical-pod-autoscaler` 的 Recommender，项目本身不发明算法。
- **两种口径对应两种风险偏好**：Guaranteed 档把 `target` 两端夹死，换来稳定但资源需求最高；Burstable 档用 `lowerBound` / `upperBound` 留弹性，适合尖峰负载，代价是节点可能被过度供给。
- **别把 recommendation 模式当自满的借口**：VPA 推荐基于历史，业务形态一变（大促、批处理上量）它就会滞后，仍需人工复核。
- **BestEffort 不要碰**：不设 requests 和 limits 的 Pod 在节点压力下最先被驱逐，且调度器完全无法为它规划容量。
- **够用就停**：Goldilocks 是基线工具，不是容量规划工具；把它给出的值当作起点，再结合压测和真实 SLO 微调。
