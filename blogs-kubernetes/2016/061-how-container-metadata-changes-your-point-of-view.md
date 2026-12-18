# 容器元数据如何改变你看问题的方式

> 原文标题：How container metadata changes your point of view
> 原文链接：https://kubernetes.io/blog/2016/03/how-container-metadata-changes-your-point-of-view/
> 发布日期：2016-03-28
> 原文作者：Apurva Davé（Sysdig）

---

## 核心要点

- Kubernetes 的元数据有两种：`labels` 用于「标识」，`annotations` 用于「非标识」，本质都是 `key:value`；label 不要求唯一，一个对象可以带任意多个。
- label 最关键的能力是让人能在「物理视图」（主机与容器）与「逻辑视图」（应用与微服务）之间自由切换——这正是高利用率部署下仍能按服务排障的前提。
- 典型的分组层级是 `namespace -> replication controller -> pod -> container`，按这层标签聚合后，指标也会在对应层级汇总，于是可以先看服务、再决定要不要下钻到主机。
- 同一套标签还能画出服务拓扑图：方框代表服务的容器聚合（角标是容器数），连线代表服务间通信及其延迟。
- 元数据的扩展方向是把应用、环境、软件组件、云厂商都纳入同一套标签体系，这样任意切片的性能差异都能被快速比较。

## 导读

这篇文章回答的是一个很实际的问题：容器被调度得到处都是，你怎么还知道「服务」跑得好不好？Sysdig 的答案是元数据——具体说就是 Kubernetes 的 labels 和 annotations。作者用一个 3 节点 GKE 集群做例子，演示了同一批容器如何从「一堆看不出组织关系的主机上的进程」变成「按 namespace/RC/pod/container 分层聚合的服务视图」，再变成「带延迟标注的服务拓扑图」。文章不含代码，讲的是视角转换这件事本身：先看服务，需要时再下钻。读完你会明白为什么 labels 不是「打标签这么简单」，而是可观测性在 Kubernetes 上的地基。

---

没错，metadata 是个挺花哨的词。它实际的意思是「描述数据的数据」。这个定义本身帮助不大，但事实证明，元数据在容器环境里格外有用。当你面对任何复杂系统时，元数据的存在能帮你把系统里涌出的各种数据分类和处理，从而少掉点头发就摸到问题的核心。

在 Kubernetes 环境中，元数据是组织与理解「容器如何跨众多服务、机器、可用区甚至（未来）多云被编排」的关键工具。这些元数据也能被运行在 Kubernetes 之上的其他服务消费，帮助你管理应用。

下面我们看几个例子，但首先……

### Kubernetes 元数据快速入门

