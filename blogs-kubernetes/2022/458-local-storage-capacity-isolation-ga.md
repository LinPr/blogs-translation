# Kubernetes 1.25：本地存储容量隔离转为 GA

> 原文标题：Kubernetes 1.25: Local Storage Capacity Isolation Reaches GA
> 原文链接：https://kubernetes.io/blog/2022/09/19/local-storage-capacity-isolation-ga/
> 发布日期：2022-09-19

---

## 核心要点

- 本地临时存储（local ephemeral storage）容量隔离在 Kubernetes 1.7 以 Alpha 引入、1.9 转 Beta，1.25 正式 GA。
- 核心能力是让 `ephemeral-storage` 像 CPU、内存一样拥有 requests 与 limits：调度期看 requests，运行期超 limits 即驱逐。
- Pod 级 limit 为各容器 limit 之和；计量范围包含各容器磁盘用量与 Pod 的 `emptyDir` 卷。
- 新增 `requests.ephemeral-storage` 与 `limits.ephemeral-storage` 两个 ResourceQuota 字段，可用 LimitRange 设默认值。
- 前提是所有临时数据共用一个文件系统：`/var/lib/kubelet` 与 `/var/log` 需位于根文件系统，否则 kubelet 可能无法正确计量。

## 导读

在容量隔离 GA 之前，本地存储是彻底的 best-effort 资源：Pod 不知道节点还剩多少，也无法申请保底容量，一个疯狂写日志的邻居就能把你挤掉。GA 之后的模型要直白得多——`ephemeral-storage` 的 requests 与 limits 分别在调度期和运行期起作用，`emptyDir` 还能再设一层 `sizeLimit`。它也给出了那条容易被忽略的部署前提：所有临时数据必须落在同一个文件系统上，否则计量会失真。文中示例中的 100Gi、85Gi、10Gi、12Gi 是一组连续的算术，值得对着配置读一遍。

---

本地临时存储容量隔离在 Kubernetes 1.7 中作为 Alpha 特性引入，并在 1.9 转为 Beta。随着 Kubernetes 1.25 的发布，我们很高兴地宣布这项特性正式可用（GA）。

Pod 使用本地临时存储来做暂存空间、缓存和日志。本地临时存储的生命周期不会超出单个 Pod 的生命周期。它通过容器的可写层、日志目录以及 `EmptyDir` 卷暴露给 Pod。在这项特性引入之前，由于缺少本地存储的计量与隔离，曾出现过若干问题，例如 Pod 不知道自己还有多少本地存储可用，也无法申请有保证的本地存储。本地存储是一种尽力而为（best-effort）资源，Pod 可能因为其他 Pod 占满本地存储而被驱逐。

