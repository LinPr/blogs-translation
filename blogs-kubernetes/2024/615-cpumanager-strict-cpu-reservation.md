# Kubernetes v1.32：为 CPU Manager static policy 新增严格 CPU 保留选项

> 原文标题：Kubernetes v1.32 Adds A New CPU Manager Static Policy Option For Strict CPU Reservation
> 原文链接：https://kubernetes.io/blog/2024/12/16/cpumanager-strict-cpu-reservation/
> 发布日期：2024-12-16
> 原文作者：Jing Zhang (Nokia)

---

## 核心要点

- Kubernetes v1.32 为 CPU Manager static policy 新增 `strict-cpu-reservation` 策略选项，处于 **alpha** 且默认隐藏，必须显式打开 alpha 行为才可用。
- 在此之前的实现里，隔离只对「申请整数个 CPU」的 Guaranteed Pod 生效；kubelet 在准入时只比较 CPU **requests**，而 limits 可以高于 requests，于是 Burstable 与 BestEffort Pod 能占满 `reservedSystemCPUs`，把主机 OS 服务饿死。
- 启用需要同时打开 `CPUManagerPolicyAlphaOptions` 特性门控与 `strict-cpu-reservation` 选项，并删除 `/var/lib/kubelet/cpu_manager_state`、重启 kubelet。
- 效果可以直接从 state 文件读出：64 核机器上 `defaultCpuSet` 由 `0-63` 变为 `2-15,17-31,34-47,49-63`，六个保留核从共享池中彻底消失。
- 用 `cpu_manager_shared_pool_size_millicores` 与 `cpu_manager_exclusive_cpu_allocation_count` 两个指标盯影响；共享池长期为 0 意味着 BestEffort 负载会被饿死。
- 主要面向 Telco/NFV 场景，也是「控制面 + 工作负载 + 存储合一」部署形态的前置条件；特性由 SIG Node 推动。

## 导读

CPU Manager 的 static policy 允许你用 `reservedSystemCPUs` 把一批核「留给」系统守护进程和中断处理，听上去足够，但在 v1.32 之前这只是名义上的预留：kubelet 在准入时只算 requests，不看 limits，Burstable 和 BestEffort 的 Pod 依然能把保留核吃干。结果就是主机 OS 服务在真实部署里被饿死，基准测试的数字也跟着失真。v1.32 给出的 `strict-cpu-reservation` 选项把这条路堵上——保留核对任何工作负载都不可见。文章讲清了它补的是哪一步、怎么开、开完怎么观测，以及为什么 Telco/NFV 场景最先需要它。

---

