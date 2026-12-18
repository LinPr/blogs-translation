# 优雅节点关机进入 Beta

> 原文标题：Graceful Node Shutdown Goes Beta
> 原文链接：https://kubernetes.io/blog/2021/04/21/graceful-node-shutdown-beta/
> 发布日期：2021-04-21
> 原文作者：David Porter（Google）、Mrunal Patel（Red Hat）、Tim Bannister（The Scale Factory）

---

## 核心要点

- 优雅节点关机在 Kubernetes 1.21 进入 beta：kubelet 感知底层系统的关机事件，在真正断电前驱逐 Pod。
- 实现依赖 systemd 的 **delay 类型 Inhibitor Lock**（抑制锁）：kubelet 启动时加锁，关机时据此把系统关机推迟一段可配置的时间。
- beta 阶段的默认行为是「不生效」：`ShutdownGracePeriod` 与 `ShutdownGracePeriodCriticalPods` 默认都为 0，必须显式配置才会激活。
- Pod 按优先级分成两档：`priorityClassName` 为 `system-cluster-critical` 或 `system-node-critical` 的算 critical，其余算 regular；关机时先终止 regular，再终止 critical。
- 两段时长共享一个总预算：若总预算 30s、critical 预算 10s，则前 20s 留给普通 Pod，最后 10s 留给 critical Pod。
- `ShutdownGracePeriodCriticalPods` 必须小于 `ShutdownGracePeriod`；该特性仍不能替代面向节点故障的架构冗余设计。

## 导读

节点关机与节点故障是两类问题：前者是可预知的，后者不是。优雅节点关机的目标就是在「可预知」的那一侧抢时间——kubelet 提前拿到关机通知，把 Pod 当成一次正常驱逐来处理，让容器收到 SIGTERM、跑完 `preStop` 钩子，而不是被一刀切断。文章解释了 Linux 上关机有多少种触发方式、kubelet 如何用 systemd 抑制锁争取窗口、为什么要把 Pod 分成 regular 和 critical 两批、以及两个配置项之间的预算关系。

---

优雅节点关机在 1.21 进入 beta，它让 kubelet 能在节点关机期间优雅地驱逐 Pod。

Kubernetes 是分布式系统，因此我们必须为不可避免的故障做好准备——节点会失效、容器可能崩溃或被重启，而理想情况下你的工作负载能够扛住这些灾难性事件。

常见的一类问题是节点关机或重启时的工作负载故障。把节点下线之前的最佳实践是[安全地 drain 并 cordon 节点](https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/)。这样能确保该节点上运行的所有 Pod 都被安全驱逐。驱逐会保证 Pod 走完预期的 [Pod 终止生命周期](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination)，也就是容器内会收到 SIGTERM，和/或执行 `preStopHooks`。

在 Kubernetes 1.20 之前（优雅节点关机在该版本以 alpha 特性引入），安全地 drain 节点并不容易：它要求用户手动操作、提前 drain 节点。如果某人或某个东西在不 drain 的情况下关掉了你的节点，你的 Pod 多半不会被安全驱逐，而是被骤然终止。与这些 Pod 通信的其他服务可能因为 Pod 突然退出而看到错误。这类情况的例子包括因安全补丁而重启，或短生命周期的云主机被抢占。

Kubernetes 1.21 把优雅节点关机带到 beta。它让你对那些意外关机的场景有更多控制。有了优雅节点关机，kubelet 能感知底层系统的关机事件，并把这些事件传递给 Pod，确保容器尽可能优雅地关闭。这给容器一个机会去 checkpoint 自己的状态，或释放手上持有的资源。

注意，即便有优雅节点关机，为了获得最佳可用性，你仍然应当把部署设计成能承受节点故障。

下图是关机时的时间线：

![kubelet 启动时持有 delay 型抑制锁；系统发出关机请求后被推迟 ShutdownGracePeriod 这么久，其中前段用于终止 regular Pod，末段留给 critical Pod。](/images/posts/kubernetes/378-graceful-node-shutdown-beta/01-shutdown-timeline.svg)

## 它是怎么工作的？

在 Linux 上，系统可能在很多不同情况下关机。比如：

- 用户或脚本执行 `shutdown -h now`、`systemctl poweroff` 或 `systemctl reboot`。
- 有人物理按下机器上的电源按钮。
- 在云厂商那边停止一个 VM 实例，例如 GCP 上的 `gcloud compute instances stop`。
- 云厂商可能意外终止的 Preemptible VM 或 Spot Instance，但会给一个短暂的预警。

