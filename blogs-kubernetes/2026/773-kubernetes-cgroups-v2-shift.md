# Kubernetes 转向 cgroup v2：你需要知道的事

> 原文标题：The Shift to cgroup v2 in Kubernetes: What You Need to Know
> 原文链接：https://kubernetes.io/blog/2026/10/06/kubernetes-cgroups-v2-shift/
> 发布日期：2026-10-06
> 原文作者：Paco Xu (DaoCloud)

---

## 核心要点

- Kubernetes **v1.35 起 `failCgroupV1` 默认为 `true`**，纯 cgroup v1 节点上的 kubelet 直接不启动；临时退出方式是显式写 `failCgroupV1: false`，但移除会遵循弃用策略，回退计划在 **v1.38** 移除。
- cgroup v2 支持自 **v1.25** 起 stable；v1 支持自 **v1.31** 进入维护模式，v2 提供单一统一层级、独立 swap 记账、官方委派支持。
- kubeadm 在 v1.35 起把 `SystemVerification` 前置检查变严：检测到 cgroup v1 + v1.35 以上 kubelet 时，`kubeadm init` / `join` / `upgrade` 直接报错，旧 kubelet 上仍只是警告。
- Memory QoS 在 **v1.36** 仍是 Alpha，但已把 throttling 与 reservation 拆开并加入分层内存保护：`memory.high` 负责限流，`memory.min` / `memory.low` 对应 Guaranteed / Burstable 的硬软保护，cgroup v1 无法提供这套模型。
- 从 v1.36 起，cgroup v2 节点上 kubelet 默认 `singleProcessOOMKill: false`，会给每个容器写 `memory.oom.group`，OOM 时整容器一起被杀，不再留下半死不活的多进程容器。
- 迁移要一起改的还有三件事：PSI 依赖 cgroup v2 + Linux 4.20 + `CONFIG_PSI=y`、直接读 cgroupfs 的软件（建议 cAdvisor v0.43.0+）、以及 crun v1.23 / runc v1.3.2 引入的 `cpu.shares` → `cpu.weight` 非线性换算。

## 导读

cgroup v1 在 Kubernetes 里已经进入退场倒计时，而 v1.35 的 `failCgroupV1` 默认值把「以后再说」变成了「现在就得处理」。这篇来自 SIG Node 的实操指南分三段：先解释 v1 的几个历史缺陷在 v2 里怎么被解决（`active_file` 记账、Memory QoS、OOM 语义、rootless 委派、eBPF、PSI、CPU weight 换算、原地扩缩容），再给出启用 cgroup v2 的内核与运行时版本要求，最后落到排查命令——包括如何从 API 一路比对到 `cpu.max` / `memory.max`。如果你要规划 1.36 → 1.38 的升级路径，这篇文章里的版本号和检查项就是清单。

---

