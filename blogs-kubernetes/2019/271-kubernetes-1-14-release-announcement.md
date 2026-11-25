# Kubernetes 1.14：Windows 节点生产级支持、kubectl 更新、持久化本地卷 GA

> 原文标题：Kubernetes 1.14: Production-level support for Windows Nodes, Kubectl Updates, Persistent Local Volumes GA
> 原文链接：https://kubernetes.io/blog/2019/03/25/kubernetes-1-14-release-announcement/
> 发布日期：2019-03-25

---

## 核心要点

- Kubernetes 1.14 共包含 **31 项增强**：10 项转为 stable、12 项处于 beta、7 项为全新引入；这是 2019 年的第一个版本。
- **Windows 节点支持从 beta 转为 stable**，支持 Windows Server 2019 工作节点与容器，并支持 Azure-CNI、OVN-Kubernetes、Flannel 等 out-of-tree 网络方案。
- **持久化本地卷（Persistent Local Volumes）GA**：把本地直连存储作为 PV 来源，面向分布式文件系统与数据库这类对性能和成本敏感的负载。
- **kubectl 迎来大改**：文档重写为书籍式独立站点，内建 kustomize（`-k` 标志与 `kustomize` 子命令），插件机制 GA 且简化到与 git 插件类似的体验。
- **PID 限制进入 beta**：默认按 Pod 设置 PID 上限实现 Pod 间隔离，管理员也可通过 node allocatable 预留 PID 实现节点与 Pod 间隔离（alpha）。
- 本次转 stable 的增强数量超过以往任何版本，同时附带 Pod priority/preemption、Pod Readiness Gates、加固默认 RBAC discovery 等更新。

## 导读

这是一篇版本发布公告，回答的是「Kubernetes 1.14 里有什么值得升级的理由」。主线是三个特性转为 GA（Windows 节点、持久化本地卷、kubectl 插件机制）加一个安全特性进入 beta（PID 限制），并给出下载方式、后续五天系列文章的日程、发布团队与社区数据。读完之后你能判断自己关心的能力（Windows 工作负载、本地 SSD 存储、kubectl 工作流、PID 隔离）在 1.14 处于什么成熟度，以及从哪里获取二进制和教程。

---

我们很高兴宣布 Kubernetes 1.14 发布，这是我们在 2019 年的第一个版本。

Kubernetes 1.14 由 **31 项增强**构成：10 项转为 stable、12 项处于 beta、7 项为全新引入。本次发布的主线是可扩展性，以及让 Kubernetes 承载更多类型的工作负载——其中三个主要特性转为正式可用（GA），另有一个重要的安全特性进入 beta。

本次发布中转为 stable 的增强数量超过了此前任何一个 Kubernetes 版本。对用户和运维者来说，这是设定支持预期方面的一个重要里程碑。此外，本版本还有值得注意的 Pod 与 RBAC 增强，将在下文「其他值得注意的特性更新」一节中讨论。

下面深入看本次发布的关键特性：

## Windows 节点的生产级支持

在此之前，Kubernetes 对 Windows 节点的支持一直处于 beta，让许多用户得以试验并看到 Kubernetes 对 Windows 容器的价值。现在 Kubernetes 正式支持把 Windows 节点作为工作节点加入集群并调度 Windows 容器，使庞大的 Windows 应用生态能够利用这一平台的能力。那些同时投资了 Windows 应用与 Linux 应用的企业，不必再为不同工作负载寻找彼此独立的编排器，无论操作系统是什么，都能在部署中获得更高的运维效率。

在 Kubernetes 中启用 Windows 容器的部分关键能力包括：

- 工作节点与容器支持 Windows Server 2019
- 支持 Azure-CNI、OVN-Kubernetes 与 Flannel 等 out-of-tree 网络方案
- 对 Pod、Service 类型、工作负载控制器以及 metrics/quota 的支持得到改进，与 Linux 容器所提供的能力更为接近

