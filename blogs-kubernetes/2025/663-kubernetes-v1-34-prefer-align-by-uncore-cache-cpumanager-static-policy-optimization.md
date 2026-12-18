# Kubernetes v1.34：为 Uncore Cache 对齐新增 CPU Manager 静态策略选项

> 原文标题：Kubernetes v1.34: Introducing CPU Manager Static Policy Option for Uncore Cache Alignment
> 原文链接：https://kubernetes.io/blog/2025/09/02/kubernetes-v1-34-prefer-align-by-uncore-cache-cpumanager-static-policy-optimization/
> 发布日期：2025-09-02

---

## 核心要点

- `prefer-align-cpus-by-uncorecache` 在 v1.32 以 alpha 引入，v1.34 晋升 **beta**，使用它需要同时打开 `CPUManagerPolicyBetaOptions` feature gate。
- 它让 static CPU Manager 尽量把同一个容器的 CPU 收敛到同一块 uncore cache（末级缓存）上，从而减少跨 cache 访问延迟与其他工作负载的缓存争用。
- 该策略是 **best-effort**：只按容器需求与节点可分配资源尽量收敛，不保证一定落在同一个 cache 内。
- 收益只出现在采用 split uncore cache 拓扑的处理器上；单体末级缓存的机器上，它退化成近似 socket 级别的打包行为。
- 典型受益负载是 vRAN、移动分组核心、防火墙等 telco 应用；内存带宽受限的应用反而可能因为用上更多 uncore cache 而变差。

## 导读

同一个 CPU 封装里的 16 个核心，可能并不是共享一块末级缓存，而是被切成两块、每块只服务 8 个核心——这就是 split uncore cache。Kubernetes 默认的 static 策略只顾「分够独占 CPU」，完全不管这些 CPU 物理上挂在哪块缓存下，于是容器可能横跨两块缓存，也可能和邻居抢同一块。v1.34 beta 的 `prefer-align-cpus-by-uncorecache` 想解决的正是这件事：在尽力而为的前提下，把一个容器的 CPU 压到尽可能少的 uncore cache 上。这篇短文讲清拓扑背景、策略到底改变了哪一步分配决策、怎么打开，以及在什么情况下它帮不上忙。

---

新增的 CPU Manager Static Policy Option 名为 `prefer-align-cpus-by-uncorecache`，它在 Kubernetes v1.32 作为 alpha 特性引入，并在 Kubernetes v1.34 晋升为 **beta**。这个 CPU Manager Policy Option 的目标，是为运行在采用 *split uncore cache* 架构的处理器上的特定工作负载优化性能。本文解释它究竟意味着什么、以及为什么有用。

## 理解这个特性

### 什么是 uncore cache？

直到不太久之前，几乎所有主流计算机处理器都拥有一块**单体**的最后一级缓存，由一颗多核 CPU 封装内的每个核心共享。这块单体缓存也被称为 *uncore cache*（因为它不与某个特定核心绑定），或者叫 Level 3 cache。除了 Level 3 缓存之外，还有通常称为 Level 1、Level 2 的缓存，它们**确实**与某个具体的 CPU 核心绑定。

为了降低 CPU 核心与缓存之间的访问延迟，近年基于 AMD64 与 ARM 架构的处理器引入了 *split uncore cache* 架构：最后一级缓存被切成多块物理缓存，每块对齐到物理封装内一组特定的 CPU。CPU 封装内更短的距离有助于降低延迟。

Kubernetes 能够以「考虑 CPU 封装内缓存拓扑」的方式来放置工作负载。

### 缓存感知的工作负载放置

