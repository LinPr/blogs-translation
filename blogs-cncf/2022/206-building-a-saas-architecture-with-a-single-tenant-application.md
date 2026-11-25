# 用单租户应用搭出 SaaS 架构

> 原文标题：Building a SaaS architecture with a single tenant application
> 原文链接：https://www.cncf.io/blog/2022/04/26/building-a-saas-architecture-with-a-single-tenant-application/
> 发布日期：2022-04-26
> 原文作者：Joram Wilander

---

## 核心要点

- Mattermost Cloud 没有把应用改写成多租户，而是给单租户应用加了一层「懂 Mattermost 的编排层」，让每个客户工作区拿到独立的 Mattermost 部署与专属 Pod。
- 关键收益是数据隔离：数据库表不共享，每个客户一个逻辑数据库，单个漏洞或 bug 不会跨客户泄露数据。
- 规模上的硬约束是 IP 与 Pod 数量：每个工作区至少 2 个 Pod，5000 个工作区就是至少 10000 个 Pod，每个都需要独立 IP。
- 系统由三个组件构成：Customer Web Server（注册/计费入口）、Provisioning Server（控制面大脑）、Mattermost Kubernetes Operator（集群内资源编排）。
- 基础设施分两类集群：唯一的 CnC（command-and-control）集群跑 Web Server、Provisioning Server 与日志/指标采集；应用集群按需创建，承载客户安装实例。
- 两个明确教训：一开始就要选对 Kubernetes CNI（后来撞上 IP 上限），以及不要试图把数据库与文件存储也全塞进集群里自管。

## 导读

Mattermost 2014 年就按「单租户、自托管」设计，用户是顶层实体，与团队是 1:n 关系；几年后要做 SaaS，团队没有选择重写应用层，而是把多租户问题下移到基础设施层——用 Kubernetes 加一层自研的 provisioning 编排，做到「一个客户一个实例」。这篇文章回答的是：这个决定在规模、成本、运维上分别付出了什么代价，以及回头看哪些选择是错的。读完你能拿到一份可参考的架构切分（控制面 / 数据面 / Operator）、一份真实遇到过的容量墙清单，以及「什么时候该重写应用、什么时候该改基础设施」的判断依据。

---

## 引言

大多数以 Software-as-a-Service（SaaS）形式运行的产品都是按多租户构建的，也就是一个实例或一次部署供多个组织共用。这有充分理由：多租户应用通常更容易扩缩容、更容易运维。

但在容器、编排、基础设施即代码与 Kubernetes 当道的新时代，部署一个新实例变得更便宜、更快、更简单，这个理由可能不再成立。在 Mattermost，我们认为这个想法足够有价值，于是直接基于我们的单租户应用搭出了 Cloud 架构。

## 为什么 Mattermost 一开始就是单租户？

在讲这套做法如何运作之前，有必要交代一下 Mattermost 的架构背景。2014 年我们开始做 Mattermost 时，目标是造一个 1) 开源、2) 自托管的协作聊天平台。当时完全没有把它当 SaaS 运营的计划，我们非常希望产品聚焦在「使用它的那个组织」上。因此我们把 Mattermost 架构成单租户：一个 Mattermost 实例内可以有多个团队，但这些团队的用户之间互相交流没有任何隔离屏障。用户被设为顶层实体，与团队是 1:n 的关系。

在 Mattermost 存在的前五年左右，这个决定对我们非常合适。它让我们能专注为自托管用户与客户打造出色体验。但两年前，我们希望扩展到把 Mattermost 作为托管服务提供。

## 把 Mattermost 搬上云

工程团队于是面对一个问题：怎么做？Mattermost 很多工程师过去做过多套大型 SaaS 系统，很清楚多租户带来的好处；我们也清楚把 Mattermost 重构成多租户绝非小事，因为单租户是它构建方式的核心。而且当时我们还是一家相当小的初创公司，没有资源把产品 fork 出来、单独为 Cloud 另做一套。我们问自己的问题是：必须在应用层重构吗，还是另有办法？也许可以在基础设施层解决，比如用 Kubernetes？长话短说：经过无数次讨论、POC 与大量调研，我们确信可以做到。

于是我们做成了。它大致长这样：

简版说法是，我们借用了 Kubernetes 的编排能力，在其上又加了一层编排——这一层更「懂 Mattermost」——从而能在客户注册工作区时，快速、按需地部署单独的 Mattermost 实例。这意味着每个拥有自己工作区的客户，都会拿到一份属于自己的单租户 Mattermost 部署，以及一组只属于他们的 Pod。

此外，如果没有大量其他优秀的开源 CNCF 项目，这一切都不可能实现。我们用它们搭出了 Cloud：

