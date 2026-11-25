# OpenKruise v1.4 发布：新增 Job Sidecar Terminator 能力

> 原文标题：OpenKruise v1.4 release: new job sidecar terminator capability
> 原文链接：https://www.cncf.io/blog/2023/05/12/openkruise-v1-4-release-new-job-sidecar-terminator-capability/
> 发布日期：2023-05-12
> 原文作者：OpenKruise maintainers

---

## 核心要点

- OpenKruise 于 2023 年 3 月 31 日发布 v1.4，核心新特性是 Job Sidecar Terminator：主容器结束后由控制器终止 long-running sidecar，无需改动容器镜像。
- 该能力靠一个环境变量 `KRUISE_TERMINATE_SIDECAR_WHEN_JOB_EXIT` 标记 sidecar；真节点走 CRR（ContainerRecreateRequest），虚拟节点走「换 quick-exit 镜像」的原地升级路径。
- v1.4 默认开启 6 个原本需要显式配置的 FeatureGate，包括 ResourcesDeletionProtection、WorkloadSpread、PodUnavailableBudgetDeleteGate、InPlaceUpdateEnvFromMetadata、StatefulSetAutoDeletePVC、PodProbeMarkerGate。
- Kruise-Manager 的选主方式从 configmaps 迁移到 configmapsleases，为将来迁移到 leases 做准备，且支持平滑升级。
- CloneSet 新增 `disablePVCReuse` 字段解决节点故障后复用 PVC 导致新 Pod 起不来的问题，新增 PreNormal 生命周期钩子用于「Pod 可用但不接流量」的部署后检查，并引入 CloneSetEventHandlerOptimization 减少无效 reconcile。
- ContainerRestart 增加 `forceRecreate` 强制重启，ImagePullJob 支持把 metadata 透传给 CRI，便于镜像仓库按业务维度降级非关键拉取。

## 导读

一份版本发布说明，回答的是「v1.4 里哪些能力会影响我现有的集群、哪些新能力值得立刻用」。前半篇讲升级注意事项（默认开启的 FeatureGate、选主方式迁移），中段是本次的主角 Job Sidecar Terminator——它解决的是 Kubernetes Job 与 long-running sidecar 共存的经典难题：主容器干完活了，sidecar 却不肯退出，Pod 永远到不了 Completed。文章给出了真节点与虚拟节点两条实现路径，以及必须满足的前提条件（SIGTERM、退出码 0、RestartPolicy 为 Never/OnFailure）。后半篇是 Advanced Workload 与 Enhanced Operations 两组改进，涉及 CloneSet 的性能与 PVC 复用、PreNormal 生命周期，以及 CRR 与 ImagePullJob 的增强。

---

OpenKruise（<https://github.com/openkruise/kruise>）是一个开源的云原生应用自动化管理套件，也是云原生计算基金会（CNCF）当前托管中的孵化项目。它是基于 Kubernetes 的标准扩展组件，被互联网规模的公司广泛应用于生产环境。它紧跟上游客服社区的标准，并针对互联网规模场景适配技术改进与最佳实践。

