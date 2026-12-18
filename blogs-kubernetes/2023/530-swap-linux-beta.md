# Kubernetes 1.28：Linux 节点上的 swap 支持进入 Beta

> 原文标题：Kubernetes 1.28: Beta support for using swap on Linux
> 原文链接：https://kubernetes.io/blog/2023/08/24/swap-linux-beta/
> 发布日期：2023-08-24
> 原文作者：Itamar Holder (Red Hat)

---

## 核心要点

- swap 支持在 v1.22 以 Alpha 引入（按节点配置），v1.28 晋级 Beta，同时补上了 Alpha 阶段的几处短板：cgroup v2 支持、指标与 summary API 统计、测试覆盖。
- Beta 版本**只支持 cgroup v2**；v1.28 起使用 swap 与 cgroup v1 并存已不再受支持。
- 启用方式：kubelet 打开 `NodeSwap` 特性门控，并把 `failSwapOn` 设为 `false`（或停用已弃用的 `--fail-swap-on`）。
- `memorySwap.swapBehavior` 有两个值：`UnlimitedSwap`（默认，最多用到系统上限）与 `LimitedSwap`（只允许 Burstable QoS 的 Pod 使用 swap）。
- `LimitedSwap` 下每个容器的 swap 上限按 `(containerMemoryRequest / nodeTotalMemory) × totalPodsSwapAvailable` 自动计算，无需用户配置。
- 可观测性补全：`/metrics/resource`、`/stats/summary` 暴露 swap 统计，cadvisor 新增 `machine_swap_bytes` 指标。官方不建议在对性能敏感的环境使用 swap，且未加密的 swap 存在敏感数据落盘风险。

## 导读

Kubernetes 早期版本对 swap 的态度是「发现就拒绝启动」，原因很实在：一旦允许换页，Pod 的内存用量就不再可预期，kubelet 的资源核算和调度假设都会失效。v1.22 的 Alpha 开了口子，但只到「能跑起来」的程度——cgroup v2 支持不足、swap 用量观测不到。这篇 v1.28 Beta 的公告把差距补齐了：功能默认更安全（只给 Burstable QoS 分配、配额按比例自动算）、观测数据到位、并给出了用 kubeadm 起一个启用 swap 的集群的完整步骤。文章后半段也很坦率地讲了代价：性能回归、noisy neighbour、以及在 I/O 受限的云主机上 swap 会慢到什么地步。

---

