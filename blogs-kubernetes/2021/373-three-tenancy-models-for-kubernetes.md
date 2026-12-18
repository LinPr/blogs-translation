# Kubernetes 的三种多租户模型

> 原文标题：Three Tenancy Models For Kubernetes
> 原文链接：https://kubernetes.io/blog/2021/04/15/three-tenancy-models-for-kubernetes/
> 发布日期：2021-04-15
> 原文作者：Ryan Bezdicek（Medtronic）、Jim Bugwadia（Nirmata）、Tasha Drew（VMware）、Fei Guo（Alibaba）、Adrian Ludwin（Google）

---

## 核心要点

- Kubernetes Multi-Tenancy 工作组把多租户归纳成三种模型：以命名空间为服务（namespaces as a service）、以集群为服务（clusters as a service）、以控制面为服务（control planes as a service）。
- namespaces 模型共享控制面与工作节点，隔离靠三样东西：每个命名空间里的 role binding、network policy 和 resource quota；租户因此不能创建或修改 ClusterRole、CRD 这类集群级资源。
- clusters 模型给每个租户一整套集群，允许租户各自持有不同版本的 CRD，隔离最彻底，代价是管理与资源开销最高；CAPI 负责批量供应。
- 控制面即服务（CPaaS）给每个租户独立控制面但共享工作节点，Virtual Cluster 与 CAPI Nested 是它的两个实现。
- 安全上有五条最低要求：镜像扫描、RBAC、默认拒绝的 network policy、`Restricted` 级别的 Pod Security Standards、以及 CIS Kubernetes Benchmark。
- 2020 年 CNCF 调查显示生产环境的 Kubernetes 使用量自 2016 年以来增长超过 300%，这是多租户模型需要被讲清楚的根本原因。

## 导读

多租户不是一个开关，而是一组取舍：隔离越强，共享越少，成本越高。这篇文章出自 Kubernetes 多租户工作组，把工程上真实存在的三种做法摊开对比，并说明每种做法的隔离边界在哪里、该配哪些能力组件。文章还强调了一件常被忽略的事——上游 Kubernetes 的默认安装是不安全的，多租户的安全性不能靠模型本身，只能靠 RBAC、网络策略、Pod 安全标准这些基础控制逐层加上去。读完你能判断自己的场景该选哪一种，以及最容易漏掉的配置是什么。

---

Kubernetes 集群通常会被组织内的多个团队共用。另一种情况是，Kubernetes 被用来向终端用户交付应用，而这些用户来自不同组织，需要在资源上做切分与隔离。在这两种场景下，安全地共享 Kubernetes 控制面与工作节点资源，既能最大化生产力，也能节省成本。

Kubernetes Multi-Tenancy 工作组的职责是定义 Kubernetes 的租户模型，并让与租户相关的用例更容易落地运维。这篇来自工作组成员的博客描述了三种常见的租户模型，并介绍了工作组的相关项目。

