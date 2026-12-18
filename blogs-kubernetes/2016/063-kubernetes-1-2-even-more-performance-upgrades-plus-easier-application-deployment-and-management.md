# Kubernetes 1.2：又一次性能升级，以及更简单的应用部署与管理

> 原文标题：Kubernetes 1.2: Even more performance upgrades, plus easier application deployment and management
> 原文链接：https://kubernetes.io/blog/2016/03/kubernetes-1-2-even-more-performance-upgrades-plus-easier-application-deployment-and-management/
> 发布日期：2016-03-17
> 原文作者：David Aronchick（Google）

---

## 核心要点

- 单集群规模提升 400%，达到 **1000 节点 / 30000 容器**，这是 1.2 最硬的指标。
- ConfigMap API 把配置从镜像里剥出来，应用在**运行时**拉取配置，同一个镜像可以跨环境复用。
- Beta 版 Deployment API 提供开箱即用的声明式发布：版本管理、多批次并行滚动、聚合所有 Pod 状态、保持可用性、一键回滚。
- 集群管理侧补齐了跨可用区故障转移与多区调度、DaemonSet（每节点恰好一个 Pod）、Ingress（TLS + L7 路由）、Node Drain 优雅下线，以及基于自定义指标的自动伸缩。
- 社区侧：680+ 独立贡献者、每周 400+ PR（比 1.1 增长 50%）、18 个活跃 SIG，并且 Kubernetes 成为 CNCF 接纳的第一个项目；同期上线新 GUI 与重构后的 kubernetes.io。

## 导读

这是一篇发布公告，但它列出的清单恰好是理解 Kubernetes「从能跑到好管」这个转折点的最佳切片：1.2 之前你要自己拼装发布流程、自己处理节点维护、自己接七层流量；1.2 之后这些能力开始以 Beta API 的形式进入主干。读完你能说清 1.2 到底解决了哪几类问题——规模、配置与发布、集群运维、可视化——以及每一类背后对应哪个 API 对象。公告末尾的 roadmap 也预告了 Pet Set、Federation、集群自动伸缩等后续主线。

---

今天，Kubernetes 项目发布了 Kubernetes 1.2。这个版本为构建分布式系统的大型组织带来了显著改进。目前项目已有超过 680 位独立贡献者，这是我们有史以来规模最大的一次发布。

从一开始，我们的使命就是让构建分布式系统变得简单、人人可用。在 Kubernetes 1.2 中，我们通过提升规模、降低延迟，以及整体上简化应用的部署与管理方式，朝这个目标迈出了一大步。现在，各种规模组织里的开发者都能比以往更容易地构建生产级应用。

## 新增内容

- **显著的规模提升**。集群规模提升 400%，单集群可达 1,000 个节点、30,000 个容器。
- **简化的应用部署与管理**。

  - 动态配置（通过 ConfigMap API）让应用在运行时拉取自己的配置，而不必在构建阶段就把它打进镜像里。
  - 开箱即用的 Deployment（通过 Beta 版 Deployment API）让你只声明应用，剩下的交给 Kubernetes。它会处理版本管理、多个同时进行的滚动发布、聚合所有 Pod 的状态、维持应用可用性，以及回滚。
- **自动化的集群管理**：

  - 通过跨可用区（cross-zone）故障转移与多可用区调度提升可靠性
  - 简化的「每节点一个 Pod」类应用（通过 Beta 版 DaemonSet API），让你可以调度一个服务（例如日志采集 agent），在每个节点上运行且仅运行一个 Pod。
  - TLS 与 L7 支持（通过 Beta 版 Ingress API），同时支持用于安全通信的 TLS 和用于基于 HTTP 流量路由的 L7，从而提供一条接入自定义网络环境的直接路径。
  - 优雅节点关停（Graceful Node Shutdown，即 Node Drain）负责把 Pod 迁出节点，让节点能够干净地关机。
  - 自动伸缩的自定义指标：现在支持自定义指标，你可以指定一组信号来驱动 Pod 的自动伸缩。
- **新的 GUI** 让你快速上手，并在一个更易接近、更易发现的界面里提供与 CLI 相同的功能。

