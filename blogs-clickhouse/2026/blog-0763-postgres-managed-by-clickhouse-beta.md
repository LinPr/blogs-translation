# ClickHouse Managed Postgres 进入公开 beta

> 原文标题：ClickHouse Managed Postgres is now in public beta
> 原文链接：https://clickhouse.com/blog/postgres-managed-by-clickhouse-beta
> 发布日期：2026-10-29
> 原文作者：Sai Srirampur

---

## 核心要点

- **ClickHouse Managed Postgres**（原名 Postgres managed by ClickHouse）面向 ClickHouse Cloud 用户开放公开 beta，任何 Cloud 用户都可以直接开通。
- 底层是**本地 NVMe** 存储，事务性能最高提升 **10 倍**；原生 CDC 把数据同步进 ClickHouse，分析最高快 **100 倍**；统一查询层由 **`pg_clickhouse`** 扩展提供。
- 计费从 **2026 年 6 月 15 日**开始，beta 期间所有套餐**五折**，在此之前完全免费；CDC 与 `pg_clickhouse` **不额外收费**。
- 规格超过 **50 种**本地 NVMe VM 配置，最小 1 vCPU / 8 GB / 59 GB NVMe，起步价约 **每月 32 美元**；最大到 96 vCPU / 768 GB / 60 TB NVMe。
- 生产可用性能力齐备：最多 **2 个 standby** 的高可用、PITR 与数据库分支、读副本、**90+** PostgreSQL 扩展、Private Link、`clickhousectl` agent 访问、OpenAPI 声明式开通。
- 迁移走 **ClickPipes** 全托管工作流，可从 RDS、Aurora、CloudSQL、Neon 等迁入，停机时间与运维开销都很小；beta 期间备份与网络出口流量也免费。

## 导读

这是 ClickHouse Managed Postgres 从私有预览转为公开 beta 的发布公告，核心信息有三层：能力上，它是一个 NVMe 支撑的全托管 Postgres，并通过 CDC 与 `pg_clickhouse` 与 ClickHouse 拼成一个「事务 + 分析」的数据栈；商业上，给出了明确的时间线（6 月 15 日开始计量）与折扣（beta 期五折、CDC 与扩展免费）；边界上，它承认定价与打包在 GA 时可能变化。如果你在评估是否把生产 Postgres 迁到它上面，本篇的价值在于把「能省多少、什么时候开始付钱、迁移路径长什么样」三件事一次讲清。

---

**TL;DR：** ClickHouse Managed Postgres（公开 beta，原名 Postgres managed by ClickHouse）现已向 ClickHouse Cloud 用户开放。它以本地 NVMe 为底座，事务性能最高快 10 倍；通过原生 CDC 把数据实时送入 ClickHouse 做分析，并提供由 pg_clickhouse 驱动的统一查询层。2026 年 6 月 15 日之前免费，之后在整个 beta 期间享受五折。CDC 与 pg_clickhouse 不额外收费。

> 本文发布时使用的是旧产品名。当前名称是 ClickHouse Managed Postgres。文中描述的服务与能力没有变化。

ClickHouse Cloud 用户现在可以开通一个完全托管的、由本地 NVMe 存储支撑、与 ClickHouse 原生集成的 Postgres 服务。任何 ClickHouse Cloud 用户都能开通一个企业级、完全托管、由本地 NVMe 存储驱动并与 ClickHouse 原生集成的 Postgres 服务。我们提供的是一套**同类最佳的数据栈**，把 Postgres 用于事务（OLTP）负载、ClickHouse 用于分析（OLAP）负载，消除把多个独立系统缝在一起的传统复杂度，为实时与 AI 原生应用提供必不可少的基础。

