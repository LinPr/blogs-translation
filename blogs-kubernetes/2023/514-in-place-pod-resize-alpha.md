# Kubernetes 1.27：Pod 资源的原地调整（Alpha）

> 原文标题：Kubernetes 1.27: In-place Resource Resize for Kubernetes Pods (alpha)
> 原文链接：https://kubernetes.io/blog/2023/05/12/in-place-pod-resize-alpha/
> 发布日期：2023-05-12
> 原文作者：Vinay Kulkarni（Kubescaler Labs）

---

## 核心要点

- Kubernetes v1.27 引入 Alpha 特性，允许直接修改 Pod 的 CPU/内存 request 与 limit 而**不重启容器**，只需 patch 运行中 Pod 的 spec。
- Pod spec 的 `resources` 字段从此不再等于「实际生效值」；要看真实值得读 status 里新增的 `resources` 与 `allocatedResources` 字段。
- 新增 resize 策略（`resizePolicy`），让用户按资源类型选择「原地调整」还是「重建容器」，因为内存这类资源通常无法原地缩容。
- Pod status 新增 `resize` 字段，取值为 `Proposed`、`InProgress`、`Deferred`、`Infeasible`，分别对应已受理、执行中、暂不可行但会重试、节点永远无法满足。
- 使用前提是开启特性门控 `InPlacePodVerticalScaling`；containerd 低于 v1.6.9 时 resize 会卡在 `InProgress`，且与静态 CPU 管理策略不兼容。
- 典型场景：云上开发环境按需扩缩、Java 应用启动阶段临时要更多 CPU 后再缩回正常值。

## 导读

「改 Pod 的 CPU/内存要重启」这件事在 Kubernetes 里存在了很多年，对有状态负载和长跑的训练/开发环境来说一直是硬伤。1.27 的 Alpha 特性把这件事变成了 patch 一次 spec：容器不重建，资源原地变更。代价是资源模型变复杂了——spec 里的 `resources` 从「事实」退化成「意图」，真实值要经 CRI 从运行时查回来写进 status；同时引入了 resize 策略和四种 resize 状态。这篇文章交代了新增字段、状态机语义、启用方式、两个典型用例，以及 Alpha 阶段已知的坑（containerd 版本、竞态、静态 CPU 管理策略）。想知道自己能不能用、用了会遇到什么，看这篇就够了。

---

如果你部署过指定了 CPU 和/或内存资源的 Kubernetes Pod，可能已经注意到：改动资源值意味着重启 Pod。对运行中的工作负载来说，这是一种破坏性操作……直到现在。

在 Kubernetes v1.27 中，我们新增了一个 Alpha 特性，允许用户在不重启容器的前提下，调整分配给 Pod 的 CPU/内存资源。为此，Pod 容器中的 `resources` 字段现在允许变更 `cpu` 与 `memory` 两类资源。只要 patch 运行中 Pod 的 spec，就能改掉它们。

这也意味着，Pod spec 里的 `resources` 字段不能再被当作该 Pod 实际资源量的指示器。监控工具之类的应用现在必须去看 Pod status 中的新字段。Kubernetes 通过一次 CRI（Container Runtime Interface）API 调用向运行时（例如负责运行容器的 containerd）查询实际施加在运行中容器上的 CPU 与内存 request/limit，运行时的响应会被反映到 Pod 的 status 中。

此外还新增了一套针对 resize 的 `restartPolicy`，让用户能控制资源调整时容器如何被处理。

## v1.27 带来了什么

除了在 Pod spec 中新增 resize 策略之外，Pod status 的 `containerStatuses` 里还新增了一个名为 `allocatedResources` 的字段。这个字段反映分配给 Pod 各容器的节点资源。

此外，容器 status 中新增了一个名为 `resources` 的字段。这个字段反映运行中容器上实际配置的资源 request 与 limit——由容器运行时上报。

最后，Pod status 中新增了一个名为 `resize` 的字段，用于显示最近一次 resize 请求的状态：

- `Proposed`：表示对 resize 请求的确认，说明该请求已通过校验并被记录。
- `InProgress`：表示节点已接受 resize 请求，正在把该请求应用到 Pod 的容器上。
- `Deferred`：表示请求的 resize 当前无法被满足，节点会持续重试。当其他 Pod 离开、释放出节点资源后，这次 resize 可能被批准。
- `Infeasible`：表示节点无法容纳所请求的 resize。当请求的 resize 超过了节点能为某个 Pod 分配的资源上限时，就会出现这种情况。

> 💡 **译注**：为什么必须区分 `Deferred` 和 `Infeasible`？因为两者对自动化系统意味着完全不同的动作。`Deferred` 是「现在不行、以后可能行」，正确的反应是等——节点腾出空间后请求会自动被满足，不需要人干预；`Infeasible` 是「永远不行」，继续等只是浪费，必须回退到重启重建（或改小请求）。如果把这两者合并成「失败」，运维脚本就会在永远无法满足的请求上无限重试，或者在仅需等待时误触发 Pod 重建——后者恰恰是这个特性想避免的破坏性操作。