1.22 版本[引入了 Alpha 支持](https://kubernetes.io/blog/2021/08/09/run-nodes-with-swap-alpha/)，可以按节点为运行在 Linux 上的 Kubernetes 工作负载配置 swap 内存的使用。现在，在 1.28 版本中，Linux 节点上的 swap 支持已晋级为 Beta，并带来了诸多新改进。

在 1.22 版本之前，Kubernetes 并不为 Linux 系统上的 swap 内存提供支持。这是因为在涉及 swap 内存时，要保证并核算 Pod 的内存使用本身就存在固有困难。因此，swap 支持在 Kubernetes 的初始设计中被视为超出范围，而 kubelet 的默认行为是：一旦在节点上检测到 swap 内存，就启动失败。

在 1.22 版本中，Linux 的 swap 特性首次以 Alpha 阶段引入。这代表了重大进步，让 Linux 用户第一次有机会试验 swap 特性。然而作为 Alpha 版本，它并未完全成熟，存在若干问题，包括对 cgroup v2 支持不足、指标与 summary API 统计不足、测试不充分等等。

Kubernetes 中的 swap 有着面向广泛用户的众多[使用场景](https://github.com/kubernetes/enhancements/blob/master/keps/sig-node/2400-node-swap/README.md#user-stories)。因此，Kubernetes 项目中的节点特别兴趣小组为在 Linux 节点上支持 swap 进入 Beta 投入了大量精力。相比 Alpha，kubelet 在启用 swap 情况下的支持更稳定、更健壮、更易用，并解决了诸多已知缺陷。这次晋级 Beta 是朝着在 Kubernetes 中完全支持 swap 这一目标迈出的关键一步。

## 我该怎么用？

要在已经完成 swap 供给的节点上使用 swap 内存，可以通过在 kubelet 上激活 `NodeSwap` 特性门控来启用。此外，你必须禁用 `failSwapOn` 配置项，或者停用已弃用的 `--fail-swap-on` 命令行标志。

可以配置 `memorySwap.swapBehavior` 选项来定义节点使用 swap 内存的方式。例如：

```
# this fragment goes into the kubelet's configuration file
memorySwap:
  swapBehavior: UnlimitedSwap
```

`swapBehavior` 可用的配置项有：

- `UnlimitedSwap`（默认）：Kubernetes 工作负载可以使用它们所请求的任意多 swap 内存，直到系统上限。
- `LimitedSwap`：Kubernetes 工作负载对 swap 内存的使用受到限制。只有 [Burstable](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/#burstable) QoS 的 Pod 被允许使用 swap。

如果未指定 `memorySwap` 配置且特性门控已启用，kubelet 默认会采用与 `UnlimitedSwap` 设置相同的行为。

注意 `NodeSwap` 仅支持 **cgroup v2**。对于 Kubernetes v1.28，将 swap 与 cgroup v1 一起使用已不再受支持。

> 💡 **译注**：`UnlimitedSwap` 当默认值看起来和 Kubernetes 一贯的保守风格相悖，其实有历史原因：Alpha 阶段只提供这一种行为，Beta 为了不破坏已有试验集群的语义而保留了它。生产环境里更该显式写 `LimitedSwap`——`UnlimitedSwap` 让 swap 用量不受 kubelet 约束，等于把「内存不够就换页」的决定权完全交给内核，由此带来的性能抖动和 noisy neighbour 风险由整个节点承担。

## 用 kubeadm 安装一个启用 swap 的集群

### 开始之前

本演示要求已安装 kubeadm 工具，安装步骤见 [kubeadm 安装指南](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/create-cluster-kubeadm/)。如果节点上已启用 swap，可以继续创建集群；如果未启用 swap，请参考给出的说明来启用它。

### 创建 swap 文件并打开 swap

我将演示创建 4GiB 未加密的 swap。

```
dd if=/dev/zero of=/swapfile bs=128M count=32
chmod 600 /swapfile
mkswap /swapfile
swapon /swapfile
swapon -s # enable the swap file only until this node is rebooted
```

要在启动时自动启用该 swap 文件，请在 `/etc/fstab` 中加入类似 `/swapfile swap swap defaults 0 0` 这样的一行。

### 搭建使用启用 swap 节点的 Kubernetes 集群

为了更清楚，下面是用于启用 swap 集群的 kubeadm 配置文件示例 `kubeadm-config.yaml`。

```
---
apiVersion: "kubeadm.k8s.io/v1beta3"
kind: InitConfiguration
---
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
failSwapOn: false
featureGates:
  NodeSwap: true
memorySwap:
  swapBehavior: LimitedSwap
```

然后用 `kubeadm init --config kubeadm-config.yaml` 创建一个单节点集群。在 init 期间会出现一条告警，提示节点上已启用 swap 而 kubelet 的 `failSwapOn` 被设为 true。我们计划在未来的版本中移除这条告警。

## LimitedSwap 下 swap 上限是如何确定的？

swap 内存的配置（包括其限制）是一项重大挑战。它不仅容易配置错误，而且作为一项系统级属性，任何配置错误都可能危及整个节点，而不只是某个特定工作负载。为缓解这一风险并保证节点健康，我们在 Beta 版中实现了限额的自动配置。

在 `LimitedSwap` 下，不属于 Burstable QoS 分类的 Pod（即 `BestEffort`/`Guaranteed` QoS 的 Pod）被禁止使用 swap 内存。`BestEffort` QoS 的 Pod 表现出不可预测的内存消耗模式，并且缺乏关于其内存用量的信息，因此很难确定一个安全的 swap 分配量。反过来，`Guaranteed` QoS 的 Pod 通常用于那些依赖工作负载所指定资源精确分配、内存即刻可用的应用。为维持前述的安全性与节点健康保证，当 `LimitedSwap` 生效时，这些 Pod 不被允许使用 swap 内存。

在详细说明 swap 上限的计算方式之前，有必要先定义以下术语：

- `nodeTotalMemory`：节点上可用的物理内存总量。
- `totalPodsSwapAvailable`：节点上可供 Pod 使用的 swap 内存总量（部分 swap 内存可能保留给系统使用）。
- `containerMemoryRequest`：容器的内存请求。

swap 限额的配置方式为：
`(containerMemoryRequest / nodeTotalMemory) × totalPodsSwapAvailable`

换句话说，一个容器能够使用的 swap 量，与它的内存请求、节点的物理内存总量以及节点上可供 Pod 使用的 swap 内存总量成比例。

需要强调的是，对于 Burstable QoS Pod 中的容器，可以通过把内存请求设置为与内存限制相等来退出 swap 使用。以这种方式配置的容器将无法访问 swap 内存。

![swap 上限的落地链路：kubelet 只负责按比例算出配额，把值交给 CRI，由运行时写入容器级 cgroup 的 memory.swap.max，内核据此执行限制。](/images/posts/kubernetes/530-swap-linux-beta/01-swap-limit-path.svg)

## 它是如何工作的？

人们可以设想出节点上使用 swap 的多种可能方式。当节点上已经供给并可用 swap 时，SIG Node [提出](https://github.com/kubernetes/enhancements/blob/9d127347773ad19894ca488ee04f1cd3af5774fc/keps/sig-node/2400-node-swap/README.md#proposal)，kubelet 应当可以被配置为：

- 它能够在启用 swap 的情况下启动。
- 默认情况下，它会指示容器运行时接口（CRI）为 Kubernetes 工作负载分配零 swap 内存。

节点上的 swap 配置通过 [KubeletConfiguration 中的 `memorySwap`](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1/) 暴露给集群管理员。作为集群管理员，你可以通过设置 `memorySwap.swapBehavior` 来指定节点在存在 swap 内存时的行为。

kubelet [使用 CRI](https://kubernetes.io/docs/concepts/architecture/cri/)（容器运行时接口）API，指示 CRI 以某种方式配置特定的 cgroup v2 参数（例如 `memory.swap.max`），从而为容器启用所需的 swap 配置。随后由 CRI 负责把这些设置写入容器级别的 cgroup。

## 我该如何监控 swap？

Alpha 版本的一个明显缺陷是无法监控和内省 swap 使用情况。这个问题在 Kubernetes 1.28 引入的 Beta 版本中已经得到解决，现在可以通过多种不同的方式监控 swap 使用情况。

Beta 版本的 kubelet 现在会收集[节点级指标统计](https://kubernetes.io/docs/reference/instrumentation/node-metrics/)，可以通过 kubelet 的 `/metrics/resource` 和 `/stats/summary` HTTP 端点访问。这使得能够直接查询 kubelet 的客户端在使用 `LimitedSwap` 时监控 swap 使用量和剩余 swap 内存。此外，cadvisor 新增了 `machine_swap_bytes` 指标，用于展示机器的物理 swap 总容量。

## 注意事项

系统上存在 swap 会降低可预测性。swap 的性能比常规内存更差，有时差上好几个数量级，这可能引发意料之外的性能回归。更进一步，swap 会改变系统在内存压力下的行为。由于启用 swap 允许 Kubernetes 中的工作负载使用更多无法被可预期核算的内存，它也增加了 noisy neighbour 和意外装箱配置的风险——因为调度器无法把 swap 内存使用纳入计算。

启用 swap 内存的节点性能取决于底层物理存储。当 swap 内存被使用时，在每秒 I/O 操作数（IOPS）受限的环境中（例如带 I/O 限流的云虚拟机），性能将显著劣于固态硬盘或 NVMe 这类更快的存储介质。

因此，我们不主张在受性能约束的工作负载或环境中使用 swap 内存。此外，建议采用 `LimitedSwap`，因为它能显著缓解节点面临的风险。

集群管理员和开发者应当先对节点和应用做基准测试，再在生产场景中使用 swap，而这件事上我们需要你的帮助！

### 安全风险

在未加密的系统上启用 swap 会带来安全风险，因为关键信息（例如代表 Kubernetes Secrets 的卷）[可能被换出到磁盘上](https://kubernetes.io/docs/concepts/configuration/secret/#information-security-for-secrets)。如果未授权人员获得了对磁盘的访问权，他们就有可能获取这些机密数据。为缓解这一风险，Kubernetes 项目强烈建议对 swap 空间加密。不过，处理加密 swap 不在 kubelet 的职责范围内；它属于通用的操作系统配置问题，应当在那个层面解决。为管理员提供加密的 swap 以缓解该风险，是管理员的责任。

此外，如前所述，在 `LimitedSwap` 下用户可以通过把内存请求设置为与内存限制相等，来选择对某个容器完全禁用 swap。这样就能阻止相应容器访问 swap 内存。

## 展望

Kubernetes 1.28 版本引入了 Linux 节点上 swap 内存的 Beta 支持，我们将继续朝着该特性的[正式可用](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#feature-stages)努力。我希望这包括：

- 增加从 kubelet 在宿主机上检测到的 swap 中预留一部分给系统的能力。
- 增加通过 cgroups 在 Pod 级别控制 swap 消耗的支持。
  - 这一点仍在讨论中。
- 收集来自测试用户场景的反馈。
  - 我们将考虑引入新的 swap 配置模式，例如针对工作负载的节点级 swap 限额。

## 我怎样才能了解更多？

你可以查阅当前关于在 Kubernetes 中使用 swap 的[文档](https://kubernetes.io/docs/concepts/architecture/nodes/#swap-memory)。

更多信息，以及协助测试和提供反馈，请参阅 [KEP-2400](https://github.com/kubernetes/enhancements/issues/4128) 及其[设计方案](https://github.com/kubernetes/enhancements/blob/master/keps/sig-node/2400-node-swap/README.md)。

## 我如何参与？

我们始终欢迎你的反馈！SIG Node [定期开会](https://github.com/kubernetes/community/tree/master/sig-node#meetings)，可以通过 [Slack](https://slack.k8s.io/)（频道 **#sig-node**）或该 SIG 的[邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)[联系](https://github.com/kubernetes/community/tree/master/sig-node#contact)我们。还有一个专门讨论 swap 的 Slack 频道 **#sig-node-swap**。

如果你想提供帮助或提出更多问题，欢迎直接联系我 Itamar Holder（Slack 和 GitHub 上的 **@iholder101**）。

---

## 总结

- **状态**：v1.22 Alpha → v1.28 Beta，仅支持 cgroup v2；要启用必须同时处理 `NodeSwap` 特性门控与 `failSwapOn`。
- **两种模式**：`UnlimitedSwap` 是默认值但风险最高，生产环境应显式选 `LimitedSwap`。
- **配额是自动算的**：`LimitedSwap` 下只有 Burstable QoS 能拿到 swap，额度按 `(memoryRequest / nodeTotalMemory) × totalPodsSwapAvailable` 比例分配，管理员不需要也无法手工指定每容器额度。
- **落地路径**：kubelet 算配额 → 通过 CRI 下发 → 运行时写容器级 cgroup 的 `memory.swap.max`，内核执行限制。
- **代价要认**：swap 破坏内存用量的可预测性，调度器看不见 swap，noisy neighbour 和装箱风险上升；I/O 受限的云盘上性能下降尤其明显。
- **安全与退出**：未加密的 swap 会把 Secrets 换到磁盘，加密属于 OS 层责任；Burstable QoS 容器把 memory request 设成与 limit 相等即可完全退出 swap。
