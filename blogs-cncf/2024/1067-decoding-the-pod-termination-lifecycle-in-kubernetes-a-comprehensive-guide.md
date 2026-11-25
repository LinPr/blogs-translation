# 拆解 Kubernetes 中的 Pod 终止生命周期：一份完整指南

> 原文标题：Decoding the pod termination lifecycle in Kubernetes: a comprehensive guide
> 原文链接：https://www.cncf.io/blog/2024/12/19/decoding-the-pod-termination-lifecycle-in-kubernetes-a-comprehensive-guide/
> 发布日期：2024-12-19

---

## 核心要点

- Pod 删除不是「关掉进程」，而是一条固定顺序的链路：标记 Terminating → 执行 preStop → 发 SIGTERM → 等宽限期 → 必要时 SIGKILL。
- `terminationGracePeriodSeconds` 默认 30 秒，它是 preStop 与 SIGTERM 的**共同预算**，不是各给 30 秒；preStop 超时会被 Kubernetes 打断。
- 非自愿终止绕开整条链路：节点资源压力导致的驱逐、OOM Killer、长期 Pending 都会让优雅退出失效。
- QoS 等级决定驱逐顺序：BestEffort 最先走，Burstable 次之，Guaranteed 最后；把关键 Pod 配成 Guaranteed 是最直接的防护。
- StatefulSet 缩容按「序号从大到小」逆序删除，且 Pod 删除时 PVC 不会被删，重建后能接回原数据和原身份。
- `kubectl delete pod --grace-period=0 --force` 只应作为最后手段：它能解掉卡住的 Terminating，但也可能丢数据。

## 导读

几乎所有人都用 `kubectl delete pod`，但很少有人说清那 30 秒里到底发生了什么——为什么有时候请求会打到正在退出的 Pod 上，为什么 preStop 写了 `sleep 60` 却只执行了 30 秒就被切掉。这篇文章按时间顺序拆开 Pod 终止的每个阶段，接着解释哪些场景根本走不到优雅退出（驱逐、OOM、Pending），最后给出排障时真正用得上的两条命令和它们各自的风险。读完你能判断：该调宽限期、该加 preStop、还是该改 QoS 等级。

---

## 引言

当 Kubernetes 中的一个 Pod 关闭时，背后发生了什么？在 Kubernetes 里，理解 Pod 终止的细节，对维持应用的稳定与高效至关重要。Pod 被终止时并不是简单地关掉，而是要走一条定义清晰的生命周期，以确保中断最小、数据不丢。这个过程被称为优雅终止（graceful termination），对于处理进行中的请求、在 Pod 最终被移除前完成必要的清理工作，都是必不可少的。

本指南逐个考察 Pod 终止过程中的每个生命周期阶段，详细说明优雅处理的机制、资源优化策略、持久化数据管理，以及常见终止问题的排障方法。读完本文，你将对如何在 Kubernetes 环境中有效管理 Pod 终止有完整的理解，从而保证运行顺畅高效。

## Pod 终止的生命周期阶段

在 Kubernetes 中，优雅终止意味着系统给 Pod 留出时间，让它在被移除之前把进行中的请求处理完并干净地退出。这有助于避免服务中断与数据丢失。Kubernetes 支持 Pod 的优雅终止，通过以下步骤实现：

当 Pod 被要求终止时，Kubernetes 会更新该对象的状态，把它标记为 “Terminating”。

Kubernetes 还会向 Pod 内每个容器的主进程发送 SIGTERM 信号。

SIGTERM 信号是一个指示：容器内的进程应当停止。这些进程有一段宽限期（默认 30 秒）来正常关闭。

如果进程在宽限期之后仍在运行，Kubernetes 会发送 SIGKILL 信号强制该进程终止。

要优雅终止 Pod，你可以在 spec 中加入 `terminationGracePeriodSeconds`，或者执行 `kubectl delete pods <pod> –grace-period=<seconds>`。

下面是优雅终止的时间序列图：

{{< figure src="/images/posts/cncf/1067-decoding-the-pod-termination-lifecycle-in-kubernetes-a-comprehensive-guide/01-termination-timeline.svg"
    caption="Pod 终止的时序：preStop 与 SIGTERM 共享同一个宽限期预算，预算耗尽后由 SIGKILL 强制收尾。" >}}

`preStop` 钩子在容器被终止之前执行。

当 Pod 的终止被请求时，Kubernetes 会先运行 preStop 钩子（如果定义了），再向容器发送 SIGTERM 信号，然后等待一段宽限期，最后才发送 SIGKILL 信号。

下面是一个在 Pod 配置中定义 preStop 钩子的示例：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-pod
spec:
  containers:
  - name: my-container
    image: my-image
    lifecycle:
      preStop:
        exec:
          command: ["/bin/sh", "-c", "echo Hello from the preStop hook"]