## 何时使用这个特性

下面举几个该特性可能有用的例子：

- Pod 跑在节点上，但资源给得太多或太少。
- 集群中还有富余，但 Pod 因 CPU 或内存不足而调度不上去，原因是已运行的 Pod 被超配（overprovisioned）。
- 某些有状态 Pod 需要更多资源、以便被调度到更大的节点上，而驱逐它们的代价高昂或破坏性强——此时节点上的其他低优先级 Pod 可以被缩容或挪走。

## 如何使用这个特性

要在 v1.27 中使用这个特性，必须开启 `InPlacePodVerticalScaling` 特性门控。可以按下面的方式启动一个已开启该特性的本地集群：

```
root@vbuild:~/go/src/k8s.io/kubernetes# FEATURE_GATES=InPlacePodVerticalScaling=true ./hack/local-up-cluster.sh
go version go1.20.2 linux/arm64
+++ [0320 13:52:02] Building go targets for linux/arm64
    k8s.io/kubernetes/cmd/kubectl (static)
    k8s.io/kubernetes/cmd/kube-apiserver (static)
    k8s.io/kubernetes/cmd/kube-controller-manager (static)
    k8s.io/kubernetes/cmd/cloud-controller-manager (non-static)
    k8s.io/kubernetes/cmd/kubelet (non-static)
...
...
Logs:
  /tmp/etcd.log
  /tmp/kube-apiserver.log
  /tmp/kube-controller-manager.log

  /tmp/kube-proxy.log
  /tmp/kube-scheduler.log
  /tmp/kubelet.log

To start using your cluster, you can open up another terminal/tab and run:

  export KUBECONFIG=/var/run/kubernetes/admin.kubeconfig
  cluster/kubectl.sh

Alternatively, you can write to the default kubeconfig:

  export KUBERNETES_PROVIDER=local

  cluster/kubectl.sh config set-cluster local --server=https://localhost:6443 --certificate-authority=/var/run/kubernetes/server-ca.crt
  cluster/kubectl.sh config set-credentials myself --client-key=/var/run/kubernetes/client-admin.key --client-certificate=/var/run/kubernetes/client-admin.crt
  cluster/kubectl.sh config set-context local --cluster=local --user=myself
  cluster/kubectl.sh config use-context local
  cluster/kubectl.sh
```

本地集群起来之后，Kubernetes 用户就可以调度带资源的 Pod，并通过 kubectl 调整这些 Pod。下面的演示视频展示了如何使用这个特性（原文嵌入的是 YouTube 视频 `1m2FOuB6Bh0`）。

![原地调整的执行路径：kubectl patch 改的是 Pod spec（意图），kubelet 经 CRI 把新值下发给 containerd 落到 cgroup，实际生效值再经 CRI 查回写入 Pod status。](/images/posts/kubernetes/514-in-place-pod-resize-alpha/01-resize-path.svg)

## 用例示例

### 云端开发环境

在这个场景里，开发者或开发团队在本地写代码，但把构建与测试放在配置一致、能反映生产环境的 Kubernetes Pod 里做。开发者写代码时这些 Pod 只需要极少资源，而构建代码或跑一整套测试时需要明显更多的 CPU 与内存。该用例可以借助原地 resize 特性（再加上一点 eBPF 的辅助）快速调整 Pod 资源，避免内核 OOM killer 把它们进程杀掉。

