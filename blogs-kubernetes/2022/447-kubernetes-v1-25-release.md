# Kubernetes v1.25：组合者（Combiner）

> 原文标题：Kubernetes v1.25: Combiner
> 原文链接：https://kubernetes.io/blog/2022/08/23/kubernetes-v1-25-release/
> 发布日期：2022-08-23
> 原文作者：Kubernetes 1.25 Release Team

---

## 核心要点

- Kubernetes v1.25 共包含 40 项增强：15 项进入 Alpha、10 项转入 Beta、13 项转为 Stable，另有 2 项被弃用或移除。
- PodSecurityPolicy 在 v1.25 被彻底移除，接替它的是同版本转为 Stable 的 Pod Security Admission（PSA）。
- 13 项转 Stable 里包含多个基础能力：临时容器（Ephemeral Containers）、cgroups v2、CSI 内联（临时）卷、核心 CSI Migration、NetworkPolicy 的 `endPort`、本地临时存储容量隔离、DaemonSet 支持 `maxSurge`。
- 容器镜像仓库从 `k8s.gcr.io` 迁到 `registry.k8s.io`；kube-proxy 镜像改用 distroless 基础镜像，体积缩小近 50%。
- 新增 KMS v2（`v2alpha1`）API，改用 AES-GCM 加密 DEK；CRD 校验表达式语言（CEL）与 Server-Side Unknown Field Validation 进入 Beta。
- v1.25 开发周期为 14 周（5 月 23 日至 8 月 23 日），来自 1065 家公司、1620 位贡献者参与了该版本。

## 导读

这是 Kubernetes 1.25 的官方发布公告，发布代号 *Combiner*（组合者）。它在传统栏目（主题与 Logo、主要特性、后续更新、社区活动）之外，把"移除"和"转正"放在了同等位置：一边是 PodSecurityPolicy 正式退场、PSP 的接替者 PSA 转 Stable，另一边是 cgroups v2、CSI 内联卷、核心 CSI Migration 这些存量和基础能力的收尾。公告本身不含技术细节，但那份 40 项增强的清单、13 项转 Stable 名单和两项移除，正好是一份升级前需要逐条核对的检查表。想评估升级影响的读者，重点看「主要主题」与「弃用与移除」两节。

---

宣布 Kubernetes v1.25 发布！

本版本共包含 40 项增强。其中 15 项进入 Alpha，10 项转入 Beta，13 项转为 Stable。此外还有两项特性被弃用或移除。

## 发布主题与 Logo

**Kubernetes 1.25：Combiner**

Kubernetes v1.25 的主题是 *Combiner*（组合者）。

Kubernetes 项目本身由许许多多独立组件构成，它们组合起来，才呈现出你今天看到的这个项目。它同样由许多人构建和维护——这些人有着不同的技能、经验、经历和兴趣，他们不只以发布团队的身份，也以全年支撑项目与社区的那些 SIG 的身份，联合在一起。

本次发布，我们想致敬这种协作与开放的精神：它把散布在全球各地、彼此孤立的开发者、文档作者和用户，凝聚成一股足以改变世界的力量。Kubernetes v1.25 包含多达 40 项增强，而它们中的任何一项，离开了我们协同工作时所拥有的力量都不可能存在。

受发布负责人儿子 Albert Song 的启发，Kubernetes v1.25 以你们每一个人命名——无论你选择以何种方式，为最终组合成 Kubernetes 的那股力量贡献自己独特的那一份。

## 新增内容（主要主题）

### PodSecurityPolicy 被移除；Pod Security Admission 转为 Stable

