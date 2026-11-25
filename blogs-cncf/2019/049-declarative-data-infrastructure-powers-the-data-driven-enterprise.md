# 声明式数据基础设施如何支撑数据驱动型企业

> 原文标题：Declarative data infrastructure powers the data driven enterprise
> 原文链接：https://www.cncf.io/blog/2019/09/27/declarative-data-infrastructure-powers-the-data-driven-enterprise/
> 发布日期：2019-09-27
> 原文作者：Kiran Mova、Chuck Piercey（MayaData）

---

## 核心要点

- 企业数据项目的最大阻力不是技术工具，而是「人和流程」——原文引用的调研结论是：组织与流程造成的障碍大于技术本身。
- DataOps 借鉴 DevOps，把数据分析师、数据科学家、数据工程师放进同一套共享 KPI 与同一套 CI/CD 流程，而不是按职能切成竖井。
- 关键使能技术是 **Declarative Data Infrastructure（DDI，声明式数据基础设施）**：用 YAML / CRD 描述「我要什么存储和数据服务」，由 Kubernetes 自己收敛到目标状态。
- 典型数据栈分三层：Data Pipeline（Airflow）、Data Access（Kafka / Postgres）、Data Storage（OpenEBS），近几年三层都在往 Kubernetes 上迁移。
- CSI 只统一了「如何挂载存储」，数据本地性、GDPR/HIPAA 合规、多云与混合云、按团队的使用分析与计量这些仍留给厂商——DDI 要补的正是这块。

## 导读

这篇文章要回答的是：为什么很多企业的数据平台建起来了却用不动？作者（来自 MayaData，OpenEBS 背后的公司）的答案是组织结构问题，而解法是把 DevOps 那套「声明式 + 自助 + 版本管理」搬到数据层，也就是 DDI。文章从 DataOps 的定义讲到 data mesh 的三层架构，再落到 CSI 的能力边界与容器附加存储（CAS）如何补位。读完你会有两个具体收获：一是能画出自己数据栈的三层分工并判断哪层该上 Kubernetes，二是明白「声明式」在这里的确切含义——不是写脚本，而是写期望状态并让控制器去收敛。

---

大数据、AI/ML 与现代分析已经渗透到商业世界的每个角落，成为企业战略的关键组成，用来 *更好地服务客户、更快地创新、保持领先于竞争对手*。数据是这一切的核心。本文聚焦 Kubernetes 与相关的容器原生存储技术，如何让数据工程师（也就是 DataOps 团队）构建出可扩展、敏捷、能达成上述目标的数据基础设施。

## 成为数据驱动型企业是一项战略选择

企业正在加大投入，以支撑数据驱动的决策、培育数据驱动的文化。最近一项针对企业高管投资方向的调查显示，数据驱动分析对 C 层的重要性。

值得强调的一个数据点是：**人和流程对落地造成的挑战，大于技术和工具**。

## 什么是 DataOps

