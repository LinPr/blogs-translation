# Kubernetes v1.37 前瞻

> 原文标题：Kubernetes v1.37 Sneak Peek
> 原文链接：https://kubernetes.io/blog/2026/07/31/kubernetes-v1-37-sneak-peek/
> 发布日期：2026-07-31
> 原文作者：Arsh Sharma、Christopher Tineo、Kirti Goyal、Sophia Ugochukwu、Swathi Rao、Troy Connor

---

## 核心要点

- `kubectl run` 的 `--filename`/`-f` 标志被弃用：它生成的 Pod 从来只由 `NAME`、`--image` 等命令行参数拼出，读文件没有意义。
- Static Pod 不能再引用 Secret 或 ConfigMap，`PreventStaticPodAPIReferences` 特性门控一并移除——这是修掉一个历史 bug，而不是新增限制。
- `kube-proxy` 的 `ipvs` 模式进入弃用流程：v1.40 默认关闭（仍可用特性门控选回），v1.43 彻底移除。
- `SELinuxMount` 在 v1.37 转 GA 并默认启用，卷改为以 `-o context=<label>` 挂载；同一节点上 SELinux 标签不同、共享同一卷的 Pod 可能因此启动失败，需要显式设 `seLinuxChangePolicy: Recursive` 退回旧行为。
- `metrics.k8s.io` 在 Beta 待了近九年后转 GA，API 本身没有功能变化，`v1` 与 `v1beta1` 在过渡期并存。
- kubelet 以非特权用户运行（Rootless Mode）转 Beta；Volume health monitor 则以 Alpha 重新出发，新增四个 CSI RPC，把存储健康分别写进 PVC、Pod 和 CSINode 的 status。

## 导读

距 Kubernetes v1.37 发布还有不到一个月，发布团队照例先把「会影响你现有集群」的变更提前摊开：哪些字段、标志、模式要弃用，哪些行为会变，哪些增强值得期待。这一版没有大刀阔斧的重构，重点是收尾——SELinuxMount 与 `metrics.k8s.io` 转 GA、`ipvs` 模式正式走上退出路径、cgroup v1 继续施压。读完这篇你能判断自己的集群是否踩在改动点上，以及需要提前做哪些迁移动作。

---

距 Kubernetes v1.37 的发布日越来越近，项目也在持续演进：为了整体健康度，一些特性会被弃用、移除，或替换成更好的方案。本文梳理了 v1.37 计划中的部分变更，发布团队认为这些内容值得你关注，以便继续维护好 Kubernetes 环境、跟上最新变化。下文反映的是 v1.37 的当前状态，在正式发布前仍可能调整。

## Kubernetes v1.37 的弃用与移除

### Kubectl：`kubectl run --filename/-f` 将被弃用

`kubectl run` 的 `--filename`（或 `-f`）标志正在被弃用，因为生成的 Pod 始终是纯粹由 `NAME`、`--image` 这类 CLI 参数构建出来的。

