# 深入解读 NSA/CISA 的 Kubernetes 加固指南

> 原文标题：A Closer Look at NSA/CISA Kubernetes Hardening Guidance
> 原文链接：https://kubernetes.io/blog/2021/10/05/nsa-cisa-kubernetes-hardening-guidance/
> 发布日期：2021-10-05
> 原文作者：Jim Angel (Google), Pushkar Joglekar (VMware), Savitha Raghunathan (Red Hat)

---

## 核心要点

- 美国 NSA 与 CISA 于 **2021-08-03** 发布 Kubernetes 加固指南，把威胁来源归为三类：供应链风险、恶意攻击者、内部威胁（管理员/用户/云服务商）。
- 指南强调**网络层隔离**：etcd、controller-manager、scheduler 只需对 API server 可达；外部访问应统一走 API server 端口。
- 建议在**构建时**就以非 root 用户构建镜像，而不是只靠 Pod spec 的 `runAsUser`；Kubernetes 1.22 引入的 user namespace Alpha 特性可降低 root 容器逃逸的影响。
- `readOnlyRootFileSystem` + `tmpfs` 挂载是限制运行时篡改的低成本手段，但会在启动时解压 WAR/JAR 的应用上出问题。
- 把漏洞扫描器做成 admission controller 有三个现实风险：启动延迟不确定、误判（示例中的 `openssl`、distroless + 漏洞 Go 标准库）、以及「有漏洞但无补丁」导致镜像永远无法运行。
- PodSecurityPolicy 自 **v1.21 起废弃**，替代方案是 v1.22 的 **Pod Security Admission**（Alpha），其隔离级别源自 Pod Security Standards，且**只对新建 Pod 生效**。

## 导读

2021 年 8 月，NSA 和 CISA 联合发布了一份 Kubernetes 加固指南，按威胁模型逐层给出配置建议。Kubernetes 博客的三位作者（分别来自 Google、VMware、Red Hat）没有照抄指南，而是挑出其中值得展开的部分做补充：哪些建议在生产里其实很难落地、哪些地方官方文档比指南更新、以及哪些工具能真的帮上忙。文章覆盖了 Pod 隔离（非 root、只读根文件系统、RuntimeClass）、网络安全（NetworkPolicy、CVE-2020-8554）、控制面加固（etcd 证书、kubeconfig、Secrets 外置）和审计日志四块，并给出了对扫描器误报与审计日志粒度的具体判断。

---

#### 免责声明

本文列出的开源工具仅作为示例，绝不代表 Kubernetes 社区或作者的直接推荐。

## 背景

美国国家安全局（NSA）与网络安全和基础设施安全局（CISA）于 2021 年 8 月 3 日发布了 Kubernetes 加固指南（Kubernetes Hardening Guidance）。该指南详述了 Kubernetes 环境面临的威胁，并给出安全配置建议以最小化风险。

本文的各个小节与 NSA/CISA 指南中的章节相对应。缺失的章节被跳过，因为对既有内容能补充的新东西有限。

*注意*：本文不能替代阅读原指南。建议先阅读已发布的指南再往下看，因为下面的内容是补充性的。

**2023 年 11 月更新：**

美国国家安全局（NSA）与网络安全和基础设施安全局（CISA）于 2021 年 8 月发布 Kubernetes 加固指南 1.0 版，并在 2022 年 3 月根据业界反馈更新（1.1 版）。