- Prometheus 与 Thanos 用于监控
- Fluent Bit 用于日志采集
- Flux 与 ArgoCD 用于自动化部署
- Helm 与 Operator Framework 用于构建和管理部署
- Chaos Mesh 用于混沌故障模拟与可靠性测试
- 以及更多！

## 收益

除了不必把整个应用重构成多租户之外，围绕单租户应用搭 Cloud 架构还带来了一些其他好处：

- **客户之间的数据隔离更好**。数据库表不共享，每个客户拥有自己的逻辑数据库，降低了某个漏洞或 bug 导致数据跨多个客户泄露的可能性。
- **应用可靠性更好**。因为每个客户有自己的部署与 Pod，某个客户的部署挂掉并不意味着任何客户受影响。
- **客户可以彼此独立地扩缩容**，把托管成本直接归因到单个客户也变得容易得多。
- **可以更缓慢地在多个部署上灰度新变更**，用于测试的不只是功能层面的改动。

这些都不是小事，尤其考虑到 Mattermost 创立时就把数据隐私与安全当作核心原则。

## 挑战

运营任何 SaaS 产品都很难，走的又是没人走过、需要自己开路的路线时更难。下面是（非穷尽的）一些我们遇到的挑战。每一条都足够单独写一篇博客，其中一些确实已经写了。

