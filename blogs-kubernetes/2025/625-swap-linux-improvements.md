# Kubernetes 1.32 为 Linux 用户带来的 Swap 新特性

> 原文标题：Fresh Swap Features for Linux Users in Kubernetes 1.32
> 原文链接：https://kubernetes.io/blog/2025/03/25/swap-linux-improvements/
> 发布日期：2025-03-25
> 原文作者：Itamar Holder（Red Hat）

---

## 核心要点

- Linux 节点的 swap 支持从 1.22 的 Alpha、1.28 的 Beta 一路演进，1.32 起专注于稳定性、可调试性与 GA 前的打磨。
- 只支持 cgroup v2：在 cgroup v1 系统上，所有 Kubernetes 工作负载都不允许使用 swap。
- `memorySwap.swapBehavior` 只有 `NoSwap`（默认）与 `LimitedSwap` 两个取值；`UnlimitedSwap` 已被移除，因为它可能危及节点健康。
- `LimitedSwap` 下只有非高优先级的 Burstable QoS Pod 能拿到 swap，限额公式为 `(containerMemoryRequest / nodeTotalMemory) × totalPodsSwapAvailable`。
- 高优先级 Pod 一律不得使用 swap，确保其内存始终驻留、随时可用；把 request 与 limit 设为相等即可让容器主动放弃 swap。
- kubelet 只负责计算并下发限额，真正写 cgroup v2 的是容器运行时，`/metrics/resource` 与 `/stats/summary` 两个端点暴露用量；内存型卷靠 `noswap` tmpfs 选项防换出，需要 Linux 6.3+ 或发行版回移。

## 导读

swap 曾是 Kubernetes 明确不支持的 Linux 特性——因为一旦启用，「Pod 用了多少内存」就无法可靠核算。这篇文章由 SIG Node 的 Itamar Holder 撰写，回顾了从 1.22 到 1.32 这条演进路线，并解释了当前设计里的每一个取舍：为什么只给 Burstable Pod、为什么高优先级 Pod 被排除、限额为什么按 request 比例算。文章还给了完整的操作路径，从创建加密 swap 文件、用 kubeadm 起一个 swap-enabled 集群，到监控 swap 用量与生产环境的注意事项。如果你在运行内存敏感型负载，这篇是当前最完整的一手资料。

---

