# Grafana Metrics Enterprise 发布：面向企业规模的 Prometheus-as-a-service

> 原文标题：Introducing Grafana Metrics Enterprise, a Prometheus-as-a-service solution for enterprise scale
> 原文链接：https://grafana.com/blog/introducing-grafana-metrics-enterprise-a-prometheus-as-a-service-solution-for-enterprise-scale/
> 发布日期：2020-09-18

---

## 核心要点

- Grafana Labs 发布 Grafana Metrics Enterprise（后更名为 Grafana Enterprise Metrics），一个基于 Cortex 的可扩缩、Prometheus 兼容的指标服务，面向大型组织。
- Prometheus 在企业里的四个具体痛点：单进程模型需自行做功能分片、HA 靠成对实例抓同一批 target（重启即出现图上空洞）、没有访问控制与多租户、pull 模型与防火墙/网络分区冲突。
- 产品形态是**单一二进制**即可部署与扩缩，组织只需额外提供 S3 兼容存储，从而把「用开源组件自己拼一套监控栈」这件事省掉。
- 实例管理（instance / access policy / token）让单个集群上从 1 个扩到数百个指标实例；每个实例是集群内的逻辑隔离，配合细粒度访问控制可按租户限制写入、放开全局读。
- 支持用 OpenID Connect 做集中认证，管理员可以不发 token，把企业现有认证提供方接进来。
- Grafana Labs 有 8 位 Cortex 维护者中的 5 位；官方承诺 Grafana Metrics Enterprise 与开源 Cortex 功能 100% 兼容，新增能力只做增量。

## 导读

这是一篇产品发布公告，回答的是「大型组织想继续用 Prometheus，但单机形态撑不住了怎么办」。文章的论证路径是：先把 Prometheus 在企业环境里的四类具体障碍列清楚（分片、HA、多租户、pull 模型与网络），再指出 Cortex 正是为解决这些问题而生的 CNCF 孵化项目，而 Grafana Labs 是该项目的主要贡献方，于是产品化的 Metrics Enterprise 就成了自然的下一步。读完你会知道这个产品提供了什么（单二进制、S3 后端、实例管理、细粒度访问控制、OIDC 认证）以及与开源 Cortex 的边界在哪里——它不加不减地打包 Cortex，再补上企业需要的管理与认证能力。由于是公告，本文不含基准测试数据，也不讨论具体部署架构。

---