在 Kubernetes v1.32 中，经过多年的社区讨论，我们很高兴为 [CPU Manager static policy](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/#static-policy-options) 引入 `strict-cpu-reservation` 选项。该特性目前处于 alpha 阶段，相关策略默认隐藏。只有在你于集群中显式启用 alpha 行为后，才能使用该策略。

## 理解该特性

CPU Manager 的 static policy 用于降低延迟或提升性能。`reservedSystemCPUs` 为操作系统系统守护进程和 Kubernetes 系统守护进程定义了一个明确的 CPU 集合。该选项是为 Telco/NFV 类用例设计的：在这类场景中，不受控的中断/定时器可能会影响工作负载性能。你可以用它为系统/Kubernetes 守护进程以及中断/定时器指定明确的 cpuset，这样系统上其余的 CPU 就可以被工作负载独占使用，受不受控中断/定时器的影响更小。关于该参数的更多细节可以查阅[显式保留的 CPU 列表](https://kubernetes.io/docs/tasks/administer-cluster/reserve-compute-resources/#explicitly-reserved-cpu-list)页面。

如果你想保护系统守护进程与中断处理，最直接的办法就是使用 `reservedSystemCPUs` 选项。

然而，在 Kubernetes v1.32 发布之前，这种隔离只对申请了整数个 CPU 的 Guaranteed Pod 生效。在 Pod 准入时，kubelet 只把 CPU **requests** 与可分配的 CPU 做比较。而在 Kubernetes 里 limits 可以高于 requests；旧实现因此允许 Burstable 和 BestEffort Pod 用光 `reservedSystemCPUs` 的容量，进而把主机 OS 服务的 CPU 饿死——而且我们知道，人们在真实部署中确实遇到了这种情况。既有行为还让（基础设施与工作负载两方面的）基准测试结果变得不准确。

当新的 `strict-cpu-reservation` 策略选项启用后，CPU Manager static policy 将不允许任何工作负载使用保留的系统 CPU 核。

下图对比了启用前后的差别：

![未启用时保留核仍留在共享池 defaultCpuSet 里，突发负载可以越界使用；启用后保留核被从共享池剔除，工作负载无论 requests 还是 limits 都碰不到它们。](/images/posts/kubernetes/615-cpumanager-strict-cpu-reservation/01-strict-vs-default.svg)

> 💡 **译注**：为什么「预留」会名不副实？因为 kubelet 的 CPU 分配是**准入时的一次性记账**，账本上只有 requests：Guaranteed Pod 按整数核从独占池分配，其余所有 Pod 都从共享池（`defaultCpuSet`）取 CPU，而共享池默认是把整台机器的 CPU 减去独占分配后的结果——保留核也在其中。运行时并没有一个「工作负载不许超过 requests」的执行点，cgroup 的 CPU 限额是按 limits 设的，所以 limits 高于 requests 的 Pod 只要真的跑起来，就能把保留核的时间片用在业务上。`strict-cpu-reservation` 做的事情很朴素：直接把保留核从共享池里删掉，让越界在分配阶段就不可能发生，而不是等到运行阶段再拦。

## 启用该特性

要启用该特性，你需要同时打开 `CPUManagerPolicyAlphaOptions` 特性门控和 `strict-cpu-reservation` 策略选项。此外，如果 `/var/lib/kubelet/cpu_manager_state` 文件存在，需要删除它并重启 kubelet。

使用如下的 kubelet 配置：

```
kind: KubeletConfiguration
apiVersion: kubelet.config.k8s.io/v1beta1
featureGates:
  ...
  CPUManagerPolicyOptions: true
  CPUManagerPolicyAlphaOptions: true
cpuManagerPolicy: static
cpuManagerPolicyOptions:
  strict-cpu-reservation: "true"
reservedSystemCPUs: "0,32,1,33,16,48"
...
```

当 `strict-cpu-reservation` 未设置或设为 false 时：

```
# cat /var/lib/kubelet/cpu_manager_state
{"policyName":"static","defaultCpuSet":"0-63","checksum":1058907510}
```

当 `strict-cpu-reservation` 设为 true 时：

```
# cat /var/lib/kubelet/cpu_manager_state
{"policyName":"static","defaultCpuSet":"2-15,17-31,34-47,49-63","checksum":4141502832}
```

## 监控该特性

你可以通过查看以下 CPU Manager 计数器来监控该特性的影响：

- `cpu_manager_shared_pool_size_millicores`：报告共享池大小，单位为毫核（例如 `13500m`）
- `cpu_manager_exclusive_cpu_allocation_count`：报告被独占分配的核数，按整核计数（例如 `16`）

如果 `cpu_manager_shared_pool_size_millicores` 长时间为 0，你的 BestEffort 工作负载可能会被饿死。

我们认为，任何承担运维职责的 Pod（例如日志转发器）都不应以 BestEffort 运行；不过你可以按需复查并调整保留的 CPU 核数量。

## 结论

严格 CPU 保留对 Telco/NFV 用例至关重要。它同时也是启用「一体化」部署形态的前置条件——在这种形态中，工作负载被放置在同时承担控制面、工作节点和存储角色的节点上。

我们希望你能开始使用该特性，并期待你的反馈。

## 延伸阅读

请查看[在节点上控制 CPU 管理策略](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/)任务页面，以进一步了解 CPU Manager，以及它与其他节点级资源管理器之间的关系。

## 参与其中

该特性由 [SIG Node](https://github.com/Kubernetes/community/blob/master/sig-node/README.md) 推动。如果你有兴趣帮助开发该特性、分享反馈，或参与 SIG Node 的其他在研项目，请参加 SIG Node 会议以了解更多细节。

---

## 总结

- **补的是哪一环**：`reservedSystemCPUs` 只保证了「账面上保留」，`strict-cpu-reservation` 才保证「分配上不可见」——差别在于是否把保留核从共享池 `defaultCpuSet` 中剔除。
- **谁受影响**：Guaranteed Pod 本来就走独占分配，受影响最大的是 limits 高于 requests 的 Burstable 和 BestEffort Pod；开启后它们只能在缩小后的共享池里运行。
- **启用顺序**：门控 `CPUManagerPolicyAlphaOptions` 与策略选项缺一不可，且必须清掉 `cpu_manager_state` 再重启 kubelet，否则旧状态会让新选项看起来「没生效」。
- **怎么验证生效**：直接看 `/var/lib/kubelet/cpu_manager_state` 里的 `defaultCpuSet`；如果保留核还在里面，说明选项没有真正落地。
- **容易踩的坑**：共享池被压小后，BestEffort 类的基础组件（日志转发、监控 agent）最容易先饿死；它们应当改为带 requests 的部署，而不是靠抢占共享池的余量。
- **一句话**：这不是新的分配算法，而是把「保留核」从共享池的可用集合里删掉，让预留第一次在运行时真的成立。