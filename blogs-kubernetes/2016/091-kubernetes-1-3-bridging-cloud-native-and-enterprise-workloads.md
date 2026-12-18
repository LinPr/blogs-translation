# Kubernetes 1.3：打通云原生与企业级工作负载

> 原文标题：Kubernetes 1.3: Bridging Cloud Native and Enterprise Workloads
> 原文链接：https://kubernetes.io/blog/2016/07/kubernetes-1-3-bridging-cloud-native-and-enterprise-workloads/
> 发布日期：2016-07-06
> 原文作者：Aparna Sinha（Google）

---

## 核心要点

- 1.3 是当时最健壮、功能最丰富的一个版本，由 800 多名贡献者共同完成。
- 单集群最大节点数翻倍，同时让集群的自动扩缩更容易：用户不必再预先估算集群规模，交给底层集群按需求响应。
- 新增跨集群联邦服务发现——服务可以部分甚至全部跑在其他集群里，容器与外部客户端仍能以一致方式解析到它。
- 引入 alpha 阶段的 `PetSet`，为数据库、KV 存储这类有状态负载提供重启后不变的 hostname、每容器独立的持久磁盘、组内唯一身份与初始化容器。
- Minikube 让开发者用一条命令在笔记本上起一个与完整集群 API 兼容的本地集群；节点侧原生支持 CNI、把 rkt 接成 kubelet 的一等运行时，并已开始跟进还在定稿的 OCI。
- 新版 Dashboard 覆盖 Deployment、PetSet 等全部工作负载资源的创建与编辑，多数日常交互不必再回 CLI。

## 导读

这篇是 Kubernetes 1.3 的发布公告，回答的问题是：1.3 到底把哪些「不够用」补上了。结论可以压成两条主线——让服务跨越集群、可用区与云的边界连通，以及让更多种类的负载（尤其是有状态服务）能跑进容器。读完你能对得上号：六个亮点分别落在哪个 API 对象或组件上，以及它们在此后生态里的走向。公告本身不展开实现细节，但它给出的清单是理解 2016 年下半年 Kubernetes 能力边界的一个很好的切片。

---

大约两年前，我们正式启动 Kubernetes 项目，目标很朴素：简化分布式系统的管理，把所需的核心技术交给每一个人。社区对这个努力的回应远远超出我们的预期。今天，成千上万的客户、合作伙伴和开发者正在用 Kubernetes 运行生产集群，加入了云原生这场变革。

在 800 多名贡献者的帮助下，我们很高兴地宣布 Kubernetes 1.3 正式可用——这是我们迄今为止最健壮、功能最丰富的一个版本。

随着用户的生产部署不断扩张，我们清楚地听到两个诉求：一是服务要能跨越集群、可用区和云的边界部署；二是更多负载要能跑进容器，包括有状态服务。这个版本里，我们重点解决的就是这两件事，同时让新开发者和企业更容易用 Kubernetes 在大规模下管理分布式系统。

Kubernetes 1.3 的产品亮点包括：跨多个云（含 on-prem）打通服务、支持多种节点类型、内建对有状态服务（比如 KV 存储和数据库）的支持，以及大幅简化在笔记本上的集群搭建与部署。现在，任何规模组织里的开发者都能比以往更容易地构建生产级应用。

## 新增内容

- **更强的规模与自动化** —— 客户希望服务能随应用需求自动扩缩。1.3 里我们让集群的自动扩缩更容易，同时把单集群的最大节点数翻了一倍。客户不必再操心集群大小，可以放手让底层集群自己去响应需求。
- **跨集群联邦服务** —— 客户希望服务能横跨一个或多个（可能是远程的）集群，并且无论从集群内还是集群外都能以一致的方式访问到。跨集群的服务可用性更高、能提供地理分布，也让混合云与多云场景成为可能。Kubernetes 1.3 引入跨集群的服务发现，容器和外部客户端都可以一致地解析到服务，不管这个服务是部分还是全部运行在其他集群里。
- **有状态应用** —— 想把容器用于有状态负载（比如数据库或 KV 存储）的客户，会看到一个全新的 `PetSet` 对象，带有一批 alpha 特性，包括：

  - 跨重启保持不变的永久 hostname
  - 每个容器自动分配持久磁盘，且磁盘的生命周期长于容器本身
  - 组内唯一身份，用于支撑集群化与 leader election
  - 初始化容器（init container），这对启动集群类应用至关重要