OpenKruise 已于 2023 年 3 月 31 日发布最新版本 v1.4（[ChangeLog](https://github.com/openkruise/kruise/blob/master/CHANGELOG.md)），新增了 Job Sidecar Terminator 特性。本文对新版本做一次完整介绍。

## 1. 升级注意事项

- 为了便于使用 Kruise 的增强能力，一些已经稳定的能力被默认开启，包括 **ResourcesDeletionProtection、WorkloadSpread、PodUnavailableBudgetDeleteGate、InPlaceUpdateEnvFromMetadata、StatefulSetAutoDeletePVC 和 PodProbeMarkerGate**。这些能力大多需要专门配置才会生效，因此默认开启通常不会对既有集群产生影响。如果你不想使用其中某些特性，可以在升级过程中把它们关掉。
- Kruise-Manager 的选主（leader election）方式已从 configmaps 迁移到 configmapsleases，为将来迁移到 leases 方式做准备。此外，这是官方提供的平滑升级方式，不会影响既有集群。

## 2. 新增 Job Sidecar Terminator 能力

在 Kubernetes 中，对于 Job 这类工作负载，通常希望主容器完成任务并终止后，Pod 能进入 completed 状态。然而当这些 Pod 带有 long-running sidecar 容器时，sidecar 在主容器退出后无法自行终止，导致 Pod 一直停留在未完成状态。社区对这个问题的常见解法，通常是同时改动主容器与 sidecar 容器，通过共享 Volume 来实现「主容器完成后 sidecar 退出」的效果。

社区方案虽然能解决问题，但需要修改容器；对于常用的第三方 sidecar 容器尤其如此，改动与维护成本都很高。

为此，我们在 Kruise 中新增了一个名为 SidecarTerminator 的控制器。该控制器专门用于监听这类场景下主容器的完成状态，并在合适的时机终止 Pod 中的 sidecar 容器，而**不需要对主容器和 sidecar 容器做侵入式修改**。

{{< figure src="/images/posts/cncf/401-openkruise-v1-4-release-new-job-sidecar-terminator-capability/01-two-paths.svg"
    caption="两条终止路径：节点上能跑 Kruise Daemon 时用 ContainerRecreateRequest 重建容器；虚拟节点上跑不了 Daemon，只能把镜像换成「启动即退出」的 quick-exit 镜像。" >}}

下图对比社区方案与 SidecarTerminator 的差别——核心问题其实是「谁负责让 sidecar 退出」：

{{< figure src="/images/posts/cncf/401-openkruise-v1-4-release-new-job-sidecar-terminator-capability/02-compare.svg"
    caption="社区做法把退出责任推给容器自身，因此必须改容器；SidecarTerminator 把责任交给外部控制器，容器只需一个环境变量。" >}}

### 运行在真实节点上的 Pod

对于运行在普通节点上的 Pod，使用这个特性非常简单，因为 Kruise daemon 可以安装在这些节点上。用户只需在 Pod 中添加一个特殊的环境变量来标识目标 sidecar 容器，控制器就会利用 Kruise Daemon 提供的 [ContainerRecreateRequest](https://openkruise.io/docs/user-manuals/containerrecreaterequest)（CRR）能力，在合适的时机终止这些 sidecar 容器。

```
kind: Job
spec:
  template:
    spec:
      containers:
        - name: sidecar
          env:
            - name: KRUISE_TERMINATE_SIDECAR_WHEN_JOB_EXIT
              value: "true"
        - name: main
...
```

### 运行在虚拟节点上的 Pod

对于提供 Serverless 容器的某些平台，例如 ECI 或 Fargate，其 Pod 只能运行在 Virtual-Kubelet 这类虚拟节点上。而 Kruise Daemon 无法在这些虚拟节点上部署和工作，因此无法使用 CRR 能力来终止容器。

好在我们还可以利用 Kubernetes 原生的 Pod 原地升级机制达到同样目的：只需构造一个特殊镜像，它唯一的作用就是一启动就让容器快速退出。这样在需要退出 sidecar 时，把原来的 sidecar 镜像替换成这个快速退出镜像，即可达到让 sidecar 退出的目的。

#### 第一步：准备快速退出镜像

- 该镜像只需要非常简单的逻辑：这个镜像的容器启动时，直接以退出码 0 退出。
- 该镜像需要兼容原 sidecar 镜像的 command 与 args，以免容器启动时报错。

#### 第二步：在 sidecar 的环境变量中配置该特殊镜像

```
kind: Job
spec:
  template:
    spec:
      containers:
        - name: sidecar
          env:
            - name: KRUISE_TERMINATE_SIDECAR_WHEN_JOB_EXIT_WITH_IMAGE
              value: "example/quick-exit:v1.0.0"
        - name: main
...
```

把 "example/quick-exit:v1.0.0" 替换为你在第一步中准备好的快速退出镜像。

### 注意事项

- sidecar 容器必须能够响应 **SIGTERM** 信号，并且在收到该信号时，**entrypoint** 进程需要退出（也就是 sidecar 容器需要退出），且退出码应为 **0**。
- 该特性适用于任何由 Job 类型工作负载管理的 Pod，只要它们的 **RestartPolicy** 是 **Never/OnFailure**。
- 带有环境变量 **KRUISE_TERMINATE_SIDECAR_WHEN_JOB_EXIT** 的容器会被当作 sidecar 容器，其他容器则被当作主容器。只有当所有主容器都完成后，sidecar 容器才会被终止：

- 在 **Never** 重启策略下，主容器一旦退出，就会被认为「已完成」。
- 在 **OnFailure** 重启策略下，主容器的退出码必须为 **0** 才算「已完成」。

{{< figure src="/images/posts/cncf/401-openkruise-v1-4-release-new-job-sidecar-terminator-capability/03-lifecycle.svg"
    caption="启用后的 Pod 生命周期：主容器按 RestartPolicy 判定完成，控制器随后用 CRR 或换镜像的方式终止 sidecar，Pod 才进入 Completed。" >}}

> 💡 **译注**：Kubernetes 早期没有原生 sidecar 概念，sidecar 就是一个普通容器，它跑着自己的长驻进程，不会因为「主容器干完活」而主动退出——Job 控制器只关心主容器的退出码，于是 Pod 卡在 Running。社区从共享 Volume 到 kubectl 侧注入标记，都是在绕这个语义缺口；Kubernetes 后来引入的 native sidecar（restartPolicy: Always 的 init container）才算正面解决。OpenKruise 这个特性走的是另一条路：不改 Kubernetes 语义，而是在控制面加一个「收尾者」，所以它对已经存在的第三方 sidecar 镜像也生效。

## 3. Advanced Workload 改进

### CloneSet 性能优化：新增 FeatureGate CloneSetEventHandlerOptimization

目前，无论是 Pod 的状态变化还是 metadata 变化，Pod Update 事件都会触发 CloneSet 的 reconcile 逻辑。CloneSet Reconcile 默认配置了三个 worker，对较小的集群场景来说没有问题。

然而对于规模较大或繁忙的集群，这些不必要的 reconcile 会阻塞真正需要的 CloneSet reconcile，延迟 CloneSet 的滚动更新等变更。为解决这个问题，可以开启 feature-gate `CloneSetEventHandlerOptimization`，减少一些不必要的 reconcile 入队。

### CloneSet 新增 disablePVCReuse 字段

如果 Pod 被其他控制器或用户直接删除或驱逐，与该 Pod 关联的 PVC 仍会保留。当 CloneSet 控制器创建新 Pod 时，会复用已有的 PVC。

然而，如果 Pod 所在节点发生故障，复用已有的 PVC 可能导致新 Pod 无法启动。详情请参考 [issue 1099](https://github.com/openkruise/kruise/issues/1099)。为解决这个问题，可以设置 `disablePVCReuse=true` 字段。Pod 被驱逐或删除后，与其关联的 PVC 将被自动删除，不再被复用。

```
apiVersion: apps.kruise.io/v1alpha1  
kind: CloneSet  
spec:  
  ...  
  replicas: 4  
  scaleStrategy:  
    disablePVCReuse: true
```

### CloneSet 新增 PreNormal 生命周期

CloneSet 目前支持两个生命周期钩子，PreparingUpdate 和 PreparingDelete，用于应用的优雅终止。详情请参考[社区文档](https://openkruise.io/docs/user-manuals/cloneset#lifecycle-hook)。为了支持应用的优雅部署，新增了一个名为 PreNormal 的状态，如下所示：

```
apiVersion: apps.kruise.io/v1alpha1  
kind: CloneSet  
spec:  
  # define with finalizer  
  lifecycle:  
    preNormal:  
      finalizersHandler:  
      - example.io/unready-blocker  
        
  # or define with label  
  lifecycle:  
    preNormal:  
      labelsHandler:  
        example.io/block-unready: "true" 
```

当 CloneSet 创建 Pod 时（包括正常的扩缩容与升级）：

- 只有当 Pod 满足 PreNormal 钩子的定义时，才会被认为「Available」并进入「Normal」状态。

这对于创建 Pod 后的一些后置检查很有用，例如检查 Pod 是否已挂载到 SLB 后端，从而避免滚动升级中旧实例销毁后、新实例挂载失败带来的流量损失。

> 💡 **译注**：这里的关键是「可用」与「就绪」之间的空隙。Kubernetes 原生的 readinessProbe 只能表达「容器内部是否准备好接流量」，无法表达「外部负载均衡器是否已经把这个实例注册进去」。PreNormal 把这个外部确认变成 Pod 进入 Normal 的前置条件，滚动升级时才不会出现旧实例已销毁、新实例还没被 SLB 接管的空窗。

## 4. Enhanced Operations 改进

### ContainerRestart 新增 forceRecreate 字段

在创建 [CRR](https://openkruise.io/docs/user-manuals/containerrecreaterequest) 资源时，如果容器正处于启动过程中，CRR 不会再重启该容器。如果你希望强制重启容器，可以开启以下字段：

```
apiVersion: apps.kruise.io/v1alpha1  
kind: ContainerRecreateRequest  
spec:  
  ...  
  strategy:  
    forceRecreate: true
```

### ImagePullJob 支持把 metadata 附加到 CRI 接口

当 Kubelet 创建 Pod 时，Kubelet 会通过 CRI 接口向容器运行时附加 metadata。镜像仓库可以利用这些 metadata 信息识别启动容器所关联的业务。一些业务价值较低的容器操作可以被降级，从而保护过载的仓库。

OpenKruise 的 ImagePullJob 也支持类似能力，如下所示：

```
apiVersion: apps.kruise.io/v1alpha1  
kind: ImagePullJob  
spec:  
  ...  
  image: nginx:1.9.1  
  sandboxConfig:  
    annotations:  
      io.kubernetes.image.metrics.tags: "cluster=cn-shanghai"  
    labels:  
      io.kubernetes.image.app: "foo"
```

## 参与社区

欢迎通过 GitHub/Slack/DingTalk/WeChat 加入 OpenKruise 社区。有想向社区广播的内容？可以在[双周社区会议（中文）](https://shimo.im/docs/gXqmeQOYBehZ4vqo)上分享，或通过以下渠道：

- 在 [Slack](https://kubernetes.slack.com/channels/openkruise) 上加入社区（英文）。
- 在 DingTalk 上加入社区：搜索 GroupID 23330762（中文）。
- 在微信上加入社区（新）：搜索用户 openkruise，让机器人邀请你入群（中文）。

---

## 总结

- **升级前先确认默认开启的 FeatureGate**：v1.4 把 6 个稳定能力的 Gate 默认打开，多数需要额外配置才生效，但 `ResourcesDeletionProtection` 这类会影响删除行为的特性值得在预发环境先验证一遍。
- **Job Sidecar Terminator 的适用边界很明确**：Pod 必须由 Job 类工作负载管理、RestartPolicy 为 Never/OnFailure、sidecar 要能响应 SIGTERM 且以 0 退出；缺任何一条都不成立。
- **两条实现路径的分界线是 Kruise Daemon 能否部署**：真节点用 CRR 重建容器，虚拟节点（ECI/Fargate/Virtual-Kubelet）用「换 quick-exit 镜像」的原地升级，代价是要额外维护一个只负责退出的镜像。
- **CloneSet 的三个改动针对的是真实生产事故**：`CloneSetEventHandlerOptimization` 解决大集群 reconcile 排队，`disablePVCReuse` 解决节点故障后 PVC 复用导致新 Pod 起不来（issue 1099），PreNormal 解决滚动升级时的流量空窗。
- **运维侧增强偏「补刀」性质**：`forceRecreate` 解决容器启动中 CRR 不生效的场景，ImagePullJob 的 metadata 透传让仓库能按业务标签做降级保护。

一句话概括：v1.4 的主线是把「Job + sidecar」这个长期靠打补丁的场景，变成由控制器统一收尾的标准能力。