Swap 是 Linux 的一项基础且极其有价值的特性。它带来诸多好处，例如通过换出未使用的数据有效增加节点内存、让节点免受系统级内存尖峰冲击、避免 Pod 在触及内存上限时崩溃，以及[更多好处](https://github.com/kubernetes/enhancements/blob/master/keps/sig-node/2400-node-swap/README.md#user-stories)。因此，Kubernetes 项目中的 node special interest group（SIG Node）投入了大量精力来支持 Linux 节点上的 swap。

1.22 版本[引入](https://kubernetes.io/blog/2021/08/09/run-nodes-with-swap-alpha/)了 Alpha 支持，可以按节点为运行在 Linux 上的 Kubernetes 工作负载配置 swap 内存使用。随后在 1.28 版本中，Linux 节点上的 swap 支持晋级到 Beta，并带来了许多新改进。在后续的 Kubernetes 版本中又做了更多改进，为不久的将来晋级 GA 铺路。

在 1.22 版本之前，Kubernetes 不提供对 Linux 系统上 swap 内存的支持。原因在于：一旦涉及 swap，要保证并核算 Pod 的内存使用量存在固有困难。因此 swap 支持在 Kubernetes 最初的设计中被认为超出范围，而 kubelet 的默认行为是：一旦在节点上检测到 swap 内存，就启动失败。

在 1.22 版本中，Linux 的 swap 特性首次以 Alpha 阶段引入。这让 Linux 用户第一次有机会试用 swap 特性。但作为 Alpha 版本，它并未完全开发成熟，只在有限环境中部分可用。

在 1.28 版本中，Linux 节点上的 swap 支持晋级为 Beta。Beta 版本是一次巨大的飞跃。它不仅修复了大量 bug、让 swap 以稳定方式工作，还带来了 cgroup v2 支持，引入了大量测试（其中包含节点级内存压力等复杂场景）等。它还带来了许多令人兴奋的新能力，例如 `LimitedSwap` 行为（为容器设置自动计算出的 swap 限额）、OpenMetrics 指标暴露（通过 `/metrics/resource` 端点）以及面向 VerticalPodAutoscaler 的 Summary API（通过 `/stats/summary` 端点）等。

今天我们正在做更多改进，为 GA 铺路。当前的重点尤其放在确保节点稳定性、增强调试能力、回应用户反馈、打磨特性并使其稳定上。例如，为了提升稳定性，高优先级 Pod 中的容器不能访问 swap，从而保证它们需要的内存随时可用。此外，`UnlimitedSwap` 行为已被移除，因为它可能损害节点健康。我们还引入了对 Secret 内容的防换出保护（详见下文「基于内存的卷」一节中的安全风险说明）。

总结一下：与之前的版本相比，kubelet 在启用 swap 情况下运行的支持更稳定、更健壮、更易用，并解决了诸多已知缺陷。话虽如此，NodeSwap 特性引入的只是基础的 swap 支持，这仅仅是开始。在不久的将来，还计划通过多种方式增强 swap 功能，例如改进驱逐、扩展 API、提升可定制性等！

## 我该怎么用？

为了让 kubelet 能在启用了 swap 的节点上完成初始化，必须把 kubelet 配置中的 `failSwapOn` 字段设为 `false`，或者停用已废弃的 `--fail-swap-on` 命令行参数。

可以通过配置 `memorySwap.swapBehavior` 选项来定义节点使用 swap 内存的方式。例如：

```
# this fragment goes into the kubelet's configuration file
memorySwap:
  swapBehavior: LimitedSwap
```

`swapBehavior` 当前可用的配置选项有：

- `NoSwap`（默认）：Kubernetes 工作负载不能使用 swap。但 Kubernetes 范围之外的进程——比如系统守护进程（包括 kubelet 自己！）——可以使用 swap。这种行为有利于保护节点免受系统级内存尖峰影响，但并不能保护工作负载本身免受这类尖峰影响。
- `LimitedSwap`：Kubernetes 工作负载可以使用 swap 内存，但有一定限制。Pod 可用的 swap 量是自动确定的，依据是其申请的内存量相对于节点总内存的比例。只有处于 [Burstable](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/#burstable) QoS 层级的非高优先级 Pod 才被允许使用 swap。更多细节见下文「LimitedSwap 下 swap 限额是如何确定的」。

如果没有指定 `memorySwap` 配置，kubelet 默认采用与 `NoSwap` 设置相同的行为。

在 Linux 节点上，Kubernetes 只支持在 cgroup v2 的主机上启用 swap 运行。在 cgroup v1 系统上，所有 Kubernetes 工作负载都不允许使用 swap 内存。

## 用 kubeadm 安装一个启用 swap 的集群

### 开始之前

本演示要求已安装 kubeadm 工具，安装步骤见 [kubeadm 安装指南](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/create-cluster-kubeadm/)。如果节点上已经启用了 swap，可以直接继续创建集群。如果 swap 尚未启用，请参考提供的说明启用 swap。

### 创建 swap 文件并开启 swap

我将演示如何创建 4GiB 的 swap，分加密与未加密两种情况。

#### 设置未加密的 swap

未加密的 swap 文件可以这样设置。

```
# Allocate storage and restrict access
fallocate --length 4GiB /swapfile
chmod 600 /swapfile

# Format the swap space
mkswap /swapfile

# Activate the swap space for paging
swapon /swapfile
```

#### 设置加密的 swap

加密的 swap 文件可以这样设置。请注意，本示例使用 `cryptsetup` 二进制（大多数 Linux 发行版都有）。

```
# Allocate storage and restrict access
fallocate --length 4GiB /swapfile
chmod 600 /swapfile

# Create an encrypted device backed by the allocated storage
cryptsetup --type plain --cipher aes-xts-plain64 --key-size 256 -d /dev/urandom open /swapfile cryptswap

# Format the swap space
mkswap /dev/mapper/cryptswap

# Activate the swap space for paging
swapon /dev/mapper/cryptswap
```

#### 验证 swap 已启用

可以用 `swapon -s` 命令或 `free` 命令验证 swap 已启用：

```
> swapon -s
Filename				Type		Size		Used		Priority
/dev/dm-0                               partition	4194300		0		-2
```

```
> free -h
               total        used        free      shared  buff/cache   available
Mem:           3.8Gi       1.3Gi       249Mi        25Mi       2.5Gi       2.5Gi
Swap:          4.0Gi          0B       4.0Gi
```

#### 开机自动启用 swap

设置好 swap 之后，要让 swap 文件在启动时生效，你可以配置一个 systemd unit 来激活（加密的）swap，或者在 `/etc/fstab` 中加入类似 `/swapfile swap swap defaults 0 0` 的一行。

### 搭建一个使用 swap 节点的 Kubernetes 集群

为清晰起见，这里给出一个启用了 swap 的集群所用的 kubeadm 配置文件示例 `kubeadm-config.yaml`。

```
---
apiVersion: "kubeadm.k8s.io/v1beta3"
kind: InitConfiguration
---
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
failSwapOn: false
memorySwap:
  swapBehavior: LimitedSwap
```

然后用 `kubeadm init --config kubeadm-config.yaml` 创建单节点集群。初始化期间会出现一条警告，提示节点已启用 swap 且 kubelet 的 `failSwapOn` 被设为 true。我们计划在未来的版本中移除这条警告。

## LimitedSwap 下 swap 限额是如何确定的？

swap 内存的配置（包括其限额）是一项重大挑战。它不仅容易配错，而且作为系统级属性，任何配置错误都可能危及整个节点，而不只是某个特定工作负载。为缓解这一风险并保证节点健康，我们实现了自动配置限额的 swap 支持。

在 `LimitedSwap` 下，不属于 Burstable QoS 分类的 Pod（即 `BestEffort` / `Guaranteed` QoS 的 Pod）被禁止使用 swap 内存。`BestEffort` QoS 的 Pod 内存消耗模式不可预测，且缺乏内存使用信息，使得难以确定安全的 swap 分配量。反过来，`Guaranteed` QoS 的 Pod 通常用于那些依赖工作负载所声明精确资源分配的应用，内存是即时可用的。为维持上述安全与节点健康保证，在 `LimitedSwap` 生效时这些 Pod 不得使用 swap 内存。此外，高优先级 Pod 也不允许使用 swap，以确保它们消耗的内存在磁盘上始终驻留、随时可用。

在详述 swap 限额的计算方式之前，有必要先定义以下术语：

- `nodeTotalMemory`：节点上可用的物理内存总量。
- `totalPodsSwapAvailable`：节点上可供 Pod 使用的 swap 内存总量（部分 swap 内存可能预留给系统使用）。
- `containerMemoryRequest`：容器的内存 request。

swap 限额的配置方式为：
`(containerMemoryRequest / nodeTotalMemory) × totalPodsSwapAvailable`

换句话说，一个容器能使用的 swap 量，与它的内存 request、节点物理内存总量，以及节点上可供 Pod 使用的 swap 内存总量成正比。

需要特别说明的是，对于 Burstable QoS Pod 内的容器，可以通过把内存 request 设为与 limit 相等来主动放弃 swap 使用。这样配置的容器将无法访问 swap 内存。

下图列出这个模型下管理员与工作负载作者各自能控制什么、不能控制什么：

![swap 行为的责任划分：节点级配置由集群管理员掌握，工作负载作者只能通过 QoS 层级与 request/limit 的取值间接影响能否拿到 swap。](/images/posts/kubernetes/625-swap-linux-improvements/02-responsibility.svg)

> 💡 **译注**：为什么 swap 限额要按 `containerMemoryRequest / nodeTotalMemory` 的比例算，而不是给每个容器一个固定额度？因为节点上的 swap 是共享资源，且它的容量与节点总内存强相关。按比例分配的好处是「self-consistent」：一个占节点内存 1/10 的容器，最多也只能占用全部可用 swap 的 1/10，把所有容器的额度加起来不会超过节点 swap 总量。这也解释了为什么 request 与 limit 相等（Guaranteed 语义）的容器被排除在外——它的内存已被承诺为「始终驻留」，允许它换出等于违背承诺。

## 它是如何工作的？

在节点上使用 swap 有若干种可能的方式。当节点上已经准备好并可用 swap 时，kubelet 可以被配置成：

- 在 swap 开启的状态下启动。
- 默认引导容器运行时接口（CRI）给 Kubernetes 工作负载分配零 swap 内存。

节点上的 swap 配置通过 [KubeletConfiguration 中的 `memorySwap`](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1/) 暴露给集群管理员。作为集群管理员，你可以通过设置 `memorySwap.swapBehavior` 来指定节点在存在 swap 内存时的行为。

kubelet 使用 [CRI](https://kubernetes.io/docs/concepts/architecture/cri/)（容器运行时接口）API，指示容器运行时以某种方式配置特定的 cgroup v2 参数（例如 `memory.swap.max`），从而为容器启用期望的 swap 配置。对于使用 control group 的运行时，容器运行时随后负责把这些设置写入容器级 cgroup。

下图是这条下发路径——注意 kubelet 并不直接写 cgroup：

![swap 限额的下发路径：kubelet 读配置并算出限额，经 CRI 传给容器运行时，最终由运行时写入容器 cgroup 的 memory.swap.max。](/images/posts/kubernetes/625-swap-linux-improvements/01-swap-path.svg)

## 我该如何监控 swap？

### 节点与容器级指标统计

kubelet 现在会采集节点级与容器级的指标统计，可通过 `/metrics/resource`（主要供 Prometheus 这类监控工具使用）和 `/stats/summary`（主要供 Autoscaler 使用）这两个 kubelet HTTP 端点访问。这让能够直接查询 kubelet 的客户端在使用 `LimitedSwap` 时监控 swap 使用量与剩余 swap 内存。此外，cadvisor 新增了 `machine_swap_bytes` 指标，用于显示机器的物理 swap 总容量。更多信息见[这个页面](https://kubernetes.io/docs/reference/instrumentation/node-metrics/)。

### Node Feature Discovery（NFD）

[Node Feature Discovery](https://github.com/kubernetes-sigs/node-feature-discovery) 是一个用于探测硬件特性与配置的 Kubernetes addon。可以用它来发现哪些节点配置了 swap。

举例来说，要找出哪些节点配置了 swap，使用以下命令：

```
kubectl get nodes -o jsonpath='{range .items[?(@.metadata.labels.feature\.node\.kubernetes\.io/memory-swap)]}{.metadata.name}{"\t"}{.metadata.labels.feature\.node\.kubernetes\.io/memory-swap}{"\n"}{end}'
```

输出大致如下：

```
k8s-worker1: true
k8s-worker2: true
k8s-worker3: false
```

在这个例子里，`k8s-worker1` 与 `k8s-worker2` 配置了 swap，而 `k8s-worker3` 没有。

## 注意事项

系统上存在 swap 会降低可预测性。虽然 swap 通过提供更多可用 RAM 可以提升性能，但把数据换回内存是一项沉重的操作，有时会慢上好几个数量级，可能导致意料之外的性能退化。此外，swap 改变了系统在内存压力下的行为。启用 swap 会增加 noisy neighbor 的风险：频繁占用自身 RAM 的 Pod 可能迫使其他 Pod 发生换出。另外，由于 swap 让 Kubernetes 中的工作负载可以使用无法被可靠核算的更多内存，再加上不可预期的装箱配置，调度器目前并不考虑 swap 内存使用量。这进一步放大了 noisy neighbor 的风险。

启用了 swap 的节点性能取决于底层物理存储。当 swap 内存被使用时，在每秒 I/O 操作数（IOPS）受限的环境中——例如带 I/O 限流的云主机——性能会显著差于固态硬盘或 NVMe 这类更快的存储介质。由于 swap 可能造成 IO 压力，建议给系统关键守护进程更高的 IO 延迟优先级。参见下文「在 Kubernetes 集群中使用 swap 的良好实践」一节中的相关内容。

### 基于内存的卷

在 Linux 节点上，基于内存的卷（例如 [`secret`](https://kubernetes.io/docs/concepts/configuration/secret/) 卷挂载，或带 `medium: Memory` 的 [`emptyDir`](https://kubernetes.io/docs/concepts/storage/volumes/#emptydir)）是通过 `tmpfs` 文件系统实现的。这类卷的内容应当始终留在内存中，因此不应被换出到磁盘。为确保这类卷的内容留在内存中，系统使用了 `noswap` 这个 tmpfs 选项。

Linux 内核从 6.3 版本起正式支持 `noswap` 选项（更多信息见 [Linux 内核版本要求](https://kubernetes.io/docs/reference/node/kernel-version-requirements/#requirements-other)）。不过不同发行版常常会把这个挂载选项向后移植到更老的 Linux 版本。

为了验证节点是否支持 `noswap` 选项，kubelet 会这样做：

- 如果内核版本高于 6.3，则假定支持 `noswap` 选项。
- 否则，kubelet 会在启动时尝试用 `noswap` 选项挂载一个临时的 dummy tmpfs。如果 kubelet 失败并报出「选项未知」类的错误，则假定不支持 `noswap`，因而不会使用它。此时 kubelet 会输出一条日志条目，警告用户基于内存的卷可能被换出到磁盘。如果 kubelet 成功，则删除这个 dummy tmpfs，并使用 `noswap` 选项。
  - 如果不支持 `noswap` 选项，kubelet 会输出一条警告日志，然后继续执行。

强烈建议对 swap 空间加密。参见上文「设置加密的 swap」一节的示例（那里也给出了未加密 swap 的设置方式）。不过，处理加密 swap 不在 kubelet 的职责范围内；它属于通用的操作系统配置问题，应当在那一层解决。管理员有责任提供加密 swap 以缓解这一风险。

## 在 Kubernetes 集群中使用 swap 的良好实践

### 为系统关键守护进程禁用 swap

在测试阶段以及基于用户反馈，我们观察到系统关键守护进程与服务的性能可能退化。这意味着包括 kubelet 在内的系统守护进程可能比平时运行得更慢。如果遇到这个问题，建议把 system slice 的 cgroup 配置为禁止换出（即设置 `memory.swap.max=0`）。

### 保护系统关键守护进程的 I/O 延迟

swap 会增加节点上的 I/O 负载。当内存压力导致内核快速换入换出页面时，依赖 I/O 操作的系统关键守护进程与服务可能出现性能退化。

为缓解这一点，建议 systemd 用户把 system slice 在 I/O 延迟上设为优先。非 systemd 用户则建议为系统守护进程与进程建立专用的 cgroup，并以同样方式优先其 I/O 延迟。这可以通过为 system slice 设置 `io.latency` 来实现，从而赋予它更高的 I/O 优先级。更多信息见 [cgroup 文档](https://www.kernel.org/doc/Documentation/admin-guide/cgroup-v2.rst)。

### swap 与控制平面节点

Kubernetes 项目建议控制平面节点不要配置任何 swap 空间。控制平面主要承载 Guaranteed QoS 的 Pod，因此通常可以禁用 swap。主要担忧在于：控制平面上的关键服务发生换出，可能对性能造成负面影响。

### 为 swap 使用专用磁盘

建议为 swap 分区使用独立的加密磁盘。如果 swap 位于某个分区或根文件系统上，工作负载可能干扰需要写盘的系统进程。当它们共享同一块磁盘时，进程可能压垮 swap，打乱 kubelet、容器运行时与 systemd 的 I/O，进而影响其他工作负载。由于 swap 空间位于磁盘上，确保磁盘对目标用例足够快至关重要。另一种做法是，在单一后备设备的不同映射区域之间配置 I/O 优先级。

## 展望未来

如你所见，swap 特性近来得到了大幅改进，为特性的 GA 铺平了道路。然而，这仅仅是开始。它是一个基础性实现，标志着增强型 swap 功能的起点。

在不久的将来，还计划推出更多特性来进一步提升 swap 能力，包括更好的驱逐机制、扩展的 API 支持、更强的可定制性、更好的调试能力等！

## 我该怎么进一步了解？

你可以查阅当前关于在 Kubernetes 中使用 swap 的[文档](https://kubernetes.io/docs/concepts/architecture/nodes/#swap-memory)。

想了解更多信息，请参阅 [KEP-2400](https://github.com/kubernetes/enhancements/issues/4128) 及其[设计提案](https://github.com/kubernetes/enhancements/blob/master/keps/sig-node/2400-node-swap/README.md)。

## 我该如何参与？

我们始终欢迎你的反馈！SIG Node [定期开会](https://github.com/kubernetes/community/tree/master/sig-node#meetings)，也可以通过 [Slack](https://slack.k8s.io/)（频道 **#sig-node**）或该 SIG 的[邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)联系到他们。另外还有一个专门讨论 swap 的 Slack 频道 **#sig-node-swap**。

如果你想帮忙或提出更多问题，欢迎直接联系我 Itamar Holder（Slack 与 GitHub 上的 **@iholder101**）。

## 总结

- **swap 不是「开了就好」**：它降低系统的可预测性，把内存压力转化为 I/O 压力，并让调度器对内存的核算失效。开启之前先确认节点存储足够快、且关键守护进程已被隔离。
- **默认行为是 `NoSwap`**：即便节点上配了 swap，不显式设置 `swapBehavior: LimitedSwap` 时 Kubernetes 工作负载也用不到它。这是刻意的保守默认值。
- **能否拿到 swap 由 QoS 决定**：只有 Burstable 且非高优先级的 Pod 有机会。想彻底退出 swap，把 request 与 limit 设成相等即可，这比调整节点配置更细粒度。
- **`UnlimitedSwap` 已不存在**：这条路径因为可能危及节点健康被移除，所以不要指望通过配置把限额拉到无限。
- **Secret 的防换出依赖内核**：`noswap` tmpfs 选项需要 Linux 6.3+（或发行版回移）。老内核上 kubelet 只会打一条警告然后继续，此时内存型卷的内容真的有落盘风险——这类节点应当考虑加密 swap。
- 一句话：swap 是内存超卖与抗尖峰的实用工具，但它的代价是 I/O 延迟与可预测性，适合给 Burstable 的批处理类负载留出缓冲，不适合给延迟敏感或内存精确承诺的服务。
