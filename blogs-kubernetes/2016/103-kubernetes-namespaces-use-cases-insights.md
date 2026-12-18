# Kubernetes Namespace：用例与实践洞察

> 原文标题：Kubernetes Namespaces: use cases and insights
> 原文链接：https://kubernetes.io/blog/2016/08/kubernetes-namespaces-use-cases-insights/
> 发布日期：2016-08-16
> 原文作者：Mike Altarace（Google Cloud Platform）、Daz Wilkin（Google Cloud Platform）

---

## 核心要点

- Namespace 是把一个 Kubernetes 集群逻辑切分成多个「虚拟集群」的手段，让多个用户、团队或应用共享同一集群而不互相干扰。
- 2016 年时 Namespace 只做逻辑分区，**不提供任何强制隔离**：集群里任何用户或资源都能访问其他 Namespace 的资源，所以它只能用在可信域内部。
- 三类典型用法：企业内部按角色分工、按 dev/qa/prod 切分环境、按客户切分非多租户应用；对应的反模式也各有三条。
- 行政区划不能嵌套：Namespace 是扁平的，`my-team.my-org` 这种层级不存在，只能用 `team-org` 这样的单层名字。
- 真正需要硬隔离时，边界应当是**独立集群**，而不是同一集群内的 Namespace；地域分布与按客户计费同样应该交给独立集群或云厂商的 Project 解决。
- 把 Namespace 当版本号用是明确的反模式：版本应由容器镜像与 Deployment 表达，否则 Namespace 会爆炸。

## 导读

这篇 2016 年的文章回答的是「Namespace 到底该拿来干什么、什么时候不该用」。它先用人名与姓氏的比喻讲清 Namespace 的定位——集群内部的姓名作用域，然后给出三类落地场景与企业内的角色分工，最后用相当长的篇幅强调边界：Namespace 不做访问控制，需要安全隔离就得开新集群。读完之后你能拿到一套可操作的判断标准：什么情况下该按 Namespace 切分、切分时容易踩哪三个坑，以及为什么 2016 年的「Namespace 即虚拟集群」其实只是逻辑上的说法。

---

*「谁在一垒，什么在二垒，我不知道在三垒」*

