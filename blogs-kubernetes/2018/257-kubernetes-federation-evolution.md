# Kubernetes Federation 的演进

> 原文标题：Kubernetes Federation Evolution
> 原文链接：https://kubernetes.io/blog/2018/12/12/kubernetes-federation-evolution/
> 发布日期：2018-12-12

---

## 核心要点

- 跨集群部署没有唯一最优解：资源可能是**全量复制到所有集群**、**复制到选定集群**、或**按集群分区**，需要不同的模型。
- Federation v1 失败的三条具体原因：联邦扩展只能塞进 annotation、与 Kubernetes API 1:1 映射导致类型与调谐缺少灵活性、API 成熟度没有通向 GA 的路径（Deployment 在 Kubernetes 已是 GA，在 Federation v1 还没到 Beta）。
- Federation v2 把声明拆成 `Template`（基线定义）、`Placement`（分发到哪些集群）、`Override`（在特定集群上的变体）三个核心类型，外加 `TypeConfig` 控制是否同步；三者**按「同名 + 同 namespace」关联**，名为 `foo` 的 `Template` 对应同名的 `Placement` 与 `Override`。
- 上层 API 建立在这套机制之上：`ReplicaSchedulingPreference` 按权重与 min/max 上下限分配副本，并支持副本无法调度时的动态重分配。
- 联邦 `Service` 必须声明为 `LoadBalancer` 类型才可跨集群发现；跨集群解析通过 `myservice.mynamespace.myfederation` 这个显式后缀触发，未显式指定时不会产生跨区流量。
- Federation v2 支持 **cluster-scoped** 与 **namespace-scoped** 两种部署形态：前者需要 cluster-admin 权限，后者只需单个 namespace 的权限、更适合在跑生产负载的集群上评估。

## 导读

这篇文章是 SIG Multicluster 对「跨集群部署该怎么抽象」这个问题的一次阶段性回答。它先反思了 Federation v1 为什么走不通——把联邦当成 Kubernetes API 的复刻品，结果既不能灵活放置、也没法收敛到 GA；然后完整介绍 Federation v2 的设计：把声明切成 `Template` / `Placement` / `Override` 三块，用 `TypeConfig` 决定是否同步，再在核心机制之上叠出副本调度偏好与跨集群服务发现。如果你正在评估多集群方案，或者只想搞清楚「联邦服务那个奇怪的 `myfederation` 后缀是怎么来的」，这篇是原始说明。

---

Kubernetes 为把应用部署到集群提供了很好的原语：简单到 `kubectl create -f app.yaml` 就行。而把应用部署到多个集群，却从来没有这么简单。应用负载应该如何分布？应用资源应该复制到所有集群、复制到选定的集群，还是按集群分区？对集群的访问如何管理？如果用户想分发的某些资源已经在部分或全部集群中以某种形式存在，又会发生什么？

