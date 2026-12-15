# 宣布 ClickHouse Managed Postgres 登陆 Google Cloud

> 原文标题：Announcing ClickHouse Managed Postgres on Google Cloud
> 原文链接：https://clickhouse.com/blog/postgres-managed-by-clickhouse-gcp-private-preview
> 发布日期：2026-09-13
> 原文作者：Kunal Gupta

---

## 核心要点

- ClickHouse Managed Postgres 现已在 **Google Cloud** 上开放 **Private Preview**，即 4 月在 AWS 上线的那个全托管、NVMe 支撑的 Postgres 服务搬到了 GCP。
- 整套栈**全部落在同一个 GCP region 内**：Postgres 跑在 **GCP Local SSD**，ClickPipes 原生在 GCP 运行，CDC 复制不出云，消除了跨云复制与出口成本。
- 底层仍是**计算同机的本地 NVMe**，磁盘延迟从毫秒级降到微秒级，IOPS 不再是天花板；受益最大的是重更新、vacuum、WAL 峰值与高负载下的尾延迟。
- 与 ClickHouse 的两项集成照旧：ClickPipes 的 **Postgres CDC**（首全量 + 持续增量，复制延迟以秒计）与 **`pg_clickhouse`** 统一查询层（filter / join / 聚合下推）。
- 预制能力覆盖生产要求：跨可用区 **2 个 standby**（quorum 复制）、PITR 与 fork、读副本、**PgBouncer** 连接池、**90+** 扩展、集成监控与 Query Insights、**ClickHouse Agents**、计划内升级。
- 自动化面已把 GCP 当一等公民：OpenAPI 的 create 端点接受 `cloud_provider = "gcp"`，Terraform 与 `clickhousectl` 同样支持；可用区域对齐 ClickHouse Cloud 在 GCP 支持的全部 region。

## 导读

这篇公告的核心不是「又上了一个云」，而是补上了 GCP 用户长期缺失的那半套栈。此前 ClickHouse Cloud 早已在 GCP 运行、ClickPipes 也已原生落地 GCP，但 Postgres 侧只能留在 AWS 或第三方，于是跨云复制、出口费用、两套网络与合规成了默认代价。现在 Postgres 可以和应用、和 ClickHouse 服务放在同一个 region、同一套网络里，统一数据栈才在 GCP 上真正闭环。文章同时给出了迁移路径（Cloud SQL / AlloyDB 等经 Postgres-to-Postgres ClickPipes）与预览期的边界条件。

---

