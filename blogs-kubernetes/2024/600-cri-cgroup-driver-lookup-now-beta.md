# Kubernetes 1.31：节点 cgroup 驱动的自动配置（beta）

> 原文标题：Kubernetes 1.31: Autoconfiguration For Node Cgroup Driver (beta)
> 原文链接：https://kubernetes.io/blog/2024/08/21/cri-cgroup-driver-lookup-now-beta/
> 发布日期：2024-08-21
> 原文作者：Peter Hunt (Red Hat)

---

## 核心要点

- `KubeletCgroupDriverFromCRI` 特性门控在 **v1.28.0** 引入、**v1.31.0** 升为 beta，让 kubelet 直接向 CRI 实现询问应该用哪个 cgroup 驱动。
- 在它之前，kubelet 与 CRI 实现（containerd / CRI-O）必须手工配成同一个驱动，否则 kubelet 直接退出——这是长期困扰集群管理员的老问题。
- 要启用它，除了开门控，CRI 实现也必须够新：**containerd v2.0.0+**、**CRI-O v1.28.0+**。
- 驱动不再由 kubelet 决定：管理员应在 CRI 实现侧配置想要的 `cgroup_driver`（如 `systemd` 或 `cgroupfs`），kubelet 跟着 CRI 的答复走。
- 长期计划是彻底移除 kubelet 的 `cgroupDriver` 配置字段；届时 CRI 实现不够新，kubelet 将无法启动。

## 导读

这是一篇只有两屏的短公告，但它终结了 Kubernetes 运维里最经典的一类启动失败：「kubelet 与容器运行时的 cgroup 驱动不一致」。过去两份配置要人工对齐，一旦换运行时、改发行版或者升级集群，就可能踩空。v1.31 把这件事翻转过来：kubelet 不再自己决定，而是通过 CRI 问运行时「你用的是哪个」。文章交代了来历、两个 CRI 实现的版本门槛，以及「以后 kubelet 的那个字段会被删掉」这个需要提前规划的方向。

---

从历史上看，配置正确的 cgroup 驱动一直是运行新 Kubernetes 集群的用户的心头之痛。在 Linux 系统上有两种不同的 cgroup 驱动：`cgroupfs` 和 `systemd`。过去，[kubelet](/docs/reference/command-line-tools-reference/kubelet/) 与 CRI 实现（如 CRI-O 或 containerd）必须被配置成使用同一个 cgroup 驱动，否则 kubelet 会直接退出并报错。这给不少集群管理员带来过麻烦。不过，隧道尽头已经有光了！

## 自动探测 cgroup 驱动

在 v1.28.0 中，SIG Node 社区引入了特性门控 `KubeletCgroupDriverFromCRI`，指示 kubelet 向 CRI 实现询问该用哪个 cgroup 驱动。之后又过了几个 Kubernetes 小版本，等两大 CRI 实现（containerd 与 CRI-O）的支持落地，而到 v1.31.0，这个特性已经进入 beta！

除了设置特性门控，集群管理员还需要确保自己的 CRI 实现足够新：

- containerd：v2.0.0 中加入支持
- CRI-O：v1.28.0 中加入支持

然后，他们应当确保自己的 CRI 实现配置的是自己想要的 cgroup 驱动。

下图对比这两种配置方式：

{{< figure src="/images/posts/kubernetes/600-cri-cgroup-driver-lookup-now-beta/01-manual-vs-lookup.svg"
    caption="从左到右的变化：过去 kubelet 与 CRI 两侧必须手工配成同一个 cgroup 驱动，不一致则 kubelet 退出；v1.31 起 kubelet 通过 CRI 查询驱动，以运行时的答复为准。" >}}

> 💡 **译注**：为什么「谁问谁」比「两边都配对」更可靠？因为 cgroup 驱动其实是**运行时的事实属性**——容器最终由 CRI 实现创建，`cgroupfs` 还是 `systemd` 决定了 cgroup 路径长什么样、谁来接管资源限制。kubelet 自己并不知道运行时实际选了哪个，只能靠约定。把答案改由运行时提供，就等于把「两份可能不一致的配置」收敛成「一个事实来源」，从根上消除了配置漂移。

## 未来工作

最终，kubelet 对 `cgroupDriver` 配置字段的支持会被移除；届时如果 CRI 实现不够新、不支持这一特性，kubelet 将无法启动。

---

## 总结

- **一句话**：cgroup 驱动从「kubelet 与运行时各自配置、必须一致」变成「kubelet 问运行时」，答案只有一个来源。
- **版本门槛**：特性门控 `KubeletCgroupDriverFromCRI`（v1.28 alpha → v1.31 beta），加上 containerd v2.0.0+ 或 CRI-O v1.28.0+。
- **配置重心转移**：驱动在 CRI 实现侧配置，kubelet 侧不再需要（也不应继续依赖）独立设置。
- **升级风险点**：一旦 kubelet 的 `cgroupDriver` 字段被移除，老版本 CRI 实现会让节点起不来，规划升级时应把运行时版本纳入清单。
- **适用范围**：仅 Linux 节点存在 `cgroupfs` / `systemd` 二选一的问题，Windows 节点无关。
