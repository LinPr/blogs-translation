# Kubernetes 1.31：cgroup v1 支持转入维护模式

> 原文标题：Kubernetes 1.31: Moving cgroup v1 Support into Maintenance Mode
> 原文链接：https://kubernetes.io/blog/2024/08/14/kubernetes-1-31-moving-cgroup-v1-support-maintenance-mode/
> 发布日期：2024-08-14

---

## 核心要点

- Kubernetes v1.31 把 cgroup v1 支持移入**维护模式**：不再新增特性，只保留安全修复与尽力而为的 bug 修复——注意维护模式**不等于废弃**，v1 仍会收到关键修复。
- 维护模式的驱动力在生态侧：主流发行版与 systemd 都已转向 cgroup v2，新特性只在 v2 上开发。
- Kubernetes 在 Linux 节点上完全依赖 cgroup 隔离容器，每个容器一个 cgroup，用于资源限制、隔离与用量监控三件事。
- cgroup v2 相比 v1 的关键收益是统一层级（unified hierarchy）、更一致的接口、更好的资源控制、cgroup-aware OOM killer 与 rootless 支持。
- 对集群管理员的实际动作只有两步：确认操作系统与容器运行时支持 cgroup v2，然后验证工作负载在 v2 下行为正确。
- 这次变更不改变任何 API，也不移除 v1 代码路径，属于「方向声明 + 特性冻结」，迁移窗口仍然很长。

## 导读

cgroup v1 在 Kubernetes 里服役了将近十年，但它的多层级模型一直是资源记账不一致的根源。v1.31 的这则公告不是功能发布，而是一次方向声明：v1 进入维护模式，新特性只在 v2 上加。文章从 cgroup 是什么讲起，说到 Kubernetes 怎么用它隔离容器，最后落到管理员该做什么。读完之后你应当能判断自己的集群是否已经在 v2 上、以及还没迁移的话要验证哪几件事。

---