[本地存储容量隔离特性](/docs/concepts/configuration/manage-resources-containers/#local-ephemeral-storage)允许用户像管理 CPU 和内存那样管理本地临时存储。它支持对 Pod 之间共享存储的容量隔离：如果某个 Pod 对共享存储的消耗超过了限制，可以通过驱逐该 Pod 来硬性限制其消耗。它还允许设置临时存储的 requests 用于资源预留。对共享的 `ephemeral-storage` 设置 limits 与 requests，和设置内存、CPU 消耗的 limits 与 requests 是类似的。

> 💡 **译注**：这里说的"驱逐"不是调度层面的拒绝，而是运行期的结果。CPU 与内存被超用时的代价是节流（throttling）或 OOM Kill，而磁盘写满的代价是整台节点上的 kubelet、容器运行时乃至日志采集一起出问题——影响面远超单个 Pod。所以本地存储的隔离只能靠"提前计量 + 超限驱逐"来实现：它宁可牺牲那个越界的 Pod，也不能让节点根盘被写满。GA 的含义正是这套计量已经足够可靠，可以当作硬约束来依赖，而不是仅作告警参考。

### 如何使用本地存储容量隔离

本地临时存储的典型配置是把各种临时本地数据（emptyDir 卷、可写层、容器镜像、日志）都放在同一个文件系统上。通常 `/var/lib/kubelet` 和 `/var/log` 都位于系统的根文件系统上。如果用户以不同方式配置本地存储，kubelet 可能无法正确测量磁盘用量，也就无法使用这项特性。

{{< figure src="/images/posts/kubernetes/458-local-storage-capacity-isolation-ga/01-accounting-layers.svg"
    caption="本地临时存储的计量层次：节点根盘减去预留量得到 allocatable，调度器按 requests 准入，kubelet 按 Pod 级 limit 与 emptyDir 的 sizeLimit 驱逐。" >}}

#### 为本地临时存储设置 requests 与 limits

你可以通过指定 `ephemeral-storage` 来管理本地临时存储。Pod 中的每个容器都可以指定下列两项中的任意一项或两项：

- `spec.containers[].resources.limits.ephemeral-storage`
- `spec.containers[].resources.requests.ephemeral-storage`

在下面的示例中，Pod 有两个容器。第一个容器请求 8GiB 本地临时存储，限制为 12GiB。第二个容器请求 2GiB 本地存储，但没有设置限制。因此，该 Pod 总共请求 10GiB（8GiB+2GiB）本地临时存储，并施加 12GiB 的本地临时存储限制。它还把 emptyDir 的 sizeLimit 设为 5GiB。在 Pod spec 中这样设置，会同时影响调度器做出调度决策的方式，以及 kubelet 驱逐 Pod 的方式。

```
apiVersion: v1
kind: Pod
metadata:
  name: frontend
spec:
  containers:
  - name: app
    image: images.my-company.example/app:v4
    resources:
      requests:
        ephemeral-storage: "8Gi"
      limits:
        ephemeral-storage: "12Gi"
    volumeMounts:
    - name: ephemeral
      mountPath: "/tmp"
  - name: log-aggregator
    image: images.my-company.example/log-aggregator:v6
    resources:
      requests:
        ephemeral-storage: "2Gi"
    volumeMounts:
    - name: ephemeral
      mountPath: "/tmp"
  volumes:
    - name: ephemeral
      emptyDir: {}
        sizeLimit: 5Gi
```

首先，调度器会确保已调度容器的资源 requests 之和小于节点容量。在这个例子中，只有当节点的可用临时存储（allocatable 资源）大于 10GiB 时，这个 Pod 才能被分配到该节点上。

其次，在容器层面，由于其中一个容器设置了资源限制，kubelet 的驱逐管理器会测量该容器的磁盘用量；如果第一个容器的存储用量超过它的限制（12GiB），就会驱逐该 Pod。在 Pod 层面，kubelet 会把该 Pod 中所有容器的限制相加，得出整体的 Pod 存储限制。在这个例子中，Pod 层面的总存储用量等于所有容器的磁盘用量之和再加上该 Pod 的 `emptyDir` 卷用量。如果这个总用量超过整体的 Pod 存储限制（12GiB），kubelet 同样会把该 Pod 标记为待驱逐。

最后，在这个例子中，emptyDir 卷把 sizeLimit 设为 5Gi。这意味着如果该 Pod 的 emptyDir 占用的本地存储超过 5GiB，该 Pod 就会被从节点上驱逐。

{{< figure src="/images/posts/kubernetes/458-local-storage-capacity-isolation-ga/02-schedule-vs-evict.svg"
    caption="两道闸门的分工：调度器只用 requests 之和与 allocatable 做准入判断，真正让 Pod 退场的是运行期 kubelet 的计量与驱逐。" >}}

#### 为本地临时存储设置资源配额与 LimitRange

这项特性新增了两个存储相关的资源配额。requests 与 limits 约束的是一个命名空间内所有容器 requests/limits 的总和。

- `requests.ephemeral-storage`
- `limits.ephemeral-storage`

```
apiVersion: v1
kind: ResourceQuota
metadata:
  name: storage-resources
spec:
  hard:
    requests.ephemeral-storage: "10Gi"
    limits.ephemeral-storage: "20Gi"
```

与 CPU 和内存类似，管理员可以用 LimitRange 为命名空间设置容器默认的本地存储 request/limit，以及最小/最大资源约束。

```
apiVersion: v1
kind: LimitRange
metadata:
  name: storage-limit-range
spec:
  limits:
  - default:
      ephemeral-storage: 10Gi
    defaultRequest:
      ephemeral-storage: 5Gi
    type: Container
```

此外，也可以为 kubelet 或系统预留 `ephemeral-storage`。例如 `--system-reserved=[cpu=100m][,][memory=100Mi][,][ephemeral-storage=10Gi][,][pid=1000] --kube-reserved=[cpu=100m][,][memory=100Mi][,][ephemeral-storage=5Gi][,][pid=1000]`。如果你的集群节点根盘容量为 100Gi，在设置 system-reserved 与 kube-reserved 的取值之后，可用的 allocatable 临时存储就会变成 85Gi。调度器会利用这一信息，依据每个节点的 request 与 allocatable 资源来分配 Pod。驱逐管理器同样会用 allocatable 资源来判断是否驱逐 Pod。更多细节参见[为系统守护进程预留计算资源](/docs/tasks/administer-cluster/reserve-compute-resources/)。

### 我该如何参与？

这个项目与所有 Kubernetes 项目一样，是来自不同背景的众多贡献者共同努力的结果。

我们向 [Kubernetes Storage SIG](https://github.com/kubernetes/community/tree/master/sig-storage) 与 CSI 社区中帮助评审该项目设计与实现的各位贡献者致以诚挚的感谢，包括但不限于：

- Benjamin Elder ([BenTheElder](https://github.com/BenTheElder))
- Michelle Au ([msau42](https://github.com/msau42))
- Tim Hockin ([thockin](https://github.com/thockin))
- Jordan Liggitt ([liggitt](https://github.com/liggitt))
- Xing Yang ([xing-yang](https://github.com/xing-yang))

---

## 总结

- **变化点**：`ephemeral-storage` 在 1.25 补齐了 CPU/内存早已具备的能力——requests 参与调度、limits 触发驱逐，而且正式 GA 可放心依赖。
- **两处阈值**：调度器只看 requests 之和是否超过节点 allocatable；真正的驱逐由 kubelet 依据 Pod 级 limit（各容器 limit 之和）与 `emptyDir.sizeLimit` 判断。
- **配额手段**：命名空间级用 ResourceQuota 的 `requests/limits.ephemeral-storage` 兜底，用 LimitRange 给未显式声明的容器补默认值。
- **预留算式**：根盘 100Gi 减去 system-reserved 10Gi 与 kube-reserved 5Gi，才是调度器眼里的 85Gi——把系统盘算成可分配容量是最常见的误配。
- **前提条件**：`emptyDir`、可写层、镜像、日志必须落在同一文件系统；拆盘却不告知 kubelet，计量会失真、隔离也就失效。