这篇 [KubeCon North America 2022 会议演讲](https://www.youtube.com/watch?v=jjfa1cVJLwc)展示了该用例。

### Java 进程初始化阶段的 CPU 需求

某些 Java 应用在初始化阶段需要的 CPU 可能远多于正常运行时所需。如果这类应用按正常运行需求指定 CPU request 与 limit，就可能遭遇非常漫长的启动时间。这类 Pod 可以在创建时申请更高的 CPU 值，等应用初始化完成后再缩回正常运行时所需。

> 💡 **译注**：这两个用例的共同点是「资源需求是时间函数」，而旧的 Pod 模型假设资源需求在生命周期内是常量。也正因为如此，这个特性真正解锁的不是「省事」，而是「按阶段匹配资源」——代价是容量规划变难了：调度器仍按 `allocatedResources` 占位，如果大量 Pod 同时从 Deferred 变成可满足，节点上会出现一次集中的资源收紧，这类波动需要在设计自动化策略时提前考虑。

## 已知问题

该特性以 [Alpha 阶段](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#feature-stages)进入 v1.27。以下是用户可能遇到的一些已知问题：

- containerd 低于 v1.6.9 的版本缺少该特性完整端到端运行所需的 CRI 支持。此时对 Pod 的 resize 会看起来*卡*在 `InProgress` 状态，并且即使新资源可能已经在运行中的容器上生效，Pod status 里的 `resources` 字段也永远不会更新。
- Pod resize 可能与其他 Pod 更新发生竞态，导致 resize 的生效被延后。
- 把调整后的容器资源反映到 Pod status 中可能需要一段时间。
- 静态 CPU 管理策略（Static CPU management policy）与该特性不兼容。

## 致谢

这个特性是 Kubernetes 社区高度协作的成果。这里仅向众多贡献者中的一小部分致谢——他们投入了无数小时，让这件事成为现实。

- [@thockin](https://github.com/thockin)：细致入微的 API 设计与严丝合缝的代码评审。
- [@derekwaynecarr](https://github.com/derekwaynecarr)：简化设计，以及全面的 API 与节点侧评审。
- [@dchen1107](https://github.com/dchen1107)：带来来自 Borg 的丰富知识，帮我们避开陷阱。
- [@ruiwen-zhao](https://github.com/ruiwen-zhao)：补上 containerd 支持，使完整的 E2E 实现成为可能。
- [@wangchen615](https://github.com/wangchen615)：实现完备的 E2E 测试并推动调度器侧修复。
- [@bobbypage](https://github.com/bobbypage)：在准备 CI 与快速排查问题上给予宝贵帮助，并在休假期间替我顶上。
- [@Random-Liu](https://github.com/Random-Liu)：细致的 kubelet 评审，并发现了有问题的竞态条件。
- [@Huang-Wei](https://github.com/Huang-Wei)、[@ahg-g](https://github.com/ahg-g)、[@alculquicondor](https://github.com/alculquicondor)：帮助完成调度器侧改动。
- [@mikebrow](https://github.com/mikebrow)、[@marosset](https://github.com/marosset)：在极短通知下完成评审，帮助 CRI 改动进入 v1.25。
- [@endocrimes](https://github.com/endocrimes)、[@ehashman](https://github.com/ehashman)：帮助确保那些常被忽视的测试处于良好状态。
- [@mrunalp](https://github.com/mrunalp)：评审 cgroup v2 改动，确保 v1 与 v2 都被干净地处理。
- [@liggitt](https://github.com/liggitt)、[@gjkim42](https://github.com/gjkim42)：追踪并定位合并后被漏掉的重要问题。
- [@SergeyKanzhelev](https://github.com/SergeyKanzhelev)：在冲刺阶段支持并推动处理各类问题。
- [@pdgetrf](https://github.com/pdgetrf)：让最初的 prototype 成为现实。
- [@dashpole](https://github.com/dashpole)：帮我快速熟悉「Kubernetes 式的做事方法」。
- [@bsalamat](https://github.com/bsalamat)、[@kgolab](https://github.com/kgolab)：早期阶段非常周到的洞察与建议。
- [@sftim](https://github.com/sftim)、[@tengqm](https://github.com/tengqm)：确保文档易读易懂。
- [@dims](https://github.com/dims)：无处不在，并在关键时刻帮助推动合并。
- 各 Release 团队：确保项目保持健康运转。

还要感谢非常支持我的管理者 [Dr. Xiaoning Ding](https://www.linkedin.com/in/xiaoningding/) 与 [Dr. Ying Xiong](https://www.linkedin.com/in/ying-xiong-59a2482/)，感谢他们的耐心与鼓励。

## 参考资料

### 面向应用开发者

- [调整分配给容器的 CPU 与内存资源](https://kubernetes.io/docs/tasks/configure-pod-container/resize-container-resources/)
- [为容器与 Pod 分配内存资源](https://kubernetes.io/docs/tasks/configure-pod-container/assign-memory-resource/)
- [为容器与 Pod 分配 CPU 资源](https://kubernetes.io/docs/tasks/configure-pod-container/assign-cpu-resource/)

### 面向集群管理员

- [为命名空间配置默认的内存 request 与 limit](https://kubernetes.io/docs/tasks/administer-cluster/manage-resources/memory-default-namespace/)
- [为命名空间配置默认的 CPU request 与 limit](https://kubernetes.io/docs/tasks/administer-cluster/manage-resources/cpu-default-namespace/)

## 总结

- **能力边界**：只支持 `cpu` 与 `memory` 两类资源的原地变更；能否真正「原地」取决于资源类型与 resize 策略，内存这类资源通常只能靠重建容器来收缩。
- **语义转变**：Pod spec 的 `resources` 从「实际值」变成「期望值」，任何依赖它做容量统计或告警的工具都要改读 status 的 `allocatedResources` / `resources`，否则会在 resize 后报出错误的数字。
- **状态机是给自动化用的**：`Proposed` → `InProgress` 是正常路径，`Deferred` 该等、`Infeasible` 该退，把两者混为一谈是最容易踩的坑。
- **启用的三个前提**：开启 `InPlacePodVerticalScaling` 门控、containerd ≥ v1.6.9、不使用静态 CPU 管理策略，缺一个都会表现为「卡在 InProgress」或「status 不更新」。
- **Alpha 的取舍**：有竞态导致的生效延迟、status 回填滞后，且不支持回缩内存等场景。它适合实验性地按阶段匹配资源，但在 1.27 上谈论「生产可用」还为时过早。