随着 Kubernetes 持续演进、适应容器编排不断变化的格局，社区已经决定在 v1.31 中把 cgroup v1 支持转入[维护模式](#维护模式意味着什么)。这一转变与整个行业向 cgroup v2 迁移的趋势一致，后者带来了更好的功能：包括可扩展性和更一致的接口。在深入讨论这对 Kubernetes 的影响之前，我们先退一步，理解 cgroup 到底是什么，以及它在 Linux 中的意义。

## 理解 cgroups

[控制组](https://man7.org/linux/man-pages/man7/cgroups.7.html)（control groups，即 cgroups）是 Linux 内核的一项特性，它允许在进程之间分配、设定优先级、拒绝和管理系统资源（例如 CPU、内存、磁盘 I/O 和网络带宽）。这一能力对于维持系统性能至关重要，可以确保没有哪个单独的进程能独占系统资源——在多租户环境中这一点尤其重要。

cgroup 有两个版本：[v1](https://docs.kernel.org/admin-guide/cgroup-v1/index.html) 和 [v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)。cgroup v1 为资源管理提供了足够的能力，但它存在一些局限，这些局限促成了 cgroup v2 的开发。cgroup v2 提供了更统一、更一致的接口，并在此基础上带来了更好的资源控制能力。

> 💡 **译注**：v1 的「局限」核心在于**层级分裂**：CPU、内存、IO 各自挂一棵独立的树，同一个进程要在多棵树里分别登记。这带来两个后果：一是跨资源的用量无法关联（想同时看某容器的内存和 IO 得去两个地方取数），二是各控制器之间的优先级和回收行为没有统一语义。v2 把这些收进一棵树，记账口径才真正统一。

## Kubernetes 中的 cgroups

对 Linux 节点而言，Kubernetes 高度依赖 cgroup 来管理和隔离 Pod 中容器消耗的资源。Kubernetes 中的每个容器都被放进它自己的 cgroup，这使 Kubernetes 能够施加资源限制、监控用量，并确保所有容器之间公平地分配资源。

下图展示了一个 Pod 在 cgroup v2 下的层级：Pod 一层、容器一层，最下面才是内核控制器。

{{< figure src="/images/posts/kubernetes/591-kubernetes-1-31-moving-cgroup-v1-support-maintenance-mode/01-cgroup-tree.svg"
    caption="kubelet 为每个 Pod 建一个父 cgroup，容器运行时再为每个容器切出子 cgroup；requests/limits 最终落到 cpu.weight、cpu.max、memory.max、io.max 等接口文件上。" >}}

### Kubernetes 如何使用 cgroups

**资源分配（Resource Allocation）**
:   确保容器不会超出分配给它的 CPU 与内存限制。

**隔离（Isolation）**
:   把容器彼此隔离开，避免资源争抢。

**监控（Monitoring）**
:   跟踪每个容器的资源用量，为观测与指标提供数据。

## 向 cgroup v2 迁移

Linux 社区一直把 cgroup v2 作为新特性和改进的落点。主流 Linux 发行版以及 [systemd](https://systemd.io/) 等项目都在[向 cgroup v2 迁移](https://github.com/systemd/systemd/issues/30852)。使用 cgroup v2 相比 cgroup v1 有多项好处，例如统一层级（Unified Hierarchy）、改进的接口（Improved Interface）、更好的资源控制（Better Resource Control）、[cgroup-aware OOM killer](https://github.com/kubernetes/kubernetes/pull/117793)、[rootless 支持](https://github.com/kubernetes/enhancements/blob/master/keps/sig-node/2033-kubelet-in-userns-aka-rootless/README.md#cgroup)等。

鉴于这些优势，Kubernetes 也在更全面地拥抱 cgroup v2。不过这次过渡需要小心处理，才能避免打断现有工作负载，并为用户提供平滑的迁移路径。

下图对比了两代 cgroup 的模型差异：

{{< figure src="/images/posts/kubernetes/591-kubernetes-1-31-moving-cgroup-v1-support-maintenance-mode/02-v1-vs-v2.svg"
    caption="v1 每个控制器一棵独立的树，进程要在多棵树里重复登记；v2 只有一棵统一层级树，进程写一次即对全部控制器生效。" >}}

## 把 cgroup v1 支持转入维护模式

### 维护模式意味着什么？

当 cgroup v1 在 Kubernetes 中被置入维护模式，意味着：

1. **特性冻结（Feature Freeze）**：cgroup v1 支持不会再加入任何新特性。
2. **安全修复（Security Fixes）**：关键安全修复仍会提供。
3. **尽力而为的 bug 修复（Best-Effort Bug Fixes）**：重大 bug 在可行的情况下会被修复，但有些问题可能一直悬而未决。

> 💡 **译注**：「维护模式」（maintenance mode）是 Kubernetes 里介于「正常维护」与「废弃」（deprecated）之间的一档状态，和 API 的 Deprecation Policy 不是一回事。它约束的是**代码维护意愿**，而不是接口可用性：v1 的代码路径还在、还能跑、还接收安全补丁，只是不再有功能投入。真正需要警惕的是，当上游生态（发行版、systemd、容器运行时）逐步移除对 v1 的支持时，你的集群会在「Kubernetes 还支持」与「操作系统不再提供」之间被夹住。

### 为什么要转入维护模式？

转入维护模式的驱动力，是跟上更广泛的生态、并鼓励采用 cgroup v2——后者提供更好的性能、安全性和易用性。通过把 cgroup v1 转入维护模式，Kubernetes 可以把精力集中在完善对 cgroup v2 的支持上，确保它满足现代工作负载的需求。需要强调的是，维护模式并不意味着废弃；cgroup v1 仍会按需获得关键安全修复和重大 bug 修复。

## 这对集群管理员意味着什么

目前仍依赖 cgroup v1 的用户，强烈建议开始规划向 cgroup v2 的过渡。这一过渡包括：

1. **升级系统**：确认底层操作系统和容器运行时支持 cgroup v2。
2. **测试工作负载**：验证工作负载与应用在 cgroup v2 下能正常运行。

## 延伸阅读

- [Linux cgroups](https://man7.org/linux/man-pages/man7/cgroups.7.html)
- [Kubernetes 中的 Cgroup v2](/docs/concepts/architecture/cgroups/)
- [Kubernetes 1.25：cgroup v2 晋级 GA](/blog/2022/08/31/cgroupv2-ga-1-25/)

---

## 总结

- **这是一次方向声明，不是功能变更**：v1.31 没有改任何 API，也没有删 v1 代码，只是把 v1 的特性开发关掉。收到这条公告后不需要立刻做任何操作。
- **动因在生态而不是 Kubernetes 自己**：systemd 与主流发行版都在往 v2 走，Kubernetes 如果继续在 v1 上投入新特性，收益会越来越低。维护模式是让投入与生态对齐。
- **别把维护模式和废弃混为一谈**：v1 仍会拿到安全修复和重大 bug 修复，迁移窗口很长；但「Kubernetes 还支持」不等于「你的发行版还提供」，真正的截止日期往往来自操作系统。
- **迁移的成本主要在工作负载验证**：换运行时、换节点镜像本身不复杂，麻烦的是那些直接读 `/sys/fs/cgroup` 下 v1 目录结构的监控 agent、Java 应用（对 cgroup 内存限制的识别方式不同）和自研脚本。
- **一句话**：cgroup v1 进入「只修不建」阶段，v2 是唯一的前进方向，现在该做的是盘点节点在哪个版本上，而不是急着改配置。