![](https://1.bp.blogspot.com/-_xwIlw1gJo4/VusiOuHRzCI/AAAAAAAAA3s/NDN91tgdypQE7iBjzTCWlO7vzfDNt_guw/s1600/k8-1.2-release.png)

- **还有更多**。完整的更新列表见 [GitHub 上的 release notes](https://github.com/kubernetes/kubernetes/releases/tag/v1.2.0)。

## 社区

没有热情而全球化的社区，所有这些改进都不可能实现。势头惊人：我们每周能看到 400 多个 pull request，比上一个 1.1 版本增长了 50%。全世界有 85 个 Kubernetes 相关的 [meetup 组织](http://www.meetup.com/topics/kubernetes/)，几乎每天都有 meetup 和会议在讨论 Kubernetes。我们也看到社区以 Special Interest Group（SIG）的形式深度参与，目前有 18 个活跃 SIG，覆盖从 AWS、OpenStack 到大数据与可扩展性等主题，想参与可以[加入或发起新的 SIG](https://github.com/kubernetes/kubernetes/wiki/Special-Interest-Groups-(SIGs))。最后，我们很自豪 Kubernetes 是第一个被 Cloud Native Computing Foundation（CNCF）接纳的项目，公告详情见[这里](https://cncf.io/news/announcement/2016/03/cloud-native-computing-foundation-accepts-kubernetes-first-hosted-projec-0)。

## 文档

伴随 Kubernetes 1.2，我们在 [kubernetes.io](http://kubernetes.io/) 上重新上线了网站。我们精简了文档贡献流程，你只需要 fork/clone 然后发一个 PR。无论你是在自己的笔记本上、在 github.io 上做 staging，还是看生产环境，站点表现都完全一致。它是一个纯粹的 GitHub Pages 项目：没有脚本，没有插件。

从现在起，我们的文档放在新的仓库：<https://github.com/kubernetes/kubernetes.github.io>

为了进一步吸引你参与贡献，我们同时宣布新的悬赏（bounty）计划。对于每一个你通过已合并的 pull request 解决的「悬赏 bug」，我们按标注金额提供 Google Cloud Platform 服务额度。具体细节请在新仓库里查找[标记为「Bounty」的 bug](https://github.com/kubernetes/kubernetes.github.io/issues?q=is%3Aissue+is%3Aopen+label%3ABounty)。

## 路线图

我们的所有工作都在公开状态下进行。想了解项目最新进展，可以[参加每周的社区会议](https://groups.google.com/forum/#!forum/kubernetes-community-video-chat)或[观看录播的 hangout](https://www.youtube.com/playlist?list=PL69nYSiGNLP1pkHsbPjzAewvMgGUpkCnJ)。按照我们每三到四个月一次大版本的节奏，下面只是[下一个版本及更远期](https://github.com/kubernetes/kubernetes/wiki/Release-1.3)正在开发的部分内容：

- 改进的有状态应用支持（即 Pet Set）
- 集群联邦（Cluster Federation，即 Ubernetes）
- 更多（更多！）性能改进
- 集群内 IAM
- 集群自动伸缩
- 定时任务（Scheduled job）
- 公开的 dashboard，可在多个云厂商上运行夜间测试
- 还有很多很多！

> 💡 **译注**：这里的 Pet Set 在 1.3 正式发布前被改名成 StatefulSet，Ubernetes 则演化为后来的 Federation（联邦）机制；你现在按这两个旧词去搜官方 API 会找不到，原因是改名都发生在 1.2 之后。

Kubernetes 1.2 可从 [get.k8s.io](http://get.k8s.io/) 下载，也可通过托管在 [GitHub](https://github.com/kubernetes/kubernetes) 上的开源仓库获取。想开始使用 Kubernetes，可以试试我们新的 [Hello World 应用](https://kubernetes.io/docs/hellonode/)。

## 联系我们

我们很乐意听到你的声音，也期待看到你参与这个不断成长的社区：

- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stackoverflow](https://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.kubernetes.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

感谢你的支持！

## 总结

- 1.2 的核心叙事是「规模 + 易用」两条线同时推进：规模从 250 节点量级跳到 1000 节点，易用性则靠 ConfigMap 与 Deployment 两个 Beta API 落地。
- 判断一个平台是否「可用于生产」，看的是它有没有把发布、配置、节点维护、七层入口这四件事变成声明式 API；1.2 正好把这四件事凑齐了。
- 这里列出的能力在当时都是 Beta 或刚进入主干，接口与语义在后续版本仍有调整，引用具体字段时要以对应版本的官方文档为准。
- 公告本身不解释实现细节，想理解规模提升是怎么做到的，要读同期那篇关于 1000 节点性能与可扩展性的深入文章。
