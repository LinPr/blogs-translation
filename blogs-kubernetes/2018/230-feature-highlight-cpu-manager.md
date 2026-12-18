# 特性聚焦：CPU Manager

> 原文标题：Feature Highlight: CPU Manager
> 原文链接：https://kubernetes.io/blog/2018/07/24/feature-highlight-cpu-manager/
> 发布日期：2018-07-24
> 原文作者：Balaji Subramaniam（Intel）、Connor Doyle（Intel）

---

## 核心要点

- CPU Manager 在 1.10 起是 Kubelet 里的 beta 特性，从 1.10 起**默认以 `none` 策略启用**；要拿到独占 CPU 必须显式切到 `static` 策略。
- 使用门槛只有两条：Pod 属于 **Guaranteed** QoS 类，且容器请求的是**整数个** CPU（如 `1000m`、`4000m`、`2`）。
- 它管的是第三种 CPU 控制手段——**CPU 亲和性**（进程允许在哪些逻辑 CPU 上执行），而不是 CFS shares 或 CFS quota。
- static 策略从共享池里摘出 CPU 交给容器，容器生命周期内独占；容器结束时这些 CPU 归还共享池，非独占容器（Burstable / BestEffort / 请求非整数 CPU 的 Guaranteed）继续在剩余共享池上跑。
- 拓扑分配顺序是「尽力而为」的三级：整 socket → 同一物理核的两个超线程 → 任意可用逻辑 CPU（优先同 socket）。
- 独占 CPU 的容器**不会被 CFS 限流**：quota 正好等于该周期内独占 CPU 能提供的最大 CPU 时间。实测在双路 Xeon E5-2680 v3（48 逻辑 CPU / 24 物理核）上做、每次跑 10 次，性能更好且波动更小；限制是不支持 `isolcpus`、不支持按外部设备就近对齐、可能碎片化。

## 导读

这篇文章解释 Kubelet 的 CPU Manager 到底解决了什么问题：同一条节点上多个 Pod 争抢 CPU 时，负载会在不同 CPU 之间漂移、被 CFS 限流、还会互相污染缓存，这些都会让「对延迟敏感」的负载表现得不可预测。CPU Manager 的做法很直接——给 Guaranteed 且请求整核的容器分配一组独占逻辑 CPU，把「共享」换成「独占」。读完之后你应该能判断自己的负载是否需要它、怎么开、以及它的三条局限在哪里；文中还给出了 PARSEC 与 TensorFlow 两组实测数据来说明收益来自哪里。

