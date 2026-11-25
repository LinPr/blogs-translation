# ING 银行：Volcano 如何支撑其大数据分析平台

> 原文标题：ING Bank: How Volcano empowers its big data analytics platform
> 原文链接：https://www.cncf.io/blog/2023/02/21/ing-bank-how-volcano-empowers-its-big-data-analytics-platform/
> 发布日期：2023-02-21

---

## 核心要点

- ING 的数据分析平台（DAP）上有 400+ 项目，用户 5.32 亿、员工 5.6 万、业务覆盖 40+ 国家；受银行业合规与数据孤岛限制，平台必须同时做到自助、强隔离与强合规。
- 迁移前，ING 把 Hadoop 与 Kubernetes 资源静态切分：白天两边各用各的，Spark 高峰拿不到额外资源；夜间 Kubernetes 全空闲也无法借给 Hadoop，整体利用率被锁死。
- 换成 Kubernetes + Volcano 后资源不再静态划分，可按 Pod、批任务与交互式任务的优先级和资源压力动态再分配：白天批任务借用在线服务的空闲资源，夜间批任务吃满整个集群。
- Volcano 作为 Spark on Kubernetes 的默认批调度器（自 Apache Spark 3.3 起）提供带权重优先级的队列、队列限额之上的超额提交、抢占、竞争负载的可配置策略，并兼容 Yarn 调度语义。
- DRF（Dominant Resource Fairness）按「主导资源份额」排序：18 CPU / 72 GB 的集群里，User1 份额 0.33、User2 份额 0.67，因此先调度 User1 的作业；低份额作业天然获得更高优先级。
- ING 自己补了几块平台能力：DRF 调度仪表盘、节点空闲资源预留、自动队列管理、新的 Prometheus 指标、Grafana 看板更新、kube-state-metrics 更新与集群角色收敛，并计划回馈社区。

## 导读

这篇文章讲的是一次很典型的「调度器替换」：把 Spark 作业从 Yarn 搬到 Kubernetes 时，原生调度器并不理解「作业」这个概念，于是资源切分只能靠静态分区，利用率被锁死。Volcano 补上的正是批调度这一层——队列、优先级、抢占、DRF 公平性、资源预留。文章给了 ING 的真实规模（400+ 项目、700+ 集群级别的体量虽然没提，但 5.6 万员工的银行平台并不小），也给了 DRF 的具体算术。读完你能判断：什么样的平台该考虑 Volcano，以及它到底补了 Kubernetes 的哪一块短板。

---

## 概述

在 KubeCon 北美 2022 上，来自 ING 集团的 Krzysztof Adamski 与 Tinco Boekestijn 做了一场主题演讲「Efficient Scheduling Of High Performance Batch Computing For Analytics Workloads With Volcano」。演讲聚焦于云原生批计算项目 Volcano 如何为 ING 数据管理平台上的大数据分析作业提供高性能调度支持。