> [开始使用 ClickHouse Managed Postgres](https://console.clickhouse.cloud/signUp?intent=PG)

你得到的是一个由本地 NVMe 支撑的高性能 Postgres 服务，事务性能最高快 10 倍。借助原生 CDC，只需点击几下就能把数据从 Postgres 同步到 ClickHouse，获得 [100 倍更快的分析](https://benchmark.clickhouse.com/)。再配合由 [pg_clickhouse](https://clickhouse.com/blog/introducing-pg_clickhouse) 扩展驱动的统一查询层，你可以构建同时包含事务与分析的应用程序，而不必维护两套系统。而这一切都在一个有竞争力的价格点上，让你不必在「为应用构建一个快速可靠的数据基础」上做妥协。

## AI 需要「同类最佳」的数据栈 {#ai-needs-the-best-of-breed-data-stack}

[AI 负载正在消解事务型数据库与分析型数据库之间的传统分界。](https://clickhouse.com/blog/ai-redrawing-database-market#real-time_analytics) 曾经只跑可预期的硬编码查询的应用，现在会产生无法预测的、由 agent 驱动的请求突发，而这些请求需要同时从事务和分析两侧拿到答案。与此同时，数据量、并发度和性能预期在指数级增长，而安全与可靠性也变得前所未有地重要。

这就是为什么「同类最佳」比以往更重要：Postgres 管 OLTP，ClickHouse 管 OLAP。这也是为什么成千上万的 AI 原生公司已经收敛到这个架构上。

![postgres_beta_may2026_image1.png](https://clickhouse.com/uploads/postgres_beta_may2026_image1_4ffdd4d2c0.png)

我们对 Postgres managed by ClickHouse 的设想很简单：消除通过外部管道、自定义应用逻辑和运维复杂度把 Postgres 与 ClickHouse 缝合起来的开销，让开发者能轻松地在统一数据栈上构建 AI 原生应用。

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/open2_compressed_5863ec1cce.mp4" type="video/mp4" />
</video>

### 用 ClickPipes 做全托管迁移 {#fully-managed-migrations-with-clickpipes}

迁移生产环境的 Postgres 负载，是采用新平台过程中最困难的部分之一。借助由 [ClickPipes](https://clickhouse.com/docs/cloud/managed-postgres/migrations/clickpipes) 驱动的全托管迁移工作流，客户可以把负载从 RDS、Aurora、CloudSQL、Neon 以及其他供应商迁过来，停机时间与运维开销都极小。

客户可以持续实时复制数据、简化切换过程，并避免自己搭建迁移基础设施——这项能力很快就成了生产环境客户最喜爱的方面之一。

### 面向生产负载的企业级 Postgres {#enterprise-grade-postgres-for-production-workloads}

Postgres managed by ClickHouse 包含客户在大规模运行关键业务应用时所期望的运维能力，包括：

* 最多两个 standby 的高可用
* 时间点恢复与数据库分支
* 用于扩展读密集型负载的读副本
* 90+ 个 PostgreSQL 扩展
* 以 Private Link 实现的企业级安全
* 集成监控、日志与 [Query Insights](https://clickhouse.com/blog/postgres-query-insights-clickhouse-cloud)
* 兼容 Prometheus 的指标
* 通过 `clickhousectl` 的 agent 式访问
* 通过 OpenAPI 实现的基础设施即代码
* 以及更多！

而这只是开始。我们正在朝着一个面向实时与 AI 原生应用的、完全统一的运维与分析数据平台努力。

关于上述能力的详细文档，可以访问我们的官方文档[此处](https://clickhouse.com/docs/cloud/managed-postgres)。

## 定价 {#pricing}

Postgres managed by ClickHouse 的设计目标是性价比，让开发者不必在「由 Postgres 与 ClickHouse 驱动的快速可靠数据基础」上做妥协。我们给这项服务定的价格相比其他托管 Postgres 产品属于最有竞争力的档位，而且这还没有算上本地 NVMe 存储带来的性价比收益。

该服务在 **2026 年 6 月 15 日**开始计量之前保持免费。在 Beta 期间，所有套餐都包含五折优惠，这是我们面向早期客户的承诺。

> 关于精确价格，请访问[价格计算器](https://clickhouse.com/pricing?service=postgres#pricing-calculator)，为你的负载找到最合适的配置与价格。

通过 ClickPipes 的原生 CDC 与 pg_clickhouse 扩展不额外收费，这与我们「由 Postgres 和 ClickHouse 驱动的统一 OLTP + OLAP 平台」的设想一致。

该平台支持 50 多种本地 NVMe 支撑的 VM 配置，从 1 vCPU / 8 GB 内存 / 59 GB NVMe、起步价约每月 32 美元的部署，到 96 vCPU / 768 GB 内存 / 60 TB NVMe 存储的集群。这提供了灵活性，既能支撑轻量开发负载，也能支撑计算密集、存储密集的生产部署。

在 Beta 期间，备份与网络出口流量同样不额外收费。

随着我们走向通用可用（GA），定价与打包方式可能会演进。更多细节与免责说明请参考定价[文档](https://clickhouse.com/docs/cloud/managed-postgres/pricing)。

## 开始使用 {#get-started}

Postgres managed by ClickHouse 今天已在 ClickHouse Cloud 上以 Beta 形式提供！

---

## 开始使用 ClickHouse Managed Postgres

注册 ClickHouse Cloud，开通你的第一个 NVMe 支撑的 Postgres 服务，配置到 ClickHouse 的原生 CDC，然后用 pg_clickhouse 在两侧同时查询。

每个新账户都包含 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signup?intent=PG&loc=blog-cta-2811-start-with-clickhouse-managed-postgres-sign-up&utm_blogctaid=2811)

---

访问 [ClickHouse Managed Postgres 页面](https://clickhouse.com/cloud/postgres)了解更多，或直接进入[文档](https://clickhouse.com/docs/cloud/managed-postgres)开始构建。

> 💡 **译注**：为什么这套定价结构值得细看，而不是当成普通公告扫过？因为它的三个组成部分各自代表一种取舍：**6 月 15 日这个时间点**说明计量管道（与 ClickHouse Cloud 共用同一套 metering）已经就绪，不是「永远免费」的营销话术；**beta 期五折**是典型的早期换反馈定价，隐含 GA 时会回到标价；**CDC 与 `pg_clickhouse` 不额外收费**才是真正的信号——这两项恰恰是把两套数据库粘起来的关键部件，把它们免费等于承认「统一数据栈」的价值来自组合而不是单项。做成本测算时应该按标价打五折之外再算一遍，别把 beta 价当成长期基线。

## 总结

- **这是一次「从私有预览到公开 beta」的可用性升级**，不是新服务：任何 ClickHouse Cloud 用户现在都能自助开通，不必再等邀请。
- **性能主张仍是 NVMe 这一条主线**：本地盘带来最高 10 倍事务性能，ClickHouse 列式引擎带来最高 100 倍分析性能，二者靠 CDC 与 `pg_clickhouse` 连成一体。
- **钱的时间线要记牢**：2026 年 6 月 15 日前免费，之后整个 beta 期五折；CDC、`pg_clickhouse`、beta 期备份与出口流量均不额外收费，GA 时定价可能调整。
- **规格跨度极大**：从 1 vCPU / 8 GB / 59 GB 约 32 美元/月起，到 96 vCPU / 768 GB / 60 TB，同一个产品线覆盖开发机与重存储生产集群。
- **迁移路径是全托管的**：ClickPipes 支持从 RDS、Aurora、CloudSQL、Neon 等持续复制并自助切换，这是「敢把生产库搬过来」的前提。
- **运维能力对齐生产要求**：双 standby 高可用、PITR 与分支、读副本、90+ 扩展、Private Link、`clickhousectl` 与 OpenAPI/Terraform 式声明开通，缺项主要在 GA 级别的定价确定性上。
