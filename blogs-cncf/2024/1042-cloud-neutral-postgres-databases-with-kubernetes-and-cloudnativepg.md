# 用 Kubernetes 与 CloudNativePG 构建云中立的 Postgres 数据库

> 原文标题：Cloud Neutral Postgres Databases with Kubernetes and CloudNativePG
> 原文链接：https://www.cncf.io/blog/2024/11/20/cloud-neutral-postgres-databases-with-kubernetes-and-cloudnativepg/
> 发布日期：2024-11-20
> 原文作者：Gabriele Bartolini

---

## 核心要点

- 2023 年全球数据库市场增长 13.4%，其中近 80% 是 PostgreSQL 这类关系型系统，PostgreSQL 也是 Stack Overflow 2024 调查中最受欢迎的数据库。
- 作者用「云中立」（cloud neutral）而非「云无关」（agnostic）：不自欺地认为可以完全不依赖云，而是有意识地承担更多运维责任，换取供应商选择上的自由。
- 四种部署形态各有取舍：本地部署可控但慢、IaaS 灵活但 Day 2 仍靠 DBA、DBaaS 快但锁厂商且数据可移植性差。
- Kubernetes 提供标准化抽象层，CloudNativePG 以 Operator 模式补上 PostgreSQL 缺失的高可用、自愈、备份与 PITR 能力。
- 一份 `Cluster` 资源即可跨裸金属、私有云、EKS/AKS/GKE 原样部署，年可用性可达 99.99%，且无厂商锁定。
- 决策前提是人：如果团队里没有具备 Kubernetes 知识的 DBA，继续用裸金属、虚拟机或 DBaaS 反而更稳妥。

## 导读

这篇文章回答一个很现实的问题：既然公有云的托管 PostgreSQL 又快又省心，为什么还有一批组织把数据库搬回 Kubernetes，甚至搬回裸金属？作者 Gabriele Bartolini 是 CloudNativePG 的创始人之一，他用「云中立」替代常说的「云无关」，逐一拆解本地部署、IaaS、DBaaS 三种形态的代价，再说明 Kubernetes + CloudNativePG 这套组合如何把 Day 1 与 Day 2 操作统一起来。文末的三张对照表是全文精华——它把厂商锁定风险、成本可预测性、数据可移植性这些抽象议题落成了可以逐行打勾的决策依据。需要注意作者身份带来的立场，但不影响这些对照维度本身的价值。

---

## 摘要

*本文深入探讨 PostgreSQL 部署中的「云中立」概念——相比「无关」（agnosticism），我更愿意用这个词。文章强调 Kubernetes 作为云中立平台的变革性影响，它让组织能够在包括本地、混合与多云在内的多样环境中部署和管理 PostgreSQL。文中审视了供应商锁定、成本可预测性与开发速度等关键组织层面的考量，以及从传统本地 Linux 到现代 Kubernetes 方案的多种部署模型。讨论强调让数据库管理员（DBA）参与云原生架构转型的重要性，并给出 CloudNativePG 作为构建可扩展、灵活且云中立的 PostgreSQL 生态的稳健方案。*

## 引言

