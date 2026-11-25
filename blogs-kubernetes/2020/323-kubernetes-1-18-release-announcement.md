# Kubernetes 1.18：打磨与收尾（Fit & Finish）

> 原文标题：Kubernetes 1.18: Fit & Finish
> 原文链接：https://kubernetes.io/blog/2020/03/25/kubernetes-1-18-release-announcement/
> 发布日期：2020-03-25
> 原文作者：Kubernetes 1.18 Release Team

---

## 核心要点

- Kubernetes 1.18 是 2020 年的第一个版本，共包含 38 个增强（Enhancement）：15 个进入 stable，11 个进入 beta，12 个进入 alpha。
- 这是一个 "fit and finish" 版本：大量精力花在打磨已有 beta/stable 特性的体验上，alpha/beta/stable 三档数量几乎持平，说明社区同时在「加固」和「扩容」。
- Topology Manager 升为 beta，让 CPU 与外设（SR-IOV VF、GPU 等）能在同一个 NUMA 节点上对齐，避免多路（multi-socket）机器上的跨节点分配导致延迟敏感应用性能下降。
- Server-side Apply 迎来 Beta 2：1.18 起所有新建对象都会记录 `managedFields`，字段所有权与冲突检测终于覆盖全量对象。
- Ingress 新增 `pathType` 字段（`Exact` / `Prefix` / `ImplementationSpecific`）与 `IngressClass` 资源，取代已废弃的 `kubernetes.io/ingress.class` annotation。
- `kubectl alpha debug` 与 Windows CSI Proxy（alpha）落地，前者基于 ephemeral containers 提供集群内 Pod 调试能力。

## 导读

1.18 的版本名是 "Fit & Finish"，意思是「收尾与打磨」：38 个增强里，stable、beta、alpha 三档分别为 15、11、12 个，几乎三等分。值得关注的是四条主线：Topology Manager 的 NUMA 对齐、Server-side Apply 的字段所有权追踪、Ingress API 的 `pathType`/`IngressClass` 改造，以及基于 ephemeral containers 的 `kubectl alpha debug`。此外还有 15 项特性毕业到 stable，其中 `kubectl diff`、CSI Block 存储、API Server dry run、PVC 克隆、Node-local DNS cache 都会直接改变日常运维的手感。文末还给出了社区数据：上一季度有 641 家公司、6400 多名个人贡献者参与。

---

我们很高兴宣布 Kubernetes 1.18 的发布——这是我们在 2020 年的第一个版本！

Kubernetes 1.18 由 38 个增强组成：15 个增强进入 stable，11 个进入 beta，12 个进入 alpha。

Kubernetes 1.18 是一个 "fit and finish" 版本。我们投入了大量工作来改进 beta 和 stable 特性，确保用户获得更好的体验；同时投入了同等的精力去加入新的开发方向和令人兴奋的新特性，它们承诺会进一步提升用户体验。

alpha、beta、stable 三档的增强数量几乎一样多，这是一项了不起的成就。它说明社区在提升 Kubernetes 可靠性的同时，还在持续扩展它已有的功能——两件事都做得很扎实。

## 主要主题

### Kubernetes Topology Manager 进入 Beta —— 对齐起来！