> 💡 **译注**：这里的「out-of-tree」指网络插件不随 Kubernetes 主仓库一起编译发布，而是通过 CNI 接口以独立组件的形式实现与升级。这样 Windows 网络栈的演进不必等待 Kubernetes 的发布节奏，插件也可以针对不同云厂商的底层网络单独优化——这正是 1.14 之前 Windows 网络能力滞后的主要原因之一。

## kubectl 的重要更新

**新的 kubectl 文档与 Logo**

kubectl 的文档已被彻底重写，重点放在用声明式 Resource Config 来管理资源。这套文档以书籍的形式发布为一个独立站点，并从 k8s.io 主文档链接过去（地址：<https://kubectl.docs.kubernetes.io>）。

新的 kubectl Logo 与吉祥物（读作 *kubee-cuddle*）展示在新的文档站点上。

**Kustomize 集成**

[kustomize](https://github.com/kubernetes-sigs/kustomize) 的声明式 Resource Config 编写能力现在已进入 kubectl，通过 `-k` 标志（例如用于 `apply`、`get` 等命令）以及 `kustomize` 子命令提供。Kustomize 帮助用户使用 Kubernetes 原生概念来编写和复用 Resource Config。现在用户可以用 `kubectl apply -k dir/` 把带 `kustomization.yaml` 的目录应用到集群，也可以用 `kubectl kustomize dir/` 把定制后的 Resource Config 输出到标准输出而不实际应用。这些新能力记录在新文档 <https://kubectl.docs.kubernetes.io> 中。

kustomize 子命令将继续在 Kubernetes 拥有的 [kustomize](https://github.com/kubernetes-sigs/kustomize) 仓库中开发。最新的 kustomize 特性会以较高的发布频率从独立的 kustomize 二进制（发布在 kustomize 仓库中）获得，并在每次 Kubernetes 发布之前同步更新进 kubectl。

> 💡 **译注**：kustomize 与 Helm 解决的是不同层次的问题——它不做模板渲染，而是基于「基础配置 + 覆盖补丁」做结构化合并，因此产物始终是合法的 Kubernetes 资源，可以用 `kubectl apply` 的声明式语义追踪。把 `-k` 内建进 kubectl 的意义在于：用户不必先安装一个独立工具，就能在原生 kubectl 工作流里复用配置片段。

**kubectl 插件机制转为 Stable**

kubectl 插件机制允许开发者以独立二进制文件的形式发布自己的 kubectl 子命令。这可用于为 kubectl 扩展更高层的能力，以及增加额外的「porcelain」（例如新增一个 `set-ns` 命令）。

插件必须带有 `kubectl-` 名称前缀，并存在于用户的 `$PATH` 中。为了 GA，插件机制已被大幅简化，其体验与 git 插件系统类似。

## 持久化本地卷现已 GA

该特性转为 stable 之后，本地直连存储可以作为持久卷（PV）来源使用。由于性能和成本上的原因，分布式文件系统与数据库是持久化本地存储的主要使用场景。在云厂商上，本地 SSD 的性能优于远程磁盘；在裸金属上，除了性能之外，本地存储通常更便宜，而且对分布式文件系统来说使用本地盘几乎是必需的前提。

## PID 限制进入 Beta

进程 ID（PID）是 Linux 主机上的一种基础资源。在完全不触碰其他任何资源上限的情况下，任务数上限就可能被轻易耗尽，从而导致主机不稳定。管理员需要某种机制来确保用户 Pod 不会引发 PID 耗尽，进而阻止主机上的守护进程（runtime、kubelet 等）运行。此外，还需要确保 Pod 之间的 PID 也受到限制，以使它们对该节点上其他工作负载的影响可控。

管理员可以通过把每个 Pod 的 PID 数量设为默认值来实现 Pod 间 PID 隔离，该能力处于 beta。此外，管理员还可以通过 node allocatable 为用户 Pod 预留一定数量的可分配 PID，以 alpha 形式启用节点与 Pod 之间的 PID 隔离。社区希望在下个版本中把这部分提升到 beta。

> 💡 **译注**：PID 的特殊之处在于它是「隐式」消耗的——线程、fork 风暴、甚至容器里一次失控的构建都可能瞬间占满 `kernel.pid_max`，而 CPU、内存看起来还很空闲。这种资源耗尽不会表现为某个 Pod 变慢，而是整个节点无法创建新进程，因此必须在 cgroup（`pids.max`）层面做隔离，而不是靠应用自律。

## 其他值得注意的特性更新

[Pod priority and preemption](https://github.com/kubernetes/enhancements/issues/564) 让 Kubernetes 调度器优先调度更重要的 Pod；当集群资源不足时，它会驱逐较不重要的 Pod 以腾出空间给更重要的 Pod。重要性由 priority 指定。

[Pod Readiness Gates](https://github.com/kubernetes/enhancements/issues/580) 引入了一个扩展点，用于让外部系统反馈 Pod 是否就绪。

[Harden the default RBAC discovery clusterrolebindings](https://github.com/kubernetes/enhancements/issues/789) 把 discovery 移出默认允许未认证访问的 API 集合，从而改善 CRD 的隐私性以及默认集群整体的安全态势。

## 可用性

Kubernetes 1.14 可在 [GitHub 下载](https://github.com/kubernetes/kubernetes/releases/tag/v1.14.0)。如果要开始使用 Kubernetes，可以查看这些[交互式教程](https://kubernetes.io/docs/tutorials/)。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 轻松安装 1.14。

## 特性博客系列

如果你想更深入地了解这些特性，请在下周回来查看我们的「5 Days of Kubernetes」系列，其中会提供以下特性的详细演练：

- 第 1 天 - Windows Server 容器
- 第 2 天 - 加固默认 RBAC discovery clusterrolebindings
- 第 3 天 - Kubernetes 中的 Pod Priority 与 Preemption
- 第 4 天 - PID 限制
- 第 5 天 - 持久化本地卷

## 发布团队

本次发布得益于数百位在技术与非技术内容上做出贡献的个人的努力。特别感谢由 Google 高级测试工程师 Aaron Crickenberger 领导的[发布团队](https://bit.ly/k8s114-team)。发布团队中的 43 位成员协调了本次发布的诸多方面，从文档到测试、验证以及特性完整性。

随着 Kubernetes 社区的发展，我们的发布流程已成为开源软件协作的一次极佳展示。Kubernetes 仍在快速获得新用户。这种增长形成了正向反馈循环：更多贡献者提交代码，生态更加活跃。Kubernetes 至今已有超过 28,000 位个人贡献者，以及超过 57,000 人的活跃社区。

## 项目活跃度

CNCF 一直在完善 DevStats，这是一个雄心勃勃的项目，用于可视化投入到项目中的种种贡献。[K8s DevStats](https://devstats.k8s.io) 展示了主要公司贡献者的贡献构成，以及一整套预置报表，覆盖从个人贡献者到 pull request 生命周期时间等各方面。过去一年平均来看，每月有 381 家不同公司和超过 2,458 位个人为 Kubernetes 做出贡献。想进一步了解 Kubernetes 项目与社区的整体活跃度，可以[查看 DevStats](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=m&var-repogroup_name=All)。

## 用户案例

成熟的全球化组织正在大规模地把 [Kubernetes 用于生产](https://kubernetes.io/case-studies/)。社区近期发布的用户故事包括：

- **NetEase** 迁移到 [Kubernetes 后研发效率提升](https://www.cncf.io/netease-case-study/)超过 100%，部署效率提升 280%。
- **VSCO** 发现迁移到持续集成、容器化与 Kubernetes 之后，[交付速度大幅提升](https://www.cncf.io/blog/2019/02/20/how-vsco-saved-with-kubernetes/)。对典型服务而言，从代码完成到在真实基础设施上部署进生产的时间从 1–2 周缩短到 2–4 小时。
- **NAV** 迁移到 [Kubernetes 后为公司节省了 50% 的基础设施成本](https://www.cncf.io/blog/2019/03/21/nav-saved-the-company-50-in-infrastructure-costs-with-kubernetes/)，每日部署次数从 10 次增加到 50 次（5 倍），资源利用率从 1% 提升到 40%。

Kubernetes 是否正在帮助你的团队？欢迎向社区[分享你的故事](https://docs.google.com/a/google.com/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)。

## 生态更新

- Kubernetes 正在 CNCF 下[参与 GSoC 2019](https://summerofcode.withgoogle.com/organizations/5638078861934592/)。2019 年的完整项目想法列表可在 [CNCF 的 GitHub 页面](https://github.com/cncf/soc#project-ideas)查看。
- [CNCF 2018 年度报告](https://www.cncf.io/cncf-annual-report-2018/)回顾了 Kubernetes 与基金会的发展、社区参与、生态工具、测试一致性项目、KubeCon 等情况。
- [KubeCon + CloudNativeCon North America 2018](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-north-america-2018/) 的 8,000 名参会者中，73% 是首次参加 KubeCon，这凸显了 Kubernetes 与云原生技术的巨大增长与新兴趣。会议透明度[报告](https://events.linuxfoundation.org/wp-content/uploads/2019/02/KCCNC-NA-18-Report.pdf)。

## KubeCon

全球最大的 Kubernetes 聚会 KubeCon + CloudNativeCon 将于 2019 年 5 月 20–23 日来到[巴塞罗那](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-europe-2019/)，并于 2019 年 6 月 24–26 日来到[上海](https://www.lfasiallc.com/events/kubecon-cloudnativecon-china-2019/)（与 Open Source Summit 同场举办）。这些会议将包含技术演讲、案例研究、开发者深入解析、沙龙等丰富内容！[立即注册](https://www.cncf.io/community/kubecon-cloudnativecon-events/)！

## 网络研讨会

欢迎在 4 月 23 日太平洋时间上午 10 点参加 Kubernetes 1.14 发布团队的分享，了解本次发布的主要特性。在[这里](https://zoom.us/webinar/register/WN_ViJ0aL4ARiCM15i6erX-pA)注册。

## 参与进来

参与 Kubernetes 最简单的方式是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）。有想向 Kubernetes 社区广播的内容？欢迎在我们的每周[社区会议](https://github.com/kubernetes/community/tree/master/communication)以及下面的渠道分享你的声音。

感谢你持续的反馈与支持。

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Discuss](https://discuss.kubernetes.io/) 上加入社区讨论
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上加入社区
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)

---

## 总结

- **成熟度信号**：31 项增强里有 10 项转 stable，是当时历史上最多的一次；判断某个能力能否上生产，应看它是否已在 release notes 中标注为 stable，而不是看它出现在哪个版本。
- **Windows 节点 GA 的实际含义**：可以正式把 Windows 工作节点加入既有集群并调度 Windows 容器，主控组件仍然跑在 Linux 上——不需要为 Windows 单独建一套控制平面。
- **持久化本地卷的适用边界**：本地盘带来性能与成本优势，但数据与节点生命周期绑定；分布式文件系统和数据库靠自身的多副本机制兜底，普通有状态应用直接套用会丢数据。
- **kubectl 工作流变化**：`kubectl apply -k dir/` 与 `kubectl kustomize dir/` 让配置复用不再依赖外部工具；插件机制 GA 后，扩展 kubectl 只需 `kubectl-` 前缀的二进制放进 `$PATH`。
- **容易踩的坑**：PID 限制在 1.14 只做到 Pod 间隔离的 beta，节点级预留仍是 alpha；升级后若发现某些 Pod 反复重启，先检查 `pids.max` 是否过紧，而不是先怀疑应用崩溃。
- 一句话概括：1.14 把「Windows 工作负载、本地高性能存储、kubectl 扩展性」三件事同时推到了可放心使用的成熟度。