更多细节见：[KubeCon + CloudNativeCon North America](https://events.linuxfoundation.org/archive/2022/kubecon-cloudnativecon-north-america/program/schedule/)

## ING 简介

荷兰国际集团（Internationale Nederlanden Groep，ING）是一家源自荷兰的全球性金融机构，1991 年由荷兰保险公司 Nationale-Nederlanden 与国家邮政银行 NMB Postbank 合并而成。

ING 在全球 40 多个国家提供服务，核心业务是银行、保险与资产管理。其 5.6 万名员工服务全球 5,320 万客户，包括自然人、家庭、企业、政府，以及 IMF 这类组织。

## 业务背景

针对银行业的监管与限制因国家/地区而异。数据孤岛、数据安全与合规要求可能非常棘手，引入新技术并不容易。因此 ING 构建了数据分析平台（Data Analytics Platform，DAP），为员工提供安全的自助服务能力，覆盖服务的全流程管理。

2013 年，他们提出了数据平台的构想。2018 年，ING 引入云原生技术升级其基础设施平台。此后，越来越多的员工与部门转向该平台，目前数据索引平台上已有 400 多个项目。

他们的目标是在一个高度安全、自助式的平台上满足全部分析需求，该平台具备以下特征：

1. 开源工具模式
2. 强大的计算能力
3. 严格的安全与合规措施
4. 一个平台服务所有需求
5. 兼顾全球与本地

## 挑战与解决方案

ING 正在从 Hadoop 迁移到 Kubernetes。他们在作业管理与多框架支持上遇到了一些挑战，例如：

1. 作业管理
   1. Pod 调度：不感知上层应用
   2. 缺少细粒度的生命周期管理
   3. 缺少任务与作业之间的依赖关系
2. 调度
   1. 缺少基于作业的调度，例如排序、优先级、抢占、公平调度与资源预留
   2. 缺少高级调度算法，例如基于 CPU 拓扑、任务拓扑、IO 感知与回填（backfilling）的算法
   3. 作业、队列与命名空间之间缺少资源共享
3. 多框架支持
   1. 对 TensorFlow、PyTorch 等框架的支持不足
   2. 每个框架的管理都很复杂（例如资源规划与共享）

如果 Kubernetes 在批计算作业的调度与管理上能像 Yarn 一样易用，那么用 Kubernetes 管理应用（无状态甚至是有状态应用）会是完美选择。Yarn 对 TensorFlow、PyTorch 等的支持同样有限。因此 ING 开始寻找更好的方案。

### Kubernetes + Hadoop

在管理集群时，ING 曾把 Hadoop 与 Kubernetes 分开。几乎所有 Spark 作业跑在 Hadoop 集群上，其他任务与算法跑在 Kubernetes 集群上。他们希望把所有作业都跑在 Kubernetes 集群中以简化管理。

当 Kubernetes 与 Yarn 并存时，Kubernetes 与 Hadoop 的资源是被静态划分的。工作时段内，Hadoop 应用与 Kubernetes 各用自己的资源；Spark 任务压力很大时也拿不到额外资源。到了夜间，集群里只剩批处理任务，所有 Kubernetes 资源都闲置，却无法分配给 Hadoop。这种情况下资源没有被充分利用。

### Kubernetes + Volcano

当用 Kubernetes 管理集群、用 Volcano 调度 Spark 任务时，资源就不需要静态划分了。集群资源可以按 Pod、批任务与交互式任务的优先级和资源压力动态再分配，从而大幅提升集群资源的整体利用率。

例如在工作时段，普通服务应用的空闲资源可以被批处理与交互式应用临时借用；在节假日或夜间，批处理应用可以使用全部集群资源做数据计算。

两种资源划分方式的差别如下：

{{< figure src="/images/posts/cncf/315-ing-bank-how-volcano-empowers-its-big-data-analytics-platform/02-static-vs-dynamic.svg" caption="静态划分把同一批物理资源切成互不相通的两半，任何一侧的高峰都只能干等；动态共享让闲置资源按优先级与压力在批任务与在线服务之间流动。" >}}

Volcano 是为 Kubernetes 开发的批调度引擎，具备以下能力：

1. 带权重优先级的作业队列
2. 若集群有富余容量，可提交超出队列限额的资源
3. 当更多 Pod 到来时，可以抢占已有 Pod
4. 可配置策略来处理相互竞争的工作负载
5. 兼容 Yarn 调度

Volcano 在批调度方面补齐了 Kubernetes 的能力。自 Apache Spark 3.3 起，Volcano 成为 Spark on Kubernetes 的默认批调度器，安装与使用都更简单了。

下图是一次批作业从提交到落地的路径：

{{< figure src="/images/posts/cncf/315-ing-bank-how-volcano-empowers-its-big-data-analytics-platform/01-scheduling-flow.svg" caption="Spark 作业先进入带权重与限额的 Volcano 队列，volcano-scheduler 按 DRF 计算的主导资源份额排序、必要时抢占，最后 bind 到节点由 kubelet 拉起 Pod。" >}}

## 重点特性

### 冗余与本地亲和性

Volcano 保留了 Kubernetes 针对 Pod 的亲和性与反亲和性策略，并为任务（task）增加了对应的策略。

### 主导资源公平性（DRF）

DRF 的核心思想是：在多资源环境中，资源分配应由某个实体（用户或队列）的**主导份额**决定。volcano-scheduler 观察每个作业所请求的主导资源，并把它作为衡量集群资源使用的尺度。基于这个主导资源，volcano-scheduler 计算该作业的份额。份额越低的作业，调度优先级越高。

举个例子：某集群共有 18 个 CPU 与 72 GB 内存，User1 与 User2 各分配到一个队列。任何提交的作业都会基于主导资源获得自己的调度优先级。

- 对 User1，CPU 份额为 0.33（6/18），内存份额为 0.33（24/72），最终份额为 0.33。
- 对 User2，CPU 份额为 0.67（12/18），内存份额为 0.33（24/72），最终份额为 0.67。

在 DRF 策略下，份额更低的作业会被优先调度，也就是 User1 提交的作业。

集群中的队列资源可以通过配置权重来划分。不过队列中超额的（overcommitted）任务可以使用其他队列的空闲资源。在这个例子里，User2 在耗尽自己队列的 CPU 之后，可以使用 User1 的空闲 CPU；当 User1 提交新任务时，就会触发资源抢占，回收被其他队列占用的资源。

> 💡 **译注**：DRF 之所以用「主」导资源而不是把 CPU 和内存加起来算，是因为两者不可通约——18 个 CPU 与 72 GB 内存没有共同的度量单位。DRF 先找出每个作业消耗最多的那一种资源，用它归一化后的占比作为「份额」，这样异构作业之间才能比较「谁占用得更多」。Allocation 一旦超过配额，份额上升、优先级下降，公平性就自动形成了。

### 资源预留

批计算任务与其他服务可能互相抢占资源、产生冲突。假设集群里有两个可用节点，而我们需要在集群中部署一个统一的服务层对外提供服务（比如 Presto，或 Alluxio 这类缓存服务），此时批计算任务可能已经吃光了全部资源，导致这个服务层既无法部署也无法升级。因此 ING 的平台现在允许用户为其他服务预留一部分资源。

### DRF 仪表盘

ING 基于 Volcano 的监控数据构建了一个 DRF 调度仪表盘，用于获取不同层级的调度数据。在服务集群中，ING 把交互式用户的任务放在一个队列，把数据平台上所有关键项目的计算任务放在另一个队列。ING 可以从其他队列拿一些资源给关键项目队列，但这对交互式用户的任务并没有好处。

ING 正在考虑展示集群使用的峰值时段，为用户提供更多信息。这样一来，用户可以根据集群资源的就绪情况决定何时启动自己的任务，在不改动后台复杂配置的前提下提升计算性能。

## 小结

Volcano 把批任务调度做了抽象，让 Kubernetes 能更好地为 ING 提供任务调度服务。ING 将把他们开发的功能回馈给社区，例如 DRF 仪表盘、每个节点上的空闲资源预留、自动队列管理、新的 Prometheus 监控指标、Grafana 看板更新、kube-state-metrics 更新，以及集群角色（cluster role）限制。

关于 Volcano 的更多信息：

**GitHub：** <https://github.com/volcano-sh/volcano>

**Volcano 官网：** <https://volcano.sh/en>

**周会：** <https://zoom.us/j/91804791393>

---

## 总结

- **问题不在 Kubernetes 会不会调度，而在它不懂「作业」**：Pod 级调度没有队列、优先级、抢占与作业内任务依赖，这正是 Yarn 长期占住大数据场景的原因。
- **换调度器的真实收益是利用率**：静态切分下白天闲的给不了 Hadoop、夜里闲的给不了 K8s；动态再分配把这两段时间的空转都变成了产能。
- **DRF 的计算值得记住**：主导资源占比决定份额，份额低者优先——这套规则让「多资源、异构作业」的公平比较成为可能，也解释了为什么超额使用会自然触发优先级下降。
- **两个容易踩的坑**：一是超额（overcommit）依赖别的队列有空闲，一旦对方提交新任务就会触发抢占，所以要接受「借来的资源随时可能被收回」；二是资源预留是必须的，否则批任务可以把 Presto/Alluxio 这类服务层饿死，连升级都做不了。
- **判断标准**：如果你的平台同时跑 Spark/TensorFlow/PyTorch 这类批作业和交互式服务，且希望两者共享一个集群，那么 Volcano 值得评估；如果只有在线服务，原生调度器足够。