我们还会在 Kubecon EU 2021 的 panel 环节[《Multi-tenancy vs. Multi-cluster: When Should you Use What?》](https://sched.co/iE66)上讲解这些内容并讨论不同的用例。

下图对比了其中两种代表性模型：

![namespaces 与 clusters 两种模型的核心取舍：共享换效率，独占换隔离；control planes as a service 是二者之间的第三条路。](/images/posts/kubernetes/373-three-tenancy-models-for-kubernetes/01-models-compare.svg)

## 命名空间即服务（Namespaces as a Service）

在*命名空间即服务*模型中，租户共享一个集群，租户的工作负载被限制在分配给该租户的一组 Namespace 内。像 API server、调度器这样的集群控制面资源，以及 CPU、内存等工作节点资源，都在所有租户之间共享使用。

为了隔离租户工作负载，每个命名空间还必须包含：

- **[role binding](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#rolebinding-and-clusterrolebinding)：** 用于控制对该命名空间的访问
- **[network policy](https://kubernetes.io/docs/concepts/services-networking/network-policies/)：** 阻止租户之间的网络流量
- **[resource quota](https://kubernetes.io/docs/concepts/policy/resource-quotas/)：** 限制用量并保证租户之间的公平性

在这个模型下，租户共享 ClusterRole、CustomResourceDefinition（CRD）这样的集群级资源，因此不能创建或更新这些集群级资源。

[Hierarchical Namespace Controller（HNC）](https://kubernetes.io/blog/2020/08/14/introducing-hierarchical-namespaces/)项目让基于命名空间的租户管理更容易：它允许用户在一个命名空间下再创建子命名空间，并在命名空间层级内传播资源。这样一来，租户可以自助创建命名空间，而不需要集群级权限。

[Multi-Tenancy Benchmarks（MTB）](https://github.com/kubernetes-sigs/multi-tenancy/tree/master/benchmarks)项目提供了一套基准和一个命令行工具，执行若干配置检查与运行时检查，报告租户命名空间是否被正确隔离、必要的安全控制是否到位。

> 💡 **译注**：为什么这三样东西必须放在「每个命名空间」里？因为 Kubernetes 的权限、网络和配额的作用域本身就是命名空间级的：RoleBinding 只在所属命名空间内授权，NetworkPolicy 默认只对同一命名空间内的 Pod 生效，ResourceQuota 也只统计本命名空间。把它们放在集群级反而会变成「一个租户的配置影响所有人」。反过来，ClusterRole 和 CRD 是集群级对象，任何能改它们的租户实际上就能影响所有其他租户，所以这才是 namespaces 模型必须收走的权限。

## 集群即服务（Clusters as a Service）

在*集群即服务*的使用模型中，每个租户都拥有自己的集群。这个模型允许租户使用不同版本的集群级资源（例如 CRD），并且提供了 Kubernetes 控制面的完全隔离。

租户集群可以用 [Cluster API（CAPI）](https://cluster-api.sigs.k8s.io/)这类项目来供应：由一个管理集群负责供应多个工作负载集群。工作负载集群分配给某个租户，租户对集群资源拥有完全控制权。需要注意的是，在多数企业里，中央平台团队可能负责管理安全、监控这类必需的附加服务，并提供补丁与升级这类集群生命周期管理服务。租户管理员可能会被限制修改这些集中管理的服务以及其他关键集群信息。

## 控制面即服务（Control planes as a Service）

在*集群即服务*模型的一个变体中，租户集群可以是一个**虚拟集群（virtual cluster）**：每个租户拥有自己专属的 Kubernetes 控制面，但共享工作节点资源。与其他形式的虚拟化一样，虚拟集群的用户感受不到虚拟集群与其他 Kubernetes 集群之间有什么显著差异。这有时被称为 `Control Planes as a Service`（CPaaS）。

这种虚拟集群共享工作节点资源，以及与工作负载状态无关的控制面组件，例如调度器。其他与工作负载相关的控制面组件（例如 API server）则按租户分别创建，以允许重叠；另外还需要额外的组件在按租户划分的控制面与底层共享集群资源之间同步和管理状态。在这个模型下，用户可以管理自己的集群级资源。

[Virtual Cluster](https://github.com/kubernetes-sigs/multi-tenancy/tree/master/incubator/virtualcluster) 项目实现了这个模型，其中 `supercluster` 被多个 `virtual clusters` 共享。[Cluster API Nested](https://github.com/kubernetes-sigs/cluster-api-provider-nested) 项目正在把这套工作扩展到符合 CAPI 模型，从而可以用熟悉的 API 资源来供应和管理虚拟集群。

## 安全考量

云原生安全涉及不同的系统层次和生命周期阶段，正如 CNCF SIG Security 的[《Cloud Native Security Whitepaper》](https://kubernetes.io/blog/2020/11/18/cloud-native-security-for-your-clusters)所述。如果没有在全部层次和阶段实施恰当的安全措施，Kubernetes 的租户隔离就可能被攻破，一个租户的安全事件会威胁到其他租户。

对任何刚接触 Kubernetes 的用户来说，很重要的一点是认识到：全新安装的上游 Kubernetes 集群默认是不安全的，你必须投入精力去加固它，才能避免安全问题。

至少需要以下安全措施：

- 镜像扫描：容器镜像中的漏洞可被利用来执行命令、访问更多资源。
- [RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)：对*命名空间即服务*来说，用户角色与权限必须在每个命名空间级别正确配置；对其他模型，租户可能需要被限制访问集中管理的附加服务与其他集群级资源。
- [network policy](https://kubernetes.io/docs/concepts/services-networking/network-policies/)：对*命名空间即服务*，建议使用默认拒绝所有 ingress 与 egress 流量的 network policy，以阻止跨租户网络流量；对其他租户模型，这也是一项推荐的最佳实践。
- [Kubernetes Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)：为了强制执行 Pod 加固的最佳实践，建议把 `Restricted` 策略作为租户工作负载的默认值，只在确有需要时配置例外。
- [CIS Benchmarks for Kubernetes](https://www.cisecurity.org/benchmark/kubernetes/)：应使用 CIS Kubernetes 基准指南来正确配置 Kubernetes 控制面与工作节点组件。

额外的建议还包括使用：

- 策略引擎：用于落实配置安全的最佳实践，例如只允许来自受信任的镜像仓库。
- 运行时扫描器：用于检测并上报运行时安全事件。
- 基于 VM 的容器沙箱：用于更强的数据面隔离。

虽然恰当的安全措施与租户模型无关（不管选哪个模型都必须做），但在共享集群中缺少 [Pod 安全](https://kubernetes.io/docs/concepts/security/pod-security-standards/)这类基本安全控制，就等于给了攻击者破坏租户模型、甚至跨租户访问敏感信息的手段，整体风险敞口随之上升。

## 小结

2020 年的一项 CNCF 调查显示，生产环境的 Kubernetes 使用量自 2016 年以来增长了 300% 以上。随着越来越多的 Kubernetes 工作负载进入生产环境，组织正在寻找跨团队共享 Kubernetes 资源的方式，以获得敏捷性与成本节约。

**命名空间即服务**租户模型允许共享集群，因此带来了资源效率。但它需要正确的安全配置，而且由于所有租户共享同一批集群级资源，存在局限性。

**集群即服务**租户模型解决了这些局限，但管理与资源开销更高。

**控制面即服务**模型提供了一种既能共享单个 Kubernetes 集群资源、又能让租户管理自己集群级资源的方式。共享工作节点资源提升了资源效率，但也引入了共享集群固有的跨租户安全与隔离问题。

在很多情况下，组织会同时使用多种租户模型来应对不同用例，因为不同的产品团队与开发团队有不同的需求。遵循安全与管理的最佳实践，例如应用 [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)、不使用 `default` 命名空间，会让从一个模型切换到另一个模型变得更容易。

[Kubernetes Multi-Tenancy 工作组](https://github.com/kubernetes-sigs/multi-tenancy)已经创建了多个项目，例如 [Hierarchical Namespaces Controller](https://github.com/kubernetes-sigs/multi-tenancy/tree/master/incubator/hnc)、[Virtual Cluster](https://github.com/kubernetes-sigs/multi-tenancy/tree/master/incubator/virtualcluster) / [CAPI Nested](https://github.com/kubernetes-sigs/cluster-api-provider-nested) 和 [Multi-Tenancy Benchmarks](https://github.com/kubernetes-sigs/multi-tenancy/tree/master/benchmarks)，让多租户模型的供应与管理更容易。

如果你对多租户话题感兴趣，或者想分享你的用例，欢迎参加即将举行的[社区会议](https://github.com/kubernetes/community/blob/master/wg-multitenancy/README.md)，或者在 [Kubernetes slack](https://slack.k8s.io/) 的 *wg-multitenancy* 频道联系我们。

---

## 总结

- 三种模型的隔离强度依次递增：共享命名空间 < 共享工作节点、独立控制面 < 独立集群；成本与运维复杂度同样依次递增。
- 选型的关键问题是「租户是否需要修改集群级资源（CRD、ClusterRole、准入策略）」。需要，就不能选 namespaces 模型。
- namespaces 模型的三件套（role binding、network policy、resource quota）不是可选项——少任何一个，隔离承诺都不成立。
- CPaaS 看起来两全其美，但它把共享集群的安全问题原样保留了下来，只是把控制面隔开了，工作节点上的跨租户风险仍然存在。
- 上游默认安装不安全，这条结论与选哪种模型无关；`Restricted` Pod Security Standards、默认拒绝的 network policy、CIS Benchmark 属于地基。
- 一个务实的建议：不用 `default` 命名空间、尽早按 Pod Security Standards 约束工作负载，将来从一种模型迁移到另一种时改动面会小得多。