最新版本的 Kubernetes 加固指南于 2022 年 8 月发布，包含更正与澄清。1.2 版列出了一系列[加固 Kubernetes 集群](https://media.defense.gov/2022/Aug/29/2003066362/-1/-1/0/CTR_KUBERNETES_HARDENING_GUIDANCE_1.2_20220829.PDF)的建议。

## 引言与威胁模型

请注意，NSA/CISA 认为重要的威胁、或者说这份指南的目标读者所认为重要的威胁，可能与其他 Kubernetes 企业用户认为重要的威胁不同。对于关心数据、资源被盗和服务不可用的组织来说，这一节仍然有用。

指南强调了三个入侵来源：

- 供应链风险
- 恶意攻击者
- 内部威胁（管理员、用户或云服务提供商）

[威胁模型](https://en.wikipedia.org/wiki/Threat_model)试图退后一步，不仅审视存在于 Kubernetes 集群边界内的威胁，也审视 Kubernetes 并不管理的基础设施与周边工作负载。

例如，当集群外的一个工作负载与集群共享同一物理网络时，它就能访问 kubelet 以及控制面组件：etcd、controller manager、scheduler 和 API server。因此，指南建议做网络层隔离，把 Kubernetes 集群与那些不需要连到 Kubernetes 控制面节点的其他工作负载分开。具体来说，scheduler、controller-manager、etcd 只需要对 API server 可达。任何来自集群外部的 Kubernetes 交互，都可以通过开放 API server 端口来实现。

这些组件各自使用的端口与协议定义在 Kubernetes 文档的[端口与协议](https://kubernetes.io/docs/reference/ports-and-protocols/)一节中。

> 特别提示：kube-scheduler 与 kube-controller-manager 使用的端口与指南中提到的端口不同

CNCF [云原生安全白皮书 + 地图](https://github.com/cncf/tag-security/tree/main/security-whitepaper)中的[威胁建模](https://cnsmap.netlify.app/threat-modelling)一节，从云原生的视角提供了另一种对 Kubernetes 做威胁建模的思路。

下图把「控制面只对谁可达」这件事画清楚，它是指南里最容易被忽略、也最容易配错的一层：

![控制面组件的最小暴露面：etcd、scheduler、controller-manager 只需对 API server 可达；集群外部访问统一收敛到 API server 端口，而不是把 etcd 或 kubelet 暴露在共享网络上。](/images/posts/kubernetes/402-nsa-cisa-kubernetes-hardening-guidance/01-control-plane-reachability.svg)

## Kubernetes Pod 安全

Kubernetes 默认并不保证同一节点上运行的 Pod 之间有严格的工作负载隔离。不过，指南提供了若干技术来增强现有隔离、并在发生入侵时减小攻击面。

### 「非 root」容器与「无 root」容器引擎

围绕最小权限这一基础安全原则——即只提供需要的权限，不多不少——的若干最佳实践值得再审视一遍。

指南建议在**构建时**设置非 root 用户，而不是依赖在 Pod spec 里运行时设置 `runAsUser`。这是个好实践，也提供了一定程度的纵深防御。例如，如果容器镜像以用户 `10001` 构建，而 Pod spec 在其 `Deployment` 对象里漏掉了 `runAsuser` 字段。这种情况下有几个边缘场景值得了解：

1. 如果构建时定义的用户与 Pod spec 中定义的用户不同，并且某些文件因此不可访问，Pod 可能启动失败。
2. Pod 可能无意间共享用户 ID。即使这些用户 ID 非零，在容器能逃逸到宿主机文件系统的情况下也会有问题。一旦攻击者获得了宿主机文件系统的访问权，他们就能访问所有属于其他不相关的、共享同一 UID 的 Pod 的文件资源。
3. Pod 可能与其他不由 Kubernetes 管理的节点级进程共享用户 ID，例如用于审计、漏洞扫描、遥测的节点级守护进程。威胁与上一条类似：对宿主机文件系统的访问可以让攻击者完全控制这些节点级守护进程，而无需在节点上拥有 root。

不过，这些情况的影响都远不如「以 root 运行的容器能够以 root 用户身份逃逸到宿主机」——后者能让攻击者完全控制工作节点，进而横向移动到其他工作节点或控制面节点。

Kubernetes 1.22 引入了一个[Alpha 特性](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-in-userns/)，它通过 user namespace 专门降低这类以 root 用户运行的控制面组件所带来的影响，把 root 映射为非 root 用户。

这种对 user namespace / 无 root 模式的（[Alpha 阶段](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#feature-stages)）支持在以下容器运行时中可用：

- [Docker Engine](https://docs.docker.com/engine/security/rootless/)
- [Podman](https://developers.redhat.com/blog/2020/09/25/rootless-containers-with-podman-the-basics)

一些发行版支持以无 root 模式运行，例如：

- [kind](https://kind.sigs.k8s.io/docs/user/rootless/)
- [k3s](https://rancher.com/docs/k3s/latest/en/advanced/#running-k3s-with-rootless-mode-experimental)
- [Usernetes](https://github.com/rootless-containers/usernetes)

> 💡 **译注**：为什么「构建时非 root」比「运行时 `runAsUser`」更强？镜像里的 UID 是**镜像自带的属性**，随镜像一起签名、扫描、分发，改不了；而 `runAsUser` 是**部署时的声明**，可以被任何有 Deployment 写权限的人删掉。另外，两者还可能互相打架：镜像内文件属主是 `10001`，运行时却指定 `runAsUser: 20002`，结果就是读不到文件、Pod 起不来——这正是第一个边缘场景。

### 不可变容器文件系统

NSA/CISA 的 Kubernetes 加固指南强调了一个常被忽视的特性 `readOnlyRootFileSystem`，并在[附录 B](https://media.defense.gov/2021/Aug/03/2002820425/-1/-1/1/CTR_KUBERNETES%20HARDENING%20GUIDANCE.PDF#page=42) 给出了可用的示例。这个示例限制了容器在运行时的执行与篡改。之后可以用 `tmpfs` 卷挂载把读写活动限制在少数几个目录里。

然而，有些应用会在运行时修改容器文件系统，比如在容器启动时解压 WAR 或 JAR 文件，启用该特性时可能会遇到问题。要避免这个问题，请考虑在可能的情况下尽量减少运行时对文件系统的修改。

### 构建安全的容器镜像

加固指南还建议在部署时运行扫描器作为 admission controller，以阻止有漏洞或配置错误的 Pod 在集群中运行。理论上这听起来是个好方法，但在实践中落地之前有几个注意事项需要考虑：

- 取决于网络带宽、可用资源和所选的扫描器，扫描一个镜像的漏洞可能耗时不定。这可能导致 Pod 启动变慢或启动时间不可预测，在应用承受峰值负载时可能造成可用性骤降。
- 如果允许或拒绝 Pod 启动的策略是基于不正确或不完整的数据做出的，可能导致若干误报或漏报，例如：
  - 在容器镜像内，`openssl` 包被检测为有漏洞。但应用是用 Golang 写的，TLS 用的是 Go 的 `crypto` 包。因此该漏洞不在代码执行路径上，即使不被修复影响也很小。
  - 在 Debian 基础镜像的 `openssl` 包中检测到一个漏洞。但上游 Debian 社区认为这是一个影响轻微的漏洞，因此没有为它发布补丁修复。这个镜像的所有者现在被卡住了：漏洞无法修复，而集群又因为预定义策略不允许该镜像运行——策略并没有考虑漏洞的修复是否可用。
  - 一个 Golang 应用构建在 [distroless](https://github.com/GoogleContainerTools/distroless) 镜像之上，但它编译时使用的 Golang 版本带有一个有漏洞的[标准库](https://pkg.go.dev/std)。扫描器看不到 golang 版本，只能看到操作系统层的包。所以尽管镜像里包含一个基于有漏洞 golang 构建的应用二进制，它还是允许该 Pod 在集群中运行。

需要明确的是，依赖漏洞扫描器绝对是个好主意，但策略定义应该足够灵活，以允许：

- 通过标签为镜像或漏洞建立例外清单
- 基于漏洞影响用风险评分覆盖严重性等级
- 在构建时应用同样的策略，在可修复漏洞的镜像被部署进 Kubernetes 集群之前就把它拦住

如果集群运行在隔离网络（air-gapped）环境中、而扫描器需要联网更新漏洞数据库，那么可能还需要离线获取漏洞数据库这类特殊考虑。

### Pod 安全策略

自 Kubernetes v1.21 起，[PodSecurityPolicy](https://kubernetes.io/docs/concepts/security/pod-security-policy/) API 及相关特性已被[废弃](https://kubernetes.io/blog/2021/04/06/podsecuritypolicy-deprecation-past-present-and-future/)，但这一节的部分建议在未来几年内仍然适用，直到集群运维者把集群升级到更新的 Kubernetes 版本。

Kubernetes 项目正在为 PodSecurityPolicy 开发替代方案。Kubernetes v1.22 包含一个名为 [Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/) 的 Alpha 特性，旨在强制实施 Pod 之间最低程度的隔离。

Pod Security Admission 内置的隔离级别源自 [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)，后者是指南第 10 页[表 I](https://media.defense.gov/2021/Aug/03/2002820425/-1/-1/1/CTR_KUBERNETES%20HARDENING%20GUIDANCE.PDF#page=17) 中提到的所有组件的超集。

从 PodSecurityPolicy 迁移到 Pod Security Admission 特性的信息见[从 PodSecurityPolicy 迁移到内置 PodSecurity Admission 控制器](https://kubernetes.io/docs/tasks/configure-pod-container/migrate-from-psp/)。

指南中提到的一个在 PodSecurityPolicy 与其替代方案之间保持不变的重要行为是：强制执行其中任何一个都不影响已经在运行的 Pod。无论 PodSecurityPolicy 还是 Pod Security Admission，强制都发生在 Pod 创建阶段。

### 加固容器引擎

有些容器工作负载的可信度低于其他工作负载，但可能需要在同一个集群中运行。在这种情况下，把它们运行在包含加固过的容器运行时、提供更严格 Pod 隔离边界的专用节点上，可以作为一种有用的安全控制手段。

Kubernetes 支持一个名为 [RuntimeClass](https://kubernetes.io/docs/concepts/containers/runtime-class/) 的 API，它在 Kubernetes v1.20 已处于 stable/GA（因此默认启用）阶段。RuntimeClass 让你可以确保需要强隔离的 Pod 被调度到能提供强隔离的节点上。

一些可以与 RuntimeClass 配合使用的第三方项目：

- [kata containers](https://github.com/kata-containers/kata-containers/blob/main/docs/how-to/how-to-use-k8s-with-cri-containerd-and-kata.md#create-runtime-class-for-kata-containers)
- [gvisor](https://gvisor.dev/docs/user_guide/containerd/quick_start/)

正如这里和指南中所讨论的，Kubernetes 内部和周边存在许多特性和工具，可以增强 Pod 之间的隔离边界。基于相关威胁与风险态势，你应该在其中挑选组合，而不是试图套用所有建议。话虽如此，集群级隔离——即把工作负载跑在专用集群里——仍然是最严格的工作负载隔离机制，尽管前面提到的这里与指南中的改进都很有价值。

## 网络隔离与加固

Kubernetes 网络可能很棘手，这一节聚焦于如何保护与加固相关配置。指南把以下内容列为要点：

- 使用 NetworkPolicy 在资源之间创建隔离
- 保护控制面安全
- 加密流量与敏感数据

### 网络策略

可以借助网络插件创建网络策略。为了让用户更容易创建和可视化，Cilium 支持一个[网页 GUI 工具](https://editor.cilium.io)。该网页 GUI 让你创建 Kubernetes NetworkPolicy（通用 API，但仍需要兼容的 CNI 插件），和/或 Cilium 网络策略（CiliumClusterwideNetworkPolicy 与 CiliumNetworkPolicy，只在用 Cilium CNI 插件的集群中生效）。你可以用这些 API 限制 Pod 之间的网络流量，从而最小化攻击面。

另一个值得探究的场景是外部 IP 的使用。某些服务在配置错误时会创建随机外部 IP。攻击者可以利用这个错误配置轻易劫持流量。这个漏洞已在 [CVE-2020-8554](https://www.cvedetails.com/cve/CVE-2020-8554/) 中报告。使用 [externalip-webhook](https://github.com/kubernetes-sigs/externalip-webhook) 可以通过阻止服务使用随机外部 IP 来缓解这个漏洞。[externalip-webhook](https://github.com/kubernetes-sigs/externalip-webhook) 只允许创建不需要外部 IP、或外部 IP 位于管理员指定范围内的服务。

> CVE-2020-8554 - 所有版本的 Kubernetes API server 都允许能创建 ClusterIP 服务并设置 `spec.externalIPs` 字段的攻击者劫持发往该 IP 地址的流量。此外，能 patch LoadBalancer 服务 `status` 的攻击者（`status` 被视为特权操作，通常不应授予用户）也能通过把 `status.loadBalancer.ingress.ip` 设置为类似的值达到同样效果。

### 资源策略

除了配置 ResourceQuota 与限制之外，还要考虑限制给定 Pod 能使用多少进程 ID（PID），并为节点级用途保留一些 PID 以免资源耗尽。应用这些限制的更多细节见[进程 ID 限制与预留](https://kubernetes.io/docs/concepts/policy/pid-limiting/)。

### 控制面加固

下一节，指南覆盖了控制面加固。值得注意的是，从 [Kubernetes 1.20](https://github.com/kubernetes/kubernetes/issues/91506) 起，API server 的不安全端口已被移除。

### Etcd

作为一般规则，etcd server 应配置为只信任签发给 API server 的证书。这能限制攻击面，防止恶意攻击者获取集群访问权。为 etcd 使用独立的 CA 可能是有益的，因为默认情况下它信任根 CA 签发的所有证书。

### Kubeconfig 文件

除了直接指定 token 和证书之外，`.kubeconfig` 还支持通过 auth provider 插件动态获取临时 token。要当心 `kubeconfig` 文件中可能存在的恶意 shell [代码执行](https://banzaicloud.com/blog/kubeconfig-security/)。一旦攻击者获得集群访问权，他们就能窃取 ssh 密钥/secret 乃至更多东西。

### Secrets

Kubernetes [Secrets](https://kubernetes.io/docs/concepts/configuration/secret/) 是把 secret 作为 Kubernetes API 对象管理的原生方式。然而在某些场景下，比如希望所有应用 secret 有单一事实来源、而不论它们是否运行在 Kubernetes 上，可以让 secret 管理与 Kubernetes 松耦合，由 Pod 通过 sidecar 或 init container 消费，尽量少用 Kubernetes Secrets API。

[外部 secret 提供方](https://github.com/external-secrets/kubernetes-external-secrets)与 [csi-secrets-store](https://github.com/kubernetes-sigs/secrets-store-csi-driver) 是 Kubernetes Secrets 的一些替代方案。

## 日志审计

NSA/CISA 指南强调基于日志的监控与告警。要点包括在宿主机层、应用层和云上进行日志记录。在生产环境运行 Kubernetes 时，理解每一层日志由谁负责、谁承担责任很重要。

### Kubernetes API 审计

有一个领域值得更多关注：到底什么应该告警、什么应该被记录。文档在[附录 L：审计策略](https://media.defense.gov/2021/Aug/03/2002820425/-1/-1/1/CTR_KUBERNETES%20HARDENING%20GUIDANCE.PDF#page=55)中给出了一个示例策略，它记录所有 RequestResponse，包括 metadata 与请求/响应体。这对演示有帮助，但对生产环境可能不实用。

每个组织都需要评估自己的威胁模型，构建一个能补足或帮助事件响应排查的审计策略。想一想别人会怎么攻击你的组织，什么审计轨迹能够识别出来。在官方[审计日志文档](https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/#audit-policy)中查看调优审计日志的更高级选项。把审计日志调优到只包含符合你威胁模型的事件至关重要。一个把所有事件都记录在 `metadata` 级别的最小审计策略也可以作为不错的起点。

审计日志配置也可以用 kind 按[这些说明](https://kind.sigs.k8s.io/docs/user/auditing)测试。

### 流式日志与审计

日志对威胁与异常检测很重要。正如文档所述，尽可能接近实时地扫描日志并告警、并在发生入侵时保护日志不被篡改，是最佳实践。反思日志的各个层级、识别 API endpoint 这类关键区域很重要。

Kubernetes API 审计日志可以流式发送到 webhook，[附录 N：Webhook 配置](https://media.defense.gov/2021/Aug/03/2002820425/-1/-1/1/CTR_KUBERNETES%20HARDENING%20GUIDANCE.PDF#page=58)中有示例。使用 webhook 可以成为把日志存到集群之外和/或集中所有审计日志的方法。一旦日志被集中管理，就着手基于关键事件启用告警。同时确保你理解正常活动的基线是什么。

### 告警项识别

尽管指南强调了通知的重要性，但并没有一份可据以告警的通用事件清单。告警需求因你自己的要求与威胁模型而异。示例包括以下事件：

- Pod 的 `securityContext` 发生变化
- admission controller 配置被更新
- 访问某些文件 / URL

### 更多日志相关资源

- [Seccomp Security Profiles and You: A Practical Guide - Duffie Cooley](https://www.youtube.com/watch?v=OPuu8wsu2Zc)
- [TGI Kubernetes 119: Gatekeeper and OPA](https://www.youtube.com/watch?v=ZJgaGJm9NJE)
- [Abusing The Lack of Kubernetes Auditing Policies](https://www.lacework.com/blog/hiding-in-plaintext-sight-abusing-the-lack-of-kubernetes-auditing-policies/)
- [Enable seccomp for all workloads with a new v1.22 alpha feature](https://kubernetes.io/blog/2021/08/25/seccomp-default/)
- [This Week in Cloud Native: Auditing / Pod Security](https://www.twitch.tv/videos/1147889860)

## 升级与应用安全实践

Kubernetes 每年发布三次，所以升级相关的琐事对运行生产集群的人来说是常见问题。除此之外，运维者必须定期升级底层节点的操作系统和运行的应用。这是确保持续获得支持、降低 bug 或漏洞可能性的最佳实践。

Kubernetes 支持最近三个稳定版本。虽然每个 Kubernetes 版本发布前都经过大量测试，但有些团队要等一段时间才愿意跑最新稳定版。无论你运行的是哪个版本，都要确保补丁升级频繁发生或是自动进行。更多信息见[版本偏差](https://kubernetes.io/releases/version-skew-policy/)策略页面。

在考虑如何管理节点操作系统升级时，可以想想临时性节点（ephemeral nodes）。具备销毁和添加节点的能力可以让你的团队更快响应节点问题。此外，拥有能容忍节点不稳定的部署（以及鼓励频繁部署的文化）能让集群升级更容易。

另外值得重申指南中的一点：可以对各个系统组件执行周期性漏洞扫描和渗透测试，以主动寻找不安全的配置与漏洞。

### 查找发布与安全信息

要查找 Kubernetes 最新的支持版本，请参考 <https://k8s.io/releases>，其中包含次版本信息。跟上你的次版本补丁是个好习惯。

如果你在使用托管 Kubernetes 服务，请查找它们的发布文档，并找到它们各自的安全渠道。

---

## 总结

- **威胁模型决定了取舍**：NSA/CISA 关心的是数据窃取、资源盗用、服务不可用，所以建议重心在隔离与审计。如果你更担心内部误操作或成本失控，需要补的是另一套控制，不能照单全收。
- **网络是最便宜的一刀**：把 etcd、scheduler、controller-manager 收敛到只对 API server 可达，收益大、改动小，且不依赖任何 workload 侧配合。这是全文最该先做的一条。
- **纵深防御要分清「构建时」与「运行时」**：非 root 用户写在镜像里比写在 Pod spec 里更难被绕过；`readOnlyRootFileSystem` 也一样，但代价是启动时写文件的应用会挂。
- **扫描器不是策略**：把扫描结果直接当准入判据会撞上「无补丁漏洞」「执行路径外的漏洞」「扫描器看不见的 Go 标准库」三类问题，正确做法是例外清单 + 风险评分 + 构建时左移。
- **PSP 已废弃，替代品只作用于新 Pod**：Pod Security Admission 在 v1.22 还是 Alpha，且与 PSP 一样不回溯已有 Pod，迁移时存量工作负载需要单独重建才能被新策略覆盖。
- **审计日志要调，不要照抄附录**：附录 L 记录所有 RequestResponse 是为了演示，生产环境应先从 metadata 级别的全量策略起步，再按威胁模型收紧。

一句话：这份指南的价值不在「清单有多长」，而在它明确了一个顺序——先把网络边界收紧，再谈 Pod 隔离，最后用审计把「发生过什么」固定下来。
