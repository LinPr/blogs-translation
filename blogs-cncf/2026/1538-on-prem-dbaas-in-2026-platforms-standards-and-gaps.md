# 2026 年的本地 DBaaS：平台、标准与缺口

> 原文标题：On-prem DBaaS in 2026: Platforms, standards, and gaps
> 原文链接：https://www.cncf.io/blog/2026/07/15/on-prem-dbaas-in-2026-platforms-standards-and-gaps/
> 发布日期：2026-07-15
> 原文作者：Oliver Wolf（anynines）

---

## 核心要点

- 数据库交付至今只有两条路：开发团队自己在 Kubernetes 里跑 operator（拿回运维责任），或平台团队用 Crossplane 之类的工具把云托管服务包成自助接口（拿回云依赖），两者都有硬性代价。
- operator 把故障切换、扩缩容、复制这些动作自动化了，但没有消除「谁负责备份可恢复、升级怎么做、出事谁响应」这类问题；很多组织不是集中了责任，而是把责任复制了 N 份。
- 真正缺的不是自动化，而是标准：一个把「开发者申请什么」与「平台团队怎么实现」分开的框架。Open Service Broker API（OSBAPI）曾做到这一点，但离开 Cloud Foundry 后推广失败。
- 失败的教训很明确：Kubernetes 用户期待 Kubernetes 原生的工作流，`kubectl apply -f postgres.yaml` 是心理基线，任何需要另一套交互模型的东西都会产生摩擦。
- 作者提出的方向是 Klutch.io：把 service broker 概念翻译成 CRD（`PostgresService`、`ServiceBinding`、`Backup`、`Restore`、`BackupSchedule`），在本地集群创建、复制到中央控制面集群处理，消费者体验与实现方式彻底解耦。
- 数据主权、合规与多云可移植性要求越高，这个缺口越痛；随着混合/本地/多云架构继续扩散，对一致自助模式的需求只会增加。

## 导读

这篇文章提出的问题很具体：2026 年了，为什么一个团队要一个 PostgreSQL 还是这么麻烦？作者把现状归纳为两种模式——团队自管 operator，或平台团队用 Crossplane 封装云托管服务——并逐条指出它们各自的代价：前者把运维责任摊回工程团队，后者把组织绑在云上。在拆解这两条路之后，作者把矛头指向真正缺失的那一层：一个 Kubernetes 原生的 service broker 标准，并用 Klutch.io 作为可能的方向示例。读完之后你会拿到一个判断框架：问题不在 operator 不够好，而在缺少把「申请」与「实现」解耦的公共契约。

---

对应用团队来说，数据库本该像一个已经解决的问题。团队需要 PostgreSQL、MariaDB、Redis 或其他数据服务，提交一个请求，拿到凭据，然后开始写代码。

现实中，这个体验很少有这么简单。

2026 年，许多组织在平台工程和 Kubernetes 采用上都取得了显著进展，但数据库供给依然碎片化。想要云原生开发者体验的团队，常常要面对一个不舒服的取舍：运维责任，还是平台依赖。

一边是开发者用 Kubernetes operator 自己运营数据库；另一边是平台团队通过内部平台和供给系统提供托管体验，并且往往依赖云托管服务。两种做法都能跑，但都有局限。

结果就是，组织在反复重新发明同一个已经很常见的平台问题的解法：如何提供在各类环境间表现一致的 Database-as-a-Service（DBaaS）能力。

## 数据库供给的现状

如果今天一个开发团队需要数据库，流程通常落在两种模式之一。

{{< figure src="/images/posts/cncf/1538-on-prem-dbaas-in-2026-platforms-standards-and-gaps/01-two-paths.svg"
    caption="两条路径的取舍是结构性的：自管 operator 换回云中立，代价是运维责任；平台集中供给换回开发者体验，代价是云依赖与数据主权风险。" >}}

第一种模式把运维所有权直接交给团队。开发团队在自己的 Kubernetes 环境里部署并管理数据库 operator。对 PostgreSQL 来说，这可能是基于 Patroni 的方案，或其他 Kubernetes 原生的 operator。MariaDB、键值存储以及许多其他数据库技术也都有类似模式。