- **每个 Kubernetes 集群的 IP 地址与 Pod 上限**。每个客户工作区至少 2 个 Pod，那么 5000 个工作区就意味着至少 10000 个 Pod，每个都要有自己的 IP 地址。我们通过多种方式应对：选合适的子网大小、选对 Kubernetes CNI、对低频使用的工作区做「休眠」等。
- **在大量应用之间共享数据库**，而这些应用都期望自己有独立逻辑数据库，并且在使用数据库连接时相当随意。我们通过[用 PgBouncer 优化数据库连接](https://mattermost.com/blog/optimizing-database-connection-loads-with-pgbouncer-and-testwick/)，以及按需拉起/关闭 RDS 数据库的自动化来应对。
- **处理应用产生的大量指标**，而它并不吝惜产生指标。我们通过搭建合适的 [Prometheus 与 Thanos 基础设施](https://mattermost.com/blog/monitoring-cloud-environments-at-scale-with-prometheus-and-thanos/)来应对。
- **把每个工作区的成本压到足够低，才能在经济上成立**。我们通过提升 Kubernetes 集群、数据库等众多系统的共享效率来应对——想办法让每个集群、每个数据库承载更多工作区。
- **对数千个工作区与部署做滚动升级**。我们通过巧妙的安装分组管理与自动化来应对。

## 走过的弯路

做复杂的事情时总是有经验教训。我们的一些弯路包括：

- **一开始没有选对 Kubernetes CNI**。事后看很明显，但当工作区数量很多、开始撞上集群与 EC2 机器的 IP 地址上限时，这个问题带来了相当大的痛苦。
- **过于激进地「全 Kubernetes 化」**。刚开始构建 Mattermost Cloud 时，我们的设想是把数据库与文件存储也全部自己跑在 Kubernetes 集群里。结果证明这有点过于雄心勃勃，最终我们在能用的地方改用 AWS 托管服务来简化。

## 高层架构

再深入一些细节。在高层次上，系统有三个主要组件：

- **Customer Web Server（CWS）**，有些人更熟悉的名字是 Customer Portal
- **Provisioning Server** —— [GitHub 仓库](https://github.com/mattermost/mattermost-cloud)
- **Mattermost Kubernetes Operator** —— [GitHub 仓库](https://github.com/mattermost/mattermost-operator)

Customer Web Server 是一个相当标准的 Web 服务器。它提供前端门户，供客户注册、处理计费与客户账户信息，并负责通知 Provisioning Server 创建或删除新的 Mattermost 部署——在后端我们把这些部署称为 installation。它提供的就是[这类页面](https://customers.mattermost.com/cloud/signup)。

Provisioning Server 是整个 Cloud 架构的大脑，或者说指挥控制中心。它负责创建与管理 Kubernetes 集群；把 Mattermost installation 部署、配置并管理到合适的集群上；并调度、滚动推进集群与 installation 的升级。这就是我前面提到的、那层额外「懂 Mattermost」的编排的主体部分。它对外暴露 REST API，内部采用 micro-monolith 架构——能以单个二进制分发，同时可以运行一个或多个 supervisor，分别承担集群、installation 以及其他职责。想看更多细节，可以读[原始技术规范](https://docs.google.com/document/d/15Y-Wayj4w4yI6qB_Iv7QC24RntLV4_XB4J7Mrqt7r1g/edit)。

最后是我们的 Kubernetes Operator，它负责 Mattermost installation 在 Kubernetes 层面所有的底层管理工作：创建 Mattermost 运行所需的全部 Kubernetes 资源、执行滚动更新，以及其他维护任务。如果你不熟悉 Kubernetes operator，可以把它理解成「一位精通该应用的系统管理员」被代码化成程序，替你把部署管到 Kubernetes 上。我们在 Cloud 里重度依赖自己的 operator，同时它也能被那些想在自己的 Kubernetes 集群上自托管 Mattermost 的客户使用。

细节远不止这些，但作为一个高层概览已经够用了。

下图是三个组件与两类集群的关系：

{{< figure src="/images/posts/cncf/206-building-a-saas-architecture-with-a-single-tenant-application/01-cloud-architecture.svg"
    caption="注册请求进入 Customer Web Server 后，由 Provisioning Server 在某个应用集群里创建 installation，Operator 再把 installation 翻译成该集群内的实际 Kubernetes 资源；CnC 集群只承载控制面。" >}}

## 基础设施

Mattermost Cloud 的基础设施主要由两部分构成：指挥控制（command-and-control，CnC）Kubernetes 集群，以及应用 Kubernetes 集群。

整套 Cloud 基础设施的部署中只有一个 CnC 集群。Customer Web Server 与 Provisioning Server 都跑在里面，我们运营一项云服务所需的其他工具与服务（例如日志与指标采集）也都在里面。

应用 Kubernetes 集群则是客户使用的 Mattermost installation 被部署的地方。这些集群由 Provisioning Server 按需创建，数量可以任意多。

我们目前把一切跑在 AWS 上，分别用 S3 存文件、用 RDS 做数据库。未来我们希望走向多云，甚至可能让客户自己选择部署在哪个云厂商。

## 想了解更多？

看看我们 Cloud 团队的其他博客：

- [Migrating Thousands of Cloud Instances to New Kubernetes Custom Resources](https://mattermost.com/blog/migrating-thousands-of-cloud-instances-to-new-kubernetes-custom-resources/)
- [Automate EKS Node Rotation for AMI Releases | Mattermost](https://mattermost.com/blog/automate-eks-node-rotation/)
- [How We Use Sloth to do SLO Monitoring and Alerting with Prometheus](https://mattermost.com/blog/sloth-for-slo-monitoring-and-alerting-with-prometheus/)
- [Monitoring Cloud Environments at Scale with Prometheus and Thanos](https://mattermost.com/blog/monitoring-cloud-environments-at-scale-with-prometheus-and-thanos/)
- [Optimizing Database Connection Loads With PgBouncer and Testwick](https://mattermost.com/blog/optimizing-database-connection-loads-with-pgbouncer-and-testwick/)
- [Chimera: Painless OAuth for Plugin Frameworks](https://mattermost.com/blog/chimera-oauth2-proxy-for-mattermost/)

如果你想和我们讨论刚读到的内容，加入[社区服务器](https://community.mattermost.com)上的 [~Developers: Cloud](https://community.mattermost.com/core/channels/cloud) 频道。

Mattermost 正在积极招聘 SRE 与 Cloud Engineer，欢迎投递！

> 💡 **译注**：这里的 micro-monolith 不是「微服务」也不是「单体」的折中妥协，而是一种刻意的分发策略——编译成一个二进制（部署、升级、版本对齐都简单），但内部按 supervisor 职责切分，可以只启动其中的一部分。它之所以在这里成立，是因为 Provisioning Server 的瓶颈在「协调多个集群」而非单个进程的吞吐；换成按请求量横向扩展的服务，这种切分反而会成为负担。

## 总结

- **决策的关键变量是「重写成本 vs 基础设施成本」**：Mattermost 选择不动应用层，把多租户下移到编排层。这个选择成立的前提是单租户应用的部署可以被完全自动化——如果每次部署仍需人工介入，这套架构的成本会立刻反转。
- **数据隔离是这种架构最实的收益**，也是它最难被多租户方案替代的地方：独立逻辑数据库让「一个 bug 泄露全站数据」在结构上不可能发生。
- **容量上限要提前算**：每工作区 ≥2 Pod、每 Pod 一个 IP，5000 工作区就是 10000 个 IP。CNI 选型、子网规划、工作区休眠等策略，都是在这条约束下推导出来的，事后补救代价极高。
- **控制面唯一、数据面可无限扩张**是这套设计的骨架：CnC 集群不随客户数增长，应用集群数量随需增长。这个切分也让控制面成为单点，必须单独考虑其可用性。
- **容易踩的坑**：一是把数据库和文件存储也「全 Kubernetes 化」的冲动，用托管服务能省掉大量状态化运维；二是共享数据库时的连接数管理，PgBouncer 这类中间层不是优化项而是必需品。
- **适用边界**：客户数量以千计、单客户资源需求稳定、合规与隔离要求高的场景最适合这套架构；如果客户数上万且大量是小体量免费用户，per-workspace 独立部署的成本模型很难压下来。
