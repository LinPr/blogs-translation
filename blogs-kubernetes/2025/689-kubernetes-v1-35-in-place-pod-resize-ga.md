# Kubernetes 1.35：原地调整 Pod 资源晋级 Stable

> 原文标题：Kubernetes 1.35: In-Place Pod Resize Graduates to Stable
> 原文链接：https://kubernetes.io/blog/2025/12/19/kubernetes-v1-35-in-place-pod-resize-ga/
> 发布日期：2025-12-19
> 原文作者：Natasha Sarkar (Google)

---

## 核心要点

- In-Place Pod Resize（原地调整 Pod 资源）在 Kubernetes 1.35 晋级 **Stable**：从 v1.27 的 Alpha、v1.33 的 Beta，到如今 GA，历时超过 6 年。
- 容器的 `spec.containers[*].resources` 从此是**期望值**且可变；实际生效值写在 `status.containerStatuses[*].resources`。
- 调整通过新的 `resize` 子资源触发，绝大多数情况不需要重启容器。
- 与 Beta 相比的关键变化：**允许下调内存 limit**（kubelet 尽力避免 OOM-kill，但只是 best-effort）、**Deferred 调整按优先级重试**、新增 kubelet 指标与 Pod 事件。
- 仍未支持的组合：swap、static CPU Manager、static Memory Manager；CPU 和内存以外的资源依然不可变。
- VPA 的 `InPlaceOrRecreate` 更新模式已随之进入 Beta，但纯 `InPlace` 模式仍在开发中。

## 导读

容器跑起来之后改 CPU 和内存，过去只有一条路：删掉 Pod 重建。对有状态服务、批任务、延迟敏感型负载来说，这是最不该发生的中断。1.35 把这个能力做到了 GA，并且补上了 Beta 阶段最要命的两块短板——内存 limit 可以下调了，节点空间不够时的 Deferred 调整也有了明确的优先级。本文交代 GA 后的 API 语义、Beta 到 Stable 之间具体改了什么，以及现在还踩不了的地板（swap、static CPU/Memory Manager）和仍在推进的集成。

---

本次发布标志着一个重要节点：在最初构想**超过 6 年**之后，**In-Place Pod Resize** 特性（也称 In-Place Pod Vertical Scaling）——最早在 Kubernetes v1.27 以 Alpha 引入、在 Kubernetes v1.33 晋级 Beta——现已在 Kubernetes 1.35 中**稳定（GA）**！

这次晋级是提升 Kubernetes 上工作负载资源效率与灵活性的重要里程碑。

## 什么是原地调整 Pod 资源？

过去，分配给 Pod 中某个容器的 CPU 和内存资源是不可变的。这意味着要修改它们，就得删除并重建整个 Pod。对有状态服务、批处理任务或延迟敏感型工作负载来说，这是一种破坏性极强的操作。

In-Place Pod Resize 让 CPU 和内存的 requests 与 limits 变为可变，允许你在运行中的 Pod 内调整这些资源，且通常不需要重启容器。

**关键概念：**

- **期望资源（Desired Resources）**：容器的 `spec.containers[*].resources` 字段现在表示期望的资源。对 CPU 和内存而言，这些字段现在可变。
- **实际资源（Actual Resources）**：`status.containerStatuses[*].resources` 字段反映运行中容器当前配置的资源。
- **触发一次调整**：你可以通过新的 `resize` 子资源更新 Pod 规范里期望的 `requests` 和 `limits`，来请求一次资源调整。

## 如何开始使用原地调整 Pod 资源？

详细的使用说明与示例见官方文档：[调整分配给容器的 CPU 与内存资源](/docs/tasks/configure-pod-container/resize-container-resources/)。

## 这对我有什么帮助？

In-Place Pod Resize 是一块基础构件，支撑无缝的垂直自动扩缩容与工作负载效率改进。