Kubernetes 已经改变了应用开发的格局。随着数据 operator 出现在由 Kubernetes 管理的数据基础设施中，我们进入了一个 *自管理数据基础设施* 的新世界，称为 DataOps。受 DevOps 启发，[DataOps](https://www.eckerson.com/register?content=dataops-industrializing-data-and-analytics) 是一种让分布式的自治团队——数据分析师、数据科学家、数据工程师——围绕共享 KPI 协作的方式。

> “DataOps 源自软件工程世界的 DevOps 运动，后者弥合了开发、QA 与运维之间的传统鸿沟，让技术团队能以越来越快的节奏交付高质量产出。同样地，DataOps 把数据架构师、数据工程师、数据科学家、数据分析师、应用开发者和 IT 运维等数据相关方聚到一起……DataOps 对开发、测试和部署那些管理数据流、构建分析方案的代码施加严格的工程纪律。”—— [Wayne W. Eckerson DataOps 白皮书](https://s3.amazonaws.com/eckerson/content_assets/assets/000/000/195/original/DataOPS.pdf?1534882627)

Kubernetes 成功的一个关键方面在于，DevOps 可以通过版本化管理的 Intent/YAML 文件（也就是 GitOps）来驱动一切，用 IT 管理代码的方式——可复现、可扩展——来管理基础设施。同一套思路可以套用到 DataOps 上。

> 💡 **译注**：这里「Intent/YAML」强调的是**意图**而非步骤。传统运维脚本写的是「先做 A 再做 B」，声明式 YAML 写的是「最终必须是这样」；差别在于前者失败后不知道停在哪一步，后者只要控制器还在跑就会不断把现状往期望状态拉。这是后面 DDI 能「自助交付」的前提。

## 竖井式团队与流程会让 DataOps 失败

由围绕专职团队构建的组织竖井所产出的数据管道（今天许多企业仍然如此），其交付责任被拆分到多个职能组，必然受损。组织结构把开发流程约束成「能跨过工具之间缝隙」的某种东西，而这种做法不可避免地容易因官僚体系本身而失败。

## 一体化团队与流程才能让 DataOps 成功

最近一篇关于 [Distributed Data Mesh](https://martinfowler.com/articles/data-monolith-to-mesh.html) 的文章提出了许多组织与技术层面的改变，让数据工程/科学团队变得更高效、更敏捷，就像采用 DevOps/SRE 文化的产品研发团队所取得的成功那样。从以工具为中心转向以 CI/CD 流程为中心，是这一范式的核心。流程与开发执行必然共同演化；不出意外，这类团队本身通常也是分布式的，正如它们所构建的架构一样。在她的论文中，[Zhamak Dehghani](https://twitter.com/zhamakd) 提出了一种把数据当作产品来管理的方法，与施加在商业软件产品和团队上的 DevOps 技法相平行。

她这套方法的核心是重新定义团队及其职责：把架构语境从关注技术和工具（如数据工程师、ML 工程师、分析工程师）转向一个更跨学科的概念，围绕 ***把数据本身当作产品*** 来组织。在这种结构里，每个 Data Product 都有一个独立团队，可以自主创新、选型、实现，并通过标准的 API 契约对外暴露数据结果。

这些团队由多种技能构成：数据工程师、数据科学家、数据分析师、ML 工程师、决策者、数据采集专家、数据产品经理和可靠性工程师（成功的数据产品团队所需的[角色](https://hackernoon.com/top-10-roles-for-your-data-science-team-e7f05d90d961)是清晰的，但一个人可以同时承担多个角色）。关键在于，所有成员都在同一套 DataOps 流程下协作。

## 声明式数据基础设施

DataOps 依赖这样一种数据基础设施：它能抽象掉平台特有的细节，让产品团队专注于自己拥有的数据，同时复用共享资源。支撑 DataOps 的关键使能技术是 **Declarative Data Infrastructure（DDI，声明式数据基础设施）**。DDI 同时指运行在 Kubernetes 上的数据基础设施与存储基础设施，是把计算、网络、存储转换成可扩展、有韧性、自管理的全局资源的技术栈——每个自治团队都能直接使用，而不必等中央存储管理员审批。Kubernetes 及其相关技术已经成为支撑 DDI 技术栈的标准。

举例来说，上面 [data mesh](https://martinfowler.com/articles/data-monolith-to-mesh.html) 示例中的数据基础设施由三层组成：

- **Data Pipeline** 层——例如 **Airflow** 框架
- **Data Access** 层——例如 Apache **Kafka** 或 **Postgres**
- **Data Storage** 层——例如 **OpenEBS**

下图示意这三层与底层 Kubernetes 抽象的关系：

{{< figure src="/images/posts/cncf/049-declarative-data-infrastructure-powers-the-data-driven-enterprise/01-layers.svg" caption="自下而上：Kubernetes 与 CSI 把存储变成 PVC/StorageClass 这样的声明式资源，其上依次叠 Data Storage、Data Access、Data Pipeline 三层。越往上越贴近业务，越往下越需要专业存储能力。" >}}

过去几年，Data Pipeline 层和 Data Access 层下的不少技术都在向 Kubernetes 迁移。例如，数据工程团队从基于 Hadoop 的系统转向 Pachyderm 这类方案并不罕见，他们用 Airflow 把数据管道搬进 Kubernetes，以降低基础设施成本，并构建可复现、有韧性、可扩展的数据管道。

像 Airflow 这样的 Kubernetes 项目，在过去两年里已在数据管道的实现与编排上走向成熟，并正在 Lyft、Airbnb、Bloomberg 等公司被采用。

相应地，数据管道的普及也催生并带动了它所喂养的 Data Access 层与 Data Storage 层的新一批产品与工具。

一个很好的例子是 [Yolean 在 Kubernetes 上预构建的 Kafka 集群](https://github.com/Yolean/kubernetes-kafka)，它交付一个生产级、可定制的 Kafka-as-a-service Kubernetes 集群。最近，[Intuit 用这个模板](https://www.youtube.com/watch?v=1SBxxMzlLAc&feature=youtu.be)把其所有金融应用迁到了 Kubernetes 上。

有两个组件让 Data Access 层更容易落地。第一个是垫片（shim）层，为实例化 Data Access 层（如 Kafka）提供声明式 YAML，可以选本地部署版本或托管服务版本。这种运行 Data Access 层的方式帮助用户从现有实现迁移到 Kubernetes，代价是把用户锁进特定实现。另一种做法是让 Operator 来构建 Data Access 层，使其能跑在任意存储层上，从而避免被云厂商锁定。

Data Storage 层也在经历类似迁移，部分原因在于新的、天然分布式的工作负载崛起，以及一批新用户的出现。已经有一些 Kubernetes 原生存储方案，它们用同样的声明式哲学构建、由 Kubernetes 自己管理，我们称之为 **Declarative Data Plane（声明式数据平面）**。

## 声明式数据平面

数据平面由两部分组成：

1. **Access Layer（访问层）**，主要关注对存储的访问；
2. **Data Services（数据服务）**，如复制、快照、迁移、合规等。

### CSI：标准的声明式存储访问层

Kubernetes 与 CNCF 的厂商及最终用户社区已经能够拿出一个厂商中立的标准——CSI，让任何存储厂商都能为 Kubernetes 工作负载提供存储。工作负载可以运行在任何类型的容器运行时上——docker 或 hypervisor。某种程度上，一些自管理 Data Access 层产品的成功可以归功于 CSI 这个标准，以及 StorageClass、PVC、Custom Resource 与 Operator 这类构件。

然而，CSI 把许多核心数据基础设施的实现细节留给了厂商和服务，例如：

- 数据本地性与高可用
- GDPR 或 HIPPA 合规
- 多云与混合云部署
- 面向各团队的使用分析与可见性

所幸，Kubernetes 通过 custom resource 与 operator 提供的可扩展性，正在催生一批 Kubernetes 原生的新存储技术，有时被称为 [Container Attached Storage（CAS）](https://www.cncf.io/blog/2018/04/19/container-attached-storage-a-primer/)。CAS 以声明式方式把数据服务一直管理到存储设备层。

**声明式（可组合）数据服务**

取决于应用需求，数据平面可以从现有的众多方案中选一种来构建。Kubernetes 与容器帮助重新定义了存储和数据平面的实现方式。

例如，对 Kafka 这类自带复制、重建能力的分布式应用来说，Local PV 正是数据平面所需要的。要在生产中使用 Local PV，通常涉及供应、监控以及备份/迁移的管理——数据基础设施工程师只需启用 Kubernetes 原生工具的部署即可：Operator（可做静态或动态供应）、Prometheus、Grafana、Jaeger 用于可观测性，Velero 用于备份/恢复。

对另一类应用来说，可能需要一个能做复制的数据平面——集群内、跨集群、跨可用区/云——以及快照与克隆。借助 custom resource 与 operator，Kubernetes 原生项目如 **Rancher**、**Longhorn** 和 **OpenEBS** 涌现出来，对抗 Kubernetes 生态中的云厂商锁定：它们不仅为本地或云上的存储资源管理提供统一的体验和工具，还复用并优化企业在传统存储上已有的投入。

**下一代：声明式数据平面**

有了统一体验和声明式接口来管理存储/数据服务，数据工程师就能以标准方式与数据基础设施交互。在 CSI 基础上，OpenEBS、Velero 这类项目，KubeMove、SODA Foundation（即 Open Data Autonomy/OpenSDS）这类标准，正致力于为本地和云上实现易用的 Kubernetes 存储服务，并推动 [Declarative Data Plane](https://www.slideshare.net/MayaDataInc/container-attached-storage-with-openebs-cncf-paris-meetup?qid=a07c9760-a68f-4591-94d9-a3945fb2f1aa)（即 DDP）的标准化。

DDP 为下一代分布式应用的 DataOps 提供了若干在架构上至关重要的能力：

- 让自治团队管理自己的存储
- 可扩展的多语言（polyglot）大数据存储
- 静态数据与传输中数据的加密
- 计算与数据本地性
- GDPR 或 HIPPA 合规
- 多云与混合云部署
- 备份与迁移
- 面向各团队的使用分析与可见性

DDI 项目得到了大型企业中已采用 Kubernetes 的基础设施团队支持，他们用 Kubernetes 和 OpenEBS 这类项目来交付：

- Etcd As a Service
- ElasticSearch As a Service
- PostgreSQL As a Service
- 多种类型的 ML 管道（其中一个有前景的是 GitHub 上的 MELTANO）
- Kafka as a Service

这些实践表明，企业客户正在充分利用声明式数据基础设施所提供的能力。这些企业借助 DDI 在数据层带来的显著架构增强，交付更快、更好、更具差异化竞争力的企业分析。DDI 也有助于实现基础设施/成本的最优使用。

**声明式数据基础设施已成定局**

以声明式（GitOps）方式管理数据基础设施的趋势会持续下去。我们最近听到一家大型企业的高管说：如果技术栈不是声明式的，它就是不可运维的。

## 总结

- 文章的核心判断是「组织先行」：同一套工具在竖井式团队手里做不出 DataOps，先改团队边界（数据即产品、独立团队 + 标准 API 契约），工具才有意义。
- 三层数据栈（Pipeline / Access / Storage）里，最容易上 Kubernetes 的是 Pipeline 与 Access，最难的是 Storage——因为它牵涉数据本地性、合规与备份迁移，这正是 DDI/DDP 要解决的部分。
- CSI 的边界要看清：它统一的是「挂载接口」，不负责高可用、合规、多云、计量；把 CSI 当成完整存储方案是常见误解。
- 「把 Data Access 层封装成 shim YAML」与「让 Operator 自己构建 Data Access 层」是两条路，前者迁移快但会锁进特定实现，后者可移植但工程量大——选型时要明确接受哪一种代价。