```

在这个例子里，preStop 钩子运行一条命令，向容器的标准输出打印一条消息。

preStop 钩子是放置以下代码的好地方：

- 等待连接关闭
- 清理资源
- 通知其他组件即将关闭

注意：请记住，Kubernetes 会先运行 preStop 钩子，然后等待宽限期（默认 30 秒），再强制终止容器。如果你的 preStop 钩子耗时超过宽限期，Kubernetes 会打断它。

> 💡 **译注**：这条「共享预算」的细节是实践中最容易踩的坑。很多团队在 preStop 里写 `sleep 45` 想让旧连接自然排空，却忘了默认宽限期只有 30 秒——结果是 preStop 被中途 SIGKILL，连接没排空、请求照旧失败。正确做法是同时把 `terminationGracePeriodSeconds` 调到大于 preStop 耗时的值，并且给进程自身的 SIGTERM 处理逻辑也留出余量。

## 影响 Pod 终止的因素

1. 资源约束如何影响 Pod 终止的决策。

- **资源约束导致的 Pod 驱逐**：Kubernetes 节点会监控那些表明系统资源不足的情况。当 CPU、内存、磁盘空间或文件系统 inode 等资源达到特定阈值时，节点会进入 ‘DiskPressure’ 或 ‘MemoryPressure’ 状态。此时，kubelet（运行在每个节点上的 Kubernetes agent）会尝试通过驱逐 Pod 来回收资源。服务质量等级较低的 Pod 会先被驱逐，例如 BestEffort 的 Pod，或超出其 request 的 Burstable Pod。
- **内存耗尽 / CrashloopBackoff 导致的 Pod 终止**：如果节点内存严重不足，Linux 内核的 Out of Memory（OOM）Killer 进程会介入，开始终止进程以释放内存。在 Kubernetes 语境下，这可能导致你的 Pod 被突然终止。这不是优雅终止，因此通常是要避免的情形。你可以通过为 Pod 设置合适的资源 requests 与 limits 来缓解这类场景。
- **Pod 不可调度导致的终止**：创建 Pod 时，如果没有任何节点有足够资源满足该 Pod 的资源 request，Pod 会停留在 Pending 状态。如果长时间无法被调度，就可能导致 Pod 终止。

2. 通过优化资源分配来缓解潜在问题的策略。

- **设置资源 requests 与 limits**：你可以为每个 Pod 指定资源 requests 与 limits。request 是 Kubernetes 为该 Pod 保证的资源量，limit 是该 Pod 可使用的资源上限。合理设置这两者，既能确保 Pod 拿到所需资源，也能防止它们占用过多资源、影响其他 Pod。

```yaml
resources:
  limits:
    cpu: "1"
    memory: 1000Mi
  requests:
    cpu: 200m
    memory: 500Mi
```

- **使用服务质量（QoS）等级**：Kubernetes 会根据资源 requests 与 limits 把 Pod 归入服务质量（QoS）等级（Guaranteed、Burstable 或 BestEffort）。QoS 等级更高的 Pod 被驱逐的可能性更低。你可以通过调整这些设置来优化资源分配，把你最关键的业务 Pod 归入 Guaranteed 等级。

Guaranteed：Pod 中所有容器都设置了 CPU 与内存的 requests 和 limits，且两者相等。

```yaml
resources:
  requests:
    memory: "64Mi"
    cpu: "250m"
  limits:
    memory: "64Mi"
    cpu: "250m"
```

Burstable：Pod 中至少有一个容器设置了 CPU 或内存的 request，或者 limits 大于 requests。

```yaml
resources:
  requests:
    memory: "64Mi"
    cpu: "250m"
  limits:
    memory: "128Mi"
    cpu: "500m"
```

BestEffort：Pod 中没有任何容器设置 CPU 或内存的 requests 或 limits。

```yaml
resources: {}
```

- **命名空间资源配额**：你可以用 ResourceQuota 限制某个命名空间内可使用的资源总量。这能防止单个团队或项目失控消耗资源。在命名空间内，你还可以用 LimitRange 为单个 Pod 的资源 requests 与 limits 设置默认值与约束。

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: compute-resources
spec:
  hard:
    pods: "10"
    requests.cpu: "1"
    requests.memory: 1Gi
    limits.cpu: "2"
    limits.memory: 2Gi
```

- **节点亲和性规则**：这类规则让你可以依据节点标签影响 Pod 的调度位置。例如，你可以用节点亲和性确保高内存需求的 Pod 被调度到高内存节点上。

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: with-node-affinity
spec:
  affinity:
    nodeAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
        nodeSelectorTerms:
        - matchExpressions:
          - key: disktype
            operator: In
            values:
            - ssd
  containers:
  - name: nginx-container
    image: nginx
```

- **污点与容忍**：污点让节点可以排斥一组 Pod，而容忍可以被加到 Pod 上，允许（但不要求）它们被调度到带有匹配污点的节点上。

```bash
kubectl taint nodes node1 key=value:NoSchedule
```

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-pod
spec:
  containers:
  - name: my-container
    image: my-image
  tolerations:
  - key: "key"
    operator: "Equal"
    value: "value"
    effect: "NoSchedule"
```

- **自动伸缩**：用 HPA 和 VPA 对 Deployment 做扩缩容与规格调整。

## 处理持久化数据与存储

