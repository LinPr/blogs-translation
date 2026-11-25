# Kubernetes 1.25：Pod 的 PodHasNetwork 状况

> 原文标题：Kubernetes 1.25: PodHasNetwork Condition for Pods
> 原文链接：https://kubernetes.io/blog/2022/09/14/pod-has-network-condition/
> 发布日期：2022-09-14

---

## 核心要点

- Kubernetes 1.25 以 Alpha 形式引入 kubelet 管理的 Pod 状况 `PodHasNetwork`，由 `PodHasNetworkCondition` 特性门控开启。
- 该状况只回答一件事：Pod sandbox 是否已创建、网络是否已由容器运行时（通常配合 CNI）配置完成；置为 `"True"` 之后 kubelet 才开始拉镜像、启动容器。
- 它补的是 `Initialized` 的空档：无 init 容器的 Pod 在沙箱创建失败时仍可能显示 `Initialized=True`，集群级基础设施 SLI 没法用它。
- `hostNetwork: "True"` 的 Pod 只要沙箱创建成功即置 `"True"`，忽略沙箱网络配置状态；sandbox 初始化之后再动态改网络也不会反映到该状况。
- 该特性在 Kubernetes 1.28 更名为 `PodReadyToStartContainers`，特性门控相应改为 `PodReadyToStartContainersCondition`。

## 导读

Pod 卡在 `ContainerCreating` 时，你很难分清是镜像拉不下来、还是 CNI 没配好网络。`PodHasNetwork` 就是为了把这段"黑盒"切成两半：它标记的正是 sandbox 就绪、网络配置完成的那一刻。下文的主线是：它为什么不能复用 `Initialized`、在 `hostNetwork` 与动态网络配置下有什么例外、监控系统又能拿它算出什么样的 SLI。文末还给了两条 `kubectl describe` 的实际输出，便于对照。

---

Kubernetes 1.25 为 Pod 的 status 字段引入了 kubelet 管理的新 Pod 状况 `PodHasNetwork` 的 Alpha 支持。对于工作节点上的 Pod，kubelet 会用 `PodHasNetwork` 状况，从"容器运行时（通常与 CNI 插件协同）创建 Pod sandbox 并配置网络"这个视角，准确地呈现 Pod 的初始化状态。只有在 `PodHasNetwork` 状况被置为 `"True"` 之后，kubelet 才会开始拉取容器镜像并启动单个容器（包括 init 容器）。那些从集群基础设施视角（即与镜像大小、payload 等单容器特征无关）报告 Pod 初始化延迟的指标采集服务，可以利用 `PodHasNetwork` 状况来准确生成服务水平指标（SLI）。某些管理底层 Pod 的 operator 或 controller 也可以利用 `PodHasNetwork` 状况，在 Pod 反复启动失败时优化所执行的操作集合。

### Kubernetes 1.28 的更新

`PodHasNetwork` 状况已被更名为 `PodReadyToStartContainers`。伴随这一改动，特性门控 `PodHasNetworkCondition` 也被替换为 `PodReadyToStartContainersCondition`。要在 v1.28.0 及之后的版本中使用这个新特性，你需要把 `PodReadyToStartContainersCondition` 设为 true。

> 💡 **译注**：更名的原因藏在名字本身。`PodHasNetwork` 描述的是"发生了什么"——有没有网络；而 kubelet 真正想向外界承诺的是一个更宽的条件："这个 Pod 已经可以开始拉镜像、起容器了"。网络配置只是达成这个前提的必要条件之一，用结果命名会让使用者在 `hostNetwork` 这类例外上反复困惑。这也是 Kubernetes 里 condition 命名的常见取向：条件表达的是调用方能据此做出什么判断，而不是它内部检查了哪几项。

### 它与 Pod 现有的 Initialized 状况有何不同？

kubelet 会根据 Pod 中是否存在 init 容器，来设置 Pod status 字段中现有的 `Initialized` 状况。

如果 Pod 指定了 init 容器，那么在该 Pod 的所有 init 容器都成功之前，Pod status 中 `Initialized` 状况的状态不会被置为 `"True"`。然而，由用户配置的 init 容器可能出错（payload 崩溃、镜像无效等），并且不同工作负载配置的 init 容器数量也可能各不相同。因此，从集群范围来看，围绕 Pod 初始化的基础设施 SLI 不能依赖 Pod 的 `Initialized` 状况。

如果 Pod 没有指定 init 容器，Pod status 中 `Initialized` 状况的状态会在 Pod 生命周期的极早期就被置为 `"True"`。这发生在 kubelet 发起任何 Pod 运行时 sandbox 创建与网络配置步骤**之前**。结果是：没有 init 容器的 Pod 即使容器运行时无法成功初始化 Pod sandbox 环境，也会把 `Initialized` 状况报告为 `"True"`。

