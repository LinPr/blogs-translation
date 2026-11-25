# Kubernetes v1.34：节点 Cgroup Driver 自动配置正式 GA

> 原文标题：Kubernetes v1.34: Autoconfiguration for Node Cgroup Driver Goes GA
> 原文链接：https://kubernetes.io/blog/2025/09/12/kubernetes-v1-34-cri-cgroup-driver-lookup-now-ga/
> 发布日期：2025-09-12

---

## 核心要点

- Kubernetes 1.34.0 起，特性门控 `KubeletCgroupDriverFromCRI` 转为 GA（General Availability）：kubelet 直接询问 CRI 实现该用哪个 cgroup driver，不再要求管理员手工把两侧配置对齐。
- 该门控在 v1.28.0 引入，等了多个版本，直到各 CRI 实现都发布了带此能力的稳定大版本、并被主流操作系统打包，才在 1.34 完成 GA。
- 驱动侧的最低版本要求：containerd v2.0.0 起支持，CRI-O v1.28.0 起支持；更旧的实现不会响应这次查询。
- SIG Node 已敲定 containerd v1.y 的支持终点：最后一个提供支持的 Kubernetes 版本是 v1.35 的最后一个发布版本，从 v1.36.0 起彻底移除。
- 新增指标 `kubelet_cri_losing_support`，当它的 `version` 标签出现 `1.36.0` 时，说明该节点的 containerd 已不足以支撑升级到 1.36。

## 导读

在 Linux 上，kubelet 和容器运行时如果用了不同的 cgroup driver，问题不会立刻报错，只会表现为资源统计对不上、驱逐行为怪异——这是长期困扰集群管理员的经典坑。Kubernetes 从 1.28 开始让 kubelet 主动向 CRI 实现询问该用哪个驱动，到 1.34 这条路径终于 GA。文章除了宣布 GA，还给出了 containerd v1.y 的退场时间表和配套的探测指标，升级 1.36 之前应当先把这两个数字记住。

---

在历史上，配置正确的 cgroup driver 一直是运行新 Kubernetes 集群的用户的一块心病。在 Linux 系统上有两种不同的 cgroup driver：`cgroupfs` 和 `systemd`。过去，[kubelet](/docs/reference/command-line-tools-reference/kubelet/) 和 CRI 实现（比如 CRI-O 或 containerd）必须被配置成使用同一个 cgroup driver，否则 kubelet 会出现异常行为，而且不会有任何明确的错误信息。这曾是许多集群管理员的头痛来源。如今，我们（几乎）走到了这块心病的终点。

## cgroup driver 的自动探测

在 v1.28.0 中，SIG Node 社区引入了特性门控 `KubeletCgroupDriverFromCRI`，它指示 kubelet 去询问 CRI 实现该使用哪个 cgroup driver。更多内容可以看[这里](/blog/2024/08/21/cri-cgroup-driver-lookup-now-beta/)。经过多个版本的等待——等每个 CRI 实现都发布了带此能力的大版本、并被打包进主流操作系统——这个特性已经随 Kubernetes 1.34.0 转为 GA。

下图对比了配置方式的根本变化：

{{< figure src="/images/posts/kubernetes/671-kubernetes-v1-34-cri-cgroup-driver-lookup-now-ga/01-compare.svg" caption="1.28 之前需要人工把 kubelet 与运行时的 cgroup driver 配成一致；1.34 起 kubelet 直接向 CRI 实现取值，配置的权威来源只剩运行时一侧。" >}}

除了设置特性门控，集群管理员还需要确保自己的 CRI 实现足够新：

- containerd：v2.0.0 起支持
- CRI-O：v1.28.0 起支持

> 💡 **译注**：为什么驱动不一致只是「静默异常」而不是报错？因为 kubelet 并不校验运行时用的是哪个 cgroup driver，它只是假设两侧一致，然后按自己的方式去创建和统计 Pod 的 cgroup。当 kubelet 以为在用 `systemd`、而运行时实际用 `cgroupfs` 时，Pod 依然能起来，但 kubelet 读到的 cgroup 路径与运行时真正管理的层级对不上，于是资源用量统计、OOM 判定、驱逐（eviction）全都会错位——错误离根因太远，所以排查极费时间。把「该用哪个驱动」的答案收敛到运行时一处，正是为了消除这种假设。

## 公告：Kubernetes 正在弃用 containerd v1.y 支持

CRI-O 发布的版本号与 Kubernetes 版本号对齐，因此不带这套行为的 CRI-O 版本早已不在支持范围内；而 containerd 有自己独立的发布周期。containerd 对该特性的支持只存在于 v2.0 及以后的版本，但 Kubernetes 1.34 仍然支持 containerd 1.7 以及其他 containerd LTS 版本。

Kubernetes SIG Node 社区已经正式商定了 containerd v1.y 的最终支持时间线。最后一个提供这项支持的 Kubernetes 版本，将是 v1.35 的最后一个已发布版本，而在 v1.36.0 中支持会被移除。为了帮助管理员应对这次未来的迁移，新增了一套探测机制。你可以监控 `kubelet_cri_losing_support` 指标，判断集群里是否有节点正在使用即将过时的 containerd 版本。当这个指标出现、且 `version` 标签为 `1.36.0` 时，就说明该节点的 containerd 运行时不足以满足即将到来的要求。因此，管理员需要在把 kubelet 升级到 v1.36.0 之前、或与之同时，把 containerd 升级到 v2.0 或更高版本。

{{< figure src="/images/posts/kubernetes/671-kubernetes-v1-34-cri-cgroup-driver-lookup-now-ga/02-timeline.svg" caption="从门控引入到 containerd 1.y 退场的时间线：1.28 起步，1.34 GA，1.35 是最后一个兼容版本，1.36 起强制 containerd ≥ 2.0。" >}}

## 总结

- **GA 的含义是「默认可用」，不是「多了一个开关」**：1.34 之后新集群不需要再关心 cgroup driver 的对齐，kubelet 会直接采用 CRI 实现返回的值。
- **能力在控制面，前提在运行时**：特性门控 GA 不等于任何环境都能用，containerd 必须 ≥ v2.0.0、CRI-O 必须 ≥ v1.28.0，否则这套自动探测根本不会发生。
- **升级 1.36 前必须先动 containerd**：`kubelet_cri_losing_support` 出现 `version="1.36.0"` 就是明确的「含 containerd 1.y 的节点需要先升级」信号，别等 kubelet 升完才发现运行时不再被支持。
- **`cgroupfs` 与 `systemd` 的差异依然存在**：这次 GA 改变的是「谁来回答用哪个驱动」，并没有让两种驱动变得可以混用；已经有大量节点的集群仍应统一到 `systemd`。
- **留意 `kubelet_cri_losing_support` 的监控落地**：这类版本淘汰类指标只在升级窗口前后短暂有意义，提前接到告警里比事后翻日志划算得多。