Kubernetes 元数据以[*labels*](https://kubernetes.io/docs/user-guide/labels/)（标签）和[*annotations*](https://kubernetes.io/docs/user-guide/annotations/)（注解）的形式大量存在。labels 被设计为基础设施的**标识性**元数据，而 annotations 被设计为非标识性的。两者的形式都很简单，就是通用的 `key:value` 对，长这样：

```
"labels": {
  "key1" : "value1",
  "key2" : "value2"
}
```

label 并不要求唯一；你环境里的任意多个对象可以携带同一个 label，一个对象也可以拥有很多 label。

那可以用哪些 label？这里只举几个例子。**警告**：一旦开始用，你可能会发现这功能能用的地方远不止几个！

- 环境：Dev、Prod、Test、UAT
- 客户：Cust A、Cust B、Cust C
- 层级：Frontend、Backend
- 应用：Cache、Web、Database、Auth

除了你自定义的 label，Kubernetes 还会自动为你的系统打上带有有用元数据的 label。默认 label 提供了关于整个 Kubernetes 层级的关键标识信息：Pod、Service、Replication Controller 和 Namespace。

### 让元数据开始干活

在 Kubernetes 里稍作停留你就会发现，label 有一个特别强大的用途，使它成为不可或缺的东西：

**Kubernetes 的 label 让你可以轻松地在主机的、容器的「物理」视图与应用、微服务的「逻辑」视图之间切换。**

从核心上讲，Kubernetes 这样的平台天生就是为了编排底层物理资源的最优使用而设计的。这是非常高效地消费私有云或公有云资源的方式，有时你确实需要把这些物理资源可视化出来。但现实中，绝大多数时候你最关心的首先是服务的性能。

然而在 Kubernetes 的世界里，要实现高利用率，就意味着一个服务的容器可能散落各处！那你到底怎么衡量这个服务的性能？这正是元数据登场的地方。借助 Kubernetes 元数据，无论底层容器物理上位于何处，你都能建立对服务性能的深入理解。

### 给我画张图

我们看一个快速例子把它具体化：监控你的应用。假设我们有一个跑在 GKE 上的小型 3 节点部署。可视化环境我们使用 Sysdig Cloud。下面是节点列表——注意每个主机名前面都加了 `gke`。我们能看到 CPU、内存、网络这些基本性能细节。

[](https://1.bp.blogspot.com/-NSkvJcEj0L0/VvmM1eWSlLI/AAAAAAAAA5w/YupjdMPz8aEmXjSt8xyZJVOoa4osyLYBg/s1600/sysdig1.png)

每台主机上都跑着若干容器。下钻到主机层面，就能看到各自关联的容器：

[](https://2.bp.blogspot.com/-7hrB4V8zAkg/VvmJRpLcQQI/AAAAAAAAAYA/Fz7pul56ZQ8Xus6u4zHBFAwe8HJesyeRw/s1600/Kubernetes%2BMetadata%2BBlog%2B2.png)

仅仅扫一眼单台主机上的容器列表，我看不出这些对象的职责有什么组织性。比如其中一些容器运行的是 Kubernetes 服务（如 kube-ui），另一些我们推测跟正在运行的应用相关（如 javaapp.x）。

现在让我们用一些 Kubernetes 提供的元数据，切换到以应用为中心的视角。先从按 label 建立组件层级开始，顺序是：

`Kubernetes namespace -> replication controller -> pod -> container`

这会按上述 label 把容器在对应层级上聚合起来。在下面的应用界面里，这种聚合与层级就显示在主机数据上方那条灰色的「grouping」栏里。可以看到，我们有一个 `prod` namespace，下面是一组服务（replication controller）。每个 replication controller 又可以由多个 pod 组成，pod 再往下由容器组成。

[](https://4.bp.blogspot.com/-7JuCC5kuF6U/VvmJzM4UYmI/AAAAAAAAAYE/iIhR19aVCpAaVFRKujflMo047PmzP0DpA/s1600/Kubernetes%2BMetadata%2BBlog%2B3.png)

除了通过 label 组织容器，这个视图还会在相关容器之间聚合指标，从而给出某个 namespace 或 replication controller 性能的单一视图。

**换句话说，有了这个基于元数据的聚合视图，你现在可以从监控与排障「服务」开始，只在必要时再下钻到主机和容器。**

在这个环境里再做一件事——用元数据把服务及其通信拓扑可视化。这里你会看到容器按服务组织，同时还有一张类似地图的视图，展示这些服务之间如何相互关联。

[](https://1.bp.blogspot.com/-URGCJheccOE/Vvmeh7VnzgI/AAAAAAAAA6I/WIz3pmcrk9A5sgadIU5J8lVObg32HFlQQ/s1600/sysdig4.png)

图中的方框代表由容器聚合而成的服务（每个方框右上角的数字告诉你包含多少容器），连线代表服务之间的通信及其延迟。

下图把这种「标签 → 逻辑视图」的转换画出来：

```
                      按 label 聚合
   物理视图 ─────────────────────────────▶ 逻辑视图

   node-1                                namespace: prod
     javaapp.1                             rc: web
     kube-ui                                 pod-a  -> container
     javaapp.2                               pod-b  -> container
   node-2                                namespace: kube-system
     javaapp.3                             rc: kube-ui
     javaapp.4
```

两种视图描述的是同一批容器，区别只在于聚合维度：物理视图按主机聚合，逻辑视图按 label 层级聚合。排障时从逻辑视图进入，只在确认问题落在某台机器上时才切回物理视图。

这种视图提供了又一种看待应用组件如何协同工作的方式——是逻辑的，而不是物理的。由此我可以理解服务性能、服务间关系以及底层资源消耗（本例中是 CPU）。

### 元数据：爱上它，用起来

以上是对元数据的一次相当快速的巡览，但我希望它能启发你花点时间思考它与你自己系统的关联，以及你可以怎么利用它。这里我们只搭了一个很简单的例子——应用与服务——但想象一下跨你的应用、环境、软件组件和云厂商收集元数据。你就能有效地快速评估这套基础设施任意切片的性能差异，同时 Kubernetes 还在高效地调度资源使用。

今天就可以开始用元数据来可视化这些资源；在后续文章里，我们会谈谈基于元数据的自适应告警有多强大。

> 💡 **译注**：为什么 label 能撑起这套逻辑视图？因为 label 是**选择器（selector）**的输入：Service 用它选 Pod，Replication Controller 用它数副本，监控系统用它做聚合维度。换句话说，label 不只是给人看的注释，它是 Kubernetes 内部各控制器互相「认领」对象的契约。也正因如此，改 label 可能直接改变流量走向和副本归属——这是它和 annotation 最本质的区别：annotation 只存不选。

## 总结

- labels 与 annotations 的分界是「是否参与选择」：labels 被 selector 消费、会改变系统行为；annotations 只被工具读取、不影响调度与流量。
- 排障的正确起点是逻辑视图而非物理视图：先按 namespace/RC/pod 聚合看服务指标，确认异常与某台机器相关后再下钻，能省掉大量噪声。
- 聚合的前提是标签规范统一——层级顺序、命名约定一旦各团队各写一套，聚合就退化成堆在一起的一堆线条。
- 2016 年文章里的 Replication Controller 今天已由 Deployment/ReplicaSet 取代，但「按 label 层级聚合」这套方法论在 Prometheus、Grafana 里原样保留了下来。
- 元数据驱动监控的边界在于基数：标签越多、取值越散，时间序列数量越容易爆炸，这是后来 cardinality 问题的最早伏笔。