相对于上面两种情况，`PodHasNetwork` 状况能提供更准确的数据：它标出 Pod 运行时 sandbox 已被初始化且网络已配置完成，因而 kubelet 可以继续在 Pod 中启动用户配置的容器（包括 init 容器）的那个时间点。

{{< figure src="/images/posts/kubernetes/456-pod-has-network-condition/01-pod-startup.svg"
    caption="Pod 启动链路上 PodHasNetwork 的位置：它标记的是 sandbox 与网络就绪的分界点，此前 kubelet 不会发起镜像拉取。" >}}

{{< figure src="/images/posts/kubernetes/456-pod-has-network-condition/02-initialized-vs-podhasnetwork.svg"
    caption="两个状况的语义差异：Initialized 受用户配置的 init 容器影响，PodHasNetwork 只反映基础设施层面的 sandbox 与网络状态。" >}}

### 特殊情况

如果 Pod 把 `hostNetwork` 指定为 `"True"`，那么 `PodHasNetwork` 状况会依据 Pod sandbox 是否创建成功来置为 `"True"`，而忽略该 Pod sandbox 的网络配置状态。这是因为当 Pod 的 `hostNetwork` 为 `"True"` 时，CRI 实现通常会跳过 Pod sandbox 的任何网络配置。

节点上的 agent 可以通过 watch Pod 注解的变化，为 Pod 动态重新配置网络接口（例如注解 `k8s.v1.cni.cncf.io/networks` 里指定了额外的网络配置）。在 kubelet（与容器运行时协同）完成 Pod sandbox 初始化之后，对 Pod 网络配置的动态更新不会反映到 `PodHasNetwork` 状况上。

### 试用 Pod 的 PodHasNetwork 状况

要让 kubelet 在 Pod 的 status 字段中报告 `PodHasNetwork` 状况，请在 kubelet 上启用 `PodHasNetworkCondition` 特性门控。

对于一个运行时 sandbox 已成功创建、且网络已配置完成的 Pod，kubelet 会把 `PodHasNetwork` 状况的状态报告为 `"True"`：

```
$ kubectl describe pod nginx1
Name:             nginx1
Namespace:        default
...
Conditions:
  Type              Status
  PodHasNetwork     True
  Initialized       True
  Ready             True
  ContainersReady   True
  PodScheduled      True
```

对于一个运行时 sandbox 尚未创建（网络自然也未配置）的 Pod，kubelet 会把 `PodHasNetwork` 状况的状态报告为 `"False"`：

```
$ kubectl describe pod nginx2
Name:             nginx2
Namespace:        default
...
Conditions:
  Type              Status
  PodHasNetwork     False
  Initialized       True
  Ready             False
  ContainersReady   False
  PodScheduled      True
```

### 下一步

Kubernetes 团队计划根据反馈与采纳情况，把 `PodHasNetwork` 状况的报告能力在 1.26 或 1.27 推进到 Beta。

### 我该如何进一步了解？

请查阅 `PodHasNetwork` 状况的[文档](/docs/concepts/workloads/pods/pod-lifecycle/)，了解它的更多信息以及它与其他 Pod 状况之间的关系。

### 如何参与？

这个特性由 SIG Node 社区推动。欢迎加入我们，与社区建立联系，并就上述特性以及更多话题分享你的想法与反馈。我们期待听到你的声音！

### 致谢

我们想感谢以下各位对相关 KEP 与 PR 给出的富有洞察力且有益的评审：Derek Carr (@derekwaynecarr)、Mrunal Patel (@mrunalp)、Dawn Chen (@dchen1107)、Qiutong Song (@qiutongs)、Ruiwen Zhao (@ruiwen-zhao)、Tim Bannister (@sftim)、Danielle Lancashire (@endocrimes) 和 Agam Dua (@agamdua)。

---

## 总结

- **它是什么**：`PodHasNetwork`（1.28 起叫 `PodReadyToStartContainers`）由 kubelet 维护，只在 sandbox 创建且网络配置完成时置 `"True"`。
- **为什么需要**：`Initialized` 要么被 init 容器的数量与成败拖住，要么在无 init 容器时过早置 `"True"`，两者都不能用来算集群级 Pod 初始化 SLI。
- **边界之一**：`hostNetwork: "True"` 时只看 sandbox 是否创建成功，网络配置状态被忽略，因为 CRI 本来就跳过了这一步。
- **边界之二**：sandbox 初始化完成之后，通过 Multus 一类注解做的动态网络改动不会回写该状况——它描述的是初始化那一刻。
- **实践价值**：把它接进指标后，"Pod 起不来"可以按"镜像之前"与"镜像之后"分段统计；用完记得开特性门控。