- **不中断地调整资源**：对延迟或重启敏感的工作负载，可以在原地修改资源，不必停机，也不丢状态。
- **更强的自动扩缩容**：自动扩缩容组件现在能以更小的影响调整资源。例如 Vertical Pod Autoscaler（VPA）的 `InPlaceOrRecreate` 更新模式就利用了该特性，并已晋级 Beta。这让资源可以根据用量自动、平滑地调整，中断极小。
  - 更多细节见 [AEP-4016](https://github.com/kubernetes/autoscaler/tree/master/vertical-pod-autoscaler/enhancements/4016-in-place-updates-support)。
- **应对瞬时资源需求**：临时需要更多资源的工作负载可以被快速调整。这支撑了 CPU Startup Boost（[AEP-7862](https://github.com/kubernetes/autoscaler/pull/7863)）这类能力——应用可以在启动阶段申请更多 CPU，随后自动降回来。

下面是几个用例示例：

- 随在线玩家数量调整规格的游戏服务器。
- 空闲时可以缩容、第一个请求到来时再扩容的预热 worker。
- 随负载动态伸缩以实现高效装箱（bin-packing）。
- 启动时为 JIT 编译临时提高资源。

{{< figure src="/images/posts/kubernetes/689-kubernetes-v1-35-in-place-pod-resize-ga/01-resize-flow.svg" caption="一次调整的路径：用户在 spec 里写期望值并发起 resize 子资源请求，kubelet 监听变更后调整 cgroup，再把实际生效的资源回写到 status。" >}}

## Beta（1.33）到 Stable（1.35）之间的变化

自 v1.33 首次进入 Beta 以来，开发工作主要围绕稳定该特性、并基于社区反馈改善易用性。以下是稳定版本的主要变化：

- **允许下调内存 limit**：此前禁止下调内存 limit。这项限制已解除，现在允许下调内存 limit。kubelet 会通过「仅当当前内存用量低于新的期望 limit 时才允许调整」来尽量避免 OOM-kill。不过这项检查是尽力而为的，并不保证。
- **调整的优先级**：如果节点没有足够空间接受所有调整请求，*Deferred*（延迟）的调整会按以下优先级重试：
  - PriorityClass
  - QoS 类别
  - *Deferred* 的时长，更早的请求优先。
- **Pod Level Resources（Alpha）**：在独立特性门控之后，引入对 Pod Level Resources 与原地调整的配合支持，在 v1.35 中为 Alpha。
- **可观测性增强**：现在有专门针对 In-Place Pod Resize 的新 kubelet 指标与 Pod 事件，帮助用户跟踪和排查资源变更。

> 💡 **译注**：「下调内存 limit 是 best-effort」这句话值得单独理解。容器运行时下调 cgroup 的 `memory.max` 是立即生效的，如果此刻进程占用的内存已经超过新值，内核会在下一次分配时触发 OOM-killer——也就是说，真正决定成败的是检查那一瞬间的用量快照与随后分配之间的竞态。kubelet 先读用量、再写 cgroup，两步之间用量完全可能涨上去。所以 GA 并不等于「随便往下调都安全」：对内存敏感的负载，宁可分几次小幅下调，也不要一次砍到接近实际用量。

## 下一步是什么？

In-Place Pod Resize 晋级 Stable 为 Kubernetes 生态中的强大集成打开了大门。目前有几个方向计划继续改进。

### 与自动扩缩容及其他项目的集成

已有计划与若干自动扩缩容组件及其他项目集成，以在更大规模上提升工作负载效率。正在讨论的项目包括：

- VPA CPU startup boost（[AEP-7862](https://github.com/kubernetes/autoscaler/tree/master/vertical-pod-autoscaler/enhancements/7862-cpu-startup-boost)）：允许应用在启动时申请更多 CPU，并在特定时长后降回来。
- VPA 对原地更新的支持（[AEP-4016](https://github.com/kubernetes/autoscaler/tree/455d29039bf6b1eb9f784f498f28769a8698bc21/vertical-pod-autoscaler/enhancements/4016-in-place-updates-support)）：VPA 对 `InPlaceOrRecreate` 的支持最近晋级 Beta，最终目标是晋级 Stable。对 `InPlace` 模式的支持仍在推进中，见[这个 pull request](https://github.com/kubernetes/autoscaler/pull/8818)。
- Ray autoscaler：计划利用 In-Place Pod Resize 提升工作负载效率。更多细节见[这篇 Google Cloud 博客文章](https://cloud.google.com/blog/products/containers-kubernetes/ray-on-gke-new-features-for-ai-scheduling-and-scaling)。
- Agent-sandbox 的「Soft-Pause」：正在研究利用原地调整 Pod 资源来改善延迟。更多细节见[这个 GitHub issue](https://github.com/kubernetes-sigs/agent-sandbox/issues/103)。
- 运行时支持：Java 与 Python 运行时目前不支持在不重启的情况下调整内存。与 Java 开发者的沟通仍在进行，见[这个 bug](https://bugs.openjdk.org/browse/JDK-8359211)。

如果你有项目能从与原地调整 Pod 资源的集成中获益，请通过反馈一节列出的渠道联系我们！

### 特性扩展

目前，In-Place Pod Resize 在与以下内容组合使用时被禁止：swap、static CPU Manager 和 static Memory Manager。此外，CPU 和内存以外的资源仍然不可变。随着社区需求的反馈不断积累，扩展所支持的特性与资源集合已在考虑之中。

此外还有支持工作负载抢占的计划：如果节点上没有足够空间满足一个高优先级 Pod 的调整请求，目标是让策略能够自动驱逐一个低优先级 Pod，或者扩容该节点。

### 稳定性改进

- **解决 kubelet 与 scheduler 的竞态**：在原地调整 Pod 资源方面，kubelet 与 scheduler 之间存在已知的竞态条件。未来几个版本会着手解决这些问题。更多细节见[这个 issue](https://github.com/kubernetes/kubernetes/issues/126891)。
- **更安全地下调内存 limit**：把内存用量检查移进容器运行时本身，可以让 kubelet 防止 OOM-kill 的尽力检查变得更安全。更多细节见[这个 issue](https://github.com/kubernetes/kubernetes/issues/135670)。

## 提供反馈

希望在这个基础特性上继续构建，请分享你关于如何改进和扩展它的反馈。你可以通过 GitHub issue、邮件列表，或与 Kubernetes [#sig-node](https://kubernetes.slack.com/archives/C0BP8PW9G) 和 [#sig-autoscaling](https://kubernetes.slack.com/archives/C09R1LV8S) 社区相关的 Slack 频道分享反馈。

感谢每一位让这个期待已久的特性成为现实的贡献者！

---

## 总结

- **API 语义的核心是「期望 vs 实际」的两段式**：`spec.containers[*].resources` 是你想要的，`status.containerStatuses[*].resources` 是真正生效的。判断一次调整有没有落地，看 status，不看 spec。
- **触发方式是 `resize` 子资源**，不是普通 update。这一点在写自动化脚本时最容易踩错——直接 `kubectl apply` 改 resources 不会走完整的调整流程语义。
- **下调内存 limit 是新增能力，但不是无风险操作**。kubelet 的防护是 best-effort，对内存敏感的应用应当分步下调、并配合监控。
- **Deferred 调整有明确优先级**：PriorityClass → QoS → 等待时长。节点资源紧张时，低优先级 Pod 的扩容请求可能被无限期推后，这一点要写进容量告警。
- **地板仍然存在**：swap、static CPU Manager、static Memory Manager 三种组合被明确禁止；CPU/内存之外的资源不可变。若你的集群启用了 static 策略，这个特性对你等于不可用。
- 一句话：GA 意味着它从「值得一试的实验」变成「可以依赖的 API」，但周边（VPA 的 `InPlace` 模式、Java/Python 运行时的内存调整）还没跟上，集成时要把这些缺口算进去。
