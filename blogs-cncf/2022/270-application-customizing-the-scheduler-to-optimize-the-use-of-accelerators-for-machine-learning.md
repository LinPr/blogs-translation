# 应用实践：定制调度器，优化机器学习场景下的加速器使用

> 原文标题：Application: Customizing the scheduler to optimize the use of accelerators for machine learning
> 原文链接：https://www.cncf.io/blog/2022/11/21/application-customizing-the-scheduler-to-optimize-the-use-of-accelerators-for-machine-learning/
> 发布日期：2022-11-21
> 原文作者：Patrick Fu（Gemini Open Cloud）

---

## 核心要点

- 默认 kube-scheduler 只看 CPU、内存、网络，完全不感知 GPU 利用率；而 GPU 计算是异步主从结构，CPU 把向量计算交出去之后无法中断，所以「CPU 空闲」不代表节点适合再塞 ML Pod。
- Kubernetes 默认不允许 GPU 共享，一张卡在整个负载期间被独占，随着单卡算力变强，实际利用率往往很低——这是要改调度器的第二个理由。
- Gemini 的做法是「时间片分片」：把一个物理 GPU 按时间轮流分给一组 sharePOD，每个 sharePOD 声明自己能占用的目标百分比。
- 架构上分三块：scheduler 后端按剩余容量选节点、device manager 维护 vGPU 到物理 GPU 的映射与累计用量、每个节点上的 front-end（CUDA API hook 库）实时采集用量并回传。
- 用户视角没有变化：sharePOD 就是普通 Pod，只是多声明一个 GPU 百分比；绑定之后，后端会在 GPU 释放时挑「当前离目标利用率最远」的 sharePOD 补位。
- 公平调度策略是下一步：按 ML 任务类型动态分配时间片，进一步提高 GPU 利用率。

## 导读

这篇文章要回答的是一个很具体的问题：ML 负载跑在 Kubernetes 上，为什么默认调度器会把 GPU 用得很差，以及要怎么改。作者给出三条理由——调度器不感知 GPU、GPU 不可共享、缺少按用量的公平调度——然后展开 Gemini 的实现：用时间片把一张物理 GPU 切成多个 sharePOD，靠设备管理器维护虚拟到物理的映射，靠节点上的 CUDA hook 采集真实用量回传，形成一个持续的调度闭环。篇幅不长，价值在于它把一个「调度器插件」的完整责任边界拆清楚了：谁选节点、谁记账、谁采集。适合正在评估 GPU 共享方案的平台团队。

---

凭借新一代 Kube 调度器框架的细粒度与插件化架构，默认调度器可以被定制来处理不同类型的负载，从而提升性能并优化硬件资源的使用。Gang Scheduling（参考 #5）、Capacity Scheduling（参考 #6）、GPU Binpacking（参考 #7）这类负载场景都可以从新调度器框架中受益：通过实现插件对任务（即 POD）做过滤（filter）、打分（prioritize）和绑定（bind）到工作节点，以满足各自的诉求。细节请见对应的参考文献。

在 Gemini Open Computing，我们同样利用调度器框架来调度机器学习与推理任务，以优化 GPU 的使用。下面展开讲讲。

## 为什么 AI 负载需要把加速器纳入考虑

GPU 这类加速器近年来在机器学习（ML）领域极受欢迎，因为它能处理大规模分布式计算任务。同时，得益于容器架构的敏捷性与丰富的 ML 框架镜像，用 Kubernetes 管理 ML 负载集群也变得非常普遍。我们需要为 ML 负载修改默认调度器，原因有三个：

### 1. GPU 对 ML 负载的性能影响巨大

默认的 Kube 调度器只考虑工作节点的 CPU、网络、内存利用率，完全不考虑 GPU 利用率。此外，加速器计算是异步的主从架构：一旦 CPU 把向量计算交给 GPU，即使 CPU 随后空闲，也无法中断 GPU。因此默认调度器很可能无法为运行 ML 负载的 POD 选到最合适的工作节点。

### 2. 多个 POD 共享一张物理 GPU（GPU 分片）

Kubernetes 的集群管理不允许共享 GPU，这意味着在整个 ML 负载期间，你必须把整张 GPU 分配给一个 POD。而近年来 GPU 算力越来越强，ML 计算中 GPU 常常处于利用不足的状态。

### 3. 公平共享调度的能力

视具体的机器学习类型而定，GPU 的使用方式差异很大。我们可以在实时基础上动态分配时间片段，以此优化 GPU 使用、提高利用率。

{{< figure src="/images/posts/cncf/270-application-customizing-the-scheduler-to-optimize-the-use-of-accelerators-for-machine-learning/02-why-customize.svg"
    caption="左侧是默认调度器的视野：CPU、内存、网络三项指标；右侧是改造后要补上的能力——把 GPU 纳入过滤与打分、允许一张卡切成多个 sharePOD、并按实时用量决定补位顺序。" >}}

## GPU 分片

Gemini 通过在多个 POD（称为 sharePOD）之间对一张物理 GPU 做**时间片**切分来实现 GPU 共享。每个 sharePOD 是某个 ML 负载的一部分，最多可以使用物理 GPU 的一个目标百分比。GPU 分片调度的后端实现包含一个 device manager，负责把虚拟 GPU 映射到物理 GPU，同时跟踪每个 sharePOD 对物理 GPU 的使用情况。