PodSecurityPolicy 最初在 [v1.21 被弃用](https://kubernetes.io/blog/2021/04/06/podsecuritypolicy-deprecation-past-present-and-future/)，随着 v1.25 的发布，它已被移除。为提升可用性所需的改动会引入破坏性变更，因此只能把它移除，换上一个更友好的替代品。这个替代品就是 [Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/)，它在本版本中转为 Stable。如果你目前依赖 PodSecurityPolicy，请按照[迁移到 Pod Security Admission](https://kubernetes.io/docs/tasks/configure-pod-container/migrate-from-psp/) 的说明操作。

> 💡 **译注**：这里说的"为提升可用性所需的改动会引入破坏性变更"，正是 PSP 最终只能被删除而不是被修好的原因。PSP 的 API 已经积累了大量 niche 用例字段（标签、调度、细粒度卷控制等），任何让它更易用的重写都得动这些字段的语义；而 Kubernetes 对已发布 API 的兼容承诺又不允许这么做。于是 SIG Auth 选择了另一条路：保留概念、换掉接口——用命名空间标签 + 三档标准（Privileged / Baseline / Restricted）重新表达"pod 该有多安全"，把旧 API 整体下线。所以升级到 1.25 时，`policy/v1beta1` 的 PodSecurityPolicy 对象不是"被忽略"，而是**不再存在于 API 中**。

### 临时容器（Ephemeral Containers）转为 Stable

[临时容器](https://kubernetes.io/docs/concepts/workloads/pods/ephemeral-containers/)是只在一个已存在的 Pod 内短暂存在的容器。它在排障时特别有用：当你需要检查另一个容器，却因为该容器已崩溃、或其镜像里没有调试工具而无法使用 `kubectl exec` 时，临时容器就是唯一的入口。临时容器在 Kubernetes v1.23 进入 Beta，本版本转为 Stable。

### cgroups v2 支持转为 Stable

距离 Linux 内核把 cgroups v2 API 声明为稳定，已经过去两年多。如今一些发行版已默认使用该 API，Kubernetes 必须支持它，才能继续在这些发行版上运行。相比 cgroups v1，cgroups v2 带来了若干改进，详情参见 [cgroups v2](https://kubernetes.io/docs/concepts/architecture/cgroups/) 文档。cgroups v1 仍会继续得到支持，但这项增强让我们为它最终的弃用与替换做好了准备。

### Windows 支持的改进

- [性能仪表盘](http://perf-dash.k8s.io/#/?jobname=soak-tests-capz-windows-2019)增加了对 Windows 的支持
- [单元测试](https://github.com/kubernetes/kubernetes/issues/51540)增加了对 Windows 的支持
- [一致性测试](https://github.com/kubernetes/kubernetes/pull/108592)增加了对 Windows 的支持
- 为 [Windows Operational Readiness](https://github.com/kubernetes-sigs/windows-operational-readiness) 新建了 GitHub 仓库

### 容器镜像仓库服务从 k8s.gcr.io 迁至 registry.k8s.io

[把容器镜像仓库从 k8s.gcr.io 迁到 registry.k8s.io](https://github.com/kubernetes/kubernetes/pull/109938) 的改动已合入。详情参见[这篇 wiki](https://github.com/kubernetes/k8s.io/wiki/New-Registry-url-for-Kubernetes-%5C%28registry.k8s.io%5C%29)，[公告](https://groups.google.com/a/kubernetes.io/g/dev/c/DYZYNQ_A6_c/m/oD9_Q8Q9AAAJ)也已发送到 kubernetes 开发邮件列表。

> 💡 **译注**：换域名看似只是改个地址，实质是把镜像分发的归属权从"某家云厂商的存储桶"收回到社区自己手里。旧地址 `k8s.gcr.io` 依赖单一云厂商的镜像仓库，拉取流量和配额都受其约束；新地址背后是 CNCF 提供的中立基础设施，可以按地域把拉取请求分发到不同后端。对使用者而言，短期内旧地址仍会重定向，但显式改写成 `registry.k8s.io` 才能避免依赖一条随时可能被撤掉的跳转链——这也是各类离线清单、镜像同步脚本要跟着更新的原因。

### SeccompDefault 转为 Beta

SeccompDefault 转入 beta，详情参见教程[用 seccomp 限制容器的系统调用](https://kubernetes.io/docs/tutorials/security/seccomp/#enable-the-use-of-runtimedefault-as-the-default-seccomp-profile-for-all-workloads)。

### NetworkPolicy 中的 endPort 转为 Stable

[NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/#targeting-a-range-of-ports) 中的 `endPort` 已转为 GA。支持 `endPort` 字段的 NetworkPolicy 实现，现在可以用它指定一个端口范围来应用网络策略。此前，每条 NetworkPolicy 只能针对单个端口。

请注意，`endPort` 字段**必须由 NetworkPolicy 的实现支持**。如果你的实现不支持 `endPort`，而某条 NetworkPolicy 里又写了该字段，那么这条策略会被创建成只覆盖 `port` 字段（单端口）的形态。

### 本地临时存储容量隔离转为 Stable

[本地临时存储容量隔离](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/361-local-ephemeral-storage-isolation)特性转为 GA。它在 1.8 以 alpha 引入，1.10 进入 beta，如今已是稳定特性。它提供了 Pod 之间本地临时存储（例如 `EmptyDir`）的容量隔离：当某个 Pod 对本地临时存储的消耗超过限额时，该 Pod 会被驱逐，从而对共享资源的消耗形成硬性上限。

### 核心 CSI Migration 转为 Stable

[CSI Migration](https://kubernetes.io/blog/2021/12/10/storage-in-tree-to-csi-migration-status-update/#quick-recap-what-is-csi-migration-and-why-migrate) 是 SIG Storage 已经做了好几个版本的持续工作。目标是把 in-tree 卷插件迁移为 out-of-tree 的 CSI 驱动，并最终删除 in-tree 卷插件。[核心 CSI Migration](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/625-csi-migration) 特性转为 GA。GCE PD 与 AWS EBS 的 CSI Migration 同样转为 GA。vSphere 的 CSI Migration 仍处于 beta（但默认开启）。Portworx 的 CSI Migration 转入 Beta（默认关闭）。

### CSI 内联卷（CSI Ephemeral Volume）转为 Stable

[CSI 内联卷](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/596-csi-inline-volumes)特性允许在 Pod 规约里直接声明 CSI 卷，用于临时场景。通过挂载这类卷，可以把任意状态——配置、密钥、身份、变量或类似信息——直接注入 Pod。它在 1.15 作为 alpha 特性引入，如今转为 GA。一些 CSI 驱动已经在使用它，例如 [secret-store CSI driver](https://github.com/kubernetes-sigs/secrets-store-csi-driver)。

### CRD 校验表达式语言转为 Beta

[CRD 校验表达式语言](https://github.com/kubernetes/enhancements/blob/master/keps/sig-api-machinery/2876-crd-validation-expression-language/README.md)转为 beta，它让你可以用 [Common Expression Language（CEL）](https://github.com/google/cel-spec)声明自定义资源该如何校验。请参阅[校验规则](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/#validation-rules)指南。

### 服务端未知字段校验转为 Beta

`ServerSideFieldValidation` 特性门控转为 beta（默认开启）。它允许在 API server 上选择性地触发 schema 校验，在检测到未知字段时报错。这样一来，kubectl 就可以移除客户端校验，同时保持"含未知或非法字段的请求会报错"这一核心行为不变。

### 引入 KMS v2 API

引入 KMS `v2alpha1` API，在性能、密钥轮换和可观测性上带来改进。KMS 数据加密改用 AES-GCM 而非 AES-CBC，以 DEK 加密静态数据（例如 Kubernetes `Secrets`）。无需任何用户操作。使用 AES-GCM 与 AES-CBC 的读取都将继续被允许。更多信息参见[使用 KMS 提供者做数据加密](https://kubernetes.io/docs/tasks/administer-cluster/kms-provider/)指南。

### kube-proxy 镜像改为基于 distroless

在之前的版本里，kube-proxy 容器镜像以 Debian 为基础镜像构建。从本版本开始，镜像改用 [distroless](https://github.com/GoogleContainerTools/distroless) 构建。这一变化让镜像体积缩小近 50%，安装的软件包与文件数量也降到只剩 kube-proxy 完成工作所严格必需的部分。

## 其他更新

### 转为 Stable

本版本共有 13 项增强转为稳定：

- [临时容器（Ephemeral Containers）](https://github.com/kubernetes/enhancements/issues/277)
- [本地临时存储资源管理](https://github.com/kubernetes/enhancements/issues/361)
- [CSI 临时卷（CSI Ephemeral Volumes）](https://github.com/kubernetes/enhancements/issues/596)
- [CSI Migration - 核心](https://github.com/kubernetes/enhancements/issues/625)
- [kube-scheduler ComponentConfig 转为 GA](https://github.com/kubernetes/enhancements/issues/785)
- [CSI Migration - AWS](https://github.com/kubernetes/enhancements/issues/1487)
- [CSI Migration - GCE](https://github.com/kubernetes/enhancements/issues/1488)
- [DaemonSet 支持 maxSurge](https://github.com/kubernetes/enhancements/issues/1591)
- [NetworkPolicy 端口范围](https://github.com/kubernetes/enhancements/issues/2079)
- [cgroups v2](https://github.com/kubernetes/enhancements/issues/2254)
- [Pod Security Admission](https://github.com/kubernetes/enhancements/issues/2579)
- [为 StatefulSet 增加 `minReadySeconds`](https://github.com/kubernetes/enhancements/issues/2599)
- [在 API 准入层面权威地识别 Windows Pod](https://github.com/kubernetes/enhancements/issues/2802)

### 弃用与移除

本版本有两项特性从 Kubernetes 中被[弃用或移除](https://kubernetes.io/blog/2022/08/04/upcoming-changes-in-kubernetes-1-25/)：

- [PodSecurityPolicy 被移除](https://github.com/kubernetes/enhancements/issues/5)
- [GlusterFS 插件从可用的 in-tree 驱动中弃用](https://github.com/kubernetes/enhancements/issues/3446)

### 发布说明

Kubernetes v1.25 发布的完整细节见[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.25.md)。

### 可用性

Kubernetes v1.25 已在 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.25.0) 上可供下载。
想开始使用 Kubernetes，可以看看这些[交互式教程](https://kubernetes.io/docs/tutorials/)，或用 [kind](https://kind.sigs.k8s.io/) 以容器作为"节点"运行本地 Kubernetes 集群。
你也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 轻松安装 1.25。

### 发布团队

Kubernetes 之所以可能，离不开社区的支持、投入与辛勤工作。每个发布团队都由敬业的社区志愿者组成，他们协作构建出许多部件，这些部件组合起来，才是你所依赖的 Kubernetes 版本。这需要来自社区各个角落的人贡献专业技能，从代码本身到文档与项目管理。

我们要感谢整个发布团队，感谢他们为保证我们为社区交付一个可靠的 Kubernetes v1.25 版本而付出的日日夜夜。你们每个人都在其中发挥了作用，而且都做得非常出色。我们还要特别感谢我们无所畏惧的发布负责人 Cici Huang，感谢她为保障我们拥有成功所需的一切所做的工作。

### 用户亮点

- Finleap Connect 运营在受严格监管的环境中。[2019 年，他们有五个月时间为集群内所有服务实现双向 TLS（mTLS），以满足新的欧洲 PSD2 支付指令](https://www.cncf.io/case-studies/finleap-connect/)。
- PNC 希望找到一种方法，自动确保新代码符合安全标准与审计合规要求——取代他们当时那套繁琐的 30 天人工流程。借助 Knative，[PNC 开发了内部工具，自动检查新代码以及对既有代码的改动](https://www.cncf.io/case-studies/pnc-bank/)。
- Nexxiot 需要高可靠、安全、高性能且成本高效的 Kubernetes 集群。[他们选择 Cilium 作为 CNI 来加固集群，并以可靠的 day two 运维支撑弹性网络](https://www.cncf.io/case-studies/nexxiot/)。
- 由于网络保险保单的制定是一个复杂的多步骤流程，At-Bay 希望通过异步的、基于消息的通信模式与设施来改善运营。[他们判断 Dapr 满足了其需求清单，而且远不止于此](https://www.cncf.io/case-studies/at-bay/)。

### 生态更新

- KubeCon + CloudNativeCon North America 2022 将于 2022 年 10 月 24 日至 28 日在美国密歇根州底特律举行！会议信息与注册详见[活动站点](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)。
- KubeDay 系列活动将以 12 月 7 日的 KubeDay Japan 开场！请在[活动站点](https://events.linuxfoundation.org/kubeday-japan/)注册或提交议题。
- 在 [2021 云原生调查](https://www.cncf.io/announcements/2022/02/10/cncf-sees-record-kubernetes-and-container-adoption-in-2021-cloud-native-survey/)中，CNCF 看到了创纪录的 Kubernetes 与容器采用率。可以看看[调查结果](https://www.cncf.io/reports/cncf-annual-survey-2021/)。

### 项目活跃度

[CNCF K8s DevStats](https://k8s.devstats.cncf.io/d/12/dashboards?orgId=1&refresh=15m) 项目汇总了许多与 Kubernetes 及各子项目活跃度相关的有趣数据点。它涵盖从个人贡献到参与贡献的公司数量，能够体现投入这个生态演进的工作在深度与广度上的规模。

在 v1.25 发布周期中（[历时 14 周](https://github.com/kubernetes/sig-release/tree/master/releases/release-1.25)，5 月 23 日至 8 月 23 日），我们收到了来自 [1065 家公司](https://k8s.devstats.cncf.io/d/9/companies-table?orgId=1&var-period_name=v1.24.0%20-%20v1.25.0&var-metric=contributions)和 [1620 位个人](https://k8s.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1&var-period_name=v1.24.0%20-%20v1.25.0&var-metric=contributions&var-repogroup_name=Kubernetes&var-country_name=All&var-companies=All&var-repo_name=kubernetes%2Fkubernetes)的贡献。

## 即将举行的发布网络研讨会

欢迎在 2022 年 9 月 22 日（星期四）太平洋时间上午 10 点至 11 点，与 Kubernetes v1.25 发布团队成员一起了解本版本的主要特性，以及有助于规划升级的弃用与移除项。更多信息与注册请访问[活动页面](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cncf-live-webinar-kubernetes-v125-release/)。

## 参与其中

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。
有想向 Kubernetes 社区广播的内容？可以在我们每周的[社区会议](https://github.com/kubernetes/community/tree/master/communication)上发声，也可以通过下面的渠道：

- 在 [Kubernetes Contributors](https://www.kubernetes.dev/) 网站了解如何为 Kubernetes 做贡献
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 参与社区讨论
- 在 [Slack](http://slack.k8s.io/) 加入社区
- 在 [Server Fault](https://serverfault.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 动态
- 进一步了解 [Kubernetes Release Team](https://github.com/kubernetes/sig-release/tree/master/release-team)

---

## 总结

- **先看两项移除**：PodSecurityPolicy 从 API 中消失，GlusterFS in-tree 驱动被弃用。仍在用 PSP 的集群必须在升级前完成到 PSA 的迁移，否则新创建的 Pod 将失去那层约束。
- **PSP → PSA 是接口替换而非能力降级**：三档标准（Privileged / Baseline / Restricted）由社区维护，新增的安全相关特性会自动反映到标准里；代价是失去了 PSP 那种逐字段定制的灵活性，复杂场景要靠第三方准入控制器补齐。
- **13 项转 Stable 多数是"收尾"**：cgroups v2、核心 CSI Migration、CSI 内联卷、本地临时存储容量隔离都已在集群里跑了多个版本，GA 主要意味着特性门控锁定、可以放心依赖，而不是引入了新行为。
- **升级前要核对的实现侧依赖**：`endPort` 依赖 NetworkPolicy 实现的支持，不支持时策略会静默退化为单端口；`registry.k8s.io` 的迁移则需要同步更新所有离线清单与镜像同步脚本。
- **kube-proxy 镜像缩小近 50%** 是个容易被忽略但影响面很广的变化：distroless 基础镜像去掉了 shell 和包管理器，任何依赖 `kubectl exec` 进 kube-proxy 容器排查问题的运维脚本都会失效。
- 一句话：v1.25 是"组合者"，也是一个以**清理与收尾**为主线的版本——把试用多年的能力扶正，把修不好的旧接口下架。
