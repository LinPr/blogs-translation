# Kubernetes v1.33：就地调整 Pod 资源（In-Place Pod Resize）晋升 Beta

> 原文标题：Kubernetes v1.33: In-Place Pod Resize Graduated to Beta
> 原文链接：https://kubernetes.io/blog/2025/05/16/kubernetes-v1-33-in-place-pod-resize-beta/
> 发布日期：2025-05-16
> 原文作者：Tim Allclair（Google）

---

## 核心要点

- 就地调整 Pod 资源（In-Place Pod Resize，即 In-Place Pod Vertical Scaling）在 v1.27 以 Alpha 引入，v1.33 晋升 Beta 并**默认开启**（特性门控 `InPlacePodVerticalScaling`）。
- 语义变化：`spec.containers[*].resources` 变成**期望值**且对 CPU/内存可变，`status.containerStatuses[*].resources` 才是容器上**实际生效**的值。
- 修改资源必须走新的 `resize` 子资源（`kubectl patch pod <name> --subresource resize`），需要 kubectl v1.32 及以上。
- 原来的 `status.resize` 字段被废弃，改由 `PodResizePending`（`Deferred`/`Infeasible`）与 `PodResizeInProgress` 两个 condition 表达进度。
- Beta 版本支持就地调整 **sidecar** 容器，新增 `allocated_pods_state` / `actuated_pods_state` 两个 checkpoint 文件，并在 CRI 中加了 `UpdatePodSandboxResources` 调用。
- 当前仍不能降低内存 limit；VPA 的 `InPlaceOrRecreate` 更新模式正在开发中。

## 导读

容器资源改一下就得重启 Pod，这对无状态服务尚可接受，对长跑批任务、有状态服务却是实打实的痛点。In-Place Pod Resize 解决的正是这件事：在 Pod 运行中直接改 CPU/内存的 request 与 limit，多数情况下不重启容器。这篇文章讲清了三件事——为什么要区分「期望资源」和「实际资源」、Alpha 到 Beta 之间 Kubelet 侧做了哪些重写、以及接下来 VPA 集成会带来什么。读完你能判断自己的场景适不适合开这个特性，也知道第一次改资源时该用哪条命令。

---

我代表 Kubernetes 项目高兴地宣布：**就地 Pod 调整**（in-place Pod resize，也叫 In-Place Pod Vertical Scaling）在 Kubernetes v1.27 首次以 Alpha 形态引入，如今已晋升为 **Beta**，并将在 Kubernetes v1.33 版本中**默认启用**！这是让 Kubernetes 工作负载的资源管理更灵活、更少中断的一个重要里程碑。

## 什么是就地 Pod 调整？

传统上，要改变分配给某个容器的 CPU 或内存资源，必须重启 Pod。对很多无状态应用来说这还可以接受，但对有状态服务、批处理任务，以及任何对重启敏感的工作负载来说，这就可能造成实质性影响。

就地 Pod 调整允许你在一个**运行中**的 Pod 里修改分配给各容器的 CPU 与内存 request 和 limit，而且通常不需要重启容器。

核心思路如下：

- Pod 规范中的 `spec.containers[*].resources` 字段现在表示**期望**资源，并且对 CPU 和内存是可变的。
- `status.containerStatuses[*].resources` 字段反映运行中容器当前**实际**配置的资源。
- 你可以通过新的 `resize` 子资源更新 Pod spec 里的期望资源，从而触发一次 resize。

在 v1.33 集群上，你可以用 kubectl 编辑 Pod 直接试用（需要 `kubectl` v1.32+）：

```
kubectl edit pod <pod-name> --subresource resize
```