从用户视角看，sharePOD 和普通 POD 没有区别，用户只需指定这个 POD 允许消耗物理 GPU 的目标百分比。Gemini 的 GPU 分片调度器在每个工作节点上都有一个 front-end 来监控 GPU 使用率，front-end 会把 POD 的实时用量发给调度器后端，以便后端决定下一个要调度的 POD。

从调度器后端的视角看，当用户创建一个带「部分 GPU」规格的 sharePOD 时，后端会遍历工作节点集合，把该 sharePOD 绑定到剩余容量满足要求的节点上。于是一组 sharePOD 绑定到同一个共享该 GPU 的工作节点。front-end 是一个 CUDA API hook 库，它能检测 GPU 何时被释放；一旦发生，后端就会去调度那些正在等待 GPU、且当前离目标利用率最远的 POD。

下面这张图对应原文的 Figure 4，描绘的是 Gemini GPU 分片的实现：当用户请求一个只占部分 GPU 的 POD 时，Gemini 调度器会分配一个 sharePOD，并请求 device manager 把这个 sharePOD 映射到最适合该请求的工作节点。我们定制的调度器包含一个 front-end，用于采集 sharePOD 的实际 GPU 用量，并回传给 device manager 实时更新总消耗量。这样 Gemini 调度器后端就能决定该工作节点上下一个要调度的 sharePOD 是谁。

{{< figure src="/images/posts/cncf/270-application-customizing-the-scheduler-to-optimize-the-use-of-accelerators-for-machine-learning/01-scheduling-loop.svg"
    caption="调度闭环：创建 sharePOD → 后端按剩余容量选节点 → device manager 建立 vGPU 映射 → 节点 front-end 采集真实用量并回传，回传值决定下一个补位者。" >}}

> 💡 **译注**：为什么必须有一个「节点侧采集 → 后端记账」的回路？因为时间片分片本质上是在赌「每个 sharePOD 会主动收敛到它声明的百分比」。GPU 是独占式硬件，一旦某个进程拿到卡就可能一直占着，内核调度器管不到显存里的计算。只有持续拿到真实用量，后端才知道谁超发、谁在挨饿，从而在 GPU 释放的那一刻把机会让给最需要的那个 sharePOD——这也是它跟「静态切分 MIG 分区」最根本的区别：MIG 靠硬件隔离，这里靠用量观测加调度纠偏。

我们还设计了一套公平共享的调度策略，详情请见我们的下一篇文章。

Gemini Open Cloud 是 CNCF 会员，也是 CNCF 认证的 Kubernetes 服务提供商。凭借十余年的云技术经验，Gemini Open Cloud 是台湾地区云技术的早期领导者。

我们目前是国家级 AI 云软件与 Kubernetes 技术及服务提供商，也是许多企业导入与管理容器平台的最佳伙伴。

除既有产品「GOC AI Console」与「GOC API Gateway」之外，Gemini Open Cloud 还为企业提供云原生与 Kubernetes 相关技术服务的咨询与导入，帮助企业拥抱云原生、达成数字化转型目标。

## K8s 调度器系列参考

- [Kubernetes worker nodes](https://www.aquasec.com/cloud-native-academy/kubernetes-101/kubernetes-nodes/)
- [Kube scheduler Framework](https://github.com/kubernetes/enhancements/blob/master/keps/sig-scheduling/624-scheduling-framework/README.md)
- [Creating a Kube schedule plugin](https://medium.com/@juliorenner123/k8s-creating-a-kube-scheduler-plugin-8a826c486a1)
- [Sample Scheduler framework Plugins](https://github.com/kubernetes-sigs/scheduler-plugins)
- [Gang Scheduling](https://dhingrayash001.medium.com/gang-scheduling-in-operating-system-bd408eee243)
- [Capacity Scheduling](https://www.techtarget.com/searcherp/definition/finite-capacity-scheduling)
- [GPU Binpacking](https://www.alibabacloud.com/blog/the-burgeoning-kubernetes-scheduling-system-part-3-binpack-scheduling-that-supports-batch-jobs_597321)

## 总结

- **默认调度器的问题不在算法，而在指标缺失**：filter / prioritize 两阶段再好，只要输入里没有 GPU 利用率，就选不出对 ML 负载最优的节点。补指标比换调度器更关键。
- **GPU 不可中断这件事决定了调度粒度**：CPU 把计算交给 GPU 后无法打断，所以「按 CPU 空余塞 Pod」在 ML 场景会直接伤到正在跑的负载。
- **时间片分片是软共享，不是硬隔离**：sharePOD 声明的是「目标百分比」，实际达成依赖持续观测与调度纠偏；如果要硬隔离，应该看 MIG 这类硬件切分方案。
- **三组件分工要记清**：scheduler 后端负责选节点、device manager 负责 vGPU 映射与记账、节点 front-end（CUDA API hook）负责采集。少任何一环，闭环就断了。
- **对使用者是零门槛**：sharePOD 就是普通 Pod 加一个百分比参数，这也是它比「让业务改代码适配 GPU 共享」更容易推广的原因。
- **原文没给的部分**：公平共享策略的具体算法、时间片长度、以及超发时的抢占行为都留给了「下一篇文章」，评估时需要另行索取。