原始 issue 与讨论见 [kubernetes/kubernetes#138671](https://github.com/kubernetes/kubernetes/issues/138671)。

### Kubelet：Static Pod 不能再引用 Secret 或 ConfigMap

Static Pod 从来就不该直接读取 API 资源，因为它们并不是通过 API server 创建的——但一个 bug 让它们可以通过 `configMapRef`、`secretRef` 这类字段引用 Secret 或 ConfigMap。这个 bug 现已修复：从 v1.37 起，这类引用被严格禁止，此前用于绕过该限制的 `PreventStaticPodAPIReferences` 特性门控也已被移除。

原始 issue 与讨论见 [kubernetes/kubernetes#140226](https://github.com/kubernetes/kubernetes/issues/140226)。

> 💡 **译注**：为什么这件事必须修的是一个 bug 而不是「加限制」？Static Pod 的清单由节点上的 kubelet 直接读取，它的存在意义就是在 API server 不可用时仍能把控制面关键组件（如 `kube-apiserver`、`etcd`、`kube-scheduler`）拉起来。如果它又能引用 Secret 或 ConfigMap，就等于在「无 API server」的前提下依赖了 API server 的数据，同时绕开了 RBAC 与准入控制——节点上能写 manifest 目录的人，就顺带读到了集群里任意 Secret 的内容。修复把这条越权路径关掉，代价是从此这类 Pod 只能用 `hostPath` 或本地文件提供凭据。

### 弃用 kube-proxy 对 `ipvs` 模式的支持

`kube-proxy` 对 `ipvs` 模式的支持是在 v1.8 引入的，用来解决 `iptables` 的性能瓶颈。然而，仅靠内核的 `ipvs` API 无法完整实现 Kubernetes Service，因此 `ipvs` 模式底下仍在继续使用 `iptables`（见 [KEP-3866，"The ipvs mode of kube-proxy will not save us"](https://github.com/kubernetes/enhancements/blob/master/keps/sig-network/3866-nftables-proxy/README.md#the-ipvs-mode-of-kube-proxy-will-not-save-us)）。

在 `ipvs` 模式下运行的集群（或在 KubeProxyConfiguration 中写了 `mode: ipvs` 的集群），现在启动时会打印一条弃用告警。弃用时间线如下：

- 到 v1.40，`kube-proxy` 的 `ipvs` 模式预期默认关闭（仍可通过特性门控选回）
- 到 v1.43，`ipvs` 模式的支持将被彻底移除（[KEP-5495, Graduation Criteria](https://github.com/kubernetes/enhancements/blob/master/keps/sig-network/5495-deprecate-ipvs-mode-in-kube-proxy/README.md#graduation-criteria)）

要确认当前跑的是哪种模式，可以用：

```
kubectl -n kube-system get configmap kube-proxy -o jsonpath='{.data.config\.conf}' | grep 'mode:'
```

想了解这次弃用背后的理由，见 [KEP-5495: Deprecate ipvs mode in kube-proxy](https://kubernetes.dev/resources/keps/5495)。

> 💡 **译注**：为什么当年寄予厚望的 `ipvs` 会走到这一步？`ipvs` 擅长的是四层负载均衡（VIP + 后端池），而 Service 的语义远不止于此：`ExternalTrafficPolicy: Local` 要保留客户端源 IP、`sessionAffinity` 要做连接粘滞、`endpointSlice` 变更要精确摘除单个后端、NodePort 还要处理节点本地流量——这些能力 `ipvs` 的 API 都给不了，于是 `kube-proxy` 只能在 `ipvs` 之外再叠一层 `iptables` 规则，结果反而比纯 `iptables` 更难排查。`nftables` 后端能用同一套规则原语表达完整语义，这才是真正的替代者。

## 正在进行中的重大变更

### 未来将移除对 cgroup v1 的支持

随着现代 Linux 发行版与容器运行时默认使用 [cgroup v2](https://kubernetes.io/docs/concepts/architecture/cgroups/)，对遗留的 cgroup v1 的支持正被正式淘汰。自 v1.35 起，`failCgroupV1` 设置的默认值就是 true。因此，除非显式覆盖配置，`kubelet` 在任何仍依赖 cgroup v1 的节点上都会初始化失败。

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
failCgroupV1: false # temporary override
```

这个覆盖只能当作短期补救。像 In-Place Pod Resizing、Tiered Memory Protection 这类高级资源管理能力，完全依赖 cgroup v2。虽然该覆盖在 Kubernetes v1.37 中仍然可用，但用户应尽快迁移到 cgroup v2，因为对 cgroup v1 的支持计划在未来版本中移除。

想进一步了解这次弃用，请参考 [KEP-5573: Remove cgroup v1 support](https://kubernetes.dev/resources/keps/5573)。

## Kubernetes v1.37 中的破坏性变更

### SELinux 卷重打标签（"SELinuxMount"）转 GA

`SELinuxMount` 预计在 v1.37 达到 GA 并默认启用。届时卷将以 `-o context=<label>`（挂载选项的默认做法）挂载，而不再被递归重打标签——但**仅当**该卷的 CSI driver 通过 `CSIDriver` 对象设置 `.spec.seLinuxMount: true` 显式选择加入时才生效。

由于一次挂载只能携带一个 SELinux 上下文，同一节点上 SELinux 标签不同、共享同一卷的 Pod（过去在递归重打标签下可以共存）现在可能启动失败。若要为某个特定工作负载保留旧的递归行为，可在 Pod spec 中设置 `seLinuxChangePolicy: Recursive`。

未启用 SELinux 的集群完全不受影响。想了解更多，请参阅 [SELinux Volume Label Changes goes GA (and likely implications in v1.37)](https://kubernetes.io/blog/2026/04/22/breaking-changes-in-selinux-volume-labeling/)。

## Kubernetes v1.37 的重点增强

### Metrics API 转 GA

`metrics.k8s.io` API 预计在 Kubernetes v1.37 转为 Stable（GA），此前它已在 Beta 停留近九年。该 API 提供了获取 Pod 与节点 CPU、内存用量的标准方式，支撑着 Horizontal Pod Autoscaler（HPA）和 `kubectl top` 这类被广泛使用的功能。

这次毕业是对该 API 稳定性与广泛采用的认可，预期不会带来功能变化。过渡期内 `v1` 与 `v1beta1` 都仍然可用，开发者可以按自己的节奏切换到稳定版 API，而不破坏现有工作流。

想进一步了解这项增强，请参考 [KEP-5207: metrics.k8s.io API definition](https://www.kubernetes.dev/resources/keps/5207/)。

### Kubelet in UserNS，又名 Rootless Mode

传统上，`kubelet` 这类 Kubernetes 节点组件在宿主机上以 root 权限运行。虽然许多部署都需要这样，但这也意味着其中任一组件出现漏洞，都可能对底层系统造成更大影响。

在 Kubernetes v1.37 中，kubelet in User Namespace（Rootless Mode）预计转 Beta。这项增强允许 Kubernetes 节点组件在 Linux user namespace 内以宿主机上的非特权用户运行，同时在 namespace 内部仍表现为 root。通过降低对宿主机 root 权限的依赖，它增加了一层隔离，有助于限制节点组件潜在漏洞的影响范围。

想进一步了解这项增强，请参考 [KEP-2033: Kubelet in UserNS(aka Rootless Mode)](https://kubernetes.dev/resources/keps/2033)。

### Volume health monitor

过去 Kubernetes 一直缺少一个让 CSI driver 上报存储故障的 API，存储故障只能通过挂载失败或 I/O 卡住才暴露出来。由于修复类控制器拿不到任何机器可读的信息去行动，定位故障根因的唯一办法就是把 Kubernetes 对象和厂商的外部面板对照着看。

在 Kubernetes v1.37 中，该 KEP 在 v1.21 的初版实现之后把毕业阶段重置为 Alpha，并引入四个新的 CSI RPC。controller 插件通过 `ControllerListVolumeHealth`（列出不健康的卷）和 `ControllerGetVolumeHealth`（检查某个特定卷）上报存储卷的健康状况。controller 侧的 health monitor 轮询这些 CSI controller，并把结果存到 `PersistentVolumeClaim.status.healthStatus`。

在节点侧，kubelet 调用 `NodeGetVolumeHealth` 获取该节点上各个卷的健康状况，并记录到 `Pod.status.volumeHealth`；而 `NodeGetStorageHealth` 上报注册到某个节点上的 driver 的健康状况，写入 `CSINode.status.storageHealth`。

错误词汇保持简单、可扩展、机器可解析（`Inaccessible`、`Degraded` 等），driver 特有的细节则通过 `reason` 与 `message` 进一步说明。最后，controller 侧与节点侧的报告相互独立、分别展示，从而给使用方一个更完整的存储健康视图。

下图示意这四个 RPC 各自的写入落点：

![Volume health monitor：controller 侧轮询 CSI controller 写 PVC 状态，节点侧由 kubelet 调用 Node* RPC 写 Pod 与 CSINode 状态，两条链路互相独立。](/images/posts/kubernetes/751-kubernetes-v1-37-sneak-peek/01-volume-health.svg)

想进一步了解这项增强，请参考 [KEP-1432: Volume Health Monitor](https://kubernetes.dev/resources/keps/1432)。

## 想了解更多？

新特性与弃用变更也会在 Kubernetes release notes 中公布。我们会在 [Kubernetes v1.37](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.37.md) 的 CHANGELOG 中正式公布该版本的全部新内容。

Kubernetes v1.37 计划于 **2026 年 8 月 26 日（周三）** 发布。敬请关注后续更新！

你可以查看以下版本的 release notes 中关于变更的公告：

- [Kubernetes v1.36](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.36.md)
- [Kubernetes v1.35](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.35.md)
- [Kubernetes v1.34](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.34.md)
- [Kubernetes v1.33](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.33.md)

## 参与进来

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多 [Special Interest Groups](https://kubernetes.dev/community/community-groups/sigs/)（SIG）。

如果你不知道从哪开始，可以参加我们每月的 [New Contributor Orientations](https://www.kubernetes.dev/docs/orientation/)，我们会讲解社区如何组织项目，并指导你完成第一次贡献。

- 了解如何成为 [Kubernetes Contributor](https://www.kubernetes.dev/docs/guide/)
- 在我们的 [blog](https://kubernetes.io/blog/) 上了解 Kubernetes 正在发生什么
- 加入我们的 [Slack](http://slack.k8s.io/)
- 在 [X](https://x.com/kubernetesio) 上关注我们
- 在 [LinkedIn](https://www.linkedin.com/company/kubernetes/) 上关注我们
- 在 [Bluesky](https://bsky.app/profile/kubernetes.io) 上获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上参与社区讨论
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 [Kubernetes End User Story](https://www.cncf.io/case-studies/)
- 进一步了解 [Kubernetes Release Team](https://github.com/kubernetes/sig-release/tree/master/release-team)

---

## 总结

- **先查有没有踩到弃用点**：`kubectl run -f`、Static Pod 的 `configMapRef`/`secretRef`、`kube-proxy` 的 `ipvs` 模式，这三条在 v1.37 都会开始告警或直接拒绝；其中 `ipvs` 有明确的 v1.40 / v1.43 两级退出时间，够时间规划迁移。
- **SELinuxMount 是这次唯一真正的行为变更**：默认从「递归重打标签」切到「一次挂载一个 context」，只有 `CSIDriver` 声明 `seLinuxMount: true` 时才生效；同一卷被不同标签的 Pod 共享的场景会失败，用 `.spec.seLinuxChangePolicy: Recursive` 兜底，且该行为要到 v1.38 才会锁死。
- **两个 GA 都不带功能变化**：`metrics.k8s.io` 转 GA 只是把九年的 Beta 收尾，`v1beta1` 在弃用策略内继续可用；SELinuxMount 的启用条件也写死在 driver 侧，不会突然改变整个集群的行为。
- **cgroup v1 的倒计时在加速**：`failCgroupV1` 默认 true 从 v1.35 就开始了，`failCgroupV1: false` 只是临时补丁，且 memory QoS、in-place resize 等新能力都只支持 cgroup v2。
- **Volume health monitor 值得提前关注**：它把「存储坏了但没人知道」变成可查询的 status 字段，但 v1.37 是 Alpha 重置版，driver 与使用方都需要各自适配，不要指望开箱即用。