*—— Abbott 与 Costello 的 [Who's on First?](https://www.youtube.com/watch?v=kTcRRaXV-fg)*

**引言**

Kubernetes 是一个包含多个概念的系统。其中许多概念会在 RESTful API 中表现为「对象」（通常也被称为「资源」或「kind」）。[Namespace](https://kubernetes.io/docs/user-guide/namespaces/) 就是其中之一。在 Kubernetes 中，Namespace 是把单个 Kubernetes 集群切分成多个虚拟集群的方式。本文会举例说明我们的客户是如何使用 Namespace 的。

不过先打个比方：Namespace 就像人的姓氏。一个姓氏（比如 Wong）标识一个家庭单元。在 Wong 家族内部，某个成员（比如 Sam Wong）在家里直接叫「Sam」就够了；一旦走出家族、为了避免「哪个 Sam？」的歧义，他就会被称为「Sam Wong」，甚至「旧金山的 Sam Wong」。

Namespace 是一种逻辑分区能力，它让一个 Kubernetes 集群可以被多个用户、多个用户团队，或一个拥有多个应用的用户共用，而无需担心不希望的相互干扰。每个用户、团队或应用都可以存在于自己的 Namespace 中，与其他集群使用者相互隔离，就像自己是集群的唯一使用者一样。（此外，[Resource Quota](https://kubernetes.io/docs/admin/resourcequota/) 提供了把集群资源的一个子集分配给某个 Namespace 的能力。）

除了最琐碎的用法，使用 Namespace 都会带来收益。本文会介绍我们在 Google Cloud Platform 上见到的最常见的 Namespace 用法，但这份清单并不穷尽，我们也很有兴趣了解你遇到的其它例子。

**本文覆盖的用例**

- 企业中围绕 Namespace 的角色与职责
- 切分环境：dev 对 test 对 prod
- 非多租户场景下按客户切分
- 什么时候不要用 Namespace

## 用例一：企业中的角色与职责

典型的企业包含多个业务或技术实体，它们彼此独立运作，同时受企业自身某种上层管控机制的约束。在这样的环境里，只要把与 Kubernetes 相关的角色与职责定义清楚，就能有效地运营 Kubernetes 集群。

下面是我们推荐的一组角色及其职责，它们能让大规模组织里的 Kubernetes 集群管理变得更容易。

- 设计者/架构师角色：这个角色负责定义整体的 Namespace 策略，需要综合考虑产品/地域/团队/成本中心，并决定如何把它们最好地映射到 Kubernetes Namespace。在这类角色上投入，可以避免 Namespace 泛滥和「雪花式」Namespace（每个都长得不一样、无法批量管理）。
- 管理员角色：这个角色对所有 Kubernetes 集群拥有管理员权限。管理员可以创建/删除集群，可以增删节点来扩缩集群。这个角色负责集群的补丁、加固与维护，也负责在组织内不同实体之间实施配额。Kubernetes 管理员负责落实设计者/架构师定义的 Namespace 策略。

这两个角色，加上实际使用集群的开发者，还会从企业的安全团队和网络团队那里获得支持与反馈，涉及安全隔离要求以及 Namespace 如何适配这一模型，或者在网络子网与负载均衡器配置上获得协助。

反模式

1. 缺少集中管控的、彼此孤立的 Kubernetes「孤岛」：如果一开始不在 Kubernetes 管理上建立集中控制结构，最终很可能得到一个「蘑菇农场」式的拓扑——组织内各集群没有定义好的规模/形态/结构。结果是难以管理、风险更高，并且因为资源利用率不足而成本上升。
2. 旧世界的 IT 管控扼杀使用与创新：一种常见的倾向是试图把既有的本地（on-premises）管控措施/流程直接搬到新的动态框架上。这会把这类框架的敏捷性拖垮，抵消掉快速动态部署带来的好处。
3. 万能集群（Omni-cluster）：迟迟不建立 Namespace 管理的结构/机制，结果会长出一个巨大的万能集群，之后很难再把它剥离成更小的使用分组。

## 用例二：用 Namespace 切分开发环境

软件开发团队习惯上会把开发流水线切分成若干个离散单元。这些单元形式各异、叫法不同，但通常会得到一个独立的 dev 环境、一个测试/QA 环境、可能还有一个 staging 环境，最后是生产环境。由此形成的布局非常适合用 Kubernetes Namespace 承载：流水线中的每个环境或阶段都成为一个独立的 Namespace。

上述做法之所以有效，是因为每个 Namespace 都可以被模板化，并镜像到开发周期中的下一个环境，例如 dev->qa->prod。每个 Namespace 在逻辑上是离散的，这让开发团队可以在一个隔离的「development」Namespace 里工作。DevOps（在 Google 最接近的角色叫 [Site Reliability Engineering](https://landing.google.com/sre/interview/ben-treynor.html)，即「SRE」）负责让代码在流水线中迁移，并确保为每个环境分配合适的团队。最终，DevOps 独自对最终的生产环境负责——解决方案在那里交付给终端用户。

在开发周期中应用 Namespace 的一个主要好处是：软件组件（例如微服务/端点）的命名可以在不同环境之间保持不变而不发生冲突。这得益于 Kubernetes Namespace 的隔离：例如 dev 里的 serviceX 在其它所有 Namespace 里都可以继续叫 serviceX；如果确有必要，也可以在 mycluster.com 的 development Namespace 中用全限定名 serviceX.development.mycluster.com 唯一引用它。

反模式

1. 滥用 Namespace 的好处，在开发流水线里造出不必要的环境。也就是说：如果你不做 staging 部署，就不要创建「staging」Namespace。
2. Namespace 过载，例如把所有开发项目都塞进一个巨大的「development」Namespace。既然 Namespace 的目的是分区，那就用它按项目再分一次。因为 Namespace 是扁平的，你可能希望采用类似 projectA-dev、projectA-prod 作为 projectA 的 Namespace。

## 用例三：切分你的客户

假设你是一家咨询公司，希望为每个客户分别管理一套应用，那么 Namespace 提供的分区能力就很契合。你可以为每个客户、每个客户项目或每个客户业务单元创建独立的 Namespace，既保持彼此区分，又不必担心跨项目复用相同的资源名称。

这里有一个重要考量：Kubernetes 目前并不提供跨 Namespace 强制实施访问控制的能力，因此我们建议不要用这种方式开发的对外暴露的应用。

> 💡 **译注**：为什么这条限制如此关键？Namespace 在 2016 年只是一个「名字作用域」，API Server 里的对象路径带上了 namespace 前缀，但鉴权只看请求者的身份与（当时的）ABAC 策略，而 Pod 之间、Pod 到 API 之间的网络流量默认是全通的。也就是说，A 客户的 Pod 完全可以直接访问 B 客户 Service 的 ClusterIP，只要它知道地址。真正把这种访问切断需要 Network Policy（2016 年还是 alpha）或干脆换集群。作者在此处的「不要对外暴露」是一种务实的兜底，而不是架构上的推荐。

反模式

1. 多租户应用并不需要 Kubernetes Namespace 带来的额外复杂度，因为这类应用本身已经在实施分区了。
2. 客户到 Namespace 的映射不一致。比如你拿下了一家全球性大企业的业务，一开始可能只为企业建一个 Namespace，却没考虑到这个客户可能更喜欢进一步切分，比如 BigCorp Accounting 与 BigCorp Engineering。这种情况下，客户的每个部门可能都值得一个 Namespace。

## 什么时候不要用 Namespace

在某些情况下，Kubernetes Namespace 提供不了你需要的隔离。原因可能是地域、计费或安全因素。尽管 Namespace 的逻辑分区有种种好处，但当时并没有能力去**强制**这种分区：Kubernetes 集群中的任何用户或资源都可以访问集群内任何其他资源，与 Namespace 无关。所以，如果你需要保护或隔离资源，最终的 Namespace 就是一个独立的 Kubernetes 集群——在那里你可以套用常规的安全/ACL 管控。

另一个考虑不用 Namespace 的时机，是你想反映地理上分布的部署。如果你希望贴近美国、欧洲和亚洲的客户部署，那么在每个区域本地部署一个 Kubernetes 集群才是推荐做法。

当需要细粒度计费（比如按成本中心或按客户回摊费用）时，建议把计费交给你的基础设施提供商。例如在 Google Cloud Platform（GCP）上，你可以使用独立的 GCP [Project](https://cloud.google.com/compute/docs/projects) 或 [Billing Account](https://support.google.com/cloud/answer/6288653)，并把一个 Kubernetes 集群部署到某个特定客户的项目中。

在保密性或合规要求客户之间完全不透明的情况下，每个客户/工作负载一个 Kubernetes 集群才能提供所需级别的隔离。同样，资源的切分应当委托给你的提供商。

社区正在推进两件事：(a) 为 Kubernetes Namespace 提供 ACL，从而能够强制执行安全策略；(b) 提供 Kubernetes [Cluster Federation](https://kubernetes.io/blog/2016/07/cross-cluster-services)。这两种机制都将解决上述反模式中需要独立 Kubernetes 集群的那些理由。

关于 Kubernetes Namespace 一个容易理解的反模式是**版本管理**。你不应该用 Namespace 来区分 Kubernetes 资源的版本。容器和容器镜像仓库，以及 Kubernetes 的 Deployment 资源，都已经支持版本管理。多个版本应该通过 Kubernetes 的容器模型共存——该模型还通过 deployment 提供了版本间的自动迁移。而且，用 Namespace 承载版本会导致集群内 Namespace 数量暴增，变得难以管理。

下图是本文反复强调的分界线：Namespace 提供的是逻辑划分，独立集群才是物理隔离。

![Namespace 与独立集群的区别不在「能不能分区」，而在「能不能强制」。同一集群内所有 Pod 共享 kubelet、网络与内核，Namespace 只是 API 层的名字作用域；一旦需要阻断跨租户流量或套用合规审计，边界就必须上移到集群。](/images/posts/kubernetes/103-kubernetes-namespaces-use-cases-insights/01-isolation-boundary.svg)

## 注意事项（Caveat Gubernator）

你也许希望，但无法创建 Namespace 的层级结构。Namespace 不能互相嵌套。例如你不能创建一个叫 my-team.my-org 的 Namespace，但或许可以叫 team-org。

Namespace 的创建和使用都很容易，但也很容易不小心把代码部署到错误的 Namespace。良好的 DevOps 卫生习惯建议尽量把流程文档化、自动化，这会有帮助。避免用错 Namespace 的另一个办法是设置 [kubectl context](https://kubernetes.io/docs/reference/generated/kubectl/kubectl-commands#-em-set-context-em-)。

如前所述，Kubernetes（当时）并不提供跨 Namespace 强制执行安全的机制。你只应在可信域内（例如内部使用）使用 Namespace，而当你需要能够保证某个集群用户或其资源无法访问其他 Namespace 的资源时，就不要用 Namespace。这一增强的安全能力正在 Kubernetes 的认证与授权特别兴趣小组中讨论，欢迎到 [SIG-Auth](https://github.com/kubernetes/kubernetes/wiki/SIG-Auth) 参与。

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- 判断标准只有一条：**要不要强制**。要「互不干扰、名字不冲突、能配额」用 Namespace；要「保证访问不到」就得开新集群，Namespace 在 2016 年做不到这一点。
- 三类用例的划分依据是「谁需要独立的名字空间」：组织实体（角色分工）、部署阶段（dev/qa/prod）、外部客户（咨询/托管场景）。同一维度只切一层，别把项目和环境混在同一个 Namespace 里。
- 三个反模式都指向同一个病根——**Namespace 数量失控**：孤岛式集群、一个巨型 development Namespace、用 Namespace 承载版本号。Namespace 是扁平的，数量一旦上去就没有层级可以帮你收拾。
- 地域分布与按客户计费不该由 Namespace 承担：前者要就近部署，后者要交给云厂商的 Project / Billing Account，否则你在集群内部无论如何切都算不准账。
- 文末提到的 ACL 与 Cluster Federation 是当时尚未落地的方向；读这篇文章时要记住它描述的是 1.3 之前的状态，后续这些空白分别由 RBAC、Network Policy 与多集群方案填补。
