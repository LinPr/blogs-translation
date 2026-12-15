# 如何为 agentic analytics 配置 ClickHouse

> 原文标题：How to set up ClickHouse for agentic analytics
> 原文链接：https://clickhouse.com/blog/how-to-set-up-clickhouse-for-agentic-analytics
> 发布日期：2026-02-20

---

## 核心要点

- AI agent 跑偏往往不是模型笨，而是仓库没为它设计：查了原始数据、遇到五种「revenue」定义、无谓扫了 **3TB**、或跟别的进程抢资源超时。
- 核心解法是 ClickHouse Cloud 的 **warehouse** 概念：多个 service 共享同一份对象存储，按负载隔离算力，**不复制数据**。
- 起步建 4 个 service：Ingestion（读写）、Transformation（读写）、**LLM（只读）**、Development（读写），并开启自动闲置、自动扩缩、生产环境备份。
- 数据按 **raw → staging → marts** 三层组织，marts 才是给 AI 看的唯一入口；用 `incremental` 物化视图做增量清洗，用 `Refreshable` 物化视图保证 marts 一致性。
- 权限用两个角色收口：`developer_role` 可写 staging/marts，`llm_role` 只 `SELECT marts.*`；再给 `llm_role` 加 `readonly=1`、`max_execution_time=30`、`max_rows_to_read=1e8` 等资源限额当护栏。
- 只读 service 能读、能通过表函数导出，但**不能写 ClickHouse**；warehouse 的 primary service 决定所有后续 service 的发布通道与 region。

## 导读

对话式分析把数仓的「契约」改了：过去有人替你把问题翻译成仪表盘，现在业务方直接问聊天机器人「上季度 EMEA 的净收入是多少」，答案没有任何人复核。这篇文章给出的是配置层面的答案——不是换个模型，而是让仓库本身具备「只让 AI 看到可信数据、只让它花受控资源」的能力。作者以 ClickHouse Cloud 的 warehouse / service 模型为骨架，从建服务、分库、建角色、加资源限额一路讲到把 agent 接进来，中间给出可直接执行的 SQL。读完你手上会有一份能照抄的初始化脚本。

---

我是在 12 月加入 ClickHouse 的，想聊聊我最喜欢的一位同事。

他们知道 Slack 里讨论过什么。他们知道该查哪个 dbt 模型来看数仓的采用情况。我问出「控制面和数据面有什么区别」这种基础问题时，他们也不会评判我。

说实话，当我懒得动手时，他们甚至会替我去 Google。

但他们并不完美。

有时候，如果他们掌握的上下文不完整，他们会非常自信地告诉我完全错误的东西。他们有把相关当成因果的习惯。有时候，他们会毫无必要地跑非常昂贵的查询。

