# 介绍 SIG etcd

> 原文标题：Introducing SIG etcd
> 原文链接：https://kubernetes.io/blog/2023/11/07/introducing-sig-etcd/
> 发布日期：2023-11-07
> 原文作者：Han Kang (Google), Marek Siarkowicz (Google), Frederico Muñoz (SAS Institute)

---

## 核心要点

- Kubernetes 新增 [SIG etcd](https://github.com/kubernetes/community/blob/master/sig-etcd/README.md)，把 etcd 从「被依赖的外部项目」提升为社区的一等公民。
- 动因是 2022 年初社区对 etcd 项目健康状态的担忧，维护者团队变动等因素让问题必须被正面处理。
- SIG etcd 的职责之一是把 etcd 与 Kubernetes api machinery 之间的契约**显式化**，从 etcd 一侧阻止违反该契约的变更。
- etcd 因此可以采用 Kubernetes 为 SIG 提供的流程：KEP、PRR、分阶段特性门控（phased feature gates）等。
- 收益是双向的：Kubernetes 维护者成为 etcd 的潜在 reviewer 与贡献者，降低「etcd 改动弄坏 Kubernetes」的概率；Kubernetes 也能更早参与 etcd 方向的塑造。
- 范围不限于「Kubernetes 的存储组件」：目标是让 etcd 成为通用的、不受 Kubernetes 特定限制约束的高可靠 key-value 存储。

## 导读

etcd 是 Kubernetes 控制平面里唯一保存全部集群状态的地方，但长期以来它并不在 Kubernetes 社区自己的 SIG 列表里。2023 年这个缺口被补上了：SIG etcd 成立，charter 与 vision 同时落地。这件事的实际意义在于治理而不只是名义——etcd 从此可以采用 KEP、PRR、分阶段特性门控这套已被验证的流程，也能从 Kubernetes 维护者那里获得 reviewer 与贡献者。同时它明确了一件事：etcd 不只服务 Kubernetes，目标是做通用的高可靠 key-value 存储。

---

特别兴趣小组（SIG）是 Kubernetes 项目的基础组成部分，社区活动中有相当大的一部分发生在其中。当需要出现时，[可以创建新的 SIG](https://github.com/kubernetes/community/blob/master/sig-wg-lifecycle.md)，而这恰恰就是最近发生的事。

[SIG etcd](https://github.com/kubernetes/community/blob/master/sig-etcd/README.md) 是 Kubernetes SIG 列表中最新的成员。本文中我们将更深入地了解它，理解它的起源、范围与计划。

## etcd 的关键角色

如果我们观察一个 Kubernetes 集群的控制平面内部，会发现 [etcd](https://kubernetes.io/docs/concepts/architecture/#etcd)——一个一致且高可用的 key-value 存储，被用作 Kubernetes 所有集群数据的后备存储（backing store）。仅这一句描述就凸显了 etcd 所扮演的关键角色，以及它在 Kubernetes 生态中的重要性。

下图把 etcd 在控制平面链路中的位置画出来：

{{< figure src="/images/posts/kubernetes/550-introducing-sig-etcd/01-etcd-in-control-plane.svg"
    caption="客户端只能通过 kube-apiserver 间接访问 etcd；序列化格式、watch 语义与 resourceVersion 这类契约恰好落在这两者之间，因此任何一侧的变更都可能扩散成整个集群的问题。" >}}

正是这种关键角色，让 etcd 项目与社区的健康成为一个必须认真对待的考量，而[对项目状态的担忧](https://groups.google.com/a/kubernetes.io/g/steering/c/e-O-tVSCJOk/m/N9IkiWLEAgAJ)在 2022 年初并没有被忽视。维护者团队的变化以及其他一些因素，共同造成了一种需要被处理的局面。

## 为什么要成立一个特殊兴趣小组

考虑到 etcd 的关键角色，有人提议前进的方式是创建一个新的特殊兴趣小组。如果 etcd 本来就在 Kubernetes 的心脏位置，那么成立一个专门的 SIG 不仅是对这一角色的认可，它还让 etcd 成为 Kubernetes 社区的一等公民。

成立 SIG etcd 创造了一个专门的空间，用来把 etcd 与 Kubernetes api machinery 之间的契约显式化，并在 etcd 层面阻止违反该契约的变更。此外，etcd 将能够采用 Kubernetes 为其 SIG 提供的各项流程（[KEP](https://www.kubernetes.dev/resources/keps/)、[PRR](https://github.com/kubernetes/community/blob/master/sig-architecture/production-readiness.md)、[分阶段特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)等），以提升代码库的一致性与可靠性。能够使用这些流程，对 etcd 社区是一项实质性的收益。

> 💡 **译注**：为什么「把契约显式化」值得单独立一个 SIG？etcd 是 Kubernetes 唯一持久化全部集群状态的组件，但两者的耦合点藏在代码而非文档里：apiserver 依赖 etcd 的序列化格式、watch 的事件语义、`resourceVersion` 的单调性、以及 compaction 与 revision 的行为。这些东西一旦在 etcd 侧被改动，后果不是某个 API 报错，而是整个集群的 watch 缓存失效或数据不可读。「显式化」的意思是把它写下来、由熟悉双方的人评审，从而把一次跨项目的重构变成一次需要经过契约评审的变更。

作为一个 SIG，etcd 还能从 Kubernetes 本体获得贡献者支持：Kubernetes 维护者对 etcd 的活跃贡献，会通过增加潜在 reviewer 数量和接入既有测试框架，降低「etcd 变更弄坏 Kubernetes」的可能性。这不仅有利于 Kubernetes——它能就 etcd 所扮演的关键角色更好地参与并塑造 etcd 的方向——也有利于整个 etcd。

## 关于 SIG etcd

这个新近成立的 SIG 已经在朝着它的目标推进，这些目标定义在它的 [Charter](https://github.com/kubernetes/community/blob/master/sig-etcd/charter.md) 与 [Vision](https://github.com/kubernetes/community/blob/master/sig-etcd/vision.md) 中。目的很清晰：确保 etcd 是一个可靠、简单、可扩展、生产就绪的存储，用于构建云原生分布式系统，并通过 Kubernetes 这样的编排器管理云原生基础设施。

SIG etcd 的范围并不局限于 etcd 作为 Kubernetes 组件的那一面，它同样覆盖 etcd 作为一种通用解决方案的定位。我们的目标是让 etcd 成为可以在任何地方使用的最可靠 key-value 存储，不受任何 Kubernetes 特有的限制约束，并能扩展以满足许多不同用例的需求。

我们相信，SIG etcd 的成立构成了这个项目生命周期中的一个重要里程碑，它同时改善 etcd 自身，以及 etcd 与 Kubernetes 的集成。我们邀请每一位对 etcd 感兴趣的人[访问我们的页面](https://github.com/kubernetes/community/blob/master/sig-etcd/README.md)、[加入我们的 Slack 频道](https://kubernetes.slack.com/messages/etcd)，参与到 etcd 生命的这个新阶段中来。

本文是[原文](https://etcd.io/blog/2023/introducing-sig-etcd/)的镜像。

---

## 总结

- **问题出在治理而非代码**：触发成立 SIG 的是 2022 年初对 etcd 项目健康度的公开担忧与维护者团队变动，而不是某个具体 bug。成立的目的是补上治理结构，让维护人力有制度化的来源。
- **契约显式化是核心机制**：etcd 与 apiserver 的耦合藏在序列化、watch、`resourceVersion`、compaction 等行为里，SIG etcd 要做的就是把它们写下来并在 etcd 侧设卡。
- **借用 Kubernetes 的流程本身是收益**：KEP、PRR、分阶段特性门控这套流程在 Kubernetes 上已被验证能提升可靠性，etcd 直接采用，省去了自建治理的成本。
- **双向的贡献通道**：Kubernetes 维护者成为 etcd 的 reviewer 与贡献者，同时 Kubernetes 也能更早影响 etcd 的方向——这是「一等公民」待遇的实际含义。
- **范围上有意留了出口**：charter 明确 etcd 不只是「Kubernetes 的存储」，目标是通用的、不受 Kubernetes 特定限制约束的 key-value 存储，这为 etcd 独立演进留了空间。
