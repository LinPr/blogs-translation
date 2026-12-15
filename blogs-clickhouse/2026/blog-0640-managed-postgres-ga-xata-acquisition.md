# ClickHouse Managed Postgres 正式 GA，收购 Xata 为服务带来 agentic 能力

> 原文标题：ClickHouse Managed Postgres goes GA and Xata acquisition brings agentic capabilities to the service
> 原文链接：https://clickhouse.com/blog/managed-postgres-ga-xata-acquisition
> 发布日期：2026-11-09

---

## 核心要点

- [**ClickHouse Managed Postgres**](https://clickhouse.com/cloud/postgres) 正式 GA，同时[**收购 Xata**](https://xata.io/blog/xata-is-joining-clickhouse)，为平台补上即时分支、克隆与 serverless 能力。
- 过去 10 个月，基于本地 NVMe 的 Postgres 服务为 OLTP 负载带来最高 **10 倍**性能提升，目前承载数百个生产客户，覆盖从 AI 原生创业公司到多 TB 级企业负载。
- GA 后 beta 折扣结束，**备份存储与公网出口流量开始计费**，官方称对多数客户影响不大；原生 ClickHouse 连接与 ClickPipes 复制仍然包含在内。
- 生产基础能力包括：跨 AZ 最多两个 standby、自动 failover、PITR、内置 PgBouncer 连接池、只读副本、Query Insights、SAML/SSO、RBAC、IP 白名单、静态与传输加密。
- 当前 AWS 上已 GA，**GCP 处于 private preview**；Xata 的能力会通过两条路径并入：给本地 NVMe 生产库加即时分支克隆，以及新增一个专供 agent 沙箱与 agent memory 的 tier。

## 导读

这篇是产品发布公告，回答两个问题：Managed Postgres 现在能用来干什么，以及买下 Xata 之后要往哪走。文章给出了 GA 时的功能清单、计费变化、以及两个客户（Clay、David AI）的背书，最后说明 agentic 能力（即时分支、克隆、自动闲置、缩容到零）将如何并入同一套 ClickHouse Cloud 体验。如果你在评估把 Postgres 生产负载从 Aurora/RDS/Neon 迁过来，这篇能帮你判断时机。

---

生产级应用需要一个强大的数据库基础，才能获得可预测的性能和始终在线的可靠性。随着 AI agent 参与构建和运行软件，这个基础还需要支持完全隔离、成本可控、能快速开通并即时克隆的环境。借助 ClickHouse Managed Postgres，我们正在朝这个未来推进：**从第一次实验到规模化生产，一套完整的 Postgres 体验。**

今天，我们宣布 [**ClickHouse Managed Postgres**](https://clickhouse.com/cloud/postgres) 正式 GA——这是我们高性能、企业级的 Postgres 服务；同时宣布[**收购 Xata**](https://xata.io/blog/xata-is-joining-clickhouse)，为开发者和 AI agent 扩展出即时分支、克隆与 serverless 能力。

在过去 10 个月里，我们基于本地 NVMe 的 Postgres 服务为客户带来了最高 10 倍的性能提升和更好的可靠性。它现在服务着数百个生产客户，从高速成长的 AI 原生创业公司到运行多 TB 工作负载的企业，既覆盖全新应用，也覆盖从 Aurora、RDS、[Neon](https://clickhouse.com/blog/neon-to-clickhouse-managed-postgres) 等系统的迁移。通过 [WalShadow](https://clickhouse.com/blog/introducing-walshadow) 和 ClickPipes 提供的原生 CDC，加上 [`pg_clickhouse`](https://github.com/ClickHouse/pg_clickhouse) 这类扩展，把事务与分析连接在一起，由两个各自领域最好的数据库驱动：Postgres 和 ClickHouse。

[Clay](https://www.clay.com/) 是全球成长最快的 AI 公司之一，它已经在用 ClickHouse Managed Postgres 支撑其下一代平台。

> "ClickHouse Managed Postgres 和 WALShadow 为 Clay 打开了看待数据库的新方式。NVMe 的原始速度加上到 ClickHouse 的低延迟复制，让我们能构建高吞吐的运营系统，同时具备大规模实时可见性，为客户解锁了过去完全不可能实现的体验。我们目前正在规模化地用它支撑下一代平台，并期待接下来会发生什么！"
>
> —— Graham Cantor-Cooke，Clay Inc. 首席工程师

借助 Xata，我们用 agentic 能力扩展这一坚实基础。即时分支与克隆、自动闲置、缩容到零，由 [Xatastor](https://xata.io/blog/xatastor-zfs-nvme-of-for-millions-of-postgres-databases) 业界领先的 copy-on-write 存储驱动，使这套方案非常适合 agent 和开发者在隔离的 Postgres 环境中构建、预览和测试功能。通过这次收购，我们也迎来了由 Monica Sabru 和 Tudor Golubenco 带领的世界级工程人才。

在未来几个月里，我们会把 Xata 完整集成进 ClickHouse Managed Postgres。客户将获得用于关键任务生产负载的本地 NVMe Postgres，并与用于开发工作流、agent 沙箱和 agent memory 的 serverless Postgres 紧密耦合，全部与 ClickHouse 数据库集成以获得世界级的分析能力。

下面是 David AI 的评价，它是 ClickHouse 和 Xata 的共同客户，从 Neon Postgres 迁移而来。

> "作为一家处理海量数据的 AI 公司，我们需要能帮我们快速前进的可靠基础设施。为了更好的可靠性和性能，我们从 Neon 迁到了 ClickHouse Managed Postgres，用户立刻注意到一切都快了很多。Xata 的分支能力对我们的开发者（以及 AI 编码 agent！）非常合适，让并行构建和测试变得容易。把两者放在一起，意味着在一个平台里同时拥有高性能 Postgres 和即时分支，简化了我们的基础设施，也让团队有更多时间做构建。"
>
> —— Jarrod Servilla，David AI 平台工程师

<iframe
  width="768"
  height="432"
  src="https://www.youtube.com/embed/HflbD1FW-eg"
  title="ClickHouse Managed Postgres Goes GA + Xata Acquisition"
  frameborder="0"
  allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
  allowfullscreen>
</iframe>

## 今天即可使用：与 ClickHouse 统一的企业级高速 Postgres {#available_today}

### 本地 NVMe 性能

基于本地 NVMe 的存储为 OLTP 负载带来 [2–10 倍性能提升](https://clickhouse.com/blog/postgresbench)。

> **Note**：Managed Postgres 目前已在 AWS 上正式可用。在 [GCP 上处于 private preview](https://clickhouse.com/blog/postgres-managed-by-clickhouse-gcp-private-preview)，正式可用即将到来。

### Postgres 与 ClickHouse 原生连通

[WalShadow](https://github.com/ClickHouse/walshadow/blob/main/docs/quickstart.md) 消费物理 WAL 实现亚秒级复制。ClickPipes 提供一个久经考验的替代方案，且不额外收费。借助 `pg_clickhouse`，应用可以通过 Postgres 接口查询 ClickHouse，减少迁移工作量，并实现跨事务与分析数据的联邦查询。

各行业的客户，包括 Infinitas Learning、Clay 和 ShipSideKick，都亲身感受到了性能提升，并从统一的 Postgres 与 ClickHouse 平台中受益。客户还能享受到全面的[平台能力](https://clickhouse.com/docs/products/managed-postgres/overview)，包括：

* **高可用与可靠性：** 跨可用区最多两个 standby、自动 failover、自动备份、point-in-time recovery 等。
* **连接管理与读扩展：** 内置 PgBouncer 连接池和专用只读副本。
* **内置可观测性：** Query Insights、ClickHouse Agents、日志、指标，以及一个 Prometheus endpoint。
* **企业级安全：** SAML/SSO、RBAC、IP 白名单、私有连接，以及静态与传输加密。
* **基础设施即代码与自动化：** OpenAPI、Terraform 和 ClickHouse CLI，为开发者和 agent 提供程序化控制。

全部都在 ClickHouse Cloud 之内，Managed Postgres 与 ClickHouse 拥有一致的体验。完整平台特性与能力见[文档](https://clickhouse.com/docs/products/managed-postgres/overview)。

> 随 GA 生效，beta 折扣结束，备份存储与公网出口流量开始计费，这一点此前已向现有客户沟通。我们预计这些额外费用对大多数客户来说并不高。价格保持有竞争力，原生 ClickHouse 连接与 ClickPipes 复制均包含在内。详见[价格计算器](https://clickhouse.com/pricing?service=postgres#pricing-calculator)。

> 💡 **译注**：公告里两组数字值得分开看。一是「10 倍性能」——它指的是本地 NVMe 相对网络存储（如 EBS）在 OLTP 上的延迟优势，属于 I/O 路径的收益，不是查询引擎的改进；二是「数百个生产客户」——这决定了 GA 时计费策略会把成本转嫁到备份存储与公网出口上，因为这两项无法靠 NVMe 优化掉。评估迁移时，先算清出口流量（跨云、跨区读取）往往比算实例规格更重要。

## 下一步：agentic 能力，一套完整的 Postgres 体验 {#coming_next}

Xata 用由 Xatastor copy-on-write 存储驱动的即时分支与克隆、自动闲置和缩容到零，扩展了这一生产基础。我们计划通过两条互补的路径把这些能力集成进 ClickHouse Managed Postgres。

> 如果你今天就需要即时分支与克隆，我们正在积极引导客户接入 Xata，也可以帮你[开始使用](https://console.xata.io/signup)。

**为本地 NVMe Postgres 提供即时分支与克隆。** 开发者和 agent 将能够针对生产数据的隔离副本进行构建、预览和测试，并为这些分支环境提供自动闲置与缩容到零。这些能力将与 NVMe 生产 Postgres 紧密耦合，在 **ClickHouse Cloud 内交付统一的体验**。像 David AI 这类客户目前在两个独立平台上跑的工作流，将变成一个统一平台的原生能力。

**为 agent 设置的专用 tier。** ClickHouse Managed Postgres 将新增一个 tier，支持 agent 沙箱、agent memory 以及那些弹性计算和临时环境至关重要的 agent 优先工作负载。copy-on-write 存储、即时分支与克隆、自动闲置、缩容到零，将让运行数以百万计间歇活跃的 Postgres 环境在经济上变得可行。

合在一起，ClickHouse Managed Postgres 将为开发者提供一个端到端方案，用于构建、测试、部署和扩展 AI 原生应用，从 POC 到生产都更快。随着我们把这些能力带入 ClickHouse Managed Postgres，敬请关注后续更新。

---

## 今天就上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-2978-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=2978)

---

## 总结

- **这次发布是两件事叠加**：Managed Postgres 从 beta 转 GA（AWS 先行），以及收购 Xata 以补上分支、克隆与 serverless 能力。前者是可用性承诺，后者是路线图承诺。
- **性能数字有明确来源**：本地 NVMe 相对网络存储的 2–10 倍，主要来自 I/O 路径；文章同时给出了 OLTP 基准的链接，判断时应对着自己的写放大特征去看。
- **GA 带来的实际变化是计费**：beta 折扣结束，备份存储与公网出口变为计费项。原生 ClickHouse 连接和 ClickPipes 复制不额外收费，所以「Postgres + ClickHouse 一起用」的成本结构反而更有优势。
- **企业能力已就位**：跨 AZ standby、自动 failover、PITR、PgBouncer、只读副本、SAML/SSO、RBAC、私有连接、Terraform/OpenAPI——这些是能否进生产环境的硬门槛，不是加分项。
- **适用边界**：GCP 仍是 private preview，要上生产得先等 GA；Xata 的即时分支要在未来几个月才并入，现在需要的话得单独接入 Xata。文中没有给出 GA 的具体日期和 Xata 集成的时间表。