他们的名字叫 [DWAINE（Data Warehouse AI Natural Expert）](https://clickhouse.com/blog/ai-first-data-warehouse)，是我们内部的 AI agent 之一。

---

## 报名参加 webinar

欢迎参加我们 2 月 25 日开始的数仓 webinar 系列，主题是如何为数据仓库转换并交付你的数据。

[在此注册](https://clickhouse.com/company/events/202602-AMER-data-warehousing-Level2?loc=blog-cta-72-join-the-webinar-register-here&utm_blogctaid=72)

---

## AI 如何改变了业务分析界面

你大概也认识一个 DWAINE。当一个 AI agent 跑偏时，原因并不总是模型太笨。

原因可能是：

* 它查的是原始数据，而不是经过整理的数据。
* 它找到了五种「revenue」的定义。
* 它扫了 3TB，就因为扫得动。
* 它在和其他进程抢资源，然后超时了。

对话式分析和 [agentic analytics](https://clickhouse.com/blog/agent-facing-analytics) 改变了数仓的契约。利益相关方开始跳过仪表盘，直接问聊天机器人：「上季度 EMEA 的净收入是多少？」

如果你的数仓不是为这类新体验设计的，你的 AI agent 会把这些后果展示出来。

## 现在，数仓在为 agent 供能

有意思的是，数仓的许多核心原则并没有变。变的是它们**为什么**重要。

做仪表盘的时候，利益相关方通过人工整理过的仪表盘看到既有问题的答案。整理的人理解业务上下文，而且已经为你搭了好几年仪表盘。

有了 AI agent，利益相关方可以自由选择他们想问的问题，由数仓直接作答。糟糕的仓库设计现在会导致「自信的错误信息」被送到一个默认它可信的人面前。

如果你的数仓要为对话式分析供能，这些核心原则必须守住：

* **按计算资源隔离负载，而不是靠复制数据。** AI 查询、仪表盘、摄入和转换不应该在同一批机器上争抢。

* **只把整理好的数据集市（data mart）暴露给 AI。** 模型应该看到稳定、权威的定义。不要暴露原始表和互相冲突的指标逻辑。

* **在多个层面、尽早地执行护栏。** 角色级权限、资源限额和 schema 纪律能防止 PII 泄露和失控查询。

* **同时为低延迟和准确性做优化。** 没人愿意看 LLM「思考」。也没人希望它理直气壮地出错。

下面我会从较高层面介绍，如何按这些准则来配置 ClickHouse。

## 理解架构

开源版 ClickHouse 以单个系统运行，存储与计算紧密耦合。同一批机器既存数据又跑查询。在 ClickHouse Cloud 中，这两项职责分开了：

* 存储放在对象存储里。
* 计算跑在专用的 CPU 与内存集群上，这些集群称为 **service**。

虽然底层把存储和计算分开了，用起来仍然像是面对一个数据库。

ClickHouse Cloud 还更进一步。你不必只有一个计算集群，而是可以创建多个 service，它们全部访问同一份共享存储。这样你就能为特定负载分配专用资源，而无需复制数据。一组 service 构成一个 **warehouse**。

![架构图](https://clickhouse.com/uploads/diagrams_for_Data_warehousing_Blog_1396_d4f42d12d8.jpg)

在数仓场景中，为不同负载配置独立 service 很重要，这样每个负载都能拿到尺寸合适的机器，从而同时控制成本与性能。例如，仪表盘和即席查询所需的计算资源，通常比「在超大数据量上反复迭代来清洗数据集」要小。

对于敏感数据，例如 PII 或不同客户的数据集，你可能想用多个 warehouse 来隔离。你仍然可以通过 [remote 函数](https://clickhouse.com/docs/sql-reference/table-functions/remote)从另一个 warehouse 访问这些数据。但刚开始时——我们建议保持简单，先从一个 warehouse 起步。

ClickHouse Cloud 的 warehouse 设计还支持两种 service：**读写**与**只读**。两者都能读数据，但**只有读写 service 能写入 ClickHouse**。只读 service 仍然可以通过表函数把数据导出到外部，但不能改动 ClickHouse 里的数据。warehouse 里有一个特殊概念：primary（也称 parent）service。它是你为这个 warehouse 创建的第一个 service，并为后续所有 service 定义一些关键默认设置，例如发布通道（你多快会被升级到新版本 ClickHouse）和 region（一个 warehouse 里所有 service 共享同一 region）。

### 配置你的 Warehouse 与 Service

起步阶段，先创建四个 service。你可以在 UI 里创建，也可以通过 API 创建。

- Ingestion Service（读写）：用于运行 ClickPipes 或自管理的摄入管道。
- Transformation Service（读写）：用于转换负载与管道。
- LLM Service（只读）：用于仪表盘和 LLM。
- Development Service（读写）：供开发者开发与做沙箱。

![配置你的 service](https://clickhouse.com/uploads/diagrams_for_Data_warehousing_Blog_1396_1_43fdcd2ac3.jpg)

创建这些 service 时，我们建议设置以下几项：

* Auto-idling（所有 service 都开，包括 Primary）
* Auto-scaling
* Backups（针对生产 service）
* 打开 Gen AI，以便使用最新的 AI 功能

### 逻辑 schema 设计

现在你已经有了 warehouse，接下来要组织数据，让人类和机器都容易发现它。

把数据组织进彼此独立的 database。ClickHouse 支持两段式命名空间：`database_name.object_name`。

按你们团队沟通的方式来选结构，让发现变容易。一种常见模型是维度建模或 medallion 架构。作为贯穿本文的例子，我们用轻量的维度建模。

- Raw（摄入层）
- Staging（清洗并标准化）
- Marts（整理、聚合、AI 就绪）

```sql
create database raw;
create database staging;
create database marts;
```

开发方面，你可以建一个共享的沙箱 database 给开发者用，也可以为每位开发者建一个。共享的好处是便于协作，尤其当你们要一起迭代同一批对象时；而按开发者独立则能提供隔离、避免意外。本文采用按开发者独立的 database 来做沙箱。

```sql
create database dev_sandbox_achen;
```

## 访问控制

由于你刚创建的所有 database 对你创建的所有 service 都可访问，你需要配置访问控制来落实护栏。

### 创建角色并授予权限

创建角色，把不同的权限（例如表访问）归组。我们建议至少从这几个开始：

- Developer（能从 Raw 读取，能在 Staging 与 Marts 库中创建/修改）
- LLM（只能查询 Marts 库的表与视图）
- *（可选）* Service_Role（类似 Developer，用于编排这类自动化流程）

下面是一些可以让你起步的示例 SQL：

```sql
/* Developer Role Creation & Permissioning */
create role if not exists developer_role;
grant select on raw.* to developer_role;
grant select, insert, alter, create, drop on staging.* to developer_role;
grant select, insert, alter, create, drop on marts.* to developer_role;
grant create temporary table on *.* to developer_role;

/* LLM  Role Creation & Permissioning */
create role if not exists llm_role;
grant select on marts.* to llm_role;
```

### 创建用户

现在你有了角色，可以为这些 database 创建用户。*请注意，ClickHouse Cloud 控制台里的用户管理与 database 内部的用户管理是两套独立的东西。*

```sql
/* Developer User Creation & Permissioning */
create user if not exists amy
identified with sha256_password by 'Strong_dev_password___1';
grant developer_role to amy;
alter user amy default role developer_role;
grant select, insert, alter, create, drop on dev_sandbox_achen.* to amy;

/* LLM User Creation & Permissioning */
create user if not exists dwaine_service_user
identified with sha256_password by 'Strong_llm_password__2';
grant llm_role to dwaine_service_user;
alter user dwaine_service_user default role llm_role;
```

### 定义资源分配

接下来，你不会希望 LLM 跑一个错误查询就失控，或者消耗超出预期的资源。为防止这种情况，把资源分配加到你给 LLM 用户的角色上，作为护栏。

```sql
/* Introduces some resource limitations to LLM */
alter role llm_role
settings
    readonly = 1, /*no mutations*/
    max_execution_time = 30, /*kill long running queries */
    max_memory_usage = 2000000000, /* limits high memory consumption*/
    max_rows_to_read = 100000000, /* limit full scans */
    max_bytes_to_read = 5000000000, /* prevents giant table scans*/
    max_threads = 4; /* manages CPU explosion */
```

你可以实施的 [settings](https://clickhouse.com/docs/operations/settings/query-complexity) 有很多，用来在用户、角色、会话和查询层面划定边界。

现在基础设施已经就绪，可以进入更常规的 ETL 流程：摄入与转换。

## 摄入数据

把数据拉进 ClickHouse 有很多种方式。最常见的几种是：

- [**ClickPipes**](https://clickhouse.com/docs/integrations/clickpipes)：托管式持续摄入
- [**Table Functions**](https://clickhouse.com/docs/sql-reference/table-functions)：凭借 `s3()`、`postgresql()` 等 80 多个表函数，你可以接入许多数据源做批式或流式摄入。只用一条 SQL 语句就能直接从外部源查询（无需创建外部表、无需另外配置对象存储权限等）。
- [**数据目录集成**](https://clickhouse.com/docs/use-cases/data-lake)：如果你在 ClickHouse 25.10+ 上，可以连接到你的开放表格式数据目录。可以通过 UI（Data Sources）配置，也可以通过 SQL 配置。这会让你像访问普通 ClickHouse database 一样访问外部的 iceberg/delta 表。

![ClickPipes 数据源](https://clickhouse.com/uploads/image2_70ba1b5802.png)

一切都可以通过 ClickHouse Cloud 控制台配置，或者在外部用 SQL 编排（针对表函数）。把数据摄入到 Raw database，让它准备好被处理。

### 设计转换层与消费层

数据进入 raw database 之后，staging 和 marts 就是好玩的部分了。你会在这里转换数据、构建服务层，供 AI agent 消费。这通常意味着：

Staging（转换）

* 去重
* 统一类型
* 强制排序并定义主键
* 使用增量物化视图，在新数据落地时即时处理，构建实时管道。

Marts（消费）：

* 整理权威指标
* 预聚合昂贵的 join
* 消除歧义
* 展平 schema
* 使用 Refreshable 物化视图重算完整结果，为 AI 保证一致性

当然，这个话题还有很多可以深挖，包括查询优化，以及如何通过 Skills 和文档向你的 AI agent 提供关于你们具体业务逻辑的上下文。但为了保持简短，敬请期待后续文章。

---

## 报名参加 webinar

欢迎参加我们 2 月 25 日开始的数仓 webinar 系列，主题是如何为数据仓库转换并交付你的数据。

[在此注册](https://clickhouse.com/company/events/202602-AMER-data-warehousing-Level2?loc=blog-cta-73-join-the-webinar-register-here&utm_blogctaid=73)

---

{{< figure src="/images/posts/clickhouse/blog-0544-how-to-set-up-clickhouse-for-agentic-analytics/01-flow.svg" caption="一个 warehouse 内的四类 service 共享同一份对象存储，按负载各自分配算力；只有 LLM service 是只读的，且只被授予 marts 库的查询权限。" >}}

## 最后：把 AI 请进来

在配置好 service、定义好角色、落实了护栏、建好干净的 staging 与 marts 层之后，就该让 AI agent 进来了。

通过 [Agentic Data Stack](https://clickhouse.com/ai)、MCP 或你自己的客户端连接 agent，并使用你那个只读的 LLM 凭据。

现在，你的利益相关方可以开始问这类问题了：

* 「本季度最活跃的 50 位用户是谁？」
* 「给我看看过去六个月付费与自然流量的留存曲线。
* 「上周收入为什么下滑？」

记住，一个 AI 就绪的数仓并不只是在仓库顶上塞一个聊天机器人。它要用数仓的核心原则去满足对话式分析的要求。

> 💡 **译注**：为什么一定要给 LLM 单独一个只读 service，而不是在主 service 上加个受限角色？因为资源是隔离的——`max_execution_time`、`max_memory_usage` 这类限额只能约束「单个查询」，约束不了「并发上来的一百个查询」。LLM 的调用模式恰好是突发且并发的：agent 会为了自我纠错连续重试，一次对话可能触发几十次 `SELECT`。如果它和 ingest 或 transformation 共用计算，这些查询会挤占 CPU 与内存，让写入延迟上升，而写入延迟又会反过来让 agent 拿到更旧的数据、更容易问出错误答案。只读 service 把这种相互影响降为零，代价只是多一份计算资源。

## 总结

- **问题不在模型，在仓库**：查原始数据、指标定义歧义、无谓全表扫描、资源争抢，这四类失败都能靠仓库设计消除，靠换模型消除不了。
- **隔离靠 warehouse/service，不靠复制数据**：多个 service 共享一份对象存储，按负载分配算力，成本与性能同时可控。
- **只暴露 marts**：raw 与 staging 留给人类和管道，AI 只看稳定、权威、已消除歧义的 marts，这是「自信的错误信息」最有效的防线。
- **护栏要分层且前置**：角色权限挡住越权访问，`readonly=1` 挡住写入，`max_rows_to_read` / `max_bytes_to_read` 挡住全表扫描，`max_threads` 挡住 CPU 爆炸——四类限额各自对应一种失控模式。
- **增量与全量要分开用**：staging 用 incremental 物化视图做实时处理，marts 用 Refreshable 物化视图做一致性重算，两者解决的不是同一个问题。
- **注意边界**：warehouse 内所有 service 共享 region，发布通道由 primary service 决定，后续无法单独调整；敏感数据要另起 warehouse 隔离，跨库读取走 `remote` 函数。
