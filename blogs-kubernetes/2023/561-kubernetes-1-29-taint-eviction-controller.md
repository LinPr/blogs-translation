# Kubernetes 1.29：把 taint manager 从 node lifecycle controller 中解耦

> 原文标题：Kubernetes 1.29: Decoupling taint manager from node lifecycle controller
> 原文链接：https://kubernetes.io/blog/2023/12/19/kubernetes-1-29-taint-eviction-controller/
> 发布日期：2023-12-19
> 原文作者：Yuan Chen (Apple), Andrea Tosatto (Apple)

---

## 核心要点

- v1.29 把「基于 `NoExecute` 污点的 Pod 驱逐」从 node-lifecycle-controller 拆成独立组件 `taint-eviction-controller`，特性门 `SeparateTaintEvictionController` 默认开启（Beta）。
- 拆分后原组件只保留一件事：根据 Node condition 给节点打上一组预定义的 `NoExecute` 污点；驱逐不再与它耦合。
- 新增两个指标：`pod_deletion_duration_seconds`（污点生效到 Pod 被删除的延迟）与 `pod_deletions_total`（启动以来累计删除的 Pod 数）。
- 可以用 `--controllers=-taint-eviction-controller` 在 kube-controller-manager 上单独关掉驱逐，或用 `SeparateTaintEvictionController=false` 整体退回旧实现。
- 驱逐行为本身没有变化，资源开销「可忽略」，官方给出的扩展动机是让用户能替换默认实现，例如更好地支持使用本地盘 PersistentVolume 的有状态负载。

## 导读

node-lifecycle-controller 一直干着两件互不相关的事：一是看节点状态给节点打 `NoExecute` 污点，二是看到 `NoExecute` 污点就把上面的 Pod 删掉。前者是「发现问题」，后者是「执行动作」，两者被塞在同一个控制器里，导致想改驱逐策略就得动节点生命周期逻辑。v1.29 把后者拆成独立的 `taint-eviction-controller`，腾出一个干净的扩展点。本文说明拆完之后哪个组件负责什么、新加了哪两个指标、开关怎么拨，以及官方对「行为是否改变」「资源是否变多」的明确回答。读完你能判断升级后监控面板要补什么，以及要不要自己替换这个控制器。

---

## 背景

Kubernetes 1.29 引入了一项改进，以增强节点上基于污点的 Pod 驱逐处理。本文讨论对 node-lifecycle-controller 所做的改动：拆分其职责，并提升整体代码的可维护性。

## 变更摘要

node-lifecycle-controller 此前把两个相互独立的功能合在一起：

- 根据 Node 的 condition，向 Node 添加一组预定义的 `NoExecute` 污点。
- 对 `NoExecute` 污点执行 Pod 驱逐。

在 Kubernetes 1.29 中，基于污点的驱逐实现被移出 node-lifecycle-controller，放进一个独立的组件 `taint-eviction-controller`。这次拆分旨在解开代码纠缠、提升可维护性，并让两个组件今后都能各自演进。

作为这次改动的一部分，新增了若干指标，帮助你监控基于污点的 Pod 驱逐：

- `pod_deletion_duration_seconds` 度量从污点对某个 Pod 生效，到该 Pod 被 taint-eviction-controller 删除之间的延迟。
- `pod_deletions_total` 报告 taint-eviction-controller 自启动以来删除的 Pod 总数。

{{< figure src="/images/posts/kubernetes/561-kubernetes-1-29-taint-eviction-controller/01-split.svg"
    caption="职责拆分前后：v1.28 及更早，节点状态判定与 Pod 驱逐挤在 node-lifecycle-controller 里；v1.29 把驱逐单独抽成 taint-eviction-controller，两者通过 Node 上的 NoExecute 污点与 Pod 列表这两个 API 对象衔接，中间多出一个可替换的实现位。" >}}

## 如何使用这个新特性？

新增了一个特性门 `SeparateTaintEvictionController`。该特性在 Kubernetes 1.29 中以 Beta 级别默认开启。请参阅[特性门文档](/docs/reference/command-line-tools-reference/feature-gates/)。

启用该特性后，用户可以选择通过在 kube-controller-manager 中设置 `--controllers=-taint-eviction-controller` 来关闭基于污点的驱逐。

若要关闭新特性、继续使用 node-lifecycle-controller 内部的旧 taint manager，可以把特性门设为 `SeparateTaintEvictionController=false`。

> 💡 **译注**：为什么「拆出去」值得单独发一篇博客？因为控制器拆分改变的不只是代码结构，还有**故障域**。以前 node-lifecycle-controller 一旦卡住（比如处理大规模节点 condition 抖动），污点驱逐也会跟着停摆——节点已经不健康了，Pod 却还留在上面。拆成独立控制器后，两条路径各自有独立的 workqueue 与限流，驱逐不再被节点状态同步拖累；代价是组件数从「一个控制器里两段逻辑」变成「两个控制器 + 两个指标」，观测面要相应补齐。

## 使用场景

这个新特性让集群管理员能够扩展与增强默认的 taint-eviction-controller，甚至用自定义实现替换默认的 taint-eviction-controller，以满足不同需求。一个例子是更好地支持使用本地磁盘 PersistentVolume 的有状态负载。

## 常见问题

**这个特性会改变基于污点的 Pod 驱逐的现有行为吗？**

不会，基于污点的 Pod 驱逐行为保持不变。如果特性门 `SeparateTaintEvictionController` 被关闭，仍会继续使用带 taint-manager 的旧版 node-lifecycle-controller。

**启用/使用这个特性会导致现有 SLI/SLO 所覆盖的操作耗时增加吗？**

不会。

**启用/使用这个特性会导致资源占用（CPU、RAM、磁盘、IO 等）增加吗？**

运行独立的 `taint-eviction-controller` 带来的资源占用增量可以忽略不计。

## 了解更多

更多细节请参阅 [KEP](http://kep.k8s.io/3902)。

## 致谢

与任何 Kubernetes 特性一样，众多社区成员做出了贡献——从撰写 KEP 到实现新控制器，再到评审 KEP 与代码。特别感谢：

- Aldo Culquicondor (@alculquicondor)
- Maciej Szulik (@soltysh)
- Filip Křepinský (@atiratree)
- Han Kang (@logicalhan)
- Wei Huang (@Huang-Wei)
- Sergey Kanzhelevi (@SergeyKanzhelev)
- Ravi Gudimetla (@ravisantoshgudimetla)
- Deep Debroy (@ddebroy)

---

## 总结

- 拆分的是职责，不是行为：默认打开后驱逐结果与旧版一致，`SeparateTaintEvictionController=false` 可以完整退回。
- 关键收获是多了一个扩展点，默认实现可以被替换，这是为「本地盘 + 有状态负载」这类需要自定义驱逐策略的场景铺路。
- 观测面新增 `pod_deletion_duration_seconds` 与 `pod_deletions_total`，前者能直接看出驱逐是否被卡住，值得加进告警。
- 两种关闭方式语义不同：`--controllers=-taint-eviction-controller` 是「拆了但不跑」，特性门关闭是「不拆」，排障时要先确认用的是哪一种。
- 一句话：以前「发现节点坏了」和「把 Pod 请走」是同一段代码，现在它们之间只隔着一个 `NoExecute` 污点。
