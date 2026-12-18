# Kubernetes 1.17：稳定性

> 原文标题：Kubernetes 1.17: Stability
> 原文链接：https://kubernetes.io/blog/2019/12/09/kubernetes-1-17-release-announcement/
> 发布日期：2019-12-09

---

## 核心要点

- Kubernetes 1.17 是 2019 年**第四个也是最后一个**版本，共包含 **22 项增强**：**14 项晋升 stable**、4 项进入 beta、4 项进入 alpha。
- 三大主题是**云厂商标签（cloud provider labels）GA**、**卷快照 Beta**、**CSI migration Beta**，全部围绕「把存储与拓扑抽象做得更稳」。
- 云厂商标签 GA 后，`node.kubernetes.io/instance-type`、`topology.kubernetes.io/region`、`topology.kubernetes.io/zone` 成为稳定契约，仍在用 beta 标签的 pod spec 与自定义控制器应开始迁移。
- 晋升 stable 的 14 项里包含 **Watch Bookmarks**、**kubelet 心跳迁移到 Lease API**、**Service LoadBalancer 的 finalizer 保护**、**Dynamic Maximum Volume Count** 等长期运行稳定性工作。
- 唯一一项「Major Change」是 **IPv4/IPv6 双栈支持**；另外还有 Topology Aware Routing of Services（alpha）与 Windows 的 `RunAsUserName`。
- 发布日期 2019-12-09，发布团队由 Guinevere Saenger 带领，共 **35 人**；当时 Kubernetes 累计贡献者已超过 **39,000 人**、社区规模超过 **66,000 人**。

## 导读

这是 Kubernetes 1.17 的官方发布公告，回答的是「这个版本值不值得升、升了会得到什么」。全篇结构很清晰：先给三个主题——云厂商标签 GA、卷快照 Beta、CSI migration Beta，其中后两个主题把对应特性文章的内容整段搬了进来；再列 14 项晋升 stable 的增强、1 项 major change（IPv6 双栈）和若干 notable features；最后是下载方式、发布团队致谢与参与渠道。对读者来说，前半段是「这一版在存储与拓扑上补了什么」，后半段是「哪些长期存在的稳定性问题终于收了尾」。判断升级价值时，重点看那段 stable 列表，而不是主题段落。

---

我们很高兴地宣布 Kubernetes 1.17 发布，这是我们在 2019 年的第四个也是最后一个版本！Kubernetes v1.17 共包含 22 项增强：14 项已晋升 stable，4 项正在进入 beta，4 项正在进入 alpha。

## 主要主题

### 云厂商标签达到 General Availability

云厂商标签早在 v1.2 就作为 beta 特性加入，v1.17 见证了它的 GA。

### 卷快照晋升 Beta

Kubernetes 卷快照特性在 Kubernetes v1.17 中进入 Beta。它最初以 alpha 形式随 Kubernetes v1.12 引入，随后在 Kubernetes v1.13 又经历了一次带破坏性变更的第二次 alpha。

### CSI Migration Beta

Kubernetes in-tree 存储插件到容器存储接口（CSI）的迁移基础设施在 Kubernetes v1.17 中进入 Beta。CSI migration 最初以 alpha 形式随 Kubernetes v1.14 引入。

## 云厂商标签达到 General Availability

创建节点与卷时，Kubernetes 会根据集群的底层云厂商施加一组标准标签。节点会得到一个表示实例类型的标签。节点与卷都会得到两个描述该资源在云厂商拓扑中位置的标签，通常按可用区（zone）与区域（region）组织。

Kubernetes 组件会用这些标准标签支撑某些特性。例如，调度器会确保 pod 与其申领的卷放在同一个可用区；在为某个 deployment 的 pod 调度时，调度器会优先把它们分散到多个可用区。你也可以在 pod spec 中使用这些标签来配置节点亲和性之类的东西。标准标签让你写出的 pod spec 可以在不同云厂商之间移植。

这些标签在本版本中达到 GA。Kubernetes 组件已更新为同时填充 GA 与 beta 标签，并对两者都作出反应。不过，如果你在 pod spec 中为了节点亲和性等特性使用了 beta 标签，或者在自定义控制器里用了它们，我们建议你开始迁移到新的 GA 标签。新标签的文档见：