在 Kubernetes 中，StatefulSet 确保每个 Pod 获得唯一且「粘性」的身份，这对数据库这类需要维持状态的应用程序很重要。在 Pod 终止方面，StatefulSet 的处理方式与 Deployment、ReplicaSet 等其他 Pod 控制器略有不同。

下面是 Kubernetes 在 StatefulSet 中处理 Pod 终止的步骤：

- **缩容 / 删除**：当 StatefulSet 被缩容或下令销毁时，Kubernetes 会按逆序终止 Pod，从序号最大的开始到最小的，从而保证状态得以维持。例如你有名为 web-0、web-1、web-2 的 Pod，执行缩容时会先删除 web-2，再删除 web-1，依此类推。

- **优雅终止**：与其他 Pod 一样，StatefulSet 的 Pod 也会经历优雅终止过程。Pod 被删除时，Kubernetes 会发送 SIGTERM 信号让 Pod 优雅关闭。这允许 Pod 在移除之前处理完所有进行中的请求、为关闭做好准备。如果进程没有在宽限期（默认 30 秒）内退出，就会发送 SIGKILL 信号强制关闭。你可以参考前面的说明。

- **preStop 钩子**：如果 StatefulSet 中的 Pod 规格里定义了 preStop 生命周期钩子，它会在 Pod 被终止之前执行。这在 Pod 被删除前提供了一个执行清理或收尾动作的机会。

- **Pod 身份**：使用 StatefulSet 时，Pod 的身份会在重新调度后保持不变。如果节点故障、Pod 需要重新调度，替代的 Pod 会拥有相同的网络身份（名称与主机名），如果使用了持久卷，还会挂载同一个 PersistentVolumeClaim（PVC）上的同一份数据。

- **Pod 存储**：如果 StatefulSet 中的 Pod 挂载了存储，Pod 被删除时该存储（PVC）不会被移除。这确保新创建的、身份相同的 Pod 能从旧 Pod 中断的地方继续。

> 💡 **译注**：为什么 StatefulSet 要逆序删除？因为有序缩容假定「序号越大越可能是后加入、依赖越少」的成员——比如 etcd 集群里序号大的成员通常持有更少的关键数据，先把它摘掉再逐个前移，能让剩余成员的分片与选举更平稳。反过来说，如果你跳过中间节点直接删小的，集群拓扑会出现空洞，之后再扩容时新成员无法正确对齐。

## 排查 Pod 终止问题

识别与 Pod 终止相关的常见问题：

- **Pod 卡在 Terminating 状态**：有时 Pod 会因为各种原因卡在 Terminating 状态，例如存储问题、finalizer 卡在删除流程中，或网络问题。
- **Pod 中断预算（PDB）**：如果你设置了 Pod Disruption Budget（限制可复制应用中因自愿中断而同时不可用的 Pod 数量），它可能会阻止 Pod 的自愿终止。

实用的排障技巧与解决方案：

- Pod 卡在 Terminating 状态：对于卡在 Terminating 状态的 Pod，你可以用 `kubectl delete pod <PODNAME> –grace-period=0 –force` 强制删除。不过这只应作为最后手段，因为它可能导致数据丢失。更好的做法是通过查看 Pod 描述（`kubectl describe pod <PODNAME>`）定位根因，检查是否有报错。
- Pod 中断预算：如果有 PDB 阻止了 Pod 终止，你可能需要重新审视 PDB 设置。必要时可以删除该 PDB，但要意识到这可能影响应用的可用性。永远要先考虑影响，并据此规划停机窗口。

## 结论

扎实理解 Kubernetes 中的 Pod 终止，能让应用在工作负载增长时依然平稳运行。掌握 Kubernetes 工具、合理配置资源、采用最佳实践，你就能构建出一个有韧性的环境。像 Facets 这样的方案可以强化这些工作，自动处理终止、管理资源，并轻松满足伸缩需求。

最终，对 Kubernetes Pod 终止做周到的设计，不仅能提升基础设施的稳定性与可伸缩性，还能让团队以最小的终端用户影响、更快地交付更高质量的服务。

---

## 总结

- **宽限期是总预算，不是每步各一份**：`terminationGracePeriodSeconds` 覆盖 preStop + SIGTERM 全过程，写 preStop 时必须把这笔账算进去，否则钩子会被腰斩。
- **preStop 的价值在「让流量先走」**：它比 SIGTERM 早一步执行，正好用来等待 kube-proxy / Ingress 侧的转发规则收敛，避免把请求打到即将退出的容器上。
- **非自愿终止没有优雅可言**：驱逐、OOM Killer、长期 Pending 都绕开 preStop 与 SIGTERM。想让关键业务躲开这些，唯一可靠的手段是 requests/limits + Guaranteed QoS。
- **StatefulSet 的终止语义不一样**：逆序删除保证剩余成员拓扑连续，PVC 保留保证身份可恢复——这两条是它能承载数据库的根本原因。
- **强制删除是最后的开关**：`--force --grace-period=0` 能解开卡住的 Terminating，代价是可能跳过清理与写入下刷，排障时应先看 `kubectl describe pod` 里的 finalizer 与事件。
