# Kubernetes 1.23：下一片边疆

> 原文标题：Kubernetes 1.23: The Next Frontier
> 原文链接：https://kubernetes.io/blog/2021/12/07/kubernetes-1-23-release-announcement/
> 发布日期：2021-12-07
> 原文作者：Kubernetes 1.23 Release Team

---

## 核心要点

- Kubernetes 1.23 包含 **47 个增强**：11 个转 stable、17 个进入 beta、19 个进入 alpha，另有 1 个特性被废弃。
- FlexVolume 正式废弃，官方推荐所有卷驱动改写为 out-of-tree 的 CSI 驱动；klog 专属日志参数也标记为废弃。
- 发布流程达到 [SLSA](https://slsa.dev/) 安全框架 **Level 1**：每次发布生成 provenance attestation，记录 staging 与 release 阶段并校验阶段间的产物交接。
- IPv4/IPv6 双栈网络转 GA 并移除 `IPv6DualStack` feature gate；但集群默认仍是单栈，需显式配置 CNI、Pod 与 Service 的 `.spec.ipFamilyPolicy`。
- `PodSecurity`（PodSecurityPolicy 的替代品）进入 beta 且默认启用；CRI `v1` 成为全项目默认 API，不再支持 `v1` 的运行时回退到 `v1alpha2`。
- v1.23 周期共 16 周（8 月 23 日至 12 月 7 日），来自 **1032 家公司、1084 位个人**的贡献。

## 导读

这是 Kubernetes 1.23 的官方发布公告，也是 2021 年的最后一个版本。它按「主要主题 → 其他更新 → 社区数据」展开：先是几条方向性变化（FlexVolume 退场、软件供应链 SLSA Level 1、双栈 GA、HPA v2 GA、PodSecurity beta、CRI v1 默认），再是长长的毕业清单与发布团队致谢。值得注意的是，这一版的重点不在「加了什么大功能」，而在「把默认值调对」——CRI v1、PodSecurity、结构化日志、SLSA 都属于这类改动。准备升级的读者，请重点看 FlexVolume 与 klog 参数两处废弃。

---

我们很高兴地宣布 Kubernetes 1.23 发布，这是 2021 年的最后一个版本！

本次发布包含 47 个增强：11 个增强已转 stable，17 个增强正在进入 beta，19 个增强正在进入 alpha。此外，1 个特性被废弃。

## 主要主题

### FlexVolume 废弃

FlexVolume 已废弃。out-of-tree 的 CSI 驱动是 Kubernetes 中编写卷驱动的推荐方式。更多信息见[这份文档](https://github.com/kubernetes/community/blob/master/sig-storage/volume-plugin-faq.md#kubernetes-volume-plugin-faq-for-storage-vendors)。FlexVolume 驱动的维护者应实现 CSI 驱动，并把 FlexVolume 的用户迁移到 CSI；FlexVolume 的用户应把工作负载迁移到 CSI 驱动。

### klog 专属参数废弃

为了简化代码库，Kubernetes 1.23 中[若干日志参数被标记为废弃](https://kubernetes.io/docs/concepts/cluster-administration/system-logs/#klog)。实现这些参数的代码将在未来的版本中移除，因此使用它们的用户需要开始用其他方案替换这些废弃参数。

### Kubernetes 发布流程符合软件供应链 SLSA Level 1

Kubernetes 发布现在会生成 provenance attestation（来源证明）文件，描述发布流程的 staging 与 release 阶段。产物在从一个阶段移交到下一个阶段时会被校验。这最后一块补齐了符合 [SLSA 安全框架](https://slsa.dev/)（Supply-chain Levels for Software Artifacts）Level 1 所需的工作。

> 💡 **译注**：SLSA Level 1 的门槛看起来很低——只要求「构建过程有文档、产物可追溯」，但对 Kubernetes 这种多层流水线（源码 → staging → release → 各云厂商镜像）来说，真正难的是**交接处的证明**。以前你能验证「这个 tag 的二进制是不是官方构建的」，却很难回答「它在 staging 到 release 之间有没有被人替换过」。provenance attestation 的价值就是把这个链条上的每一次移交变成可校验的签名记录，这也是后来 sigstore/cosign 那套校验思路的基础。

### IPv4/IPv6 双栈网络转 GA

[IPv4/IPv6 双栈网络](https://github.com/kubernetes/enhancements/tree/master/keps/sig-network/563-dual-stack)转 GA。自 1.21 起，Kubernetes 集群默认就可以支持双栈网络。在 1.23 中，`IPv6DualStack` feature gate 被移除。双栈网络并不是强制的。虽然集群已经能够支持双栈，Pod 与 Service 仍然默认使用单栈。要使用双栈网络，Kubernetes 节点必须有可路由的 IPv4/IPv6 网络接口，必须使用支持双栈的 CNI 网络插件，Pod 必须被配置为双栈，Service 的 `.spec.ipFamilyPolicy` 字段必须设置为 `PreferDualStack` 或 `RequireDualStack`。

### HorizontalPodAutoscaler v2 转 GA

HorizontalPodAutoscaler 的 `autoscaling/v2` 稳定 API 在 1.23 转 GA。HorizontalPodAutoscaler 的 `autoscaling/v2beta2` API 已被废弃。

### 通用临时卷特性转 GA

通用临时卷（generic ephemeral volume）特性在 1.23 转 GA。该特性允许任何支持动态供给的既有存储驱动被用作临时卷，其生命周期绑定到 Pod。卷供给的所有 StorageClass 参数、以及 PersistentVolumeClaim 支持的所有特性都可用。

### 跳过卷属主变更转 GA

为 Pod 配置卷权限与属主变更策略的特性在 1.23 转 GA。它允许用户在挂载时跳过递归的权限变更，从而加快 Pod 启动时间。

### 允许 CSI 驱动选择加入卷属主与权限变更转 GA

允许 CSI 驱动声明支持基于 fsGroup 的权限的特性在 1.23 转 GA。

### PodSecurity 进入 Beta

[PodSecurity](https://kubernetes.io/docs/concepts/security/pod-security-admission/) 进入 Beta。`PodSecurity` 取代已被废弃的 `PodSecurityPolicy` 准入控制器。`PodSecurity` 是一个准入控制器，它根据设置执行级别的特定 Namespace 标签，在 Namespace 中对 Pod 执行 Pod Security Standards。在 1.23 中，`PodSecurity` feature gate 默认启用。

### 容器运行时接口（CRI）v1 成为默认

Kubelet 现在支持 CRI 的 `v1` API，它现在是全项目范围的默认值。如果某个容器运行时不支持 `v1` API，Kubernetes 会回退到 `v1alpha2` 实现。终端用户不需要做任何中间动作，因为 `v1` 与 `v1alpha2` 在实现上没有差异。为了能够继续开发 `v1`，`v1alpha2` 很可能在未来的某个 Kubernetes 版本中被移除。

> 💡 **译注**：CRI `v1` 成为默认是 dockershim 移除那条线的收尾动作：CRI 从 2016 年引入起一直是 `v1alpha2`，长期挂着 alpha 前缀让运行时厂商不敢只实现它。`v1` 一旦稳定，kubelet 与运行时之间的契约才算真正定下来，dockershim 这种「在 kubelet 内部转译 Docker API」的 shim 也就没有存在必要了。文章特意强调 v1 与 v1alpha2「实现上无差异」，意思是这次切换不需要你做任何事——除非你自建了运行时，那就要开始关心 `v1` 的支持了。

### 结构化日志进入 Beta

结构化日志达到了 Beta 里程碑。kubelet 与 kube-scheduler 的大多数日志消息已经完成转换。我们鼓励用户尝试 JSON 输出或解析结构化文本格式，并就尚未解决的问题（例如日志值中多行字符串的处理）提供反馈。

### 调度器支持简化的多点插件配置

kube-scheduler 为 Plugins 增加了一个新的、简化的配置字段，允许在一处启用多个扩展点。新的 `multiPoint` 插件字段旨在为管理员简化大多数调度器配置。通过 `multiPoint` 启用的插件会自动为其实现的每个扩展点注册。例如，一个实现了 Score 与 Filter 扩展的插件可以同时为两者启用。这意味着可以整体启用和禁用插件，而不必手动编辑各个扩展点的设置。由于这些扩展点对大多数用户来说并不相关，现在可以把它们抽象掉。

### CSI Migration 更新

CSI Migration 支持用相应的 CSI 驱动替换既有的 in-tree 存储插件，例如 `kubernetes.io/gce-pd` 或 `kubernetes.io/aws-ebs`。如果 CSI Migration 工作正常，Kubernetes 终端用户不应该察觉到任何差异。迁移之后，Kubernetes 用户仍可通过既有的接口继续使用 in-tree 存储插件的全部功能。

- 在 1.23 中，CSI Migration 特性默认开启，但对 GCE PD、AWS EBS 与 Azure Disk 仍处于 Beta。
- 在 1.23 中，CSI Migration 作为 Alpha 特性引入 Ceph RBD 与 Portworx。

### CRD 的表达式语言校验进入 alpha

从 1.23 开始，CRD 的表达式语言校验处于 alpha。如果 `CustomResourceValidationExpressions` feature gate 被启用，自定义资源将使用 [Common Expression Language（CEL）](https://github.com/google/cel-spec) 的校验规则进行校验。

### 服务端字段校验进入 Alpha

从 1.23 开始，如果启用 `ServerSideFieldValidation` feature gate，用户在请求中发送包含未知或重复字段的 Kubernetes 对象时，会收到来自服务端的警告。在此之前，未知字段以及除最后一个之外的所有重复字段都会被服务端丢弃。

启用该 feature gate 后，我们还引入了 `fieldValidation` 查询参数，让用户可以按请求指定服务端期望的行为。`fieldValidation` 查询参数的合法取值为：

- Ignore（feature gate 关闭时的默认值，与 1.23 之前丢弃/忽略未知字段的行为相同）
- Warn（feature gate 启用时的默认值）
- Strict（请求会以 Invalid Request 错误失败）

### OpenAPI v3 进入 Alpha

从 1.23 开始，如果启用 `OpenAPIV3` feature gate，用户可以为所有 Kubernetes 类型请求 OpenAPI v3.0 规范。OpenAPI v3 力求完全透明，并支持一组在发布 OpenAPI v2 时被丢弃的字段：`default`、`nullable`、`oneOf`、`anyOf`。为提升性能与发现性，每个 Kubernetes group version 会发布独立的规范（位于 `$cluster/openapi/v3/apis/<group>/<version>` 端点），所有 group version 的汇总可以在 `$cluster/openapi/v3` 路径找到。

## 其他更新

### 转为 Stable

- [IPv4/IPv6 双栈支持](https://github.com/kubernetes/enhancements/issues/563)
- [跳过卷属主变更](https://github.com/kubernetes/enhancements/issues/695)
- [TTL After Finished 控制器](https://github.com/kubernetes/enhancements/issues/592)
- [在 CSI Driver 对象中配置 FSGroup 策略](https://github.com/kubernetes/enhancements/issues/1682)
- [通用临时内联卷](https://github.com/kubernetes/enhancements/issues/1698)
- [通过静态分析防止日志泄漏密钥](https://github.com/kubernetes/enhancements/issues/1933)
- [Namespace 作用域的 IngressClass 参数](https://github.com/kubernetes/enhancements/issues/2365)
- [降低 Kubernetes 构建维护成本](https://github.com/kubernetes/enhancements/issues/2420)
- [HPA API 转 GA](https://github.com/kubernetes/enhancements/issues/2702)

### 主要变更

- [API Server 请求的优先级与公平性](https://github.com/kubernetes/enhancements/issues/1040)

### 发布说明

完整的 Kubernetes 1.23 发布细节请看我们的[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.23.md)。

### 可用性

Kubernetes 1.23 可以在 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.23.0) 上下载。想开始使用 Kubernetes，可以看看这些[交互式教程](https://kubernetes.io/docs/tutorials/)，或者用 [kind](https://kind.sigs.k8s.io/) 以 Docker 容器作为「节点」运行本地 Kubernetes 集群。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 轻松安装 1.23。

### 发布团队

本次发布得以实现，靠的是一群极其投入的人，他们作为一支团队走到一起，交付了技术内容、文档、代码，以及每一次 Kubernetes 发布都会涉及的大量其他组件。

非常感谢发布负责人 Rey Lejano 带领我们走过一个成功的发布周期，也感谢发布团队中的其他每一位成员互相支持、如此努力地为社区交付 1.23。

### 发布主题与 logo

**Kubernetes 1.23：下一片边疆（The Next Frontier）**

「The Next Frontier」主题代表 1.23 中新增与毕业的增强特性、Kubernetes 历史上对《星际迷航》的引用，以及发布团队中社区成员的成长。

Kubernetes 有引用《星际迷航》的历史。Kubernetes 在 Google 内部的原始代号是 Project 7，指的是《星际迷航：航海家号》里的 Seven of Nine。当然，Borg 是 Kubernetes 前身的名字。「The Next Frontier」主题延续了《星际迷航》的引用。「The Next Frontier」是两个《星际迷航》标题的融合：《星际迷航 V：终极先锋》（Star Trek V: The Final Frontier）与《星际迷航：下一代》（Star Trek: The Next Generation）。

「The Next Frontier」代表了 SIG Release 章程中的一句话：「确保始终有一群稳定的社区成员来支撑跨越时间的发布流程。」每组建一支发布团队，我们都在用新的发布团队成员壮大社区，而对很多人来说，这是他们在这片开源边疆上的第一次贡献。

参考：<https://kubernetes.io/blog/2015/04/borg-predecessor-to-kubernetes/>
参考：<https://github.com/kubernetes/community/blob/master/sig-release/charter.md>

Kubernetes 1.23 的发布 logo 延续了主题的《星际迷航》引用。每一颗星都是 Kubernetes logo 里的一个舵轮。那艘飞船代表发布团队的集体协作。

logo 由 Rey Lejano 设计。

### 用户亮点

- [最新一期 CNCF 终端用户技术雷达的发现](https://www.cncf.io/announcements/2021/09/22/cncf-end-user-technology-radar-provides-insights-into-devsecops/)以 DevSecOps 为主题。想看完整的细节与结论，请访问[雷达页面](https://radar.cncf.io/)。
- 了解终端用户 [Aegon Life India 如何把核心流程从传统单体迁移到微服务架构](https://www.cncf.io/case-studies/aegon-life-india/)，以转型为领先的数字服务公司。
- 利用多个云原生项目，[Seagate 打造了 edgerX，在边缘运行实时分析](https://www.cncf.io/case-studies/seagate/)。
- 看看 [Zambon 如何与 SparkFabrik 合作，用云原生技术开发 16 个网站](https://www.cncf.io/case-studies/zambon/)，让利益相关者能轻松更新内容，同时保持一致的品牌形象。
- 使用 Kubernetes，[InfluxData 兑现了多云、多区域服务可用性的承诺](https://www.cncf.io/case-studies/influxdata/)，通过构建真正的云抽象层，把 InfluxDB 作为单一应用无缝交付到三大云厂商的多个全球集群。

### 生态更新

- [KubeCon + CloudNativeCon NA 2021](https://www.cncf.io/events/kubecon-cloudnativecon-north-america-2021/) 已于 2021 年 10 月举办，线上线下同时进行。所有演讲[现在都可以点播](https://www.youtube.com/playlist?list=PLj6h78yzYM2Nd1U4RMhv7v88fdiFqeYAP)，想补课的人可以去看！
- [Kubernetes and Cloud Native Essentials 培训与 KCNA 认证现在已开放报名与预约](https://www.cncf.io/announcements/2021/11/18/kubernetes-and-cloud-native-essentials-training-and-kcna-certification-now-available/)。此外还发布了一门新的在线课程 [Kubernetes and Cloud Native Essentials（LFS250）](https://www.cncf.io/announcements/2021/10/13/entry-level-kubernetes-certification-to-help-advance-cloud-careers/)，既为入门级云岗位做准备，也为参加 KCNA 考试做准备。
- [Inclusive Naming Initiative 发布了新的资源](https://www.cncf.io/announcements/2021/10/13/inclusive-naming-initiative-announces-new-community-resources-for-a-more-inclusive-future/)，包括一门 Inclusive Strategies for Open Source（LFC103）课程、语言评估框架（Language Evaluation Framework）与实施路径（Implementation Path）。

### 项目活跃度

[CNCF K8s DevStats](https://k8s.devstats.cncf.io/d/12/dashboards?orgId=1&refresh=15m) 项目汇总了许多与 Kubernetes 及各子项目活跃度相关的有趣数据点。从个人贡献到参与贡献的公司数量都在其中，它展示了演进这个生态所投入努力的深度与广度。

在为期 16 周的 v1.23 发布周期中（8 月 23 日至 12 月 7 日），我们看到来自 [1032 家公司](https://k8s.devstats.cncf.io/d/9/companies-table?orgId=1&var-period_name=v1.22.0%20-%20now&var-metric=contributions)和 [1084 位个人](https://k8s.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1&var-period_name=v1.22.0%20-%20now&var-metric=contributions&var-repogroup_name=Kubernetes&var-country_name=All&var-companies=All&var-repo_name=kubernetes%2Fkubernetes)的贡献。

### 活动更新

- [KubeCon + CloudNativeCon China 2021](https://www.lfasiallc.com/kubecon-cloudnativecon-open-source-summit-china/) 就在本月举行，12 月 9 日至 11 日。去年暂停一次之后，今年活动将在线举办，包含 105 个议题。活动日程见[这里](https://www.lfasiallc.com/kubecon-cloudnativecon-open-source-summit-china/program/schedule/)。
- KubeCon + CloudNativeCon Europe 2022 将于 2022 年 5 月 4–7 日在西班牙瓦伦西亚举行！关于会议与注册的更多信息见[活动网站](https://events.linuxfoundation.org/archive/2021/kubecon-cloudnativecon-europe/)。
- Kubernetes Community Days 在巴基斯坦、巴西、成都与澳大利亚都有即将举办的活动。

### 即将举行的发布网络研讨会

请在 2022 年 1 月 4 日加入 Kubernetes 1.23 发布团队的成员，了解本次发布的主要特性，以及废弃与移除内容，帮助规划升级。更多信息与注册请访问 CNCF Online Programs 站点上的[活动页面](https://community.cncf.io/e/mrey9h/)。

### 参与其中

参与 Kubernetes 最简单的方式是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。有想向 Kubernetes 社区广播的内容？在每周的[社区会议](https://github.com/kubernetes/community/tree/master/communication)上，或通过以下渠道发声：

- 在 [Kubernetes Contributors](https://www.kubernetes.dev/) 网站了解如何为 Kubernetes 做贡献
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上参与社区讨论
- 在 [Slack](http://slack.k8s.io/) 上加入社区
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 正在发生的事
- 了解更多关于 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)

---

## 总结

- **这一版的价值在「默认值」而非「新功能」**：CRI `v1` 成为默认、PodSecurity 默认启用、结构化日志进入 beta、SLSA L1 落地——都是把过去需要手动开启的东西变成默认行为，代价是升级前必须确认自己的配置没有依赖旧的默认。
- **FlexVolume 的死线已经画出**：它进入废弃，CSI 是唯一推荐路径。自研 FlexVolume 驱动的团队现在就该排期改写，因为存量的 FlexVolume 驱动不会有人替你维护。
- **双栈 GA 不等于默认双栈**：`IPv6DualStack` gate 被移除，但 Pod 与 Service 仍默认单栈；要用双栈得同时满足可路由接口、双栈 CNI、Pod 配置与 `.spec.ipFamilyPolicy` 四件事。
- **klog 参数废弃是隐性破坏面**：很多集群的 kubelet 启动参数来自几年前的装机模板，`--logtostderr` 这类参数会在未来版本被删除，升级前应把日志配置迁到 `KubeletConfiguration` 的结构化字段。
- **供应链安全正式进入版本节奏**：provenance attestation 让每次发布的产物可追溯、可校验阶段间交接，这是后续所有「验证官方镜像」实践的基础。
- **一句话概括**：1.23 是「把半成品收尾、把默认值调对」的版本——FlexVolume 与 klog 参数退场，CRI v1、PodSecurity、双栈与 SLSA 转正。