**TL;DR：** ClickHouse Managed Postgres 现已在 Google Cloud 上提供 Private Preview。它与我们今年早些时候在 AWS 上发布的是同一个全托管的、NVMe 支撑的 Postgres 服务，带原生 CDC 到 ClickHouse 以及由 pg_clickhouse 提供的统一查询层，只是现在跑在 GCP 内部。预览期间访问受限，请[加入 GCP 等待列表](https://clickhouse.com/cloud/postgres#gcp-waitlist)，我们的团队会联系你完成开通。

当我们在 4 月[发布 ClickHouse Managed Postgres](https://clickhouse.com/blog/postgres-managed-by-clickhouse) 时，说过会从 AWS 扩展到其他云厂商，先从 GCP 开始。此后，这项服务已经进入[公开 beta](https://clickhouse.com/blog/postgres-managed-by-clickhouse-beta)，如今有数百个客户在上面跑着多 TB 规模的生产负载。

一路下来，有一个请求出现得比几乎任何其他请求都频繁：**「我什么时候能在 Google Cloud 上跑它？」** 许多与我们交流的团队已经在 GCP 上运行 ClickHouse Cloud，或者把事务数据放在 Cloud SQL 和 AlloyDB 里。他们想要同一套统一数据栈——Postgres 管事务、ClickHouse 管分析——同时不离开 GCP。

今天，我们开放 ClickHouse Managed Postgres 在 Google Cloud 上的 Private Preview。

在深入细节之前，先看一段 ClickHouse Managed Postgres 在 GCP 上的简短演示：

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/GCP_Final_web_0b7a31c06b.mp4" type="video/mp4" />
</video>

## 为什么这对 Google Cloud 上的团队重要 {#why_this_matters_for_teams_on_google_cloud}

我们一直在构建的架构很简单：Postgres 负责 OLTP，ClickHouse 负责 OLAP，两者之间持续复制，上面只有一层查询接口。这个模式已经被数百家公司采用，也是 AI 原生应用正在收敛到的地基——在那种场景里，agent 驱动的负载需要同时从事务侧和分析侧拿到答案。

在此之前，GCP 上的团队只能原生拿到其中一半。ClickHouse Cloud 在 Google Cloud 上已经运行多年，今年早些时候我们还把 [ClickPipes 原生带到 GCP](https://clickhouse.com/blog/open-house-2026-day-1#user-content-clickpipes)，支持区域内摄取与 Private Service Connect。然而 Postgres 侧仍然只能待在 AWS 或第三方供应商上，这意味着跨云复制、出口费用，以及要维护两套网络与合规。

有了 GCP 上的 ClickHouse Managed Postgres，整套栈都坐在 Google Cloud 里面：

- [**跑在本地 NVMe 上的 Postgres**](https://clickhouse.com/blog/postgres-managed-by-clickhouse)，与你的应用、你的 ClickHouse Cloud 服务处于同一个 GCP region
- **原生 CDC 进 ClickHouse**，走 GCP 原生网络，没有跨云跳转
- [**pg_clickhouse**](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/introduction)，让你的应用通过一条 Postgres 连接同时查询两个引擎

{{< figure src="/images/posts/clickhouse/blog-0764-postgres-managed-by-clickhouse-gcp-private-preview/01-flow.svg"
    caption="GCP 上的数据路径：应用读写同 region 的 Postgres，ClickPipes 在同一 region 内做 CDC，复制进同样位于该 region 的 ClickHouse Cloud，跨云跳转与出口流量随之消失。" >}}

![](https://clickhouse.com/uploads/managed_postgres_gcp_sep2026_image1_7afa326329.png)

## Private Preview 里有什么 {#what_you_get_in_the_private_preview}

GCP 服务与 AWS 服务建立在同一套架构上，下面是它在 Google Cloud 上的样子。

### NVMe 支撑的 Postgres，跑在 GCP 本地 SSD 上

性能故事与这项服务从第一天起讲的是同一个。大多数托管 Postgres 产品跑在网络附加存储上，这会给每次磁盘访问加一次网络往返。ClickHouse Managed Postgres 跑在 [GCP Local SSD](https://cloud.google.com/compute/docs/disks/local-ssd) 上——物理挂载在运行数据库那台 VM 上的 NVMe 存储。磁盘延迟从毫秒降到微秒，IOPS 不再成为天花板，而在网络存储上受害最重的那些负载（重更新、vacuum、WAL 峰值、高负载下的尾延迟）收益最大。

### 与 GCP 上的 ClickHouse Cloud 原生集成

每个服务都带这两项集成能力，正是它们让这套东西成为统一数据栈，而不是两个并排摆放的数据库：

- [**Postgres 到 ClickHouse 的复制**](https://clickhouse.com/docs/products/managed-postgres/overview)**。** 用 [ClickPipes 里的 Postgres CDC 连接器](https://clickhouse.com/docs/integrations/clickpipes/postgres/index)，点击几下就能把 Postgres 表同步到 ClickHouse Cloud。首次全量加载加持续 CDC，复制延迟以秒计。由于 ClickPipes 现在原生运行在 GCP，复制全程不离开该 region。
- [**pg_clickhouse**](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/introduction)**。** 这个[开源 Postgres 扩展](https://github.com/ClickHouse/pg_clickhouse)让 Postgres 充当统一查询层，把 filter、join、聚合等下推到 ClickHouse。你可以构建横跨事务与分析的应用程序，而不必在代码里维护两个连接。

### 从第一个服务起就是企业级

Private Preview 包含你在生产负载上期望的托管服务能力：

- [高可用](https://clickhouse.com/docs/products/managed-postgres/high-availability)：跨可用区的两个 standby，使用基于 quorum 的复制
- [自动备份，支持时间点恢复与 fork](https://clickhouse.com/docs/products/managed-postgres/backup-and-restore)
- [读副本](https://clickhouse.com/docs/products/managed-postgres/read-replicas)，用于读密集型负载
- [用 PgBouncer 做连接池](https://clickhouse.com/blog/pgbouncer-clickhouse-managed-postgres)
- [90+ 个 Postgres 扩展](https://clickhouse.com/docs/products/managed-postgres/extensions)
- 集成监控、日志与 [Query Insights](https://clickhouse.com/blog/postgres-query-insights-clickhouse-cloud)
- [ClickHouse Agents](https://clickhouse.com/blog/clickhouse-agents-managed-postgres)，用自然语言探索与调优你的 Postgres 数据
- [计划内升级](https://clickhouse.com/blog/introducing-scheduled-upgrades-in-clickhouse-managed-postgres)，用于平台升级与 Postgres 补丁

### 基础设施即代码

在自动化面上，GCP 是一等供应商。[OpenAPI](https://clickhouse.com/docs/products/managed-postgres/openapi) 的 create 端点接受 `gcp` 作为 provider，[Terraform provider](https://clickhouse.com/docs/products/managed-postgres/terraform) 则在 `cloud_provider` 里接受它：

```hcl
resource "clickhouse_postgres_service" "example" {
  name           = "my-postgres-gcp"
  cloud_provider = "gcp"
  region         = "us-central1"
  size           = "<size>"
  ha_type        = "async"
}
```

你也可以从 [`clickhousectl` CLI](https://clickhouse.com/docs/concepts/features/interfaces/cli) 开通：

```bash
clickhousectl cloud postgres create \
  --name my-pg \
  --provider gcp \
  --region us-central1 \
  --size c4-standard-4 \
  --pg-version 18
```

## 从 Cloud SQL、AlloyDB 或任何其他地方迁移 {#migrating_from_cloud_sql_alloydb_or_anywhere_else}

我们有好几个 beta 客户是从 Cloud SQL 过来的。如果你的 Postgres 已经在 GCP 上，[Postgres 到 Postgres 的 ClickPipes](https://clickhouse.com/blog/clickpipes-postgres-to-postgres) 提供一条全托管、低停机的迁移路径：从你现有的数据库持续复制、自动迁移 schema，以及一个由你控制的切换点。无论你来自 Cloud SQL、AlloyDB、RDS、Aurora、Neon 还是自管理 Postgres，工作流都一样。

我们的团队会与 Private Preview 客户一起动手做迁移，所以你不需要独自规划这次搬迁。

## Private Preview 期间可以期待什么 {#what_to_expect_during_the_private_preview}

我们有意把 GCP 预览做得小一些，以便与每个团队紧密合作、在更广泛开放之前了解他们需要什么。有几点需要知道：

- **访问权来自等待列表的邀请。**[注册](https://console.clickhouse.cloud/signUp?intent=PG)，我们的团队会联系你讨论你的负载并[为你开通访问](https://clickhouse.com/cloud/postgres#gcp-waitlist)。
- **在 ClickHouse Cloud 运行的每个 GCP region 都可用。** 你可以在 [ClickHouse Cloud 支持的任何 GCP region](https://clickhouse.com/docs/cloud/reference/supported-regions#google-cloud-regions)部署 Postgres，因此它能紧挨着你现有的 ClickHouse Cloud 服务。
- **计算与存储配置跨度很大。** 可从 Local SSD 支撑的机型里选择，覆盖小型开发实例到存储密集型生产集群，让你按负载定规格，而不是把负载塞进固定档位。
- **目标是功能对齐。** GCP 服务跑的是与 AWS 相同的栈。若某项能力在 GCP 上尚不可用，我们会提前告知，并说明何时到来。

你在这个阶段的反馈会直接塑造路线图，就像 AWS 的私有预览塑造了我们在 beta 中交付的那些能力一样。

## 开始使用 {#get_started}

ClickHouse Managed Postgres on Google Cloud 今天已进入 Private Preview。

如果你在 AWS 上，不必等待。ClickHouse Managed Postgres 今天已在 [AWS 上公开 beta](https://clickhouse.com/blog/postgres-managed-by-clickhouse-beta)。[注册 ClickHouse Cloud](https://console.clickhouse.cloud/signUp?intent=PG) 即可开通你的第一个 NVMe 支撑的 Postgres 服务。

想了解更多，请访问 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres) 页面，或直接进入[文档](https://clickhouse.com/docs/cloud/managed-postgres)。

---

## 今天就开始使用 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟内上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-1968-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1968)

---

> 💡 **译注**：为什么「同 region」这件事值得单独画一张图？因为统一数据栈的收益大半来自物理位置。跨云跑 CDC 时，每一次复制都要过一次公网或专线，带来的不只是出口费用（egress 在这种高吞吐场景下可以很可观），还有不可预测的抖动——而 CDC 是持续、长跑的数据流，抖动会直接反映成复制延迟。更隐性的成本是合规与网络：两套 region、两套 VPC、两套 PrivateLink 配置，意味着两套审计范围。把 Postgres、ClickPipes、ClickHouse 收进同一个 region，这三类成本同时消失，架构图上的箭头也才真正变成「内部调用」。

## 总结

- **这是补齐 GCP 侧缺口的一步**：ClickHouse Cloud 与 ClickPipes 早就在 GCP 原生运行，唯独 Postgres 侧缺位；现在三段都在同一 region，统一数据栈在 GCP 上才算闭环。
- **性能机制与 AWS 版完全一致**：GCP Local SSD 是挂在 VM 上的本地 NVMe，磁盘延迟微秒级、IOPS 不再是瓶颈，重更新 / vacuum / WAL 峰值 / 尾延迟受益最大。
- **两项集成能力不变**：ClickPipes 的 Postgres CDC（首全量 + 秒级增量）与 `pg_clickhouse` 的统一查询下推，是「一个数据栈」而非「两个数据库」的分界线。
- **自动化面已就位**：OpenAPI 的 create 端点、Terraform 的 `cloud_provider`、`clickhousectl` 都接受 `gcp`，region 覆盖 ClickHouse Cloud 支持的所有 GCP 区域。
- **迁移有现成路径**：Cloud SQL / AlloyDB / RDS / Aurora / Neon / 自管理 Postgres 都走同一套 Postgres-to-Postgres ClickPipes，含自动 schema 迁移与可控切换。
- **预览期是邀请制且刻意做小**：功能对齐 AWS 是目标而非既成事实，尚未落地 GCP 的能力会被提前说明——评估时要按「哪些能力已在 GCP 可用」逐项核对，而不是照 AWS 文档规划。
