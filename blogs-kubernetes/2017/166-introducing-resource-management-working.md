# 资源管理（Resource Management）工作组介绍

> 原文标题：Introducing the Resource Management Working Group
> 原文链接：https://kubernetes.io/blog/2017/09/introducing-resource-management-working/
> 发布日期：2017-09-21
> 原文作者：Jeremy Eder（Red Hat）

---

## 核心要点

- Resource Management Working Group 于 2017 年 1 月成立，由 Red Hat 的 Derek Carr 与 Google 的 Vishnu Kannan 领导。
- 工作组的定位是跨 SIG 协作：向 sig-node 与 sig-scheduling 提供输入，但不代表任何 SIG 做系统级决策。
- 首批路线图有 4 项：Device Manager（设备插件）、CPU Manager（Guaranteed QoS 下的静态 CPU 分配）、HugePages 支持、Resource Class 抽象。
- 目标负载的共同特征是确定性性能（治理长尾延迟）、单机与跨节点隔离、特殊硬件依赖、可预测且可复现的放置。
- 2017 年 5 月首次线下 kickoff，Intel、NVIDIA、Google、IBM、Red Hat、Microsoft 等公司参与。
- 当时已覆盖有状态应用、批处理 Job 与 Alpha 阶段的 GPU 支持，但作者认为这只占全球算力需求的一小部分。

## 导读

Kubernetes 早期最擅长的负载是「无状态、可随时替换」的 Web 服务，而计算化学、金融仿真、机器学习训练这类负载需要的是独占 CPU 核、NUMA 亲和、GPU/FPGA 设备与确定的放置位置。这篇文章是 Resource Management Working Group 的成立说明：为什么要在社区里单独立一个跨 SIG 的工作组，它和 sig-node、sig-scheduling 是什么关系，以及第一阶段要推动哪四件事。对想理解 Kubernetes 资源模型（QoS、device plugin、CPU manager、hugepages）后来如何演进的读者，这篇是那条线的起点。

---

## 我们为什么在这里？

Kubernetes 已经演进到能支持多样且日益复杂的应用类别。我们可以接纳并横向扩展基于微服务、批处理作业，以及有持久化存储需求的有状态应用等现代云原生 Web 应用。

然而，Kubernetes 仍有改进空间；例如，运行需要专用硬件的工作负载，或者那些在把硬件拓扑纳入考虑后表现明显更好的负载。这些冲突会让某些应用类别（尤其是在成熟的垂直行业里）难以采用 Kubernetes。

我们在这里看到了前所未有的机会，而错过的代价很高。Kubernetes 生态必须为那些尚未被服务到的负载，以有意义的方式提供通往下一代系统架构的可消费路径。Resource Management Working Group 需要与其他 SIG 一起，展示出客户希望看到的愿景，同时让解决方案能在一个完全集成、经过深思熟虑的端到端栈中良好运行。

Kubernetes 的工作组（Working Group）是在某个挑战需要跨 SIG 协作时创建的。例如，Resource Management Working Group 主要与 sig-node 和 sig-scheduling 合作，推动 Kubernetes 支持更多的资源管理能力。我们会频繁征询来自各 SIG 的关键贡献者，因为工作组不代表任何 SIG 去做系统级决策。

这一点的一个例子，也是工作组的一项关键收益，就是它与 sig-node 的关系。我们先确保节点可靠性工作的若干个版本（在 1.6 中完成）收尾，然后才在上面考虑特性设计。那些设计是用例驱动的：先研究各类负载的技术需求，再按对最大用户群体的可度量影响排序。

## 目标负载与用例

工作组的关键设计原则之一是：用户体验必须保持简洁、可移植，同时仍要暴露出业务与应用所需的基础设施能力。

虽然这不代表任何承诺，但我们希望在足够长的时间之后，Kubernetes 能最优地运行金融服务负载、机器学习/训练、网格调度器、MapReduce、动画渲染负载等等。作为一个用例驱动的工作组，我们会考虑潜在的应用集成方式，从而也让互补的独立软件厂商生态能在 Kubernetes 之上繁荣发展。

## 为什么要做这件事？

Kubernetes 已经很好地覆盖了通用 Web 托管能力，那为什么还要费力去扩展 Kubernetes 的负载覆盖面？事实是，今天被 Kubernetes 优雅覆盖的负载，只代表全球算力使用的一小部分。我们有一个巨大的机会，可以安全而有条理地扩大能最优运行在 Kubernetes 上的负载集合。