在 SIG Multicluster，我们的探索表明，解决这些问题有多种可能的模型，而且很可能不存在单一的、适配所有场景的最佳方案。不过，[Kubernetes Cluster Federation（简称 KubeFed）](https://github.com/kubernetes-sigs/kubefed)是 Kubernetes 最大的开源子项目，在这个问题域中获得了社区最多的关注与贡献。项目最初选择复用 Kubernetes API，以免给现有 Kubernetes 用户增加使用复杂度。但这条路走不通，原因总结如下：

- 在集群层面重新实现 Kubernetes API 存在困难，因为联邦特有的扩展只能存放在 annotation 里。
- 由于 1:1 地仿制 Kubernetes API，联邦类型在放置与调谐（reconciliation）上缺少灵活性。
- 没有通向 GA 的确定路径，API 成熟度也普遍混乱；例如 Deployment 在 Kubernetes 中是 GA，在 Federation v1 里连 Beta 都不是。

随着联邦专用的 API 架构出现，以及与社区协作的推进，这些想法进一步演进，成为今天的 Federation v2。

# 概念概览

由于 Federation 试图解决一组复杂的问题，把问题的不同部分拆开来看是值得的。让我们看看其中涉及的几个高层领域：

## 联邦任意资源

Federation 的主要目标之一，是能够定义出 API 与 API 组，把「联邦任意给定 Kubernetes 资源」所需的基本要素涵盖进来。这一点至关重要，因为 CustomResourceDefinition 作为扩展 Kubernetes 新 API 的方式已经非常流行。

工作组最终把联邦 API 与 API 组的共同定义归结为：*「一种把『普通的』Kubernetes API 资源分发到不同集群的机制」*。这种分发最简单的形态，可以想象成把这个*「普通的 Kubernetes API 资源」*在联邦集群之间做***简单传播***。善于思考的读者当然能看出，除了这种简单的资源传播之外，还存在更复杂的机制。

在定义联邦 API 构建块的过程中，一个近期目标也演变为：*「能够只写几乎为零的代码，就为任意 Kubernetes 资源或 CRD 创建简单的联邦，也就是简单传播」*。随之而来的是一个核心 API 组，它把构建块定义为针对给定 Kubernetes 资源的 `Template` 资源、`Placement` 资源和 `Override` 资源，一个用于指定该资源是否同步的 `TypeConfig`，以及执行同步的相应 controller。更多细节见[下一节](#联邦资源的细节)。后面的小节还会谈到分层行为：更高层的联邦 API 消费这些核心构建块的行为，用户可以消费整个 API 或其中一部分及其关联 controller。最后，这套架构也允许用户编写额外的 controller，或用自己实现的 controller 替换现有的参考实现，来实现期望的行为。

*「轻松联邦任意 Kubernetes 资源」*的能力，加上一个解耦的 API——分为构建块 API、高层 API 以及可能的用户自定义类型——以不同用户能各自消费其中一部分并编写 controller 组合出特定解决方案的方式呈现出来，这些共同构成了 Federation v2 的有力论据。

{{< figure src="/images/posts/kubernetes/257-kubernetes-federation-evolution/01-architecture.svg"
    caption="Federation v2 的分发模型：控制平面持有 Template / Placement / Override 三者，按 TypeConfig 决定是否同步，把「普通」的 Kubernetes 资源写进各个 member cluster。" >}}

## 联邦资源的细节

从根本上说，联邦必须配置两类信息：

- 联邦应该处理哪些 API 类型
- 联邦应该面向哪些集群来分发这些资源。

对联邦所处理的每个 API 类型，声明状态的不同部分存放在不同的 API 资源中：

- `Template` 类型保存资源的基线定义——例如，一个叫 `FederatedReplicaSet` 的类型保存应当分发到目标集群的 `ReplicaSet` 的基线定义
- `Placement` 类型保存该资源应当分发到哪些集群的说明——例如，一个叫 `FederatedReplicaSetPlacement` 的类型保存 `FederatedReplicaSet` 应当分发到哪些集群的信息
- 可选的 `Overrides` 类型保存 `Template` 资源在某些集群上应当如何变化的说明——例如，一个叫 `FederatedReplicaSetOverrides` 的类型保存 `FederatedReplicaSet` 在特定集群上应当如何变化的信息。

这些类型全部按名称关联——也就是说，对于一个名为 `foo` 的 `Template` 资源，该资源的 `Placement` 与 `Override` 信息，由同一 namespace 下名为 `foo` 的 `Override` 与 `Placement` 资源承载。

## 更高层的行为

v2 API 的架构允许针对给定资源、利用核心 API 类型（`Template`、`Placement` 和 `Override`）以及关联 controller 所提供的机制，构造出更高层的 API。在社区里我们梳理出了若干使用场景，并为这些场景实现了有用的高层 API 及关联 controller。后续小节描述的其中一些类型，也为任何有兴趣在 v2 API 已有机制之上解决更复杂场景的人提供了有用的参考。

### ReplicaSchedulingPreference

`ReplicaSchedulingPreference` 提供了一种自动化机制，把基于 Deployment 或 ReplicaSet 的联邦工作负载的总副本数分配并维持到各联邦集群中。这一机制基于用户给出的高层偏好。这些偏好包括*按权重分配*的语义，以及分配副本的*限制*（最小与最大值）。它们还包括这样的语义：当某些副本 Pod 在部分集群中始终无法调度时（例如因为该集群资源不足），允许动态重新分配副本。
更多细节见 [ReplicaSchedulingPreferences 用户指南](https://github.com/kubernetes-sigs/federation-v2/blob/master/docs/userguide.md#replicaschedulingpreference)。

### 联邦服务与跨集群服务发现

Kubernetes Service 在构建微服务架构时非常有用。人们显然希望服务能跨越集群、可用区、地域和云的边界来部署。跨集群的服务提供了地理分布能力，支撑混合云与多云场景，并把可用性提升到单集群部署之上。希望自家服务跨越一个或多个（可能是远程的）集群的客户，需要这些服务在集群内外都能以一致的方式被访问。

联邦 `Service` 在核心上包含一个 `Template`（Kubernetes Service 的定义）、一个 `Placement`（部署到哪些集群）、一个 `Override`（在特定集群上的可选变体）以及一个 `ServiceDNSRecord`（说明如何发现它）。

注意：联邦服务必须是 `LoadBalancer` 类型，才能被跨集群发现。

#### 从联邦集群内部的 Pod 发现联邦服务

默认情况下，Kubernetes 集群预置了一个集群本地的 DNS 服务器，以及一条精心构造的 DNS 搜索路径，二者共同保证 Pod 内软件发出的 `myservice`、`myservice.mynamespace` 或 `some-other-service.other-namespace` 之类的 DNS 查询，会被自动补全并正确解析到本地集群中运行的 Service 的相应 IP。

随着联邦服务与跨集群服务发现的引入，这一概念被扩展到覆盖整个集群联邦中任意其他集群上运行的 Kubernetes Service，且是全球范围。要利用这个扩展的范围，你需要使用略有不同的 DNS 名称（例如 `myservice.mynamespace.myfederation`）来解析联邦服务。使用不同的 DNS 名称也避免了让现有应用意外穿越跨可用区或跨地域网络、从而产生你可能并不想要的网络费用或延迟——除非你显式选择启用这种行为。

让我们看一个例子，使用一个名为 `nginx` 的服务。

位于 `us-central1-a` 可用区某集群中的一个 Pod，需要访问我们的 `nginx` 服务。它不必使用该服务传统的集群本地 DNS 名称（`nginx.mynamespace`，会自动补全为 `nginx.mynamespace.svc.cluster.local`），而是可以使用该服务的联邦 DNS 名称，即 `nginx.mynamespace.myfederation`。这个名字会被自动补全并解析到我的 `nginx` 服务最近的一个健康分片上，无论它在世界何处。如果本地集群中存在健康的分片，就会返回该服务的集群本地 IP 地址（由集群本地 DNS 完成）。这与非联邦的服务解析完全等价。

如果该 Service 在本地集群中不存在（或者存在但没有健康的 backend Pod），DNS 查询会被自动补全为 `nginx.mynamespace.myfederation.svc.us-central1-a.us-central1.example.com`。在幕后，这会找到距离我的可用区最近的那个分片的外部 IP。这一补全由集群本地 DNS 服务器自动完成，它返回相应的 CNAME 记录。这会引发对 DNS 记录层级的一次遍历，最终落到附近联邦服务的某个外部 IP 上。

除了依赖自动 DNS 补全，也可以通过显式指定相应的 DNS 名称，把解析目标定在 Pod 所在可用区与地域之外的服务分片上。例如，`nginx.mynamespace.myfederation.svc.europe-west1.example.com` 会解析到欧洲当前所有健康的服务分片，即使发起查询的 Pod 位于美国，也无论美国是否有该服务的健康分片。这对远程监控以及其他类似应用很有用。

{{< figure src="/images/posts/kubernetes/257-kubernetes-federation-evolution/02-dns-resolution.svg"
    caption="联邦服务的解析路径：只有应用显式查询 myfederation 后缀时才会触发跨集群发现，本地有健康分片则退化为普通的集群本地解析。" >}}

#### 从联邦集群外部的其他客户端发现联邦服务

对于外部客户端，前述的自动 DNS 补全目前还不可用。外部客户端需要指定联邦服务的某个完全限定 DNS 名称，无论是可用区级、地域级还是全局级。为了方便，通常最好在服务中手工配置额外的静态 CNAME 记录，例如：

| 短名称 | CNAME |
| --- | --- |
| eu.nginx.acme.com | nginx.mynamespace.myfederation.svc.europe-west1.example.com |
| us.nginx.acme.com | nginx.mynamespace.myfederation.svc.us-central1.example.com |
| nginx.acme.com | nginx.mynamespace.myfederation.svc.example.com |

这样一来，你的客户端始终可以使用左侧的短名称，并始终被自动路由到其所在大洲最近的健康分片。所有需要的故障转移都由 Kubernetes 集群联邦自动为你处理。

作为延伸阅读，[Multi-Cluster Service DNS with ExternalDNS 指南](https://github.com/kubernetes-retired/kubefed/blob/dbcd4da3823a7ba8ac29e80c9d5b968868638d28/docs/servicedns-with-externaldns.md)中提供了一个更详尽的用户示例。

# 自己动手试试

要开始使用 Federation v2，请参考[用户指南](https://github.com/kubernetes-sigs/federation-v2/blob/master/docs/userguide.md)。部署可以通过 [Helm chart](https://github.com/kubernetes-sigs/kubefed/blob/master/charts/kubefed/README.md) 完成；控制平面就绪之后，可以使用[用户指南中的示例](https://github.com/kubernetes-sigs/federation-v2/blob/master/docs/userguide.md#example)动手体验 Federation v2。

Federation v2 可以部署为 *cluster-scoped* 与 *namespace-scoped* 两种配置。cluster-scoped 部署需要在 host 集群与 member 集群上都具备 cluster-admin 权限，适合在不运行关键负载的集群上评估联邦。namespace-scoped 部署只需要 host 与 member 集群上单个 namespace 的访问权限，更适合在运行负载的集群上评估联邦。用户指南的大部分内容针对 cluster-scoped 部署，[namespaced federation](https://github.com/kubernetes-sigs/federation-v2/blob/master/docs/userguide.md#namespaced-federation) 一节则说明了使用 namespace 级部署时的差异。同一个集群可以承载多个联邦；使用 namespaced federation 时，一个集群也可以属于多个联邦。

# 下一步

正如我们在本文开头所提到的，多集群问题域极其宽泛。在没有具体软件作为讨论落脚点的情况下，很难确切地知道该如何应对如此宽泛的问题域。我们在 Federation 工作组的希望是，Federation v2 能成为这样一个具体的载体，让讨论围绕它展开。我们很想了解大家在这个问题域中的经历、对 Federation v2 的看法，以及未来有兴趣探索哪些使用场景。

欢迎加入我们的 [sig-multicluster slack 频道](https://kubernetes.slack.com/messages/C09R1PJ3)，或参加每周三 07:30 PST 的[联邦工作组会议](https://docs.google.com/document/d/1FQx0BPlkkl1Bn0c9ocVBxYIKojpmrS1CFP5h0DI68AE/edit)。

> 💡 **译注**：为什么 Federation v2 要把一个声明拆成 `Template` / `Placement` / `Override` 三份，而不是像 v1 那样直接复制 Deployment？因为跨集群部署的真正难点不是「写」，而是「不同集群需要不同的值」——副本数、镜像 tag、资源配额、节点亲和都可能按集群变化。v1 把联邦扩展塞进 annotation，等于把这些差异挤进一个无类型、无法被 API 校验和默认值机制处理的位置；v2 把「基线」「去哪」「怎么变」拆成三个各有 schema 的一等资源，controller 就能分别校验、分别调谐，用户也能只替换其中一层。代价是用户要写三个对象，收益是这套机制可以被上层 API（如 `ReplicaSchedulingPreference`）复用，而不必重新发明一套联邦逻辑。同理，跨集群 DNS 用 `myfederation` 后缀而不是默认透明解析，也是刻意把「跨区」变成一个显式选择——隐式跨区会带来真实的网络账单和延迟。

---

## 总结

- 跨集群部署的问题本质是「分发策略」而非「部署动作」：全量复制、选择性复制、按集群分区分别对应不同的语义，Federation v2 用 `Placement` 把这一层显式化。
- v1 的失败是架构性的：把联邦 API 做成 Kubernetes API 的 1:1 复刻，导致扩展只能进 annotation、类型缺乏灵活性、成熟度无法收敛。
- v2 的核心技巧是「同名关联 + 分层 API」：三个同名资源合成一个完整声明，核心机制之上还能叠出高层 API 与用户自定义 controller。
- 联邦 `Service` 有两个硬约束容易被忽略：必须是 `LoadBalancer` 类型，且跨集群解析要靠显式的 `myfederation` 后缀触发。
- 两种部署形态的取舍很清楚：cluster-scoped 需要 cluster-admin、适合无关键负载的集群；namespace-scoped 只要单 namespace 权限、适合在跑负载的集群上评估。
- 一句话概括：Federation v2 没有试图给出唯一的跨集群模型，而是给出一组可组合的构建块，让不同场景各自组装。