作为 1.18 的 beta 特性，[Topology Manager](https://github.com/nolancon/website/blob/f4200307260ea3234540ef13ed80de325e1a7267/content/en/docs/tasks/administer-cluster/topology-manager.md) 支持 CPU 与设备（例如 SR-IOV VF）的 NUMA 对齐，让你的工作负载运行在为低延迟优化的环境里。在 Topology Manager 出现之前，CPU Manager 和 Device Manager 各自独立地做资源分配决策；在多路（multi-socket）系统上，这可能产生不理想的分配结果，使延迟敏感型应用性能下降。

### Server-side Apply 推出 Beta 2

Server-side Apply 在 1.16 已升为 Beta，1.18 又推出了第二个 Beta。新版本会跟踪并管理所有新建 Kubernetes 对象各字段的变更，让你知道是谁、在什么时候改动了你的资源。

### 用 IngressClass 扩展 Ingress，并替换一个废弃的 annotation

Kubernetes 1.18 给 Ingress 带来两项重要新增：`pathType` 字段和 `IngressClass` 资源。`pathType` 字段用于指定路径该如何匹配，除了默认的 `ImplementationSpecific` 类型，还新增了 `Exact` 和 `Prefix` 两种路径类型。

`IngressClass` 资源用于描述集群内某一类 Ingress。Ingress 可以通过新增的 `ingressClassName` 字段声明自己关联的 class。这个新资源和新字段取代了已废弃的 `kubernetes.io/ingress.class` annotation。

> 💡 **译注**：把 annotation 升级为正式资源，不只是「形式更规范」。annotation 时代，Ingress Controller 靠一个约定俗成的字符串认领自己的 Ingress，API Server 完全不知道它的存在——写错名字不会报错，只会静默地没有任何 controller 接管。`IngressClass` 成为一等资源后，它可以被 RBAC 管控、被 `kubectl` 校验、被集群级的默认值引用，配置错误才有机会在 apply 阶段暴露。

### SIG-CLI 引入 kubectl alpha debug

SIG-CLI 内部讨论「是否需要调试工具」已经很久了。随着 [ephemeral containers](https://kubernetes.io/docs/concepts/workloads/pods/ephemeral-containers/) 的开发，如何在 `kubectl exec` 之上为开发者提供工具支持变得越来越清晰。新增的 [`kubectl alpha debug` 命令](https://github.com/kubernetes/enhancements/blob/master/keps/sig-cli/20190805-kubectl-debug.md)（它还是 alpha，但非常欢迎你的反馈）让开发者可以方便地在集群内调试 Pod。我们认为这个新增非常有价值：它既能创建一个临时容器，运行在待排查的 Pod 旁边，也能挂到控制台上做交互式排障。

### Kubernetes 引入 Windows CSI 支持（alpha）

适用于 Windows 的 CSI Proxy 的 alpha 版本随 Kubernetes 1.18 一起发布。CSI proxy 让 Windows 上的容器可以执行特权存储操作，从而在 Windows 上启用 CSI Driver。

## 其他更新

### 毕业到 Stable 💯

- [基于污点的驱逐（Taint Based Eviction）](https://github.com/kubernetes/enhancements/issues/166)
- [`kubectl diff`](https://github.com/kubernetes/enhancements/issues/491)
- [CSI 块存储支持](https://github.com/kubernetes/enhancements/issues/565)
- [API Server dry run（试运行）](https://github.com/kubernetes/enhancements/issues/576)
- [在 CSI 调用中传递 Pod 信息](https://github.com/kubernetes/enhancements/issues/603)
- [支持树外（out-of-tree）vSphere Cloud Provider](https://github.com/kubernetes/enhancements/issues/670)
- [为 Windows 工作负载支持 GMSA](https://github.com/kubernetes/enhancements/issues/689)
- [对不可挂载的 CSI 卷跳过 attach](https://github.com/kubernetes/enhancements/issues/770)
- [PVC 克隆](https://github.com/kubernetes/enhancements/issues/989)
- [把 kubectl 包代码迁移到 staging](https://github.com/kubernetes/enhancements/issues/1020)
- [Windows 的 RunAsUserName](https://github.com/kubernetes/enhancements/issues/1043)
- [为 Service 与 Endpoint 增加 AppProtocol](https://github.com/kubernetes/enhancements/issues/1507)
- [扩展 Hugepage 特性](https://github.com/kubernetes/enhancements/issues/1539)
- [重构 client-go 签名以统一 options 与 context 处理](https://github.com/kubernetes/enhancements/issues/1601)
- [节点本地 DNS 缓存](https://github.com/kubernetes/enhancements/issues/1024)

### 重要变更

- [EndpointSlice API](https://github.com/kubernetes/enhancements/issues/752)
- [把 kubectl 包代码迁移到 staging](https://github.com/kubernetes/enhancements/issues/1020)
- [CertificateSigningRequest API](https://github.com/kubernetes/enhancements/issues/1513)
- [扩展 Hugepage 特性](https://github.com/kubernetes/enhancements/issues/1539)
- [重构 client-go 签名以统一 options 与 context 处理](https://github.com/kubernetes/enhancements/issues/1601)

### 发布说明

Kubernetes 1.18 的完整细节请见[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.18.md)。

### 可用性

Kubernetes 1.18 可以在 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.18.0) 下载。想上手 Kubernetes，可以看这些[交互式教程](https://kubernetes.io/docs/tutorials/)，或者用 [kind](https://kind.sigs.k8s.io/) 以 Docker 容器作为 "节点" 在本地跑集群。也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 轻松安装 1.18。

### 发布团队

本次发布得益于数百位贡献者的努力，他们贡献了技术与非技术内容。特别感谢由 Searchable AI 站点可靠性工程师 Jorge Alarcon Ochoa 带领的[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.18/release_team.md)。34 位发布团队成员协调了从文档、测试、验证到特性完整性的方方面面。

随着 Kubernetes 社区不断壮大，我们的发布流程已经成为开源软件开发协作的一个绝佳示范。Kubernetes 的用户数仍在快速增长，这种增长形成了正向反馈循环：更多人提交代码，生态更加繁荣。迄今为止，Kubernetes 已有超过 [40,000 名个人贡献者](https://k8s.devstats.cncf.io/d/24/overall-project-statistics?orgId=1)，活跃社区规模超过 3,000 人。

### 发布 Logo

#### 为什么是 LHC？

LHC（大型强子对撞机）是世界上最大、最强的粒子加速器。它由来自全球的数千名科学家协作建成，目的都是为了推进科学。类似地，Kubernetes 也是一个把来自数百个组织的数千名贡献者联合起来的项目——大家朝着同一个目标努力：全方位改进云计算。"A Bit Quarky" 这个发布代号，是想提醒我们：非常规的想法可以带来巨大改变，保持对多样性的开放心态会帮助我们创新。

#### 关于设计师

Maru Lango 是一位目前常驻墨西哥城的设计师。她的专长是产品设计，但她也喜欢品牌、插画，以及用 CSS + JS 做视觉实验，并积极参与技术与设计社区的多样性工作。在多数社交媒体上你都能用 @marulango 找到她，或者访问她的网站：<https://marulango.com>

### 用户亮点

- Ericsson 正在使用 Kubernetes 和其他云原生技术交付[要求极高的 5G 网络](https://www.cncf.io/case-study/ericsson/)，带来了最高 90% 的 CI/CD 开销节省。
- Zendesk 用 Kubernetes [运行约 70% 的现有应用](https://www.cncf.io/case-study/zendesk/)，并且所有新应用也都构建为运行在 Kubernetes 上，这为应用开发带来了时间节省、更强灵活性和更高交付速度。
- LifeMiles [将基础设施支出降低了 50%](https://www.cncf.io/case-study/lifemiles/)，这得益于迁移到 Kubernetes；同时可用资源容量还翻了一倍。

### 生态更新

- CNCF 公布了[年度调查](https://www.cncf.io/blog/2020/03/04/2019-cncf-survey-results-are-here-deployments-are-growing-in-size-and-speed-as-cloud-native-adoption-becomes-mainstream/)结果，显示 Kubernetes 在生产环境的使用量正在飙升。调查发现，78% 的受访者在生产环境使用 Kubernetes，去年这一比例为 58%。
- CNCF 主办的 "Introduction to Kubernetes" 课程[注册人数突破 100,000](https://www.cncf.io/announcement/2020/01/28/cloud-native-computing-foundation-announces-introduction-to-kubernetes-course-surpasses-100000-registrations/)。

### 项目速度

CNCF 在持续改进 DevStats，这是一个雄心勃勃的项目，用于可视化涌入项目的各式贡献。[K8s DevStats](https://k8s.devstats.cncf.io/d/12/dashboards?orgId=1) 展示了主要公司贡献者的贡献构成，还提供了一整套预置报告，覆盖从个人贡献者到 Pull Request 生命周期时长等各个方面。

上一季度，共有 641 家公司和 6,400 多名个人为 Kubernetes 做出贡献。想了解 Kubernetes 项目和社区的整体速度，可以[看看 DevStats](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=m&var-repogroup_name=All)。

### 活动更新

Kubecon + CloudNativeCon EU 2020 已推迟——最新信息请看[新型冠状病毒更新页面](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/attend/novel-coronavirus-update/)。

### 即将举行的发布网络研讨会

欢迎在 2020 年 4 月 23 日加入 Kubernetes 1.18 发布团队，了解本次发布的主要特性，包括 kubectl debug、Topology Manager、Ingress 升到 V1 以及 client-go。在此注册：<https://www.cncf.io/webinars/kubernetes-1-18/>。

### 参与进来

参与 Kubernetes 最简单的方式，是加入众多与你兴趣相符的[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）。有想向 Kubernetes 社区广播的内容？可以在我们每周的[社区会议](https://github.com/kubernetes/community/tree/master/communication)上发声，也可以通过下面的渠道。感谢你一直以来的反馈与支持。

- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上加入社区讨论
- 在 [Slack](http://slack.k8s.io/) 上加入社区
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 动态
- 了解 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)

---

## 总结

- **版本定位**：1.18 是典型的「打磨版」，38 个增强里 stable/beta/alpha 各占 15/11/12，重点是把已有特性做稳，而不是堆新功能。
- **基础设施层面的关键变化**：Topology Manager 进入 beta，解决了多路机器上 CPU 与设备「各分各的」导致 NUMA 错配的老问题；Server-side Apply Beta 2 让所有新对象都带上 `managedFields`，冲突检测不再有空窗。
- **API 演进**：Ingress 的 `pathType` 与 `IngressClass` 是本次最「会咬人」的变更——旧 annotation 被废弃，存量清单需要迁移；`EndpointSlice API` 与 `CertificateSigningRequest API` 也在本次进入重要变更列表。
- **日常工具链**：`kubectl diff`、`kubectl alpha debug`、API Server dry run 三项直接改善「改之前先看看会发生什么」的能力，建议升级后优先试用。
- **适用边界**：Topology Manager 是 kubelet 级全局开关，策略对整个节点上所有 Pod 生效，不能按 Pod 或容器单独设置——这是 1.18 阶段最重要的限制。
- **一句话**：如果生产集群跑在延迟敏感（NFV、5G、AI 推理）的硬件上，1.18 的 NUMA 对齐值得评估；如果只是常规业务，`IngressClass` 迁移和 `kubectl diff` 带来的收益更直接。
