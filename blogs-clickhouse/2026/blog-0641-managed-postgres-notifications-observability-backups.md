# ClickHouse Managed Postgres 新进展：客户通知、更强的可观测性、更快的备份、扩展支持等

> 原文标题：What's new in ClickHouse Managed Postgres: Customer notifications, better observability, faster backups, extensions, and more
> 原文链接：https://clickhouse.com/blog/managed-postgres-notifications-observability-backups
> 发布日期：2026-08-06

---

## 核心要点

- ClickHouse Managed Postgres 进入 Beta 数月后集中交付了一批能力：重做的 onboarding、客户通知、可观测性、备份和扩展支持。
- 新增内置客户通知：磁盘使用率持续高于容量的 **85%** 时，通过控制台与邮件主动提醒，可选 Slack；后续还会加上 replica lag、uptime 和 failover 通知。
- 可观测性补齐了日志全文检索、CPU/内存/磁盘/IOPS/连接数指标（含按表存储拆分）、Query Insights，以及 Prometheus 兼容的 `/metrics` endpoint。
- 备份与恢复配置改为在更大规格上利用更多 CPU 和更高磁盘吞吐，**10 TB 以上**实例也能在可预测时间内完成备份与恢复。
- 新增 [re2](https://github.com/ClickHouse/pg_re2) 扩展，把 ClickHouse 的正则函数搬到 Postgres，正则性能最高提升 **9 倍**。
- [pg_stat_ch](https://github.com/ClickHouse/pg_stat_ch) 改用 Apache Arrow 批量导出并支持采样，同时把 worker 内的 C++ 异常与信号映射为优雅退出，避免影响 postmaster。

## 导读

这篇是产品更新公告，把 Beta 之后几个月的工作按主题归拢：第一印象（onboarding）、出问题时的通知、以及排查问题时的可观测性。真正值得细读的是扩展那一节——pg_re2、pg_clickhouse、pg_stat_ch 三个扩展合起来，才是「Postgres + ClickHouse 统一数据栈」这句口号的具体落点。如果你正在用或评估 Managed Postgres，这篇能帮你判断哪些痛点已经被填上、哪些还要等。

---

ClickHouse Managed Postgres 进入 [Beta](https://clickhouse.com/blog/postgres-managed-by-clickhouse-beta) 已有几个月。自那以来，团队一直在快速交付，朝着我们的愿景前进——用 Postgres 和 ClickHouse 驱动一个统一的 OLTP 与 OLAP 数据栈。

大约一个月前，我们发过一篇[博客](https://clickhouse.com/blog/postgres-managed-by-clickhouse-rbac-terraform-clickpipes-extensions)，介绍 Beta 之后引入的关键平台特性，包括 RBAC、Terraform、ClickPipes、扩展支持等。本文在那次更新的基础上继续，覆盖最新的产品改进，包括更简洁的 onboarding 体验、客户通知、更丰富的可观测性、更快的备份、扩展支持的扩大，以及更多内容。

## 更精致的 onboarding 体验

我们重新设计了 onboarding 体验，让你比以往更容易上手 ClickHouse Managed Postgres，并快速体会到统一 Postgres 与 ClickHouse 数据栈的价值。

* **加载或迁移数据** —— 从示例数据集开始，或用 ClickPipes（我们完全托管的迁移与 CDC 服务）迁移已有的 PostgreSQL 数据库。
* **查询你的数据** —— 通过内置 SQL 控制台立即探索并与你的 PostgreSQL 数据库交互。
* **同步到 ClickHouse** —— 几次点击就能把运营数据复制到 ClickHouse，支撑实时分析。
* **启用统一查询** —— 配置 `pg_clickhouse`，通过单一的 PostgreSQL 接口无缝查询并 join 跨 Postgres 与 ClickHouse 的数据。

![Onboarding Short Dark.gif](https://clickhouse.com/uploads/Onboarding_Short_Dark_dc1e6e99ea.gif)

## 客户通知

Managed Postgres 服务现在内置客户通知。从今天起，如果某个 Postgres 服务的磁盘使用率持续高于容量的 85%，我们会主动在控制台和通过邮件通知你，并可选 Slack 通知。在设置页面，你可以为每个 Postgres 服务配置通知渠道：

![unnamed.png](https://clickhouse.com/uploads/unnamed_8b7bb13d43.png)

![unnamed (1).png](https://clickhouse.com/uploads/unnamed_1_a32695d642.png)

下面是一封邮件通知的示例：

![unnamed (2).png](https://clickhouse.com/uploads/unnamed_2_946181d6bd.png)

你的存储会自动扩容，所以这只是一个提醒：你的数据在增长。你可以据此判断这是否在预期之内，并提前应对自动扩容带来的短暂切换和费用。详情见文档：[https://clickhouse.com/docs/products/managed-postgres/monitoring/notifications](https://clickhouse.com/docs/products/managed-postgres/monitoring/notifications)

而这只是开始：建立在同一套指标基础上的 **replica lag seconds** 和 **uptime** 通知即将推出。同时我们还要推出 **failover** 通知，它在 failover 发生的那一刻作为事件发出。

## 全面的可观测性 —— 日志、指标、Prometheus endpoint 及更多

我们让理解 ClickHouse Managed Postgres 服务的实际表现变得前所未有地容易：全面的可观测性直接内建在 ClickHouse Cloud 控制台里，并和你已经在用的监控工具无缝集成。

### 日志

通过新的 Logs 视图直接在控制台里探索 PostgreSQL 服务端日志，使用全文检索和严重级别、时间范围过滤器，几秒钟就能找到你要的东西。

![unnamed (3).png](https://clickhouse.com/uploads/unnamed_3_674512054e.png)

### 指标

通过焕新的指标体验，一眼掌握服务健康状况——CPU、内存、磁盘、IOPS 和连接数，并带有按表拆分，能明确看出存储到底花在哪里。再用 Query insights 深入一层，实时查看每条查询的延迟、吞吐以及最慢的查询。

![unnamed.png](https://clickhouse.com/uploads/unnamed_49aca9157e.png)

![unnamed (1).png](https://clickhouse.com/uploads/unnamed_1_983493e43e.png)

### Prometheus Endpoint

我们的 OpenAPI 暴露了一个兼容 Prometheus 的 `/metrics` endpoint，用标准的 Prometheus exposition 格式呈现系统与数据库信号。把你的 Prometheus server（或任何兼容 OpenMetrics 的 scraper）指向该 endpoint，按你平常的抓取间隔拉取指标。指标从这里流入你已有的仪表盘与告警规则，于是 Managed Postgres 的健康状况和你的其他组件待在一起，而不是藏在另一个控制台里。见 [Prometheus 监控文档](https://clickhouse.com/docs/products/managed-postgres/monitoring/prometheus)。

### 用于可观测性的 OpenAPI

[ClickHouse Cloud Postgres Slow Query API](https://clickhouse.com/docs/products/cloud/api-reference/postgres/slow-query-patterns-get-list) 是一个 OpenAPI/REST 接口，专为以程序化方式拉取可观测性数据而建，其中最突出的是慢查询模式：它暴露性能最差的查询 digest，以及调用次数、平均与总执行时间、处理行数，让你找出真正在制造负载的那些查询。由于该 API 有 OpenAPI 规范，你可以生成带类型的客户端，把这些信号直接接进 CI 的性能门禁、回归检查或自定义仪表盘，而不是在控制台里靠眼睛看。

## 更快的备份

我们更新了 wal-g 的备份与恢复配置，以便在更大规格的服务器上利用更多 CPU 和更高的磁盘吞吐。有了这项改动，即便在 10 TB 以上的服务器上，备份与恢复也能在可预测的时间内完成。
这项改动可能会在 CPU 使用率图表上造成每日尖峰，不过系统已配置为让 PostgreSQL 负载在系统资源上始终优先于备份。未来我们计划用 WAL-RUS 替换 WAL-G 的部分功能——后者是 WAL-G 用 Rust 重写的开源版本，会让备份更加节省资源。

## 扩展支持扩大

我们用新的 **[re2](https://github.com/ClickHouse/pg_re2)** 扩展扩展了 Postgres 生态，让 Postgres 中的正则表达式最高快 9 倍；同时对 **[pg_clickhouse](https://github.com/ClickHouse/pg_clickhouse/)** 和 **[pg_stat_ch](https://github.com/ClickHouse/pg_stat_ch)** 做了持续改进，让 Postgres 与 ClickHouse 的结合更加容易。

### pg_re2

这个扩展在 Postgres 中复制了 ClickHouse 的全部正则表达式函数，底层使用 Google 的 RE2 正则库，与 ClickHouse 中一致。这让用户可以在两个平台上获得完全相同的正则语法与匹配结果，同时性能远高于 PostgreSQL 自带的正则函数。细节见 [re2 博客](https://clickhouse.com/blog/introducing-pg_re2-regex-in-postgres)。

### pg_clickhouse

pg_clickhouse 提供「统一查询层」，让 Postgres 用户可以透明地从 Postgres 查询 ClickHouse 表。它的第一个特性是「foreign data wrapper」，把 ClickHouse 表表示为类似 Postgres 视图的东西，并分析查询以把执行最优地下推到 ClickHouse，从而享受其分析查询性能。近几个月我们把它与 pg_re2 集成以实现函数的透明下推，为所有兼容的聚合函数实现了下推，并改进了对 TPC-H 这类基准中常见的子查询 join 的下推。细节见[近期这篇博客](https://clickhouse.com/blog/pg_clickhouse-whats-new-june-2026)，以及下周的另一个版本与文章。

### pg_stat_ch

这个扩展把来自 Postgres 的查询模式发往 ClickHouse，以支撑监控与查询性能分析。由于改用 Apache Arrow 做批处理（[#77](https://github.com/ClickHouse/pg_stat_ch/pull/77)），它现在导出更快、资源更省；同时支持采样（[#72](https://github.com/ClickHouse/pg_stat_ch/pull/72)），进一步降低资源占用（代价是可能漏掉离群值）。为进一步提升运行时安全性，我们把 worker 进程内的 C++ 异常与信号映射为优雅退出（[#86](https://github.com/ClickHouse/pg_stat_ch/pull/86)、[87](https://github.com/ClickHouse/pg_stat_ch/pull/87)、[88](https://github.com/ClickHouse/pg_stat_ch/pull/88)、[93](https://github.com/ClickHouse/pg_stat_ch/pull/93)、[94](https://github.com/ClickHouse/pg_stat_ch/pull/94)），避免影响 postmaster。为支撑上述两项工作，我们还从 clickhouse-cpp API 迁移到新的轻量级 clickhouse-c 实现（[#104](https://github.com/ClickHouse/pg_stat_ch/pull/104)）。

> 💡 **译注**：把 C++ 异常和信号「映射为优雅退出」看着像工程洁癖，其实是 Postgres 扩展开发的硬约束。Postgres 是每连接一进程的模型，postmaster 负责派生和回收子进程；如果扩展在 worker 里让一个 C++ 异常穿透 C 栈，或者让 SIGSEGV 落到 postmaster 的处理路径上，整个实例可能一起崩，而不是只挂掉一个 worker。这也是他们要从 clickhouse-cpp（C++ 客户端）换成 clickhouse-c 的原因之一——少一层 C++ 运行时，就少一类无法安全跨栈传播的异常。

## 展望

我们的下一个重要平台里程碑是把 ClickHouse Managed Postgres 带到 Google Cloud Platform。接下来的工作还包括托管维护与操作系统更新、更广泛的配置控制、性能建议、对 UX 与开发者体验的持续投入，以及更深入的 OpenTelemetry 支持，以便与既有可观测性栈集成。

在扩展与数据集成方面，我们正在构建高性能的 COPY 支持，通过 chDB 和 ClickHouse 表函数在云对象存储与文件系统之间搬运数据。我们也在推进更原生的进入 ClickHouse 的复制路径，让分析更快更可靠（敬请留意！），同时在做 autovacuum、共享内存、连接数上限等设置的智能调优。

---

## 今天就上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-1478-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1478)

---

## 总结

- **这一轮更新解决的是「上线之后」的问题**：onboarding 解决第一印象，通知解决「快满了但没人知道」，日志/指标/Prometheus/OpenAPI 解决排障。三者合起来才让服务从「能跑」到「能托管」。
- **85% 磁盘阈值是提醒不是告警**：存储会自动扩容，通知的目的是让你判断增长是否符合预期，并提前准备自动扩容带来的短暂切换与费用，而不是要你手动干预。
- **可观测性的关键设计是「不另起炉灶」**：Prometheus `/metrics` 让指标进入既有告警体系，Slow Query API 的 OpenAPI 规范让慢查询可以变成 CI 性能门禁，而不是只能靠人在控制台里翻。
- **备份加速靠的是资源配额，不是新算法**：改动是让 wal-g 在更大规格上吃到更多 CPU 与磁盘吞吐，因此 CPU 图表上会出现每日尖峰，但 PostgreSQL 负载在资源上仍优先。真正省资源的 WAL-RUS（Rust 重写）还在未来计划里。
- **三个扩展的分工值得记住**：pg_re2 负责让两边正则行为与性能一致；pg_clickhouse 负责查询下推（统一查询层）；pg_stat_ch 负责把查询模式送回 ClickHouse 做分析。它们共同构成「Postgres 做 OLTP、ClickHouse 做 OLAP」之间的黏合剂。
- **适用边界**：GCP 尚未 GA，文中只说「下一个重要里程碑」；托管维护、OS 更新、更细的配置控制都还在路上，需要精细调参的场景目前仍受限。
