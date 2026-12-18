# Kubernetes v1.36 抢先看

> 原文标题：Kubernetes v1.36 Sneak Peek
> 原文链接：https://kubernetes.io/blog/2026/03/30/kubernetes-v1-36-sneak-peek/
> 发布日期：2026-03-30
> 原文作者：Chad Crowell、Kirti Goyal、Sophia Ugochukwu、Swathi Rao、Utkarsh Umre

---

## 核心要点

- v1.36 计划于 2026 年 4 月 22 日（周三）发布，包含移除与弃用，同时塞进了数量可观的增强。
- Service 的 `.spec.externalIPs` 从 v1.36 起开始弃用：使用会出告警，计划在 **v1.43** 彻底移除；根源是 [CVE-2020-8554](https://github.com/kubernetes/kubernetes/issues/970760) 那类中间人攻击面。
- `gitRepo` 卷插件自 v1.11 弃用，v1.36 起被**永久禁用且无法重新开启**，因为它可能让攻击者以 root 在节点上执行代码。
- SELinux 卷挂载优化（KEP-1710）转 GA：用 `mount -o context=XYZ` 在挂载时一次性打标签，取代递归重标，Pod 启动更快，但会带来共享卷场景的破坏性变化。
- ServiceAccount token 的外部签名（KEP-740）预计转 stable，`kube-apiserver` 可把签名委托给云 KMS 或 HSM。
- DRA 的两项增强推进：设备 taint/toleration（KEP-5055）进入 beta 且默认可用，可分区设备（KEP-4815）让一块 GPU 拆成多个逻辑单元共享。

## 导读

这是 Kubernetes v1.36 的发布前预览。文章先复述了项目的弃用策略，再点名两个必须提前处理的动作：`externalIPs` 开始弃用、`gitRepo` 卷彻底关闭；随后介绍五项最值得关注的增强——SELinux 卷标签 GA、ServiceAccount token 外部签名 GA、DRA 设备 taint 进入 beta、DRA 可分区设备。需要强调的是，文中所有内容反映的是开发中的状态，发布前仍可能变化，不能当作最终 API 契约使用。对运维团队来说，这篇的价值主要在「升级前的检查清单」而非「新特性速览」。

---

Kubernetes v1.36 将于 2026 年 4 月底到来。这个版本会包含移除和弃用，同时塞进了数量可观的增强。以下是本周期里我们最兴奋的一些特性！

请注意，本文信息反映的是 v1.36 开发的当前状态，发布前仍可能变化。

## Kubernetes API 的移除与弃用流程

Kubernetes 项目对特性的[弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)有完整成文的规定。该策略指出，稳定的 API 只有在同一 API 存在更新的稳定版本时才可被弃用，且各稳定性级别都有最短生命周期。被弃用的 API 已被标记为将在未来版本中移除，它会一直工作到真正移除为止（至少为弃用后一年），但使用时会显示告警。已移除的 API 在当前版本中不再可用，此时你必须迁移到替代方案。

- 正式发布（GA）或稳定 API 版本可以被标记为弃用，但不得在 Kubernetes 的同一个大版本周期内移除。
- Beta 或预发布 API 版本在弃用后必须继续支持 3 个 release。
- Alpha 或实验性 API 版本可以在任意 release 中直接移除，无需提前发布弃用通知；当同一特性已有不同实现就位时，这个过程可能表现为「撤回」。

无论某个 API 被移除是因为特性从 beta 晋级到 stable，还是因为这个 API 本身没有成功，所有移除都遵循这套弃用策略。每当有 API 被移除，迁移方案都会在[弃用指南](https://kubernetes.io/docs/reference/using-api/deprecation-guide/)中说明。

近期体现这一原则的例子是 SIG-Security 于 2026 年 3 月 24 日宣布的 ingress-nginx 项目退役。随着该项目的维护职责被移出，社区被鼓励评估符合当前安全与维护最佳实践的替代 Ingress 控制器。这次交接体现的正是支撑 Kubernetes 本身的同一套生命周期纪律：确保持续演进而不产生突然的中断。

## Ingress NGINX 退役

为了优先保障生态的安全与稳定，Kubernetes SIG Network 与安全响应委员会已于 2026 年 3 月 24 日将 Ingress NGINX 退役。自此之后，该项目不再有新版本、不再修 bug，也不再发布针对已发现安全漏洞的更新。既有 Ingress NGINX 部署会继续工作，Helm chart 和容器镜像等安装产物也仍然可用。

完整细节见[官方退役公告](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/)。

在 v1.36 前后，这些日期决定了你的迁移窗口还剩多少：

![从 ingress-nginx 退役到 externalIPs 计划移除：弃用公告与真正移除之间通常隔了多个 minor 版本，但窗口并不会自动延长。](/images/posts/kubernetes/716-kubernetes-v1-36-sneak-peek/01-timeline.svg)

## Kubernetes v1.36 的弃用与移除

### Service 中 `.spec.externalIPs` 的弃用

Service `spec` 中的 `externalIPs` 字段正在被弃用，这意味着你很快会失去这条把任意 externalIP 快速路由到 Service 的途径。多年来这个字段一直是已知的安全痛点，它使集群流量可被中间人攻击，正如 [CVE-2020-8554](https://github.com/kubernetes/kubernetes/issues/970760) 中所记录。从 Kubernetes v1.36 开始，使用它时会看到弃用告警，完整移除计划在 v1.43。

如果你的 Service 仍然依赖 `externalIPs`，考虑改用 LoadBalancer Service 承接云上托管的入口、用 NodePort 做简单端口暴露，或用 Gateway API 以更灵活、更安全的方式处理外部流量。

该增强的更多细节参见 [KEP-5707: Deprecate service.spec.externalIPs](https://kep.k8s.io/5707)。

### `gitRepo` 卷驱动的移除

gitRepo 卷类型自 v1.11 起就被弃用。从 Kubernetes v1.36 开始，`gitRepo` 卷插件被永久禁用，且无法重新打开。这一改动保护集群免受一个严重安全问题影响：使用 `gitRepo` 可能让攻击者以 root 身份在节点上执行代码。

尽管 `gitRepo` 已被弃用多年、也已推荐了更好的替代方案，在之前的版本中理论上仍可以使用。从 v1.36 起，这条路彻底关闭，因此任何仍然依赖 `gitRepo` 的既有工作负载都需要迁移到受支持的做法，例如 init container 或外部 git-sync 风格的工具。

该增强的更多细节参见 [KEP-5040: Remove gitRepo volume driver](https://kep.k8s.io/5040)。

## Kubernetes v1.36 的重点增强

下面列出的增强很可能包含在即将到来的 v1.36 中。这不是承诺，发布内容仍可能调整。

### 更快的卷 SELinux 打标（GA）

Kubernetes v1.36 把 SELinux 卷挂载优化转为正式可用。这一改动用 `mount -o context=XYZ` 选项取代了递归文件重标，在挂载时就把正确的 SELinux 标签应用到整个卷上。它带来更一致的表现，并减少 SELinux 强制执行系统上的 Pod 启动延迟。

该特性在 v1.28 作为 beta 引入，仅面向 `ReadWriteOncePod` 卷。v1.32 中它获得了指标和一个退出选项（`securityContext.seLinuxChangePolicy: Recursive`），以便发现冲突。如今在 v1.36 它达到 stable 并默认应用于所有卷，Pod 或 CSIDriver 通过 `spec.SELinuxMount` 选择启用。

不过，我们预计该特性会给未来的 Kubernetes 版本带来破坏性变化的风险，因为特权与非特权 Pod 可能混用同一个卷。正确设置 Pod 上的 `seLinuxChangePolicy` 字段与 SELinux 卷标签，是 **Pod 作者的责任**。无论你写的是 Deployment、StatefulSet、DaemonSet，还是包含 Pod 模板的自定义资源，这份责任都在你身上。对这些设置不够留心，在 Pod 共享卷时可能引发一系列问题。

该增强的更多细节参见 [KEP-1710: Speed up recursive SELinux label change](https://kep.k8s.io/1710)。

### ServiceAccount token 的外部签名

作为 beta 特性，Kubernetes 已经支持 ServiceAccount token 的外部签名。这让集群可以对接外部密钥管理系统或签名服务，而不必只依赖内部管理的密钥。

借助该增强，`kube-apiserver` 可以把 token 签名委托给云密钥管理服务或硬件安全模块等外部系统。对于依赖集中式签名基础设施的集群，这提升了安全性、简化了密钥管理。我们预计它会在 Kubernetes v1.36 晋级为 stable（GA）。

该增强的更多细节参见 [KEP-740: Support external signing of service account tokens](https://kep.k8s.io/740)。

### DRA 驱动支持设备 taint 与 toleration

Kubernetes v1.33 引入了对通过 [Dynamic Resource Allocation (DRA)](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/) 管理的物理设备使用 taint 与 toleration 的支持。通常情况下，任何设备都可以被调度使用。而该增强允许 DRA 驱动把设备标记为有 taint，从而确保它们不会被用于调度。另一种方式是，集群管理员可以创建 `DeviceTaintRule`，把符合特定选择条件的设备（例如某个驱动的所有设备）标记为有 taint。这加强了调度控制，有助于确保专用硬件资源只被显式申请它们的工作负载使用。

在 Kubernetes v1.36 中，该特性晋级为 beta，测试更全面，无需特性门控即默认可用，并开放接收用户反馈。

想了解 taint 与 toleration，见 [taints and tolerations](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/)。
该增强的更多细节参见 [KEP-5055: DRA: device taints and tolerations](https://kep.k8s.io/5055)。

### DRA 支持可分区设备

Kubernetes v1.36 通过引入对可分区设备的支持来扩展 Dynamic Resource Allocation (DRA)，允许把单块硬件加速器拆分成多个逻辑单元，在工作负载之间共享。这对 GPU 这类高成本资源尤其有用——把一整个设备只分配给单个工作负载往往导致利用率偏低。

借助该增强，平台团队只需为每个工作负载分配设备中所需的那部分，而不必整块预留，从而提升集群整体效率。这让在同一硬件上运行多个工作负载变得更容易，同时保持隔离与可控，帮助组织从既有基础设施中获取更多价值。

想深入了解该增强，参见 [KEP-4815: DRA Partitionable Devices](https://kep.k8s.io/4815)。

## 想了解更多？

新特性与弃用也会在 Kubernetes 的 release notes 中公布。我们会在这份 release 的 CHANGELOG 里正式宣布 [Kubernetes v1.36](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.36.md) 的新内容。

Kubernetes v1.36 计划于 2026 年 4 月 22 日（周三）发布，敬请关注后续更新！

你也可以查看以下版本的 release notes 了解变更公告：

- [Kubernetes v1.35](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.35.md)
- [Kubernetes v1.34](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.34.md)
- [Kubernetes v1.33](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.33.md)
- [Kubernetes v1.32](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.32.md)
- [Kubernetes v1.31](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.31.md)
- [Kubernetes v1.30](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.30.md)

## 参与进来

参与 Kubernetes 最简单的方式，就是加入与你的兴趣相符的[特别兴趣小组](https://github.com/kubernetes/community/blob/master/siglist.md)（SIG）。有想向 Kubernetes 社区广播的内容？可以在每周的[社区会议](https://github.com/kubernetes/community/tree/master/communication)上发声，也可以通过下面的渠道。感谢你持续不断的反馈与支持。

- 在 Bluesky 上关注 [@kubernetes.io](https://bsky.app/profile/kubernetes.io) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 参与社区讨论
- 加入 [Slack](http://slack.k8s.io/) 上的社区
- 在 [Server Fault](https://serverfault.com/questions/tagged/kubernetes) 或 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解 Kubernetes 正在发生什么
- 进一步了解 [Kubernetes Release Team](https://github.com/kubernetes/sig-release/tree/master/release-team)

> 💡 **译注**：为什么 `externalIPs` 会被弃用，而不是「修好它」？因为 `externalIPs` 的问题不在实现细节，而在语义本身：它允许 Service 声明「某个 IP 属于我」，而 Kubernetes 从不校验这个 IP 是否真的指向本集群节点。任何能创建 Service 的人都能抢占任意 IP，把发往该 IP 的流量劫持到自己的 Pod——这正是 CVE-2020-8554 的核心。修补方案只能是加校验（比如要求 IP 在节点地址范围内），但那会破坏它最初存在的理由：「把外部 IP 快速映射进来」。Kubernetes 的选择是把这条捷径整体判定为设计缺陷，用 LoadBalancer、NodePort、Gateway API 三条各自有清晰所有权边界的路径取代它。这也解释了为什么弃用窗口给到 v1.43——从 v1.36 到 v1.43 有整整七个 minor，足够所有人迁移。

---

## 总结

- **两个必须立刻处理的项**：`Service.spec.externalIPs` 从 v1.36 起告警、v1.43 移除；`gitRepo` 卷从 v1.36 起永久禁用。两者都不是「以后再说」的类型，升级前应先扫一遍集群里有没有在使用。
- **SELinux 卷挂载 GA 是本周期影响面最大的变化**。它把标签应用从事后递归遍历改成挂载时一次性生效，性能收益明显，但会改变「谁能共享同一个卷」的语义，共享卷的 Pod 需要显式设置 `seLinuxChangePolicy`。
- **`gitRepo` 的教训值得记下**：一个从 v1.11 就弃用的特性，靠「技术上还能用」苟活了二十多个版本后终于被硬关。弃用不等于安全，长期依赖已弃用特性等于把升级窗口留给自己埋雷。
- **安全能力的重心在往控制面外移**：ServiceAccount token 外部签名让 kube-apiserver 不再独占密钥，这与云上 KMS / HSM 的集成是同一趋势。
- **DRA 正在从「能分配设备」走向「精细化分配」**：设备 taint 解决「这块设备不该被用」，可分区设备解决「一块设备该被几个人用」，两者合起来才让 GPU 这类昂贵资源的经济性成立。
- **预览稿不是契约**。文中明确写明发布内容可能变化，用它做升级规划可以，用它写代码不行。