在 Linux 中，*cgroups*（control groups）是用于管理系统资源的内核特性。Kubernetes 用 cgroup 给容器分配 CPU、内存这类资源，确保应用平稳运行且互不干扰。随着 Kubernetes v1.31 发布，对 v1 cgroup 管理的支持进入[维护模式](https://kubernetes.io/blog/2024/08/14/kubernetes-1-31-moving-cgroup-v1-support-maintenance-mode/)。对 v2 cgroup 管理的支持自 Kubernetes v1.25 起就是 stable 的。

与 cgroup v1 相比，cgroup v2 提供单一统一层级、更一致的接口，以及更强的资源隔离与现代化资源管理能力基础。

## cgroup v1 的弃用

Kubernetes 已经[弃用 cgroup v1](https://kubernetes.io/docs/concepts/architecture/cgroups/#deprecation-of-cgroup-v1)。从 Kubernetes v1.35 开始，`failCgroupV1` 默认为 `true`，因此在 cgroup v1 节点上 kubelet 默认不会启动。管理员可以在 [kubelet 配置文件](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-config-file/) 里临时设置 `failCgroupV1: false`，但移除会遵循 [Kubernetes 弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)。后续的移除工作在 [KEP-5573: Remove cgroup v1 support](https://www.kubernetes.dev/resources/keps/5573) 跟踪。

如果你仍在 v1.35 之前的版本上，请在升级前把每个 Linux 节点迁移到 cgroup v2，或者计划好设置临时的 `failCgroupV1: false` 覆盖。如果你已经在 v1.35 或更高版本上，请确认每个 Linux 节点都跑在 cgroup v2 上（或者你是有意保留覆盖）。在默认配置下，残留的 cgroup v1 节点会在 kubelet 启动时失败。

对 kubeadm 管理的集群，Kubernetes v1.35 还让这个检查更早、更严格。由 `k8s.io/system-validators` 提供的 `SystemVerification` 前置检查，在检测到 cgroup v1 且 kubelet 为 v1.35 或更高版本时，会在 `kubeadm init`、`kubeadm join` 和 `kubeadm upgrade` 期间返回错误；配旧版 kubelet 时，该检查仍然只是警告。细节见 [kubernetes/system-validators#1.12.1 发布说明](https://github.com/kubernetes/system-validators/releases/tag/v1.12.1)。

下面的常见问题覆盖三个主题：为什么要迁移、收益与代价，以及使用 cgroup v2 时的要点。

下图是两代接口的关键差异：

![cgroup v1 与 v2 的关键差异：v1 把 swap 并入 memory limit 且没有官方委派机制，v2 的独立 swap 记账是 LimitedSwap、Memory QoS、PSI 这些特性的共同前提。](/images/posts/kubernetes/773-kubernetes-cgroups-v2-shift/01-v1-vs-v2.svg)

## cgroup v1 的局限，与 cgroup v2 的改进

Linux 内核文档描述了两套接口：

- [cgroup v1 文档](https://www.kernel.org/doc/Documentation/cgroup-v1/)
- [cgroup v2 文档](https://docs.kernel.org/admin-guide/cgroup-v2.html)

下面列举一些已知问题。

### `active_file` 内存不被视为可用内存

kubelet 把 `active_file` 内存当作不可回收。对 I/O 密集型工作负载来说，一大片 page cache 因此可能让 kubelet 报告内存压力并驱逐 Pod。这是一个[已知的 kubelet 问题](https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/#active-file-memory-is-not-considered-as-available-memory)（[kubernetes/kubernetes#43916](https://github.com/kubernetes/kubernetes/issues/43916)）；迁移到 cgroup v2 本身并不会改变这个计算方式。文档给出的绕过办法是：对做密集 I/O 的容器，在测出合适值之后，把内存 request 和 limit 设成相等。

### Kubernetes v1.36 中的 Memory QoS 更新

[Memory QoS](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/#memory-qos-with-cgroup-v2) 在 Kubernetes v1.22 作为 Alpha 特性引入，v1.27 有过更新。它在 v1.36 仍是 Alpha，但现在把内存限流（throttling）与内存预留（reservation）拆开，并加入了[分层内存保护](https://kubernetes.io/blog/2026/04/29/kubernetes-v1-36-memory-qos-tiered-protection/)：

Memory QoS **只**在启用 cgroup v2 的 Linux 节点上可用。它依赖 cgroup v2 的内存控制器：`memory.high` 提供限流，而在启用分层预留时，`memory.min` 与 `memory.low` 提供硬保护与软保护。cgroup v1 无法提供这套保护模型。

- 启用 `MemoryQoS` 特性门控会给 Burstable 容器施加 `memory.high` 限流。阈值由 request、limit 和 `memoryThrottlingFactor`（默认 `0.9`）推导而来。
- `memoryReservationPolicy: None` 是默认值。它不写 `memory.min` 或 `memory.low`。
- `memoryReservationPolicy: TieredReservation` 把 Guaranteed Pod 的内存 request 映射到 `memory.min`（硬保护），把 Burstable Pod 的 request 映射到 `memory.low`（软保护）。BestEffort Pod 两者都得不到。
- kubelet 会暴露节点上 `memory.min` 与 `memory.low` 预留总量的 Alpha 指标。
- 建议使用 Linux 内核 5.9 或更高版本。在更旧的内核上，`memory.high` 的回收可能触发已知的活锁（livelock）；从 v1.36 起，kubelet 在受影响内核上启用 Memory QoS 时会打警告日志。

例如，要启用分层保护：

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
featureGates:
  MemoryQoS: true
memoryReservationPolicy: TieredReservation
memoryThrottlingFactor: 0.9
```

Kubernetes 的总体建议是不要在生产环境启用 Alpha 特性；不过，如果你判断带分层预留的 Memory QoS 对你的生产平台有用，请务必测试该配置，**并且**在启用 `TieredReservation` 特性门控之前把硬预留的内存算进容量。Kubernetes QoS 类到 cgroup v2 控制项的当前映射见 [Pod QoS](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/#memory-qos-with-cgroup-v2) 文档。

> 💡 **译注**：为什么「硬预留」必须提前算进容量？`memory.min` 是内核的硬保证——只要 cgroup 里的用量没超过这个值，全局回收也不会动它。所以把 Guaranteed Pod 的 request 写进 `memory.min`，等于把这块内存从节点的可回收池里永久划走。如果一个节点上 Guaranteed Pod 的 request 之和已经接近 `allocatable`，再开启 `TieredReservation`，一旦内存压力真的到来，剩下的 Burstable 容器没有可回收空间，会直接撞上 OOM 而不是被优雅限流。这是 Alpha 阶段最容易被忽略的容量规划项。

### 容器感知的 OOM 处理

在 cgroup v2 节点上，kubelet 默认把 `singleProcessOOMKill` 设为 `false`。因此它会为每个容器 cgroup 设置 `memory.oom.group`，让一次 OOM 事件把该容器内所有进程一起杀掉，而不是留下一个部分可用的多进程容器。只有当你需要 cgroup v1 那样的兼容行为（内核可能一次只杀一个进程）时，才设置 `singleProcessOOMKill: true`。该设置见 [`KubeletConfiguration` 参考](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1beta1/#kubelet-config-k8s-io-v1beta1-KubeletConfiguration)。

这个行为的作用范围是容器 cgroup，而不是整个 Pod。另外，`cgroup.kill` 是另一个独立的管理接口：向它写入 `1` 会给该 cgroup 及其后代的每个进程发送 `SIGKILL`；它并不配置 OOM 行为。cgroup v2 的内存控制器还额外提供 `memory.events` 计数器，供监控系统和用户态 OOM 管理器观察。

### Rootless 支持

在 cgroup v1 中，把控制器委派给权限更低的容器可能有危险。

与 cgroup v1 不同，cgroup v2 官方支持委派。大多数 rootless 容器的实现都依赖 systemd 把 v2 控制器委派给非 root 用户。

这一委派机制与 Kubernetes 的 Pod user namespace 是两件不同的事——后者把容器内的用户映射到主机上的非特权用户。[Pod user namespace 支持](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/) 在 Kubernetes v1.36 转为 stable；启用前请检查它在文件系统、内核、CRI 运行时和 OCI 运行时方面的前置条件。

### 还有什么

1. eBPF 相关：
   - 在 cgroup v1 中，设备访问控制通过接口文件暴露。
   - cgroup v2 的设备控制器没有接口文件，它建立在 cgroup BPF 之上。
   - Cilium 会挂载 BPF cgroup 程序做基于 socket 的负载均衡。它的[默认 cgroup 根](https://docs.cilium.io/en/stable/network/kubernetes/kubeproxy-free/#validate-bpf-cgroup-programs-attachment)是 `/run/cilium/cgroupv2`。
2. [Pressure Stall Information（PSI）](https://kubernetes.io/docs/reference/instrumentation/understand-psi-metrics/)报告节点、Pod 和容器级别的 CPU、内存、I/O 竞争情况。在受支持的集群上，kubelet 默认暴露 PSI（`KubeletPSI` 已 stable 且锁定为开启）。PSI 需要 cgroup v2、Linux 4.20 或更高版本、`CONFIG_PSI=y`，以及内核没有用 `psi=0` 启动。kubelet 通过 [Summary API](https://kubernetes.io/docs/reference/instrumentation/node-metrics/#summary-api-source) 和 `/metrics/cadvisor` 把这些数据暴露出来。
3. 迁移时，要更新那些直接读取 cgroup 文件系统的软件。[迁移指引](https://kubernetes.io/docs/concepts/architecture/cgroups/#migrating-cgroupv2)建议使用 cAdvisor v0.43.0 或更高版本，并列出了兼容的 Java、Node.js 和 `automaxprocs` 版本。

### 新版本 OCI 运行时中的 CPU 权重换算

cgroup v1 使用 `cpu.shares`，而 cgroup v2 使用 `cpu.weight`。较新的 OCI 运行时采用了一种改进的非线性换算，既保住默认优先级，又让小的 CPU request 获得更可用的粒度。这个改动实现在 OCI 运行时里，而不是 Kubernetes 里：它出现在 crun v1.23 和 runc v1.3.2 中。升级运行时之后，那些预测精确 `cpu.weight` 值的监控或策略工具可能需要更新。公式、示例与兼容性考量见 [New Conversion from cgroup v1 CPU Shares to v2 CPU Weight](https://kubernetes.io/blog/2026/01/30/new-cgroup-v1-to-v2-cpu-conversion-formula/)。

### 原地资源更新

[Pod 原地垂直扩缩容](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-resize-inplace) 在 Kubernetes v1.35 转为 stable。随后 Kubernetes v1.36 把 [Pod 级资源的原地垂直扩缩容](https://kubernetes.io/blog/2026/04/30/kubernetes-v1-36-inplace-pod-level-resources-beta/) 作为 Beta 特性默认启用。kubelet 会协调 Pod 级与容器级 cgroup 之间的变更：扩容时先创造余量再提升容器 limit，缩容时先约束容器再收缩 Pod 级边界。这个 v1.36 特性要想得到准确的聚合约束，需要 cgroup v2。

## 采用 cgroup v2

### 要求

以下是使用 cgroup v2 的前提。首先是你要用一个支持 v2 cgroup 管理的 Kubernetes 版本；这自 Kubernetes v1.25 起就是 stable，所有受支持的 Kubernetes 版本都包含该支持。

- 你至少需要一个 Linux 节点；cgroup 是仅限 Linux 的概念
- 你的操作系统安装必须以 cgroup v2 启用
- 内核版本必须是 5.8 或更高（使用 memory QoS 时建议 5.9 或更高）
- 容器运行时必须支持 cgroup v2。例如：
  - containerd v1.4 或更高支持 cgroup v2；要自动发现 cgroup driver，请用 containerd v2.0 或更高
  - CRI-O v1.20 或更高
- kubelet 与容器运行时都必须配置成使用正确的 cgroup driver。见[配置 kubelet 的 cgroup driver 以匹配容器运行时的 cgroup driver](https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/configure-cgroup-driver/)。

目前你仍然可以退回去使用 cgroup v1；Kubernetes 项目推荐使用 cgroup v2，但在 Kubernetes 1.36（当前版本）中，cgroup v1 选项仍作为回退方案受支持。该回退计划在 Kubernetes v1.38 移除。如果你跑的是较旧的集群，请规划迁移；如果你正在用 Linux 节点搭建新集群，应优先选 cgroup v2。无论哪种情况，都请同时查阅 [Kubernetes 运行时文档](https://kubernetes.io/docs/setup/production-environment/container-runtimes/#systemd-cgroup-driver) 以及（如相关）[containerd 兼容性矩阵](https://github.com/containerd/containerd/blob/main/RELEASES.md#kubernetes-support)。

#### cgroup v2 相关的内核更新

Kubernetes 在 2014 年首次发布时，只有 v1 cgroup。v2 cgroup 管理首次出现在 2016 年发布的 Linux 内核 4.5 中。

- 在 Linux 4.5 中，cgroup v2 的 `io`、`memory` 和 `pids` 控制器得到支持。
- Linux 4.15 增加了对 cgroup v2 `cpu` 控制器的支持。
- [Pressure Stall Information](https://docs.kernel.org/accounting/psi.html)（PSI）支持始于 Linux 4.20。
- Kubernetes 项目不建议在低于 5.2 的 Linux 内核上使用 cgroup v2，因为缺少 cgroup 级任务冻结（task freezer）支持。
- Kubernetes 把 5.8 记为 cgroup v2 的最低内核版本；root cgroup 的系统级 `cpu.stat` 文件是 Linux 5.8 加入的。
- Memory QoS 用到的 `memory.high` 活锁修复存在于 Linux 5.9 及更高版本。
- `memory.peak` 是 Linux 5.19 加入的。

### cgroup driver 配置

[配置 kubelet 的 cgroup driver 以匹配容器运行时的 cgroup driver](https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/configure-cgroup-driver/)。

如果你用 `kubeadm` 管理集群，Kubernetes 建议使用 `systemd` cgroup driver，因为 `kubeadm` 把 kubelet 作为 systemd 服务管理。对其他管理工具，请查阅你所用集群管理工具的文档。

如果你可以任选其一，我推荐 systemd driver。

无论你选了哪种工具，kubelet 都会自动尝试探测运行时推荐的 cgroup driver。这种自动探测依赖于运行时实现了 `RuntimeConfig` CRI RPC（例如 containerd v2.0+ 或 CRI-O v1.28+）。

如果你用的容器运行时支持 cgroup v2 但不支持自动探测 cgroup driver，你可以通过编辑 kubelet 配置文件手动设置覆盖。例如：

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
cgroupDriver: systemd
```

通过 CRI 自动发现运行时的 cgroup driver 由 [KEP-4033](https://www.kubernetes.dev/resources/keps/4033) 跟踪，在 Kubernetes v1.34 转为 stable。它要求运行时实现 `RuntimeConfig` CRI RPC（containerd v2.0+ 或 CRI-O v1.28+）。在可用的情况下，kubelet 会使用运行时上报的值，而不是它配置里的 `cgroupDriver`。

### 排查用的工具与命令

这些是排查 cgroup 时应该知道的工具和命令：

- `stat -fc %T /sys/fs/cgroup/`：检查是否启用了 cgroup v2；它返回 `cgroup2fs`。
- `systemctl list-units 'kube*' --type=slice` 或 `--type=scope`：列出 systemd 当前在内存中持有的 Kubernetes 相关 unit。
- `bpftool cgroup list /sys/fs/cgroup/*`：列出所有附着在 cgroup 上的程序。
- `systemd-cgls /sys/fs/cgroup/*`：递归显示 control group 的内容。
- `systemd-cgtop`：按资源用量显示占用最高的 control group。
- `tree -L 2 -d /sys/fs/cgroup/kubepods.slice`：显示 Pod 相关的 cgroup 目录。

#### 如何检查 Pod 的 CPU 或内存 limit 是否成功应用到 cgroup 文件

从 API 对象一路查到节点。先确定节点，然后把 spec 里的期望资源与 status 里的已生效值做比对（原地扩缩容可能让两者不同步）：

```
kubectl get pod <pod-name> -n <namespace> \
  -o jsonpath='{.spec.nodeName}{"\n"}'

kubectl get pod <pod-name> -n <namespace> \
  -o jsonpath='{range .spec.containers[*]}{.name}{" spec\t"}{.resources}{"\n"}{end}'

kubectl get pod <pod-name> -n <namespace> \
  -o jsonpath='{range .status.containerStatuses[*]}{.name}{" status\t"}{.resources}{"\n"}{end}'
```

在那台节点上，以 root 身份，在 systemd cgroup driver 和 cgroup v2 的环境下（这些片段还需要 `jq`）。用 kubelet 的标签把容器定位住；单凭容器名在节点上并不唯一。如果容器没在运行，用 `crictl ps -a`：

```
CONTAINER_ID=$(crictl ps \
  --label io.kubernetes.pod.namespace=<namespace> \
  --label io.kubernetes.pod.name=<pod-name> \
  --name <container-name> -q | head -n1)

# OCI view (not the CRI protobuf field names)
crictl inspect "$CONTAINER_ID" | jq '.info.runtimeSpec.linux.resources'

# Kernel cgroup path for this container
PID=$(crictl inspect "$CONTAINER_ID" | jq -r '.info.pid')
CGROUP="/sys/fs/cgroup$(awk -F: '$1=="0"{print $3}' /proc/$PID/cgroup)"

cat "$CGROUP/cpu.weight"   # request.cpu → shares → weight; not a limit
cat "$CGROUP/cpu.max"      # limit.cpu as "quota period"; unlimited is "max <period>"
cat "$CGROUP/memory.max"   # limit.memory; unlimited is "max"

# Pod-level cgroup (parent slice), used by Pod-level resources
cat "$(dirname "$CGROUP")/cpu.max" "$(dirname "$CGROUP")/memory.max"

# Present when MemoryQoS is enabled
cat "$CGROUP/memory.high" "$CGROUP/memory.min" "$CGROUP/memory.low"

SCOPE=$(basename "$CGROUP")
systemctl show "$SCOPE" \
  -p CPUWeight -p CPUQuotaPerSecUSec -p CPUQuotaPeriodUSec -p MemoryMax
```

当运行时使用 systemd driver 时，不要把 `info.runtimeSpec.linux.cgroupsPath` 当作文件系统路径；那个值是 systemd 的 unit 路径（`slice:runtime:id`），不是 `/sys/fs/cgroup` 下的目录。

一个内存 limit 从 API 到 cgroupfs 要穿过五层：

![一个内存 limit 从 API 到 cgroupfs 要穿过五层：排查时自上而下比对，才能区分「spec 里就没写」和「写了但没生效」这两种完全不同的故障。](/images/posts/kubernetes/773-kubernetes-cgroups-v2-shift/02-limit-layers.svg)

每一层的预期映射如下：

- Kubernetes：`spec.containers[*].resources`（期望值）与 `status.containerStatuses[*].resources`（原地扩缩容后的已生效值）。Pod 级资源在 `spec.resources` 和父 pod slice 上。
- CRI（kubelet → 运行时；即使在 v2 上，这些 protobuf 名字仍是 cgroup v1 风格）：`cpu_shares`、`cpu_quota`、`cpu_period`、`memory_limit_in_bytes`，外加供 Memory QoS 使用的 `unified`。`crictl inspect` 不显示这些名字；它显示的是运行时由此推导出的 OCI spec。
- OCI spec：`linux.resources.cpu.{shares,quota,period}`、`linux.resources.memory.limit`，以及 `linux.resources.unified`。运行时会把 shares、quota、period 转换成 cgroup v2 文件。升级 crun 或 runc 之后，shares 到 weight 的公式可能变化；参见上文「新版本 OCI 运行时中的 CPU 权重换算」一节。
- systemd scope：`CPUWeight`、`CPUQuotaPerSecUSec`、`CPUQuotaPeriodUSec`、`MemoryMax`。无限制或未设置的值常显示为 `[not set]` 或无穷大。
- cgroupfs：容器 scope 上的 `cpu.weight`（来自 CPU request；未设置 request 仍会得到默认的 2 shares）、`cpu.max` 和 `memory.max`。Memory QoS 会额外加上 `memory.high`、`memory.min` 与 `memory.low`。

## 延伸阅读

- [Kubernetes 1.31: Moving cgroup v1 Support into Maintenance Mode](https://kubernetes.io/blog/2024/08/14/kubernetes-1-31-moving-cgroup-v1-support-maintenance-mode/)
- [Kubernetes v1.36: Tiered Memory Protection with Memory QoS](https://kubernetes.io/blog/2026/04/29/kubernetes-v1-36-memory-qos-tiered-protection/)
- [Kubernetes v1.36: PSI Metrics for Kubernetes Graduates to GA](https://kubernetes.io/blog/2026/05/12/kubernetes-v1-36-psi-metrics-ga/)
- [Kubernetes 1.25: cgroup v2 graduates to GA](https://kubernetes.io/blog/2022/08/31/cgroupv2-ga-1-25/)
- KubeCon NA 2022 [cgroup v2: Before You Jump In](https://www.youtube.com/watch?v=WxZK-UXKvXk)，Tony Gosselin 与 Mike Tougeron，Adobe Systems
- KubeCon NA 2022 [Cgroupv2 Is Coming Soon To a Cluster Near You](https://www.youtube.com/watch?v=sgyFCp1CRhA)，David Porter（Google）与 Mrunal Patel（RedHat）
- KubeCon EU 2020 [Kubernetes On cgroup v2](https://www.youtube.com/watch?v=u8h0e84HxcE&t=783s)，Giuseppe Scrivano，Red Hat
- 这篇博客只覆盖 Kubernetes 组件的基本要求与配置，不包含如何在操作系统发行版中启用 cgroup fs。迁移方面可以参考[迁移 cgroup v2](https://kubernetes.io/docs/concepts/architecture/cgroups/#migrating-cgroupv2)

---

## 总结

- **时间表比想象中紧**：v1.31 进维护模式 → v1.35 `failCgroupV1` 默认 `true`（kubelet 拒绝启动）→ v1.38 移除回退。仍在 v1.35 之前的集群，升级前必须先迁节点或显式保留覆盖。
- **kubeadm 用户有额外一层拦截**：v1.35 起 `SystemVerification` 对 cgroup v1 + 新 kubelet 直接报错，问题会在 `init` / `join` / `upgrade` 阶段暴露，不会拖到节点上线之后。
- **迁移的实际收益集中在三处**：Memory QoS 的分层保护（`memory.high` 限流 + `memory.min` / `memory.low` 保护）、容器感知的 OOM（`memory.oom.group` 整容器被杀）、PSI 的 CPU/内存/IO 竞争指标——三者都硬依赖 cgroup v2。
- **最容易踩的坑是 `active_file`**：这个问题不会因为迁到 v2 自动消失，I/O 密集容器仍要靠把 request 与 limit 设相等来规避误驱逐。
- **排查要从 API 往 cgroupfs 逐层比对**：CRI 的 protobuf 字段名在 v2 上仍是 v1 风格（`cpu_shares`、`memory_limit_in_bytes`），`cgroupsPath` 在 systemd driver 下也不是文件系统路径，这两点是最常见的误读来源。
- **一句话**：cgroup v2 对 Kubernetes 不是「换一个更现代的接口」，而是 Memory QoS、PSI、原地扩缩容这些新能力的准入前提；v1 退场的真正含义是这些能力从可选变成默认。