到目前为止，在扩大负载覆盖面上已有可展示的进展：

- 有状态应用，如 Zookeeper、etcd、MySQL、Cassandra、ElasticSearch
- 作业（Job），比如处理当天日志的定时事件，或其他批处理
- 通过 Alpha 阶段的 GPU 支持来加速机器学习与计算密集型负载

总体来看，Kubernetes 的参与者们从客户那里听到的是：我们还需要走得更远。2014 年容器大受欢迎之后，业界话语围绕着一个更现代的、基于容器的、数据中心级负载编排器展开，大家都在规划自己的下一套架构。

因此，我们开始倡导扩大 Kubernetes 覆盖的负载范围，从总体概念一直到具体特性。我们的目标是把控制权与选择权交到用户手里，帮助他们带着信心走向自己选择的基础设施策略。在这场倡导中，我们很快发现有一大批志同道合的公司，愿意拓宽 Kubernetes 能编排的负载类型。于是，这个工作组诞生了。

## Resource Management Working Group 的由来

在 2016 年 [CloudNativeCon | KubeCon Seattle](http://events.linuxfoundation.org/events/kubecon/program/schedule) 之后的 Kubernetes Developer Summit 上，经过大量开发与特性[讨论](https://docs.google.com/document/d/1p7scsTPzPyouktBFTxu4RhRwW8yUn5Lj7VGY9SaOo-8/edit?ts=5824ee1f)，我们决定把松散组织的这个群体[正式化](https://groups.google.com/d/msg/kubernetes-dev/Sb0VlXOM8eQ/La3YCe2-CgAJ)。2017 年 1 月，Kubernetes 的 *[Resource Management Working Group](https://github.com/kubernetes/community/tree/master/wg-resource-management)* 成立。这个小组（由 Red Hat 的 Derek Carr 与 Google 的 Vishnu Kannan 领导）最初被设定为一个临时举措，主要向 sig-node 与 sig-scheduling 提供指导。然而，由于工作组内目标的跨领域性质，以及很快浮现出来的[路线图](https://docs.google.com/spreadsheets/d/1NWarIgtSLsq3izc5wOzV7ItdhDNRd-6oBVawmvs-LGw/edit)深度，Resource Management Working Group 在头几个月里就成为了一个独立实体。

最近，来自 Google 的 Brian Grant（@bgrant0607）在他的 [Twitter 时间线](https://twitter.com/bgrant0607/status/862091393723842561)上发布了下面这张图。它有助于解释各个 SIG 的职责，并展示 Resource Management Working Group 在整个项目组织中的位置。

*（原文此处嵌入了 Brian Grant 在 Twitter 上发布的一张 SIG 组织架构图；抓取的正文只保留了图片占位、没有图片资源，故此处从略。该图的作用是标出各 SIG 的职责边界，以及 Resource Management Working Group 在整个项目组织中的位置。）*

为了给这项工作提供启动推力，Resource Management Working Group 于 2017 年 5 月举行了首次面对面的 kickoff 会议。感谢 Google 提供场地！

来自 Intel、NVIDIA、Google、IBM、Red Hat 和 Microsoft（以及其他公司）的人参加了这次会议。
你可以在[这里](https://docs.google.com/document/d/13_nk75eItkpbgZOt62In3jj0YuPbGPC_NnvSCHpgvUM/edit)读到那场为期三天的会议的成果。

在 Resource Management Working group 的[章程](https://github.com/kubernetes/community/tree/master/wg-resource-management)中，列出了该工作组为扩大 Kubernetes 负载覆盖而排定优先级的功能清单：

- 支持性能敏感的负载（独占核、CPU pinning 策略、NUMA）
- 集成新的硬件设备（GPU、FPGA、Infiniband 等）
- 改进资源隔离（本地存储、hugepages、缓存等）
- 改进服务质量（性能 SLO）
- 性能基准测试
- 与上述特性相关的 API 与扩展

讨论清楚地表明，各类负载的需求之间存在大量重叠，因此我们应当去重，并做通用的管道化（plumb）设计。

## 负载特征

最初选定的一组用例共享以下一项或多项特征：

- 确定性性能（治理长尾延迟）
- 单节点内的隔离，以及共享同一控制面的多节点组内的隔离
- 对高级硬件和/或软件能力的依赖
- 可预测、可复现的放置：应用需要在放置上获得细粒度保证

Resource Management Working Group 正在牵头支持这些负载需求的功能设计与开发。我们的目标是为这些场景提供最佳实践与模式。

## 初期范围

在最近这次面对面会议之前的几个月里，我们讨论过如何安全地抽象资源——既保持可移植性与简洁的用户体验，又能满足应用需求。工作组最终得出了一份跨多个版本的[路线图](https://docs.google.com/spreadsheets/d/1NWarIgtSLsq3izc5wOzV7ItdhDNRd-6oBVawmvs-LGw/edit)，其中包含 4 个中短期目标，这些目标所面向的负载之间重叠度很高：

- [Device Manager（插件）提案](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/resource-management/device-plugin.md)

  - Kubernetes 应提供对 NIC、GPU、FPGA、Infiniband 等硬件设备的访问能力。
- [CPU Manager](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/node/cpu-manager.md)

  - Kubernetes 应提供一种方式，让用户通过 Guaranteed QoS 层请求静态的 CPU 分配。此阶段不支持 NUMA。
- [Kubernetes 中的 HugePages 支持](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/resource-management/hugepages.md)

  - Kubernetes 应提供一种方式，让用户能消费任意大小的 huge page。
- [Resource Class 提案](https://github.com/kubernetes/community/pull/782)

  - Kubernetes 应为 CPU 与内存之外的设备实现一个抽象层（类似 StorageClass），让用户以可移植的方式消费资源。例如，一个 Pod 如何请求一块有最小内存量的 GPU？

## 参与进来

我们的章程文档中有一节 [Contact Us](https://github.com/kubernetes/community/tree/master/wg-resource-management#contact-us)，其中包含邮件列表、Slack 频道和 Zoom 会议的链接。往期会议的录像会传到 [Youtube](https://www.youtube.com/channel/UCyfvrmhAGcsFlJeGgZQvZ6g)。我们计划在 Austin 举办的 2017 Kubernetes Developer Summit（[CloudNativeCon | KubeCon](http://events.linuxfoundation.org/events/cloudnativecon-and-kubecon-north-america)）上讨论这些话题以及更多内容。欢迎来参加我们的会议（用户、客户、软件与硬件厂商都欢迎），为这个工作组做贡献！

> 💡 **译注**：这四项路线图其实都在回答同一个问题——**「除了 CPU 与内存的整数数量，Kubernetes 还能表达什么资源约束？」** 在 2017 年，答案只有 `resources.requests/limits`，颗粒度是「几个 milliCPU」，节点内部完全交给 CFS 调度。Device Manager 解决的是「节点上有哪些我无法用数字表示的硬件」；CPU Manager 解决的是「我要的是第 3 号核，而不是任意一份 0.5 核算力」；HugePages 解决的是「我要的是 2Mi 页而不是 4Ki 页内存」；Resource Class 则想把这些都收敛成类似 StorageClass 的可移植抽象。理解这条脉络就能明白，为什么后来做出来的东西看起来总是「先有设备插件、再有 DRA」——因为每一层都在把「节点内部的物理事实」提升为「可以通过 API 声明的属性」。

---

## 总结

- **工作组成立的动因是「负载覆盖率」，不是性能优化。** 作者反复强调的是 Kubernetes 目前只承接了全球算力的一小部分，而不是现有负载跑得不够快。
- **跨 SIG 但不越权的定位很关键。** 工作组产出设计与需求，决策权仍在 sig-node 与 sig-scheduling，这决定了它推动事情的方式是协商而非指令。
- **先收尾旧账，再设计新特性。** 等到 1.6 的节点可靠性工作完成之后才动特性设计，这条顺序避免了在不可靠的基础上叠加抽象。
- **四项初期目标共享同一个抽象难题。** 设备、CPU 核、大页内存、可移植资源类——都是在用有限的 API 字段描述节点内部的物理差异，接口设计稍有不慎就会失去可移植性。
- **用例驱动意味着先研究再排序。** 工作组的方法论是先调研各类负载的技术要求，再按对最大用户群体的可度量影响排序，而不是按厂商意愿排序。
- **当时的进展与目标是两回事。** 有状态应用、Job、Alpha GPU 支持是可以展示的成果，而金融服务、ML 训练、网格调度器、渲染都还只是「希望」——文章本身明确声明这不构成承诺。