- [node.kubernetes.io/instance-type](https://kubernetes.io/docs/reference/labels-annotations-taints/#nodekubernetesioinstance-type)
- [topology.kubernetes.io/region](https://kubernetes.io/docs/reference/labels-annotations-taints/#topologykubernetesioregion)
- [topology.kubernetes.io/zone](https://kubernetes.io/docs/reference/labels-annotations-taints/#topologykubernetesiozone)

> 💡 **译注**：为什么标签 GA 值得单列成一个主题？因为标签是**跨组件的隐式契约**：调度器、PV 的拓扑感知供给、cluster-autoscaler、以及大量第三方控制器都在读同一组 key。beta 到 GA 不是改个名字，而是承诺这些 key 的语义与取值格式从此受 API 稳定性保护。反过来，GA 也意味着旧 beta key 的生命周期进入倒计时——还在写 `failure-domain.beta.kubernetes.io/zone` 的清单，后续版本里会静默地不再匹配。

## 卷快照晋升 Beta

Kubernetes 卷快照特性在 Kubernetes v1.17 中进入 Beta。它最初以 alpha 形式随 Kubernetes v1.12 引入，随后在 Kubernetes v1.13 又经历了一次带破坏性变更的第二次 alpha。本文总结 Beta 版本中的变化。

### 什么是卷快照？

许多存储系统（例如 Google Cloud Persistent Disk、Amazon Elastic Block Storage，以及大量本地部署的存储系统）都提供为持久卷创建「快照」的能力。快照代表卷在某个时间点的副本。快照可以用于供给一个新卷（用快照数据预填充），也可以用于把已有卷恢复到之前的状态（即该快照所代表的状态）。

### 为什么要给 Kubernetes 加卷快照？

Kubernetes 的卷插件系统已经提供了一套强大的抽象，能自动完成块存储与文件存储的供给、挂载与卸载。

支撑这一切的是 Kubernetes 的工作负载可移植性目标：Kubernetes 希望在分布式系统应用与底层集群之间建立一层抽象，使应用不必关心自己运行在哪个具体集群上，应用部署也不需要任何「集群特定」的知识。

Kubernetes Storage SIG 认定快照操作是许多有状态工作负载的关键功能。例如，数据库管理员可能希望在开始一次数据库操作之前先给数据库卷打一个快照。

通过在 Kubernetes API 中提供触发快照操作的标准方式，Kubernetes 用户现在无需绕开 Kubernetes API（手工执行存储系统特有的操作）就能处理这类场景。

反过来，Kubernetes 用户现在可以把快照操作以与集群无关的方式纳入自己的工具链与策略，并且确信无论底层存储是什么，这套东西在任何 Kubernetes 集群上都能工作。

此外，这些 Kubernetes 快照原语充当基础构件，为在 Kubernetes 之上开发更高级、企业级的存储管理能力铺路：其中包括应用级或集群级的备份方案。

你可以在[关于 CSI 卷快照晋升 Beta 的博文](https://kubernetes.io/blog/2019/12/09/kubernetes-1-17-feature-cis-volume-snapshot-beta/)中读到更多。

## CSI Migration Beta

### 为什么要把 in-tree 插件迁移到 CSI？

在 CSI 之前，Kubernetes 已经提供了一套强大的卷插件系统。这些卷插件是「in-tree」的，意思是它们的代码是 Kubernetes 核心代码的一部分，随核心 Kubernetes 二进制一起发布。然而，给 Kubernetes 增加新卷插件支持是件难事。想让 Kubernetes 支持自家存储系统的厂商（哪怕只是修一个已有卷插件的 bug），都被迫去对齐 Kubernetes 的发版流程。此外，第三方存储代码给核心 Kubernetes 二进制带来了可靠性与安全问题，而这些代码对 Kubernetes 维护者来说往往难以测试和维护，某些情况下甚至完全无法测试和维护。在 Kubernetes 中使用容器存储接口解决了这些重大问题。

随着越来越多的 CSI driver 被创建出来并达到生产可用，我们希望所有 Kubernetes 用户都能享受到 CSI 模型的好处。但我们不想通过破坏已有的、已 GA 的存储 API 来强迫用户改动工作负载或配置。前进的道路很清楚——把「in-tree 插件」API 的后端替换成 CSI。

### 什么是 CSI migration？

CSI migration 这项工作让你可以把已有的 in-tree 存储插件（例如 `kubernetes.io/gce-pd` 或 `kubernetes.io/aws-ebs`）替换成对应的 CSI driver。如果 CSI migration 工作正常，Kubernetes 终端用户不应该察觉到任何差异。迁移之后，Kubernetes 用户仍可以继续通过现有接口使用 in-tree 存储插件的全部功能。

当 Kubernetes 集群管理员升级集群并启用 CSI migration 时，已有的有状态部署与工作负载会像往常一样继续运行；但在背后，Kubernetes 把所有存储管理操作（此前指向 in-tree driver）的控制权交给了 CSI driver。

Kubernetes 团队为确保存储 API 的稳定性、以及兑现平滑升级体验的承诺付出了很多努力。这包括细致地梳理所有现有特性与行为，以保证向后兼容和 API 稳定。你可以把它想象成在赛道上飞驰的赛车换轮子。

你可以在[关于 CSI migration 晋升 Beta 的博文](https://kubernetes.io/blog/2019/12/09/kubernetes-1-17-feature-csi-migration-beta/)中读到更多。

## 其他更新

### 晋升 Stable 💯

- [Taint Node by Condition](https://github.com/kubernetes/enhancements/issues/382)
- [Configurable Pod Process Namespace Sharing](https://github.com/kubernetes/enhancements/issues/495)
- [Schedule DaemonSet Pods by kube-scheduler](https://github.com/kubernetes/enhancements/issues/548)
- [Dynamic Maximum Volume Count](https://github.com/kubernetes/enhancements/issues/554)
- [Kubernetes CSI Topology Support](https://github.com/kubernetes/enhancements/issues/557)
- [Provide Environment Variables Expansion in SubPath Mount](https://github.com/kubernetes/enhancements/issues/559)
- [Defaulting of Custom Resources](https://github.com/kubernetes/enhancements/issues/575)
- [Move Frequent Kubelet Heartbeats To Lease Api](https://github.com/kubernetes/enhancements/issues/589)
- [Break Apart The Kubernetes Test Tarball](https://github.com/kubernetes/enhancements/issues/714)
- [Add Watch Bookmarks Support](https://github.com/kubernetes/enhancements/issues/956)
- [Behavior-Driven Conformance Testing](https://github.com/kubernetes/enhancements/issues/960)
- [Finalizer Protection For Service Loadbalancers](https://github.com/kubernetes/enhancements/issues/980)
- [Avoid Serializing The Same Object Independently For Every Watcher](https://github.com/kubernetes/enhancements/issues/1152)

### 重大变更

- [Add IPv4/IPv6 Dual Stack Support](https://github.com/kubernetes/enhancements/issues/563)

### 其他值得注意的特性

- [Topology Aware Routing of Services (Alpha)](https://github.com/kubernetes/enhancements/issues/536)
- [RunAsUserName for Windows](https://github.com/kubernetes/enhancements/issues/1043)

### 可用性

Kubernetes 1.17 已可在 [GitHub 下载](https://github.com/kubernetes/kubernetes/releases/tag/v1.17.0)。想上手 Kubernetes，可以看看这些[交互式教程](https://kubernetes.io/docs/tutorials/)。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 轻松安装 1.17。

### 发布团队

本次发布得益于数百位贡献技术与非技术内容的个人。特别感谢由 Guinevere Saenger 带领的[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.17/release_team.md)。发布团队的 35 位成员协调了本次发布的方方面面，从文档到测试、验证与特性完整性。

随着 Kubernetes 社区不断成长，我们的发布流程已经成为开源软件开发中协作精神的一次绝佳展示。Kubernetes 持续快速获得新用户。这种增长形成了一个正反馈循环：更多贡献者提交代码，造就更有活力的生态。迄今为止，Kubernetes 已有超过 [39,000 位个人贡献者](https://k8s.devstats.cncf.io/d/24/overall-project-statistics?orgId=1)，活跃社区规模超过 66,000 人。

### 网络研讨会

欢迎在 2020 年 1 月 7 日加入 Kubernetes 1.17 发布团队的成员，了解本次发布的主要特性。在[这里](https://zoom.us/webinar/register/9315759188139/WN_kPOZA_6RTjeGdXTG7YFO3A)注册。

### 参与进来

参与 Kubernetes 最简单的方式，是加入与你的兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）。有什么想向 Kubernetes 社区广播的？在每周的[社区会议](https://github.com/kubernetes/community/tree/master/communication)上，以及通过下面的渠道分享你的声音。感谢你一直以来的反馈与支持。

- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上加入社区讨论
- 在 [Slack](http://slack.k8s.io/) 上加入社区
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)

---

## 总结

- **这一版的主线是稳定性，不是新功能**。22 项增强里 14 项直接晋升 stable，占近三分之二；三个主题（云厂商标签、卷快照、CSI migration）也都在补存储与拓扑抽象的欠账。
- **对普通用户最直接的影响来自标签 GA**。如果清单或控制器里还在用 `failure-domain.beta.kubernetes.io/*` 这类 key，现在就该改；新 key 是 `topology.kubernetes.io/region` 与 `topology.kubernetes.io/zone`。
- **对平台团队最直接的影响来自两个存储 Beta**。卷快照默认开启但仍需自装 CRD 与 controller，CSI migration 则默认关闭、需要按云厂商单独打开——两者的「默认状态」正好相反，升级时容易搞混。
- **IPv6 双栈是唯一的 major change**，原文只给出这一条并链接到 KEP-563，没有展开细节；把它当成「网络栈层面的结构性变更」来评估，而不是顺手打开的小开关。
- **stable 列表里的 Watch Bookmarks、Lease API 心跳、finalizer 保护、避免重复序列化**这类条目看起来不起眼，但它们直接决定大规模集群下 apiserver 与 etcd 的负载曲线，属于「升级收益在监控图里、不在 changelog 里」的那一类。
- **判断要不要升的依据**：需要卷快照或正在做云厂商解耦就升 1.17；只是跑无状态服务且不关心拓扑调度，收益主要是那批 stable 的稳定性修复。