这些情况中很多都是意外的，也没有任何机制保证集群管理员在事件发生前已经 drain 了节点。借助优雅节点关机特性，kubelet 使用 systemd 的一个叫 [「Inhibitor Locks」](https://www.freedesktop.org/wiki/Software/systemd/inhibit)（抑制锁）的机制，在大多数情况下争取到 drain 的机会。通过 Inhibitor Locks，kubelet 指示 systemd 把系统关机推迟一段指定时长，从而给节点留出 drain 并驱逐 Pod 的时间。

kubelet 利用这个机制来确保你的 Pod 被干净地终止。kubelet 启动时会获取一个 systemd 的 delay 类型抑制锁。当系统即将关机时，kubelet 可以利用先前获取的这个 delay 型抑制锁，把关机推迟一段可配置的、很短的时长。这就给 Pod 额外的终止时间。结果就是，即使在意外关机时，你的应用仍会收到 SIGTERM，[preStop 钩子](https://kubernetes.io/docs/concepts/containers/container-lifecycle-hooks/#container-hooks)仍会执行，kubelet 也会把 `Ready` 节点状况和相应的 Pod 状态正确地更新到 api-server。

例如，在一个开启了优雅节点关机的节点上，你能看到抑制锁被 kubelet 持有：

```
kubelet-node ~ # systemd-inhibit --list
    Who: kubelet (UID 0/root, PID 1515/kubelet)
    What: shutdown
    Why: Kubelet needs time to handle node shutdown
    Mode: delay

1 inhibitors listed.
```

> 💡 **译注**：为什么用「抑制锁」而不是直接监听关机信号？因为关机流程一旦启动，systemd 会并行地杀服务，kubelet 再反应就来不及了。delay 型抑制锁是 systemd 提供的**事前**协商机制：它把「我要关机」这件事挂起一小会儿，让持锁者有机会自己收尾。这是 Linux 上唯一能在关机前拿到一段可控窗口的正规做法，而不是靠信号处理里的竞态。

设计这个特性时我们考虑的一个重要问题是：并非所有 Pod 都是平等的。比如节点上某些 Pod（例如与日志相关的 DaemonSet）应当尽可能久地运行，以便在关机过程中捕获重要的日志。因此，Pod 被分成两类：「regular」和「critical」。[Critical Pod](https://kubernetes.io/docs/tasks/administer-cluster/guaranteed-scheduling-critical-addon-pods/#marking-pod-as-critical) 是指 `priorityClassName` 设为 `system-cluster-critical` 或 `system-node-critical` 的那些 Pod；其余所有 Pod 都算 regular。

在我们的例子里，日志 DaemonSet 会以 critical Pod 的形式运行。优雅节点关机期间，regular Pod 先被终止，然后才是 critical Pod。举个例子，这就能让与日志 DaemonSet 关联的 critical Pod 继续工作，在 regular Pod 终止期间收集日志。

我们会在 beta 阶段评估是否需要为不同的 Pod 优先级类别提供更多灵活性，按需补充支持；如果你有具体的场景，请告诉我们。

## 我要怎么用？

优雅节点关机由 `GracefulNodeShutdown` [feature gate](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)控制，在 Kubernetes 1.21 中默认开启。

你可以用两个 kubelet 配置项来调整优雅节点关机的行为：`ShutdownGracePeriod` 和 `ShutdownGracePeriodCriticalPods`。要配置它们，你需要编辑通过 `--config` 参数传给 kubelet 的配置文件；更多细节见[通过配置文件设置 kubelet 参数](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-config-file/)。

关机期间，kubelet 分两个阶段终止 Pod，每个阶段持续多久都是可配置的。

1. 终止节点上运行的 regular Pod。
2. 终止节点上运行的 critical Pod。

控制关机时长的设置是：

- `ShutdownGracePeriod`
  - 指定节点应当把关机推迟的总时长。这是 regular Pod 和 critical Pod 终止共享的总宽限期。
- `ShutdownGracePeriodCriticalPods`
  - 指定节点关机期间用于终止 critical Pod 的时长。它应当小于 `ShutdownGracePeriod`。

例如，若 `ShutdownGracePeriod=30s`、`ShutdownGracePeriodCriticalPods=10s`，kubelet 会把节点关机推迟 30 秒。这段时间里，前 20 秒（30 减 10）留给普通 Pod 的优雅终止，最后 10 秒留给 critical Pod 的终止。

注意，默认情况下上面这两个配置项 `ShutdownGracePeriod` 和 `ShutdownGracePeriodCriticalPods` 都设为 0，所以你需要按自己的环境配置合适的值，才能激活优雅节点关机功能。

## 我在哪里可以了解更多？

- 阅读[文档](https://kubernetes.io/docs/concepts/architecture/nodes/#graceful-node-shutdown)
- 阅读增强提案 [KEP 2000](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2000-graceful-node-shutdown)
- 查看[代码](https://github.com/kubernetes/kubernetes/tree/release-1.21/pkg/kubelet/nodeshutdown)

## 我该如何参与？

我们随时欢迎你的反馈！SIG Node 定期开会，可以通过 [Slack](https://slack.k8s.io)（频道 `#sig-node`）或该 SIG 的[邮件列表](https://github.com/kubernetes/community/tree/master/sig-node#contact)联系到我们。

## 总结

- **它买的是时间，不是可靠性**：优雅节点关机把「可预知的关机」从硬切断变成一次有序驱逐，但节点崩溃、断电这类不可预知故障仍然要靠副本和 PDB 兜底。
- **默认不生效**：1.21 里特性门控默认开启，但 `ShutdownGracePeriod` 和 `ShutdownGracePeriodCriticalPods` 都是 0，不配置等于没这功能。
- **两个参数是预算关系**：总预算里切出一块给 critical Pod，剩下的才是 regular Pod 的；`ShutdownGracePeriodCriticalPods` 必须小于 `ShutdownGracePeriod`，否则普通 Pod 没有时间窗口。
- **critical 的判定只看 priorityClassName**：`system-cluster-critical` 或 `system-node-critical`，日志、CNI、kube-proxy 这类 addon 正是靠它才能在关机尾声继续收尾。
- **实现依赖 systemd**：靠 delay 型抑制锁把关机挂起一小段，因此这属于 Linux + systemd 环境的能力；其他平台与运行时的行为不在本文覆盖范围内。