- **本地开发的易用性** —— 开发者希望有一条简单的路径学会用 Kubernetes。1.3 里我们推出 [Minikube](https://github.com/kubernetes/minikube)：一条命令，开发者就能在笔记本上起一个本地 Kubernetes 集群，其 API 与完整 Kubernetes 集群兼容。开发者可以在本地测试，准备好之后再推到自己的 Kubernetes 集群。
- **支持 rkt 与容器标准 OCI、CNI** —— Kubernetes 是一个可扩展、模块化的编排平台。Kubernetes 之所以成功，部分原因就是我们坚持让客户用上最适合其环境的最新容器技术。1.3 中原生支持 Container Network Interface（[CNI](https://github.com/containernetworking/cni)）这类正在成形中的标准，也已经朝 Open Container Initiative（[OCI](https://github.com/opencontainers)）迈出了几步——OCI 当时还在定稿中。我们还把 [rkt](https://github.com/coreos/rkt) 引入为 Kubernetes 节点上的另一种容器运行时，rkt 与 kubelet 之间是一等集成。这让 Kubernetes 用户可以用上 rkt 的一些独有特性。
- **更新的 Kubernetes Dashboard UI** —— 客户现在可以用开源 Dashboard 完成与集群的大部分交互，不必非得回到 CLI。更新后的 UI 让用户能控制、编辑和创建所有工作负载资源（包括 Deployment 和 PetSet）。
- 还有更多。完整更新列表见 [GitHub 上的 release notes](https://github.com/kubernetes/kubernetes/releases/tag/v1.3.0)。

> 💡 **译注**：`PetSet` 这个名字只活了很短一段时间——Kubernetes 1.5 把它改名为 `StatefulSet`，理由是「Pet」这个词把有状态服务拟人化了，不利于向「所有负载都该被同等对待」的叙事推进。所以你现在按 `PetSet` 去搜 API 会什么都找不到，老文章里的 `petset.md` 提案文档也只作为历史设计留存。

## 社区

没有 Kubernetes 社区里无数人不知疲倦的付出，这个里程碑不可能实现。我们有 [19 个不同的 Special Interest Group](https://github.com/kubernetes/community/blob/master/README.md#special-interest-groups-sig)，全世界有 100 多场 meetup。Kubernetes 是一个在开放状态下构建的社区项目，社区迄今投入的 233 人年努力，是它真正得以成立的前提。Woot！

> 💡 **译注**：「人年」（person-year）是开源项目衡量投入的常用量纲，233 人年既可以理解成 233 个人干满一年，也可以理解成一个人干 233 年。它刻意避开「多少行代码」「多少个 PR」这类容易注水的指标——代码量会随重构暴涨暴跌，人力投入不会。

## 可用性

Kubernetes 1.3 可从 [get.k8s.io](http://get.k8s.io/) 下载，也可通过托管在 [GitHub](http://github.com/kubernetes/kubernetes) 上的开源仓库获取。想开始使用 Kubernetes，可以试试我们的 [Hello World 应用](https://kubernetes.io/docs/hellonode/)。

想了解项目最新进展，我们鼓励大家[参加每周的社区会议](https://groups.google.com/forum/#!forum/kubernetes-community-video-chat)，或[观看录播的 hangout](https://www.youtube.com/playlist?list=PL69nYSiGNLP1pkHsbPjzAewvMgGUpkCnJ)。

## 联系我们

我们很乐意听到你的声音，也期待看到你参与这个不断成长的社区：

- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stackoverflow](https://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.kubernetes.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

感谢你的支持！

## 总结

- 1.3 的两条主线是「跨边界连通」和「让有状态负载进容器」；前者靠跨集群服务发现，后者靠 PetSet 的稳定身份与持久磁盘。
- 六个亮点里真正会在后续版本里长期留下的是 PetSet（后来成为 StatefulSet）、CNI 原生支持和 Minikube 这三项，其余（联邦服务、rkt 运行时）在后续路线里逐渐被别的方案取代或弱化。
- 公告里的能力大多是 alpha 或刚进主干，字段与语义都还会变；引用具体行为要以对应版本的官方文档为准。
- 一篇发布公告能给出的信息上限就是「有哪些能力」，至于规模翻倍是靠什么做到的，要读同期的性能与可扩展性专题文章。