对数据库的需求仍在快速增长。Gartner 报告称，2023 年全球数据库市场增长了 13.4%，其中近 80% 的数据库是 [PostgreSQL](https://www.postgresql.org/) 这类关系型系统。超大规模云厂商——Amazon、Google、Microsoft——不断扩展的 Database-as-a-Service（DBaaS）供给进一步推动了这一增长。PostgreSQL 已经稳固了自己[最受欢迎数据库](https://survey.stackoverflow.co/2024/technology#1-databases)的地位，采纳率持续上升，原因不仅是技术优势，也在于它能降低供应商锁定。

虽然公有云服务仍然主导市场，但许多依赖 PostgreSQL 的组织正越来越多地把 [Kubernetes](https://kubernetes.io/) 当作基础设施战略的核心部分。这一转向的动力来自对**云中立**的追求：让企业避开供应商层面的锁定、获得更大灵活性，同时有意识地承担更多运维责任。拥抱 Kubernetes 还让组织释放出交付多云与混合云方案的潜力，为全球客户提供更多样的服务。下面我们就来看看，这一转变是如何、以及为什么会通过 [CloudNativePG](https://cloudnative-pg.io/) 技术栈重新定义 PostgreSQL 部署的未来。

## 本地部署的 PostgreSQL

我在 2000 年代初开始在生产环境使用 PostgreSQL 时，是把它跑在带硬件 RAID 控制器和多块本地盘的裸金属 Linux 操作系统上。为了优化成本与资源利用率，我会在同一台机器上跑多个 PostgreSQL 实例，各自绑定不同的 TCP 端口。这在当时是整合数据库基础设施的常见做法。

随着技术演进，虚拟化与配置管理工具的兴起显著改善了本地数据库管理。这些创新推动了 PostgreSQL 的全球普及，也让本地部署成为那些需要对基础设施拥有完整控制权与所有权的组织的可靠选项。

今天，本地部署往往受到那些对自己工作负载有深刻理解、且必须自行管理系统安全、性能、业务连续性与合规性的组织青睐。行业特定监管、政府强制要求以及数据主权要求，使这种方式在某些行业里不可替代。

## 云上的 Postgres：基础设施即服务（IaaS）

2000 年代后期，随着云计算的快速成长，infrastructure-as-a-service（IaaS）的兴起带来了一次重大转变。到 2010 年代初，Postgres 数据库开始从传统本地数据中心迁移到云端方案，用户可以按需租用虚拟服务器和存储，并按实际资源用量付费。

借助 Terraform 这类工具和 Ansible 这类自动化平台，PostgreSQL 数据库的供给、部署与配置变得高效得多，尤其在 Day 1 操作上。然而，尽管在速度和灵活性上有优势，Day 2 操作——例如可用性、维护、扩缩容与优化——仍然需要数据库管理员（DBA）大量参与，并且常常被局限在数据库领域内，与更广泛的基础设施和应用脱节。

IaaS 方案缩短了供给计算与存储的前置时间，但也带来供应商锁定与成本不可预测的挑战——尽管它承诺了按量付费的节省。混合云与多云战略旨在降低供应商依赖，但其落地往往复杂且资源密集。

*有意思的是，IaaS 在加速 platform-as-a-service（PaaS）与 software-as-a-service（SaaS）崛起方面也起了关键作用。一个典型例子是 Heroku——这个开创性的 PaaS 在 Ruby 开发者中颇受欢迎，并对 2010 年前后 PostgreSQL 采纳率的增长贡献显著。*

## 云上的 Postgres：数据库即服务（DBaaS）

在 IaaS 模式之上，PostgreSQL 的 Database-as-a-Service（DBaaS）自 2013 年起越来越流行，尤其是对那些希望把大部分 Day 2 操作外包出去的组织。在 DBaaS 里，服务商管理底层基础设施、操作系统与 PostgreSQL 服务器，客户则可以专注于应用开发和业务需求。

今天，DBaaS 几乎就是云数据库的同义词。主要云厂商提供 [Amazon RDS for PostgreSQL](https://aws.amazon.com/rds/postgresql/)、[Google Cloud SQL for PostgreSQL](https://cloud.google.com/sql/docs/postgres)、[Azure Database for PostgreSQL](https://azure.microsoft.com/en-us/products/postgresql) 这样的 DBaaS 方案，此外还有专门化方案，比如我所在公司提供的 [EDB Postgres AI Cloud Service](https://www.enterprisedb.com/products/edb-postgres-ai-cloud-service)。这些服务通过提供高可用、灾难恢复与可观测性（含跨多个云区域的地理冗余）来简化数据库管理。

DBaaS 显著降低了基础设施复杂度与运维开销，但它限制了你对 PostgreSQL 后端的直接控制，通常只提供一个 PostgreSQL 连接、CLI 或基于 Web 的 dashboard。这种取舍能加快开发速度，但也引入供应商锁定、成本不可预测与数据可移植性方面的隐忧。近期欧盟的 [Data Act](https://digital-strategy.ec.europa.eu/en/policies/data-act) 突显了数据可移植性的重要性（即在云厂商之间切换、实施多云/混合方案、以及不停机迁移数据），敦促组织在采用 DBaaS 时审慎考虑这些因素。除非该 DBaaS 本身就按多云思路设计、并针对 PostgreSQL 专门优化（就像 EDB 的方案），否则把数据从云服务商迁移出去可能相当困难。

## 云中立的 PostgreSQL

在本地、IaaS 以及混合/多云环境之间管理 PostgreSQL，会暴露大量复杂度与运维层面的取舍。每种场景都有自己的难题，使得保持一致性与灵活性变得困难。

云中立的方法提供了解法：它带来高度可移植的基础设施，让云与本地环境之间的切换变得顺滑。这个模型同时支撑 Day 1 任务（供给、搭建）与 Day 2 任务（扩缩容、监控、备份），而不牺牲性能或可管理性。通过使用开源技术与标准化 API，组织可以避开供应商锁定、降低运维开销，并保留选择最优基础设施的灵活性。

我们提出的云中立 PostgreSQL 方案基于 CloudNativePG 开源技术栈，由 Kubernetes、PostgreSQL 与 CloudNativePG 组成。这个技术栈已经在帮助全球组织构建高度可移植的基础设施，可以部署在本地（含裸金属）或混合配置中。通过利用超大规模云厂商的 Kubernetes-as-a-service（KaaS）方案，如 [Amazon EKS](https://aws.amazon.com/eks/)、[Azure AKS](https://azure.microsoft.com/en-us/products/kubernetes-service)、[Google GKE](https://cloud.google.com/kubernetes-engine/)，或 [Red Hat OpenShift](https://www.redhat.com/en/technologies/cloud-computing/openshift) 这类容器平台，乃至标准 Kubernetes 发行版，企业就能拥抱云中立。

### 用 Kubernetes 实现云中立

Kubernetes 是一个开源平台，为在 Linux 容器中管理基础设施与应用提供了标准抽象层。它的模块化设计、可扩展性、容错与自愈能力，以及对 [Infrastructure as Code（IaC）](https://dora.dev/capabilities/flexible-infrastructure/)原则的遵循，使它成为追求高度可移植、云中立基础设施的组织的理想选择。

Kubernetes 是 [Cloud Native Computing Foundation（CNCF）](https://www.cncf.io/)最受欢迎的项目，可以部署在任何地方——从裸金属服务器到虚拟机。组织可以根据自身专业程度，在自管理 Kubernetes 与托管 KaaS 方案之间选择。此外，基于 Kubernetes 的企业级平台（如 Red Hat OpenShift、Suse Rancher、VMware Tanzu）把云中立延伸到企业环境，便于在本地、私有云与公有云基础设施之间顺畅迁移。

Kubernetes 释放出真正云中立的基础设施，让组织能以极小的代码或配置改动，把工作负载部署在私有云、公有云或混合云中。得益于 [GitOps 与 IaC 的集成](https://dora.dev/capabilities/flexible-infrastructure/)，Kubernetes 是云中立 PostgreSQL 的关键使能者，为面向未来的数据库部署提供了所需的灵活性。

### 用 CloudNativePG 实现 PostgreSQL 的云中立

Kubernetes 为基础设施与容器化工作负载带来了云中立，但在这种环境里管理 PostgreSQL 数据库有其独特挑战。Kubernetes 把 PostgreSQL 当作又一个普通应用，而依赖 [`Deployment`](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) 和 [`StatefulSet`](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 这类标准资源是[不够的，因为数据库本身固有的复杂度太高](https://www.gabrielebartolini.it/articles/2024/06/kubernetes-just-turned-ten-where-does-postgresql-stand/#the-operator-pattern-essential-for-databases)。虽然我们常努力不再把数据库当作「*宠物*」、转而采用「*牲畜*」模型，但要记得 PostgreSQL 的吉祥物是*大象*——象征着力量，也需要细致的照料（与其说「牲畜」，也许「*象群*」是更贴切的比喻）。

这正是 PostgreSQL Operator 登场的地方。Operator 模式通过自定义资源、控制器与声明式配置扩展 Kubernetes 的能力，让 PostgreSQL 这类复杂应用能以云原生方式被编排。

> 💡 **译注**：为什么数据库一定要 Operator 而不能用 `StatefulSet`？因为 `StatefulSet` 只解决了「每个 Pod 有稳定名字和稳定盘」这一件事，它不理解谁是主、谁是从、什么时候该提升副本、备份做到哪了。Operator 把 DBA 脑子里的那套操作手册（选主、故障切换、做基础备份、回放到某个时间点）编码成控制器里的调和循环，于是「期望状态」才能覆盖数据库语义。这也是「宠物 vs 牲畜」比喻在数据库上失灵的原因——数据库的每个实例都有身份和角色，不能被当成可随意替换的一次性资源。

一个设计良好的 PostgreSQL Operator 会提供必需的自定义资源与控制器，使 Kubernetes 能高效地管理数据库。这确保 PostgreSQL 满足高可用、自愈、可扩展与安全这些核心云原生要求，同时还能发挥它强大的业务连续性特性，包括 Hot Standby、同步复制、级联复制这类原生复制机制，以及对热备、持续备份与 Point-in-Time Recovery（PITR）的支持。这些能力合在一起，构成了云原生世界里数据完整性、韧性与运维卓越的坚实基础。

市面上有若干 PostgreSQL Operator，但我将聚焦 [CloudNativePG](https://cloudnative-pg.io/)，原因有几个：

- 我是这个项目的创始人兼维护者之一。
- 它是[开源](https://github.com/cloudnative-pg/cloudnative-pg/blob/main/LICENSE)的，采用 Apache License 2.0。
- 它是唯一一个[由厂商中立的社区治理](https://github.com/cloudnative-pg/governance/blob/main/GOVERNANCE.md)的 PostgreSQL Operator。虽然最初的创造者与主要贡献组织 EDB 已于 [2022 年 5 月把知识产权捐赠给 CloudNativePG 社区](https://www.enterprisedb.com/blog/introducing-cloudnativepg-new-open-source-kubernetes-operator-postgres)，但项目现在由社区公开管理。
- 它是唯一一个[提交到 CNCF Sandbox](https://github.com/cncf/sandbox/issues/128) 的 PostgreSQL Operator。
- 它是 [GitHub 上最受欢迎的 PostgreSQL Operator，超过 4.5k stars](https://star-history.com/#cloudnative-pg/cloudnative-pg&zalando/postgres-operator&CrunchyData/postgres-operator&ongres/stackgres&percona/percona-postgresql-operator&reactive-tech/kubegres&cybertec-postgresql/CYBERTEC-pg-operator&Date)、[5800 万次下载](https://github.com/cloudnative-pg/cloudnative-pg/pkgs/container/cloudnative-pg)，采纳率增长最快，[社区活跃度](https://github.com/cloudnative-pg/cloudnative-pg/graphs/community?period=last_year)也最高。
- [文档](https://cloudnative-pg.io/documentation/current/)非常完整。
- [CloudNativePG 是 Kubernetes 原生的](https://youtu.be/Nsu5Em8Ig88?si=1dyTjy0l5EKgPrXi&t=1059)，充分利用并扩展了 Kubernetes API。它完全声明式、默认安全，并与云原生标准可观测性工具无缝集成。
- CloudNativePG 与 Kubernetes 存储项目协作，以应对大型数据库工作负载的特殊需求，特别是在备份/恢复所需的卷快照，以及为性能与数据持久性服务的本地存储这两个方向上。

通过定义一个 CloudNativePG `Cluster` 资源，用户就能确保其 PostgreSQL 数据库（一个 primary 节点加任意数量只读副本）在业务连续性场景下以最小的 Recovery Time Objective（RTO）与 Recovery Point Objective（RPO）运行，一年内实现 99.99% 可用性在现实中是可达的。同一份资源可以不加修改地部署到任何云环境，或部署到多个 Kubernetes 集群以支撑混合云与多云场景，并自动处理大部分 Day 2 操作。用户对自己的数据保有完全控制权、没有厂商锁定，从而确保欧盟 Data Act 所要求的完整数据可移植性（PostgreSQL 原生的流复制——逻辑或物理——支撑了这种灵活性）。

这就是建立在 Kubernetes 与 PostgreSQL 之上的 CloudNativePG 技术栈如何交付真正的云中立。

下图是这个技术栈的分层结构：

{{< figure src="/images/posts/cncf/1042-cloud-neutral-postgres-databases-with-kubernetes-and-cloudnativepg/01-stack-layers.svg"
    caption="CloudNativePG 技术栈分层：上层是 PostgreSQL 集群的复制与备份能力，中间由 Operator 通过 CRD 声明式驱动，底层靠 Kubernetes 抹平裸金属、虚拟机与各家托管 K8s 的差异。" >}}

此外，Kubernetes 的调度能力让用户可以[为 PostgreSQL 工作负载分配特定机器](https://cloudnative-pg.io/documentation/current/architecture/#reserving-nodes-for-postgresql-workloads)。通过[给节点打标签与污点、并在 CloudNativePG `Cluster` 资源上定义亲和规则与容忍](https://cloudnative-pg.io/documentation/current/scheduling/#isolating-postgresql-workloads)，PostgreSQL 可以在物理层面与其他应用完全隔离，同时在逻辑层面无缝集成。这种做法与[微服务数据库架构](https://www.gabrielebartolini.it/articles/2024/02/maximizing-microservice-databases-with-kubernetes-postgres-and-cloudnativepg/)相呼应——应用与其后端共存于同一个 Kubernetes namespace 中。

### 用 CloudNativePG 实现 PostgreSQL DBaaS 的云中立

更进一步，CloudNativePG 技术栈是在逻辑层面隔离应用与后端数据库、同时提供云中立 database-as-a-service（DBaaS）方案的绝佳选择。依靠 [load balancer service](https://www.gabrielebartolini.it/articles/2024/08/cnpg-recipe-12-exposing-postgres-outside-kubernetes-with-service-templates/) 这类标准资源，可以安全地把 PostgreSQL 暴露到 Kubernetes 之外。这套配置同时服务组织内部客户与外部客户，[IBM 的 Cloud Pak、EDB 的 Postgres AI Cloud Service 以及 Tembo](https://github.com/cloudnative-pg/cloudnative-pg/blob/main/ADOPTERS.md) 就是例证。

### 裸金属 PostgreSQL 的回归

关于 Kubernetes 最常见的误解之一，是它只能在虚拟机上运行。实际上，Kubernetes 在不需要 hypervisor 的裸金属基础设施上运行得同样有效——甚至更高效。下图给出裸金属节点与虚拟机节点关键层次的简化视图。

{{< figure src="/images/posts/cncf/1042-cloud-neutral-postgres-databases-with-kubernetes-and-cloudnativepg/02-baremetal-vs-vm.svg"
    caption="同一个 Kubernetes，两种节点底座：裸金属省掉了 hypervisor 与网络卷这两层 I/O 转发，对有状态负载的意义远大于对无状态服务。" >}}

直接在宿主机上运行时，容器可以充分榨取底层硬件，消除虚拟化的开销，甚至[相比虚拟机把效率与性能翻倍](https://thenewstack.io/does-kubernetes-really-perform-better-on-bare-metal-vs-vms/)。这对数据库这类有状态工作负载尤其重要——它们可以被部署在专用的裸金属 Kubernetes 节点上，并享受本地挂载存储带来的好处。这种配置为数据库专业人员创造了一个独特机会：用声明式配置无缝管理极度高性能、健壮的 shared-nothing PostgreSQL 集群架构。*（毕竟 CloudNativePG 的存在本身就源于我的团队在 2019 年末启动 Postgres 计划时做的第一个 fail-fast 实验，目的就是[测量 Kubernetes 在裸金属上的性能](https://www.enterprisedb.com/blog/local-persistent-volumes-and-postgresql-usage-kubernetes)——你可能已经猜到了，结果自己会说话。）*

得益于 CloudNativePG 技术栈，PostgreSQL DBA 现在可以在本地 Kubernetes 上、在裸金属上运行 PostgreSQL，并用对称架构把它复制到私有或公有的 Kubernetes 集群之间。这为混合云环境提供了一种高度可移植、标准化的做法——一个真正云中立的 PostgreSQL 方案，可以帮助逆转或减缓数据库迁往公有云的趋势，让部署回到混合云或完全本地的形态。

## PostgreSQL DBA 的机会

正如我之前写过的，[PostgreSQL DBA 在面对 Kubernetes 时正处于职业生涯的关键十字路口](https://www.gabrielebartolini.it/articles/2024/08/the-urge-of-t-shaped-profiles-to-smooth-the-challenges-of-running-postgres-in-kubernetes/)：是拥抱它、回避它，还是否认它？

过去五年我把我的 Cloud Native 计划都投入在让 PostgreSQL 更容易跑在 Kubernetes 上，现在我正转向下一个阶段——帮助 PostgreSQL 专家平滑过渡到 Kubernetes 生态。虽然今天在 Kubernetes 里拉起一个 PostgreSQL 集群已经变得非常简单，但仍有一大片广袤且基本未被测绘的机会领域，只有经验丰富的 PostgreSQL 专家才能充分探索与掌握。这一转变无疑需要 DBA 付出努力与适应，他们必须建立足够的 Kubernetes 知识（T 型能力画像），以便从 day 0（规划）起就能与 Kubernetes 专家就 PostgreSQL 数据库有效协作。但回报是明确的，那些成功走过这段路的 PostgreSQL DBA 也印证了这一点。在很多方面，这次转变与 DBA 过去二十年从裸金属走向虚拟机的经历如出一辙。

根据我的经验，PostgreSQL DBA 深度欣赏开源软件，也熟悉 Linux 命令。Kubernetes 与 Linux、PostgreSQL 一样，是历史上最迷人、最具变革性的开源项目与社区之一。Kubernetes 虽然庞大复杂，但它是模块化的——意味着 DBA 不必掌握它的每个方面。他们只需聚焦管理 CloudNativePG PostgreSQL 集群所必需的部分：理解 pod 与容器、网络（service 资源）、存储（storage class、persistent volume claim、persistent volume），并对 IaC、GitOps、TLS 证书、监控（用 Prometheus 做指标与告警）、日志（因为日志不落盘）这些方面与基础设施管理员有效协作。投入一两个月的学习，可以解锁未来十年的新机会。

## 云数据库背后的决策过程

要在基础设施层实现真正的云中立，你的组织需要通过内部团队或外部合作来建立或获取 Kubernetes 专业能力。这种能力的要求随平台选择而变——是上游 Kubernetes（技能要求最高）、Kubernetes-as-a-Service（KaaS），还是 Red Hat OpenShift、SUSE Rancher 这类企业级容器平台。

下面的流程基于我过去五年对客户旅程与对话的经验和分析，勾勒出采用 CloudNativePG 技术栈的决策路径。虽然做了简化，但它准确反映了行业的大趋势，即便某些细节在具体情境中会有差异。

对于希望把云中立延伸到 PostgreSQL、并充分利用 CloudNativePG 技术栈的组织，让 PostgreSQL DBA 从一开始就参与进来是必要的。如果你的团队缺乏 Kubernetes 知识，或者你的 DBA 不愿接受这一转变，那么坚持更熟悉的选项——在裸金属、虚拟机或 Infrastructure-as-a-Service（IaaS）上运行 PostgreSQL——可能更为稳妥。为了简化，这些情况没有在流程中显式画出：此时 DBA 也可能转而依赖 Database-as-a-Service（DBaaS）方案，尤其当决策由开发者等其他干系人推动时。

对于没有专职 DBA、也没有 Kubernetes 专业能力的组织，DBaaS 仍然是流行且务实的选择。

不过，在那些已战略性采纳 Kubernetes、但没有专职 DBA 的组织中，一个增长中的趋势正在形成。这些公司正用 CloudNativePG 技术栈为内部客户——主要是其他部门的开发者与工程师——提供 Database-as-a-Service。这种做法在传统基础设施管理与完全托管的云 DBaaS 之间提供了一种折中方案。虽然我不能披露具体公司名，但这个用例在制造业、银行业、金融、支付、汽车与 IT 服务等行业的大型企业中越来越常见。这一趋势在欧洲尤其明显，那里的组织往往更偏好本地基础设施。CloudNativePG 技术栈在逻辑与物理两个层面提供工作负载的声明式隔离，使 PostgreSQL 能够整合到裸金属 Kubernetes 节点上，为基础设施管理员与 DBA 创造双赢。

最后需要强调一点：CloudNativePG 的创造者与创始方 EDB 有条件帮助全球企业把它们的 Postgres 数据库迁移到 Kubernetes。EDB 处于 PostgreSQL on Kubernetes 技术的最前沿，是 CNCF 的 Silver Member，也是唯一积极参与 PostgreSQL 开发的 Kubernetes Certified Service Provider。EDB 提供 CloudNativePG 的长期支持版本 EDB Postgres for Kubernetes（PG4K），它同时提供对 EDB Postgres Advanced Server（EPAS）的访问以简化 Oracle 迁移，以及面向 active-active 工作负载的 EDB Postgres Distributed for Kubernetes（PGD4K）。

## 结论

总结一下：Kubernetes 作为云中立平台的崛起，正在彻底改变 PostgreSQL 在多样环境中的部署与管理方式。虽然蓝图与最佳实践能提供有价值的指导，但正确的部署选择最终取决于你组织的具体需求与团队的专业能力。

下表汇总了当今主要 PostgreSQL 部署模型（从传统本地 Linux 到现代基于 Kubernetes 的方案）在关键**组织层面考量**上的表现——例如供应商锁定、成本可预测性与开发速度。

| 考量项 | 本地部署 PostgreSQL | 云上 PostgreSQL（IaaS） | 云上 PostgreSQL（DBaaS） | 云中立 PostgreSQL（KaaS） | 云中立 PostgreSQL（自管理） |
| --- | --- | --- | --- | --- | --- |
| 部署模型 | 采购 / 按量消费 | 按量消费 | 按量消费 | 按量消费 | 采购 / 按量消费 |
| 成本可预测性 | 高 | 低/中 | 低 | 中 | 高 |
| 数据库应用的上市时间 | 慢 | 中 | 快 | 快 | 快 |
| 供应商锁定风险 | 低/无 | 通常偏高 | 高 | 低 | 低/无 |
| 可否用作 DBaaS | 否 | 可，对内与对外 | 不适用 | 可，仅对外 | 可，对内与对外 |

在讨论完这些组织因素后，我们可以深入到**基础设施与操作系统层**，看看文中讨论的这些部署选项在关键技术差异上的表现：

| 考量项 | 本地部署 PostgreSQL | 云上 PostgreSQL（IaaS） | 云上 PostgreSQL（DBaaS） | 云中立 PostgreSQL（KaaS） | 云中立 PostgreSQL（自管理） |
| --- | --- | --- | --- | --- | --- |
| 硬件成本 | 高 | 无 | 无 | 无 | 高 |
| 安装方式 | 操作系统上装包 | 操作系统上装包 | 不适用 | 不可变容器 | 不可变容器 |
| 裸金属 + 本地存储支持 | 支持 | 通常不支持 | 不支持 | 通常不支持 | 支持 |
| 系统配置控制权 | 高 | 高 | 无 | 无 | 高 |
| 私有云能力 | 支持 | 不支持 | 不支持 | 不支持 | 支持 |
| 公有云可用性 | 不支持 | 支持 | 支持 | 支持 | 支持，可通过 IaaS 实现 |
| 混合云支持 | 支持 | 支持 | 不支持 | 支持 | 支持 |
| 多云支持 | 不支持 | 支持，但很难 | 不支持 | 支持 | 支持，有可能 |

到这里，所有主要的组织与架构考量都已覆盖，你该选哪种云模型的答案大概清楚了。不过，同样重要的是评估与 Postgres **数据库**本身及其所管理**数据**相关的方面。这些因素汇总在下表，它们可能对你的最终部署选择产生显著影响：

| 考量项 | 本地部署 PostgreSQL | 云上 PostgreSQL（IaaS） | 云上 PostgreSQL（DBaaS） | 云中立 PostgreSQL（KaaS） | 云中立 PostgreSQL（自管理） |
| --- | --- | --- | --- | --- | --- |
| 业务连续性与合规 | 支持，承担全部责任 | 支持，从操作系统往上 | 不支持，仅数据库内容 | 支持，数据库层面 | 支持，承担全部责任 |
| Day 2 操作（维护） | 手工 | 手工 | 自动化 | 自动化 | 自动化 |
| 数据可移植性（欧盟 Data Act） | 支持 | 支持 | 不支持 | 支持 | 支持 |
| PostgreSQL 配置控制权 | 高 | 高 | 有限 | 高 | 高 |
| 数据库性能 | 高 | 中 | 中 | 中 | 高 |
| Postgres 扩展支持 | 完全控制 | 完全控制 | 由供应商控制 | 完全控制 | 完全控制 |
| Postgres PKI 支持（mTLS） | 支持，配置复杂 | 支持，配置复杂 | 支持 | 支持 | 支持 |

借助 CloudNativePG，组织可以采用一套健壮、高性能且标准化的方式来在裸金属、混合云或多云环境中运行 PostgreSQL 集群，全部由声明式配置驱动。这使 DBA 能落地云中立、shared-nothing 的架构，既避开供应商锁定，又对数据与性能保有完全控制权。随着企业越来越多地离开依赖云的模式，CloudNativePG 为在多样而复杂的环境中管理 PostgreSQL 提供了一个可扩展、面向未来的方案——包括回归本地部署。

---

## 总结

- **「云中立」不等于「云无关」**：作者刻意区分这两个词，是因为完全不依赖云并不现实；云中立的实际含义是「随时可以换地方跑」，代价是你得自己承担更多 Day 2 责任。
- **四种形态不是优劣排序，而是取舍组合**：本地部署（控制力最强、最慢）、IaaS（灵活但 DBA 负担重）、DBaaS（最快但锁厂商、数据可移植性差）、Kubernetes + CNPG（兼顾可移植与自动化，但要求团队有 K8s 能力）。
- **Operator 模式是数据库进 K8s 的前提**：`Deployment`/`StatefulSet` 表达不了主从角色、选主、PITR 这些语义；只有 CRD + 控制器才能把 PostgreSQL 的复制与备份能力翻译成声明式 API。
- **裸金属回归的技术理由**：省掉 hypervisor 与网络卷两层转发，对有状态负载的 I/O 路径收益远大于无状态服务；配合节点标签/污点还能做到物理隔离、逻辑集成。
- **决策的落点是人的能力**：文中最务实的一句是——如果 DBA 不愿学 Kubernetes，就别强行上 CNPG；此时裸金属、虚拟机或 DBaaS 是更负责的选择。
- **注意作者立场**：作者是 CloudNativePG 创始人、EDB 的 Chief Architect，项目对比与产品推荐部分带有明显倾向；三张对照表的维度仍然值得直接拿来用。