详细的使用说明和示例，请参考 Kubernetes 官方文档：
[调整分配给容器的 CPU 和内存资源](https://kubernetes.io/docs/tasks/configure-pod-container/resize-container-resources/)。

下图是一次 resize 的完整路径，注意「期望」与「实际」两个字段分别在链路的哪一端：

![resize 子资源只负责改 spec 里的期望值，真正落到容器 cgroup 上是 kubelet 的职责；status 里的实际值由 kubelet 回写，二者短暂不一致是正常状态。](/images/posts/kubernetes/647-kubernetes-v1-33-in-place-pod-resize-beta/01-resize-path.svg)

## 为什么就地 Pod 调整很重要？

Kubernetes 依然擅长横向扩缩容（增减副本数），而就地 Pod 调整为纵向扩缩容解锁了几个关键收益：

- **减少中断：** 有状态应用、长时间运行的批处理任务和对中断敏感的工作负载，可以在不承受 Pod 重启带来的停机或状态丢失的前提下调整资源。
- **提升资源利用率：** 无中断地把超额配置的 Pod 缩容，把资源还给集群；反过来，也可以在高负载时给 Pod 更多资源而不必重启。
- **更快的扩缩容响应：** 能更快应对瞬时的资源需求。比如 Java 应用在启动阶段往往比稳态运行时需要更多 CPU——那就先用较高的 CPU 启动，之后再调低。

> 💡 **译注**：为什么非要把 `spec` 和 `status` 拆成「期望 / 实际」两个字段？因为容器资源的落地是异步的：API Server 改完 spec 之后，kubelet 还要经过准入检查（节点上放不放得下内存这种）、调整 cgroup、通知 runtime 几步才能真正生效，而其中任一步都可能延迟甚至不可行。如果只有一个字段，客户端就无法区分「我已经提交了」和「已经生效了」，控制器也没法安全地重试。这套 desired/actual 的分离，本质上把「声明式 API + 异步收敛」的模式搬到了容器资源这一层。

## Alpha 到 Beta 之间变了什么？

自 v1.27 的 Alpha 版本以来，社区投入了大量工作来打磨这个特性、提升其稳定性，并根据反馈与后续开发经验优化用户体验。主要变化如下：

### 面向用户的显著变化

- **`resize` 子资源：** 修改 Pod 资源现在必须通过 Pod 的 `resize` 子资源完成（`kubectl patch pod <name> --subresource resize ...`）。kubectl v1.32+ 支持该参数。
- **通过 Condition 表达 resize 状态：** 旧的 `status.resize` 字段已废弃。resize 操作的状态现在通过两个 Pod condition 暴露：
  - `PodResizePending`：表示 Kubelet 无法立即批准这次 resize（例如暂时无法满足时 `reason: Deferred`，在节点上根本不可能时 `reason: Infeasible`）。
  - `PodResizeInProgress`：表示 resize 已被接受并正在应用。这一阶段出现的错误现在通过该 condition 的 message 以 `reason: Error` 上报。
- **支持 sidecar：** 现在可以对 [sidecar 容器](/docs/concepts/workloads/pods/sidecar-containers/ "在 Pod 整个生命周期内持续运行的辅助容器。") 做就地调整。

下图是 resize 请求在 Kubelet 侧的状态流转：

![resize 被接受后进入 PodResizeInProgress；暂时不满足条件会先挂到 PodResizePending 并给出 Deferred 原因，节点上根本放不下则是 Infeasible，需要改小请求量或换节点。](/images/posts/kubernetes/647-kubernetes-v1-33-in-place-pod-resize-beta/02-resize-conditions.svg)

### 稳定性与可靠性增强

- **重构已分配资源管理：** Kubelet 中的分配管理逻辑被大幅重写，变得更一致、更健壮。这些改动消除了一整类 bug，并显著提升了就地 Pod 调整的可靠性。
- **改进 checkpoint 与状态跟踪：** 实现了一套更健壮的机制来跟踪「已分配（allocated）」和「已落实（actuated）」的资源，使用新的 checkpoint 文件（`allocated_pods_state`、`actuated_pods_state`）来在 Kubelet 重启后可靠地恢复 resize 状态，并处理 runtime 上报的资源与请求值不一致这类边界情况。若干与 checkpoint 和状态恢复相关的 bug 已修复，checkpoint 的效率也得到了提升。
- **更快的 resize 检测：** 对 Kubelet 的 Pod Lifecycle Event Generator（PLEG）做了增强，使 Kubelet 能更快响应并完成 resize。
- **增强 CRI 集成：** 新增 `UpdatePodSandboxResources` 这个 CRI 调用，用于更好地把 Pod 级别的资源变更告知 runtime 与插件（例如 NRI）。
- **大量 bug 修复：** 处理了与 systemd cgroup driver、无 limit 容器的处理、CPU 最小份额计算、容器重启退避、错误传播、测试稳定性等相关的问题。

## 下一步是什么？

晋升 Beta 意味着这个特性已准备好被更广泛地采用，但开发并不会停在这里！社区接下来关注的方向包括：

- **稳定性与生产化：** 继续打磨该特性、提升性能，并确保它在生产环境中足够健壮。
- **处理限制：** 努力放宽文档中记录的一些当前限制，例如允许降低内存 limit。
- **[VerticalPodAutoscaler](https://kubernetes.io/docs/concepts/workloads/autoscaling/#scaling-workloads-vertically)（VPA）集成：** 让 VPA 利用就地 Pod 调整的工作已经启动。新的 `InPlaceOrRecreate` 更新模式会先尝试无中断的 resize，必要时再回退到重建 Pod。这将让用户能以显著更小的中断幅度享受 VPA 的推荐值。
- **用户反馈：** 从采用 Beta 特性的用户那里收集反馈，对确定后续增强的优先级、以及发现未覆盖的问题和 bug 至关重要。

## 开始使用并提供反馈

由于 `InPlacePodVerticalScaling` 特性门控在 v1.33 中已默认启用，你可以立刻开始试验就地 Pod 调整！

详细指南和示例见[文档](https://kubernetes.io/docs/tasks/configure-pod-container/resize-container-resources/)。

在这个特性走向 Beta 的过程中，你的反馈非常宝贵。请通过 Kubernetes 的标准沟通渠道（GitHub issue、邮件列表、Slack）报告问题或分享经验。你也可以查看 [KEP-1287: In-place Update of Pod Resources](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/1287-in-place-update-pod-resources) 了解完整的设计细节。

我们期待看到社区如何利用就地 Pod 调整，在 Kubernetes 上构建更高效、更有韧性的应用！

---

## 总结

- **核心机制是「期望值 / 实际值」分离。** 改 `spec.containers[*].resources` 只是提交意图，`status.containerStatuses[*].resources` 才是容器上真正生效的资源；两者短暂不一致是设计使然，不是 bug。
- **入口只有一个：`resize` 子资源。** 直接 `kubectl edit pod` 改 resources 会被拒，必须带 `--subresource resize`，且要求 kubectl v1.32+。
- **状态看 condition，不看字段。** `status.resize` 已废弃；用 `PodResizePending`（`Deferred` 可等、`Infeasible` 无解）和 `PodResizeInProgress`（`Error` 表示应用失败）判断进度。
- **边界仍然明确。** 目前不能降低内存 limit，节点放不下时会一直挂着 Pending；纵向扩缩容也不替代横向扩缩容，副本数该加还得加。
- **与 VPA 的组合才是终局形态。** `InPlaceOrRecreate` 模式会优先就地调整、失败再重建，这让 VPA 的推荐值第一次能以低中断的方式落地。
- **一句话：** 从此「改资源」不再必然等于「重启」，但代价是要接受资源状态是最终一致的。