原文配了一张矩阵图，用纳秒为单位展示在使用 split uncore cache 的处理器上，两个 CPU 之间通过缓存一致性协议传递一个数据包所需的 [CPU 间延迟](https://github.com/nviennot/core-to-core-latency)（数值越低越好）。该例中，处理器封装由 2 块 uncore cache 组成，每块 uncore cache 服务 8 个 CPU 核心。

矩阵中的蓝色条目代表共享同一块 uncore cache 的 CPU 之间的延迟，灰色条目代表分属不同 uncore cache 的 CPU 之间的延迟。跨 cache 的 CPU 间延迟，高于同一 cache 内 CPU 之间的延迟。

启用 `prefer-align-cpus-by-uncorecache` 后，[static CPU Manager](https://kubernetes.io/docs/concepts/policy/node-resource-managers/#static-policy) 在为容器分配 CPU 资源时，会尽量让分配给同一个容器的所有 CPU 共享同一块 uncore cache。该策略按 best-effort 方式工作：它依据容器的资源需求、并考虑到节点上的可分配资源，尽量降低一个容器的 CPU 分散在多个 uncore cache 上的程度。

只要条件允许，就把工作负载跑在「所需 uncore cache 数量最少」的那组 CPU 上，应用便能享受更低的缓存延迟（如前文的矩阵所示），同时减少与其他工作负载的缓存争用，最终往往体现为整体吞吐提升。这个收益只在节点的处理器采用 split uncore cache 拓扑时才会出现。

下图展示启用该特性后 uncore cache 对齐的效果。

![分 CPU 的结果一样，物理归属不同：左侧是默认的打包分配，两个容器都压在 Uncore Cache 0 上、且 Container 2 还横跨了另一块缓存；右侧开启 prefer-align-cpus-by-uncorecache 后，每个容器各自落在一块缓存内。](/images/posts/kubernetes/663-kubernetes-v1-34-prefer-align-by-uncore-cache-cpumanager-static-policy-optimization/01-uncore-align.svg)

默认情况下，Kubernetes 不考虑 uncore cache 拓扑，容器拿到的 CPU 资源是按打包（packed）方式分配的。结果就是：Container 1 和 Container 2 可能在 Uncore Cache 0 上争抢缓存访问，从而互相成为 noisy neighbor；同时 Container 2 的 CPU 会分散在两块缓存上，引入跨 cache 延迟。

启用 `prefer-align-cpus-by-uncorecache` 之后，每个容器被隔离到各自的一块 cache 上。这消除了容器之间的缓存争用，也把所用 CPU 的缓存延迟降到最低。

## 使用场景

常见场景包括 vRAN、移动分组核心（Mobile Packet Core）、防火墙等电信类应用。需要强调的是，`prefer-align-cpus-by-uncorecache` 带来的优化效果可能因工作负载而异。例如，内存带宽受限的应用未必能从 uncore cache 对齐中获益——用上更多 uncore cache 反而可能提高内存带宽的获取能力。

## 启用该特性

要启用这个特性，请把 CPU Manager Policy 设为 `static`，并通过 CPU Manager Policy Options 打开 `prefer-align-cpus-by-uncorecache`。

在 Kubernetes 1.34 中，该特性处于 beta 阶段，还需要同时开启 `CPUManagerPolicyBetaOptions` 这个[feature gate](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)。

把下面这段追加到 kubelet 配置文件中：

```
kind: KubeletConfiguration
apiVersion: kubelet.config.k8s.io/v1beta1
featureGates:
  ...
  CPUManagerPolicyBetaOptions: true
cpuManagerPolicy: "static"
cpuManagerPolicyOptions:
  prefer-align-cpus-by-uncorecache: "true"
reservedSystemCPUs: "0"
...
```

如果你是在已有节点上做这个变更，请删除 `cpu_manager_state` 文件，然后重启 kubelet。

`prefer-align-cpus-by-uncorecache` 也可以在采用单体 uncore cache 处理器的节点上启用。此时该特性会模拟出一种 best-effort 的 socket 对齐效果，像默认的 static CPU Manager 策略那样，把 CPU 资源打包在同一个 socket 内。

> 💡 **译注**：为什么改配置前必须先删 `cpu_manager_state`？因为 kubelet 会把 CPU Manager 已经做出的分配决策（哪些 CPU 归系统保留、哪些容器占了哪些核、以及当时用的策略）持久化到这个文件里，启动时再拿它和当前配置对账。策略或 policy options 变了而状态文件还是旧的，kubelet 会判定「落盘的状态与当前配置不符」，轻则沿用一份与目标语义不一致的分配，重则直接拒绝启动。先停 kubelet、删状态文件，等于让它从零重新算一遍分配，这样新的对齐约束才会真正生效。

## 延伸阅读

阅读 [Node Resource Managers](https://kubernetes.io/docs/concepts/policy/node-resource-managers/)，了解 CPU Manager 与可用的各种策略。

`prefer-align-cpus-by-uncorecache` 的文档见[这里](https://kubernetes.io/docs/concepts/policy/node-resource-managers/#prefer-align-cpus-by-uncorecache)。

关于 `prefer-align-cpus-by-uncorecache` 的实现细节，请参阅 [Kubernetes Enhancement Proposal](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/4800-cpumanager-split-uncorecache)。

## 参与进来

该特性由 [SIG Node](https://github.com/Kubernetes/community/blob/master/sig-node/README.md) 推动。如果你有兴趣帮助开发这个特性、提供反馈，或参与 SIG Node 的其他在研项目，欢迎参加 SIG Node 会议了解详情。

---

## 总结

- **它管的是「CPU 挂在哪块缓存下」，不是「分几个 CPU」。** 请求的独占核数照旧满足，策略只在多个可行解里优先选同一个 uncore cache 内的那组 CPU。
- **best-effort 是关键字。** 节点剩余资源碎片化、容器要的核数超过单块 cache 的核数时，交叉分配照样会发生，别把它当成硬性隔离保证。
- **只在 split uncore cache 机器上有意义。** 单体末级缓存的节点上它会退化为 socket 级打包，行为接近默认 static 策略，不会带来额外隔离。
- **典型的收益方是时延敏感的 telco 负载**（vRAN、Mobile Packet Core、防火墙）；内存带宽受限的应用要谨慎评估，用更多 cache 可能反而增加带宽压力。
- **升级路径上最容易踩的坑是状态文件。** 变更策略前务必先停 kubelet、删 `cpu_manager_state`，否则可能起不来或沿用旧分配。