本文介绍 [CPU Manager](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/)，这是 [Kubernetes](https://kubernetes.io/) 中的一个 beta 特性。CPU Manager 特性通过在 [Kubelet](https://kubernetes.io/docs/reference/command-line-tools-reference/kubelet/)（Kubernetes 的节点代理）中把独占 CPU 分配给特定 Pod 容器，来实现更好的工作负载放置。

## 听起来不错！但 CPU Manager 对我有用吗？

取决于你的工作负载。Kubernetes 集群中的单个计算节点可以运行许多 [Pod](https://kubernetes.io/docs/concepts/workloads/pods/pod/)，其中一些 Pod 可能在跑 CPU 密集型负载。在这种场景下，这些 Pod 可能争抢该计算节点上可用的 CPU 资源。当争抢加剧时，取决于 Pod 是否被限流以及调度时 CPU 的可用情况，负载可能会被挪到不同的 CPU 上执行。也可能存在负载对上下文切换敏感的情况。在上述所有场景中，负载的性能都可能受到影响。

如果你的负载对这类场景敏感，那么可以启用 CPU Manager，通过为负载分配独占 CPU 来获得更好的性能隔离。

CPU Manager 可能对具备以下特征的负载有帮助：

- 对 CPU 限流效应敏感。
- 对上下文切换敏感。
- 对处理器缓存未命中敏感。
- 能从共享处理器资源（例如数据缓存与指令缓存）中获益。
- 对跨 socket 的内存流量敏感。
- 对来自同一物理 CPU 核的超线程敏感，或需要这些超线程。

## 好！我该怎么用？

使用 CPU Manager 很简单。首先，在集群计算节点的 Kubelet 上[用 Static 策略启用 CPU Manager](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/#cpu-management-policies)。然后配置你的 Pod 处于 [Guaranteed 服务质量（QoS）类](https://kubernetes.io/docs/tasks/configure-pod-container/quality-service-pod/#create-a-pod-that-gets-assigned-a-qos-class-of-guaranteed)。为需要独占核的容器请求整数个 CPU 核（例如 `1000m`、`4000m`）。像以前一样创建 Pod（例如 `kubectl create -f pod.yaml`）。然后*瞧*，CPU Manager 会按容器的 CPU request 为 Pod 中每个容器分配独占 CPU。

```
apiVersion: v1
kind: Pod
metadata:
  name: exclusive-2
spec:
  containers:
  - image: quay.io/connordoyle/cpuset-visualizer
    name: exclusive-2
    resources:
      # Pod is in the Guaranteed QoS class because requests == limits
      requests:
        # CPU request is an integer
        cpu: 2
        memory: "256M"
      limits:
        cpu: 2
        memory: "256M"
```

*请求两个独占 CPU 的 Pod 规约。*

> 💡 **译注**：为什么必须是 Guaranteed + 整数？这两个条件其实在保证同一件事——「这个容器要几个整核」必须是**确定且不可压缩**的。Burstable 的 request 是软下限，负载一忙就可能被压缩到 request 以下，那它就不配拿到独占核；而 CPU 亲和性是按逻辑 CPU 位掩码给的，只能整核分配，请求 `1500m` 无法映射到 1.5 个 CPU 上。所以这两个限制不是配置上的麻烦，而是 cpuset 这个机制本身的表达能力决定的。

## 嗯……CPU Manager 是怎么工作的？

对 Kubernetes 以及本文的目的而言，我们讨论大多数 Linux 发行版中可用的三种 CPU 资源控制。前两种是 CFS shares（我在这台系统上占多少加权公平的 CPU 时间）和 CFS quota（我在一个周期内的 CPU 时间硬上限）。CPU Manager 用的是第三种控制，叫 CPU 亲和性（我被允许在哪些逻辑 CPU 上执行）。

默认情况下，Kubernetes 集群中某个计算节点上运行的所有 Pod 与容器都可以在系统的任意可用核上执行。可分配的 shares 与 quota 总量受限于[显式为 Kubernetes 与系统守护进程保留的](https://kubernetes.io/docs/tasks/administer-cluster/reserve-compute-resources/) CPU 资源。不过，可以用 [Pod 规约中的 CPU limit](https://kubernetes.io/docs/tasks/configure-pod-container/assign-cpu-resource/#specify-a-cpu-request-and-a-cpu-limit) 来指定所用 CPU 时间的上限。Kubernetes 使用 [CFS quota](https://www.kernel.org/doc/Documentation/scheduler/sched-bwc.txt) 对 Pod 容器强制执行 CPU 上限。

当 CPU Manager 以 `static` 策略启用时，它管理一个共享 CPU 池。初始时这个共享池包含计算节点上的全部 CPU。当 Kubelet 创建一个处于 Guaranteed Pod 中、CPU request 为整数的容器时，该容器的 CPU 会从共享池中移除，并在容器的整个生命周期内被独占分配。其他容器会从这些被独占分配的 CPU 上迁走。

所有非独占 CPU 的容器（Burstable、BestEffort，以及请求非整数 CPU 的 Guaranteed）都运行在共享池中剩余的 CPU 上。当一个拥有独占 CPU 的容器终止时，它的 CPU 会被加回共享 CPU 池。

下图是一次分配的完整生命周期：共享池在节点启动时是全集，每次创建/删除 Guaranteed 整核容器都会改变池的边界。

![static 策略下的共享池：独占容器的 CPU 从池中摘出、生命周期内不回池；非独占容器（Burstable / BestEffort / 非整数 Guaranteed）始终在剩余池上执行。](/images/posts/kubernetes/230-feature-highlight-cpu-manager/01-shared-pool.svg)

## 请再多讲点细节……

上图展示了 CPU Manager 的构造。CPU Manager 使用 Container Runtime Interface 的 `UpdateContainerResources` 方法来修改容器可以运行在哪些 CPU 上。Manager 会周期性地把每个运行中容器的 CPU 资源当前状态与 `cgroupfs` 做调和（reconcile）。

CPU Manager 使用 [Policies](https://github.com/kubernetes/kubernetes/blob/master/pkg/kubelet/cm/cpumanager/policy.go#L25) 来决定 CPU 的分配。目前实现了两个策略：None 与 Static。从 Kubernetes 1.10 版本起，CPU Manager 默认以 None 策略启用。

Static 策略为 Guaranteed QoS 类中请求整数 CPU 的 Pod 容器分配独占 CPU。在尽力而为（best-effort）的基础上，Static 策略按以下顺序尝试以拓扑方式分配 CPU：

1. 如果容器请求的 CPU 数量至少相当于一整个 socket，则在可用时分配同一处理器 socket 内的所有 CPU。
2. 如果容器请求的 CPU 数量相当于一整个物理核，则在可用时分配同一物理 CPU 核的所有逻辑 CPU（超线程）。
3. 分配任意可用逻辑 CPU，优先从同一 socket 获取 CPU。

这三级的取舍可以直接画成一张图：越往下走，跨 socket 流量与缓存共享的风险越高。

![Static 策略的拓扑分配顺序：先整 socket（完全避免跨 socket 内存流量），再整物理核（拿全一对超线程，共享 L1/L2），最后才退化到「任意可用逻辑 CPU」。前两级都是尽力而为，不保证成功。](/images/posts/kubernetes/230-feature-highlight-cpu-manager/02-topology-order.svg)

## CPU Manager 如何改善性能隔离？

启用 CPU Manager static 策略后，负载可能因以下原因之一而表现更好：

1. 独占 CPU 可以分配给负载容器，而不给其他容器。这些容器不共享 CPU 资源。因此，当存在干扰者（aggressor）或同节点共置负载时，我们预期隔离会带来更好的性能。
2. 由于我们可以把 CPU 在工作负载之间做划分，负载所用资源之间的干扰会减少。这些资源也可能包括缓存层级与内存带宽，而不仅仅是 CPU。这有助于整体上改善工作负载性能。
3. CPU Manager 在尽力而为的基础上按拓扑顺序分配 CPU。如果一整个 socket 空闲，CPU Manager 会把该空闲 socket 上的 CPU 独占分配给负载。这通过避免任何跨 socket 流量提升了负载性能。
4. Guaranteed QoS Pod 中的容器受 CFS quota 约束。突发性很强的负载可能被调度上去，在周期结束前就耗尽 quota，然后被限流。在这段时间里，那些 CPU 上可能有事可做、也可能无事可做。由于 CPU quota 与 static 策略分配到的独占 CPU 数量之间的资源账正好对得上，这些容器不会受到 CFS 限流（quota 等于 quota 周期内可能的最大 CPU 时间）。

## 好！好！有实测结果吗？

很高兴你问了！为了理解在 Kubelet 中启用 CPU Manager 特性所带来的性能提升与隔离效果，我们在一台开启超线程的双路计算节点（Intel Xeon CPU E5-2680 v3）上做了实验。该节点共有 48 个逻辑 CPU（24 个物理核，每核 2 路超线程）。这里我们用基准测试与真实负载，在三种不同场景下展示 CPU Manager 特性带来的性能收益与隔离效果。

### 我该怎么看这些图？

对每个场景，我们给出箱线图，展示在启用与不启用 CPU Manager 的情况下运行某个基准测试或真实负载的归一化执行时间及其波动。各次运行的执行时间被归一化到表现最好的那次（y 轴上的 1.00 代表表现最好的一次，越低越好）。箱线图的高度反映性能的波动。例如，如果箱线图是一条线，说明各次运行之间没有性能波动。箱子中间那条线是中位数，上面的线是 75 分位，下面的线是 25 分位。箱子的高度（即 75 分位与 25 分位之差）被定义为四分位距（IQR）。须线（whisker）显示该范围之外的数据，点表示离群值。离群值定义为低于下四分位或高于上四分位 1.5 倍 IQR 的任何数据。每个实验跑十次。

### 对干扰者负载的防护

我们从 [PARSEC 基准测试套件](http://parsec.cs.princeton.edu/)中取六个基准（作为受害负载），与一个 CPU 压力容器（作为干扰者负载）共置运行，分别在启用与不启用 CPU Manager 特性的情况下对比。CPU 压力容器[以 Pod 形式](https://gist.github.com/balajismaniam/7c2d57b2f526a56bb79cf870c122a34c)运行在 Burstable QoS 类中，用 `--cpus 48` 参数请求 23 个 CPU。[这些基准也以 Pod 形式](https://gist.github.com/balajismaniam/fac7923f6ee44f1f36969c29354e3902)运行在 Guaranteed QoS 类中，请求相当于一整个 socket 的 CPU（在这台系统上是 24 个 CPU）。下图绘制了基准 Pod 与压力 Pod 共置运行时，启用与不启用 CPU Manager static 策略的归一化执行时间。可以看到，在所有测试用例中，启用 static 策略后性能都有改善、性能波动都有降低。

### 共置负载之间的性能隔离

本节展示在共置负载场景下 CPU Manager 如何让多个负载受益。在下面的箱线图中，我们展示 PARSEC 基准测试套件中的两个基准（Blackscholes 与 Canneal）分别运行在 Guaranteed（Gu）与 Burstable（Bu）QoS 类中并相互共置时的性能，启用与不启用 CPU Manager static 策略各一组。

从左上角开始顺时针看，我们依次展示 Blackscholes 在 Bu QoS 类中的性能（左上）、Canneal 在 Bu QoS 类中的性能（右上）、Canneal 在 Gu QoS 类中的性能（右下），以及 Blackscholes 在 Gu QoS 类中的性能（左下）。在每种情况下，它们分别与 Canneal 在 Gu QoS 类中（左上）、Blackscholes 在 Gu QoS 类中（右上）、Blackscholes 在 Bu QoS 类中（右下）、Canneal 在 Bu QoS 类中（左下）共置，从左上顺时针依次对应。例如，Bu-blackscholes-Gu-canneal 这张图（左上）展示的是 Blackscholes 运行在 Bu QoS 类中、与运行在 Gu QoS 类中的 Canneal 共置时的性能。在每种情况下，Gu QoS 类中的 Pod 请求一整个 socket 的核（即 24 个 CPU），Bu QoS 类中的 Pod 请求 23 个 CPU。

在所有测试中，两个共置负载的性能都更好、波动都更小。例如看 Bu-blackscholes-Gu-canneal（左上）与 Gu-canneal-Bu-blackscholes（右下）这两种情况，它们展示了 Blackscholes 与 Canneal 同时运行、启用与不启用 CPU Manager 的性能对比。在这个特例中，Canneal 因为处于 Gu QoS 类且请求整数个 CPU 核，通过 CPU Manager 拿到了独占核；但 Blackscholes 也拿到了一组独占 CPU，因为它是共享池里唯一的负载。结果是 Blackscholes 与 Canneal 都从 CPU Manager 获得了性能隔离收益。

### 独立负载的性能隔离

本节展示 CPU Manager 为独立运行的现实负载带来的性能提升与隔离。我们使用 [TensorFlow 官方模型](https://github.com/tensorflow/models/tree/master/official)中的两个负载：[wide and deep](https://github.com/tensorflow/models/tree/master/official/r1/wide_deep) 与 [ResNet](https://github.com/tensorflow/models/tree/master/official/r1/resnet)。wide and deep 与 ResNet 分别使用 census 与 CIFAR10 数据集。在每种情况下，[Pod](https://gist.github.com/balajismaniam/941db0d0ec14e2bc93b7dfe04d1f6c58)（[wide and deep](https://gist.github.com/balajismaniam/9953b54dd240ecf085b35ab1bc283f3c)、[ResNet](https://gist.github.com/balajismaniam/a1919010fe9081ca37a6e1e7b01f02e3)）都请求 24 个 CPU，相当于一整个 socket 的核。如这些图所示，CPU Manager 在两种情况下都带来了更好的性能隔离。

## 限制

用户可能希望把 CPU 分配到离连接外部设备（例如加速器或高性能网卡）的总线较近的那个 socket 上，以避免跨 socket 流量。CPU Manager 目前还不支持这种对齐方式。

由于 CPU Manager 对属于某 socket 与物理核的 CPU 提供的是尽力而为的分配，它容易受边界情况影响，并可能导致碎片化。

CPU Manager 没有考虑 `isolcpus` 这个 Linux 内核启动参数，尽管据报道这对某些低抖动用例是常见做法。

## 致谢

我们感谢为这个特性做出贡献或提供反馈的社区成员，包括 WG-Resource-Management 与 SIG-Node 的成员。

cmx.io（那个有趣的绘图工具）。

#### 声明与免责

性能测试中所用的软件与负载，可能只针对 Intel 微处理器做过性能优化。SYSmark、MobileMark 等性能测试使用特定的计算机系统、组件、软件、操作与功能来度量。这些因素中的任何变化都可能导致结果不同。你应当查阅其他信息与性能测试，以帮助你完整评估你所考虑的各项采购，包括该产品与其他产品组合时的性能。更多信息请见 [www.intel.com/benchmarks](https://www.intel.com/benchmarks)。

Intel 技术的特性与优势取决于系统配置，并可能需要启用硬件、软件或服务激活。性能随系统配置而异。没有计算机系统是绝对安全的。请咨询你的系统制造商或零售商，或访问 intel.com 了解更多信息。

负载配置：

<https://gist.github.com/balajismaniam/fac7923f6ee44f1f36969c29354e3902>
<https://gist.github.com/balajismaniam/7c2d57b2f526a56bb79cf870c122a34c>
<https://gist.github.com/balajismaniam/941db0d0ec14e2bc93b7dfe04d1f6c58>
<https://gist.github.com/balajismaniam/a1919010fe9081ca37a6e1e7b01f02e3>
<https://gist.github.com/balajismaniam/9953b54dd240ecf085b35ab1bc283f3c>

系统配置：

CPU
Architecture: x86\_64
CPU op-mode(s): 32-bit, 64-bit
Byte Order: Little Endian
CPU(s): 48
On-line CPU(s) list: 0-47
Thread(s) per core: 2
Core(s) per socket: 12
Socket(s): 2
NUMA node(s): 2
Vendor ID: GenuineIntel
Model name: Intel(R) Xeon(R) CPU E5-2680 v3
Memory
256 GB
OS/Kernel
Linux 3.10.0-693.21.1.el7.x86\_64

Intel、Intel 标志、Xeon 是 Intel Corporation 或其子公司在美国和/或其他国家的商标。  
\*其他名称与品牌可能是他人的财产。
© Intel Corporation。

## 总结

- **它只解决一类问题。** CPU Manager 改善的是「CPU 被争抢 / 上下文切换 / 缓存污染 / 跨 socket 流量」造成的抖动，对本来就吃满整机或者对延迟不敏感的批处理负载收益有限。
- **三个开关缺一不可。** Kubelet 的 `static` 策略、Guaranteed QoS、整数 CPU request。少任何一个，容器就留在共享池里，行为与没开这个特性完全一样。
- **它不是 cgroup 的替代品。** shares 与 quota 仍在生效，CPU Manager 只是额外把 cpuset 收紧。也正因为 quota 与独占核数量正好对上，才能得出「独占容器不被 CFS 限流」这个结论。
- **「尽力而为」是理解它的关键。** 拓扑分配不保证成功，也不考虑 `isolcpus`，还会碎片化。生产上要独占核，最稳的做法仍是让节点只跑这类 Pod，并留出足够的整 socket 空闲。
- **和 NUMA / 设备亲和性不是一回事。** 想把 CPU 绑定到某块加速器或网卡所在的 socket，需要的是 topology manager 之类的设备感知机制，不是 CPU Manager。