第二种模式把责任集中到平台团队。平台团队使用 Crossplane composition 之类的工具创建抽象层，让开发者可以申请服务，而底层供给的是云资源——通常是通过托管关系型数据库这类服务。

第二种做法显著改善了开发者体验：开发者获得自助供给，而运维任务仍然集中。很多情况下，平台团队用 Crossplane 这类工具提供自助接口，底层供给云托管资源，例如 AWS RDS 数据库。开发者得到简单一致的体验，运维负担从各个团队转移到集中的平台自动化。虽然「Crossplane 这类工具可以用在应用工作负载所在的同一个集群里」这一点相对清楚，但把它当作跨多个环境的集中平台层来用，仍然是一个开放问题。许多平台团队目前正在各自探索不同做法，往往彼此独立，生态范围内也缺少协调。

然而，把云托管服务作为底层实现，通常要附带一个重要的妥协：云依赖。

对于在数据主权、监管合规或多云可移植性方面有要求的组织来说，重度依赖云厂商专有的托管产品会变成问题。如果云中立是硬性要求，退路往往就变成了在 Kubernetes 集群里自管数据库。

这个方案可行——但它把运维责任又推回给了工程团队。

## operator 降低了复杂度，但没有降低运维责任

Kubernetes operator 大幅改善了数据库自动化。

团队不必再自己写脚本和运维工作流，而是可以采用成熟的开源项目，把故障切换、扩缩容、复制等常见任务自动化。

对 PostgreSQL 来说，基于 Patroni 及类似项目的 operator 降低了实现工作量。组织不再需要从零构建数据库生命周期管理。

但 operator 并没有消除运维责任。

仍然得有人回答这些重要问题：

- 备份是否在持续运行？
- 备份是否真的能恢复？
- 升级怎么处理？
- 出现可用性问题时谁响应？
- 运维策略如何在各团队之间强制执行？

在很多组织里，每个团队都在独立回答这些问题。

即使平台团队定义了「黄金路径」，运维责任依然是分散的。组织常常不是把所有权集中起来，而是把它乘了好几份。

## 缺失的那一层：一个公共的平台标准

底层挑战超出了一般的数据库自动化。Kubernetes operator 已经显著改善了数据库生命周期管理的许多方面，但组织仍然需要一致的方式，把这些能力跨团队、跨环境地暴露和管理出来。

缺的那块拼图是标准化。

目前仍然没有一个被广泛采用的框架，能够把*开发者申请什么*与*平台团队如何实现*分开。

历史上，Open Service Broker API（OSBAPI）尝试解决的正是这个挑战。

Cloud Foundry 成功使用了 service broker 模型，为基础设施资源提供自助访问。开发者通过标准接口申请服务，而平台运维者可以自由地用任何后端系统实现供给。

这个模型运行得很好。

但 Cloud Foundry 之外的采用一直有限。

把 service broker 概念整合进 Kubernetes 生态的尝试，最终都没能获得 traction。这些努力带来的一条教训越来越清晰：Kubernetes 用户通常期待 Kubernetes 原生的工作流。

对很多工程团队来说，想要的用户体验很直白：

`kubectl apply -f postgres.yaml`

任何要求换一套交互模型的东西，往往都会制造摩擦。

> 💡 **译注**：OSBAPI 的失败不是因为设计得差，而是因为它把「控制面」放在了 Kubernetes 之外。service broker 模型要求平台侧提供一个 HTTP 服务，开发者通过 `cf create-service` 或 `PUT /v2/service_instances/:id` 这类 API 去申请资源；而在 Kubernetes 世界里，所有状态都该体现为 API server 里的对象，被 GitOps 同步、被 RBAC 管控、被 `kubectl get` 观察。一旦资源的真实状态不在这套对象模型里，你就失去了声明式收敛、审计和权限继承——这三点恰恰是平台团队最不愿放弃的。所以问题不是「接口够不够标准」，而是「状态存在哪」。

## 一个 Kubernetes 原生的 service broker 会长什么样？

这给云原生生态提出了一个有意思的问题：

如果专门为 Kubernetes 设计一个现代 service broker 标准，它会是什么样？