今天，我们宣布推出 Grafana Labs 的新产品：[Grafana Metrics Enterprise（编者注：现名为 Grafana Enterprise Metrics）](https://grafana.com/products/enterprise/metrics/)，一个可扩缩的 Prometheus 兼容服务，专为大型组织设计，使用顺滑、维护简单。

过去几年里，[Prometheus](https://grafana.com/oss/prometheus/) 的流行度持续上升，已成为 Kubernetes 周边云原生生态事实上的监控系统——这是有理由的。它有一个简单而强大的数据模型，以及一门让你分析应用与基础设施表现的查询语言。

但在更大的企业里运行 Prometheus 就复杂得多。他们要面对规模问题、Prometheus 拉取式架构与其网络拓扑之间的阻抗不匹配，以及安全合规要求。

## 大规模使用 Prometheus 的挑战

虽然在 Kubernetes 这类复杂分布式环境中使用 Prometheus 有显而易见的优势，但在企业层面采用这项技术也有充分记录的挑战：

1. Prometheus 的单进程模型要求你按功能分片部署才能应对增长；这带来管理开销与复杂度。
2. Prometheus 的高可用模型依赖成对的 Prometheus 服务器抓取同一批 target。当某台服务器故障，或者需要重启以应用更新时，你的图表上就会出现空洞。
3. Prometheus 没有访问控制与多租户能力。这些只能靠定制软件叠加实现，或者给不同团队分配不同的 Prometheus 实例。
4. Prometheus 的设计是部署在它所抓取的服务附近，借助服务发现来找 target。但如果要把多个数据中心里多个集群的指标集中起来，pull 模型在那些本就设计为阻止此类流量的防火墙与网络面前很难管理。

为帮助解决这些问题，[Cortex——一个 CNCF 孵化中的项目](https://grafana.com/blog/2020/08/20/cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf/)被设计成可扩缩、高可用的「集群版」Prometheus 实现。我们的团队深度参与 Cortex 项目，如今 Grafana Labs 雇佣了 8 位 Cortex 维护者中的 5 位。

正是参与这个项目的经验，构成了 [Grafana Metrics Enterprise](https://grafana.com/products/enterprise/metrics/) 的基础。

## Grafana Metrics Enterprise 简介

Grafana Metrics Enterprise 是安装配置简单、安全、开箱即用的解决方案，为 Prometheus 指标提供统一视图，兼顾实时分析与历史分析。它提供 Cortex 开源项目的全部能力，同时加上企业看重的特性，例如内置的实例管理与认证，用于开通与控制访问。该方案还将提供用量洞察，帮助深入分析使用模式，找出价值所在或可改进之处；以及细粒度访问控制，允许部分用户只看到自己有权访问的数据，而另一些用户可以看到全量数据。

Grafana Metrics Enterprise 构建在 Cortex 项目之上，并扩展这些能力，为客户提供集中式、可水平扩展、带复制的架构，让他们可以按自身架构轻松管理与维护 Prometheus 实现。

它是同类中的第一个：一个面向大型公司的 Prometheus-as-a-Service 方案，为任何想要把现有 Prometheus 安装扩展开来的组织提供若干关键能力。

### 简单的配置

上手 Grafana Metrics Enterprise 非常容易。开箱即用时，它就给组织一套组装并配置完毕的监控栈，因此无需再从开源组件自行搭建系统。Grafana Metrics Enterprise 只有一个二进制需要部署和扩展，这限制了系统的整体复杂度，同时仍保留水平扩展能力与最少的依赖：组织只需提供 S3 兼容存储。

### 简化的扩缩

Grafana Metrics Enterprise 简化并自动化了 Prometheus 指标的扩缩与长期存储。使用它，用户可以轻松地把应用与基础设施指标存进一个集中集群（很快将支持跨多个集群），而无需一个专职团队。

Prometheus 的拉取式架构在企业环境中难以采用，往往与其网络拓扑和防火墙规则不兼容。Grafana Metrics Enterprise 以一种更贴合企业架构需求的方式，把 Prometheus 的好处带给企业。

### 实例管理

实例管理让用户可以创建和管理实例、访问策略与 token，从而在单个 Metrics Enterprise 集群上从 1 个指标实例扩展到数百个。每个实例在集群内提供隔离的逻辑分区，带来更安全的访问，并确保合适的团队拥有合适的可见性。

使用 Grafana Metrics Enterprise 的运维人员将完全掌控其集群上运行的实例，既可以直接使用内置 API，也可以使用官方的 Grafana Labs Metrics Enterprise 插件。

### 访问控制

借助企业级访问控制，Grafana Metrics Enterprise 让用户超越简单的读/写权限，在实例内部与实例之间进行细粒度控制。例如，有些客户希望按租户控制数据写入，但允许全局读取。

此外还有更健壮的数据访问策略，让管理员能够保护与治理数据。这使多个团队可以在完全隔离的前提下安全共享同一个集群。

另一种方式是用集中认证让管理员彻底不用 token，改用 OpenID Connect 认证，把企业认证与访问策略配对，并与现有认证提供方集成。

### 支持

使用 Grafana Metrics Enterprise，团队可获得由 Grafana Labs 团队（其中包括 Prometheus 与 Cortex 的维护者）提供的支持、培训与咨询。组织在落地 Prometheus 与 Grafana Metrics Enterprise 时需要的任何事情，我们都会帮忙。

### 对开源的承诺

Grafana Metrics Enterprise 与开源 Cortex 已有的功能集 100% 兼容。它在 Cortex 现有能力之上构建，增加专为企业定制的功能，这些功能是对开源项目的补充，绝不削弱开源项目。Grafana Labs 团队致力于改进并为上游 Cortex 增加新功能，并将继续对这个开源项目做深度贡献。

> 💡 **译注**：这里的「100% 兼容」不只是营销话术，它决定了这套产品的运维形态。因为 Grafana Metrics Enterprise 与 Cortex 共享同一套组件边界（distributor / ingester / querier / compactor / 对象存储），企业版多出来的部分主要落在「控制面」——实例的创建与配额、token 与访问策略、用量统计——而不是重写数据面。这带来的实际后果是：从开源 Cortex 迁移过来主要是配置与认证方式的改变，而不是数据模型的改变；反过来，如果企业版停用，数据仍以 Cortex 的 block 布局躺在对象存储里，不至于变成无法读出的孤岛。作者强调「只做增量」，本质上是在承诺这条可逆性。

## 进一步了解 Grafana Metrics Enterprise

Tom Wilkie（Grafana Labs 产品 VP、Prometheus 维护者、Cortex 共同创建者）和我在一场一小时的网络研讨会上更深入地讨论了 Grafana Metrics Enterprise，你可以[在这里按需观看](https://grafana.com/go/webinar/adopting-prometheus-enterprise/?pg=blog&plcmt=body-txt)。

你可以[在这里查看 Grafana Metrics Enterprise 的文档](https://grafana.com/docs/metrics-enterprise/latest/)，如果想试用，[联系我们](https://grafana.com/contact?about=grafana-metrics-enterprise)。

---

## 总结

- **产品定位是「Cortex 的企业发行版」**：数据面沿用 Cortex 的分布式架构（单一二进制内含全部组件角色），企业版加的是实例管理、访问策略、用量洞察与官方支持。
- **部署门槛被压到「一个二进制 + 一个 S3 桶」**：这是它相对「自己拿开源组件拼监控栈」的核心卖点，也是它敢说「无需专职团队」的依据。
- **它解决的是组织问题，不只是规模问题**：多租户隔离与细粒度访问控制对应的是「多个团队共享一套监控」的治理需求，而不是单纯的吞吐。
- **pull 模型的网络矛盾被绕开而非消除**：集中式集群接收远程写入，避免了 Prometheus 直接跨防火墙抓取 target 的困难，但采集侧仍需有 agent 或 remote write 把数据送进来。
- **公告本身不含性能数据**：文章没有给出容量、延迟或成本数字，评估时应以官方文档与实测为准。
- 一句话：这是 Grafana Labs 把自己在 Cortex 上的工程积累打包成企业可采购形态的一步，卖点是运维简化与多租户治理。