这样的系统很可能会保留那些让 OSBAPI 有价值的设计：

- 服务消费者与服务提供者之间有清晰分离
- 标准化接口
- 平台团队可以自由地用不同方式实现服务
- 一致的自助工作流

但它也会拥抱 Kubernetes 原生原则：

- Custom Resource Definition（CRD）
- 声明式工作流
- GitOps 兼容性
- Kubernetes 工具与 API

在这个模型里，一个控制面实现中央治理，同时仍允许本地自助。这种组合为计费、审计与监控、配额分配，以及平台团队在大型组织中需要的其他策略驱动控制打下基础。

一个可能的方向是 Klutch.io，一个正在探索这条路径的开源项目。

Klutch 把 service broker 概念翻译成 Kubernetes 原生资源。这些资源在本地集群中创建，并被复制到一个集中的控制面集群，由那里的自动化系统处理。

实践中，工程团队打交道的是熟悉的 Kubernetes 资源：

```
kind: PostgresService

kind: ServiceBinding

kind: Backup

kind: Restore

kind: BackupSchedule
```

随后由平台团队决定这些资源应该如何被满足。

一个 PostgresService 可以通过以下方式实现：

- 一个开源的 PostgreSQL operator
- 一条自定义的自动化管线
- 一个商业数据库平台
- 一个云托管服务

消费者体验保持不变。

实现方式保持灵活。

同一个 PostgresService，平台团队可以决定用哪种后端满足它——消费者对此毫无感知：

{{< figure src="/images/posts/cncf/1538-on-prem-dbaas-in-2026-platforms-standards-and-gaps/02-klutch-fanout.svg"
    caption="Klutch 的解耦点：本地集群里只有 CRD，中央控制面按策略选择用开源 operator、自建管线、商业平台还是云托管服务来兑现；换后端时本地清单不需要改。" >}}

注意箭头上写的是「复制」而不是「调用」：本地集群与中央控制面之间同步的是对象本身，而不是转发一次远端 HTTP 请求。这正是它与 OSBAPI 那套「开发者调用 broker 接口、broker 在远端开资源」最直观的区别——对象进了 API server，就自动具备 GitOps 同步、RBAC 管控和 `kubectl get` 可观测这三件事。

## 走向共享的 DBaaS 基础

云原生生态已经有很多优秀的积木。

Kubernetes operator 自动化数据库生命周期管理。平台工程实践改善开发者体验。Crossplane 这类工具提供跨基础设施的抽象层。

仍然缺失的，是一个被广泛采用、能把这些积木连接起来的标准。

没有这样的标准，组织就会继续重复构建相似方案——每个方案都有自己的 API、工作流和运维假设。

数据库供给本身不太会自己变简单。随着组织继续采用混合、本地和多云架构，对一致自助模式的需求只会增加。

问题或许不再是 Database-as-a-Service 是否属于 Kubernetes 生态。

更有意思的问题是：云原生社区能否收敛出一个交付它的公共模型。

想了解更多 klutch.io，请访问 <https://anynines.com/products/hub/.>。

---

## 总结

- **两种模式其实是同一个取舍的两种切法**：自管 operator 换来云中立、付出运维责任；Crossplane + 云托管换来开发者体验、付出云依赖与数据主权风险。选哪条取决于你的合规边界画在哪。
- **operator 的边界要认清**：它自动化的是「动作」（failover、scaling、replication），不是「责任」（备份可恢复性、升级策略、on-call）。把 operator 装上不等于把 DBA 干掉。
- **标准缺失才是复读机式重复建设的根因**：Kubernetes 生态里每个组织各写一套 API 和工作流，是因为没有一个把「申请」与「实现」解耦的公共契约。
- **Kubernetes 原生不是审美偏好，是采用前提**：OSBAPI 的失败证明，接口再标准，只要状态不在 API server 的对象模型里，就得不到 GitOps、RBAC 与声明式收敛的好处，也就推不动。
- **判断一个方案是否值得投入**：看它能否让同一份 `kubectl apply` 清单在不同后端（operator / 商业平台 / 云托管）之间平移，并且在换后端时开发者无需改任何东西。Klutch 是这个方向的示例，但还不是既成标准。
