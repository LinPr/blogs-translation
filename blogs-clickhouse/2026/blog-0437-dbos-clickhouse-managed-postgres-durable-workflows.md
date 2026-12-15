# 用 DBOS 与 ClickHouse Managed Postgres 构建持久、可审计的工作流

> 原文标题：Durable and auditable workflows with DBOS and ClickHouse Managed Postgres
> 原文链接：https://clickhouse.com/blog/dbos-clickhouse-managed-postgres-durable-workflows
> 发布日期：2026-11-24

---

## 核心要点

- DBOS 是一个**开源的、以 Postgres 为原生底座**的持久执行（durable execution）库，把工作流和每个 step 的 checkpoint 直接写进 Postgres，因此进程崩溃后能从最后一个已完成的 step 恢复，而不是从头重跑。
- 它刻意不引入外部编排服务器：可靠性内建在应用进程里，执行状态（checkpoint、队列、定时、消息、应用版本）全在 Postgres，扩缩容只是增减进程。
- 生产环境的新问题是「历史留不住」：DBOS 支持在 Conductor 配保留策略或用 `DBOS.delete_workflows` 清理旧工作流，但审计/合规往往要求留 **3 年**，而在 Postgres 里留这么多年会推高存储与维护成本。
- WalShadow（目前 private preview）直接读 Postgres 的 WAL，把变更增量复制到 ClickHouse，不需要自建导出管道；不想等预览也可以先用 ClickPipes。
- 关键机制是**软删除**：WalShadow 给每行追加 `_lsn`、`_xid`、`_commit_ts`、`_is_deleted` 四列，Postgres 里的 DELETE 到 ClickHouse 变成 `_is_deleted = 1` 的新版本行；目标表默认是 `ReplacingMergeTree`，开启软删除后墓碑行被保留为最新版本，于是 Postgres 已删掉的工作流仍可被审计。
- 代价是查询语义要跟着改：查「活跃工作流」必须加 `WHERE _is_deleted = 0`，否则被删的工作流也会出现。

## 导读

这篇文章讲的是一个在真实生产里会很快撞上的矛盾：工作流引擎需要 Postgres 保持「小而热」，审计需求却要求「历史长而全」，两者压在同一个库上必然有一方要妥协。作者的方案是职责分离——DBOS 继续把执行状态写在 ClickHouse Managed Postgres 里，WalShadow 顺着 WAL 把变更流式复制进 ClickHouse，用 `ReplacingMergeTree` 加软删除把「被删掉的行」也留下来，从而得到一份可查询的审计轨迹。文中给出的 Python 实操路径很完整：建应用、连托管 Postgres、跑一个三步工作流并中途杀掉进程验证恢复、再去 Postgres 里看 `dbos` schema 的 checkpoint 表。读这篇的重点不是 API 细节，而是理解「软删除」为什么是这类审计方案的核心开关，以及打开它之后查询语义发生了什么变化。

---

> 本文是 DBOS 联合创始人兼 CEO Qian Li 的客座文章。

构建可靠的应用程序很难，因为失败可能发生在任何一步。一个支付工作流可能在等待客户审批时超时，一个 LLM API 可能变得不可用，或者一台服务器可能在执行到一半时崩溃。

[DBOS](https://dbos.dev/) 让工作流变得持久：它们可以从失败中恢复，而不必从头重来。但生产系统还面临另一个挑战：你如何在不对运营数据库造成过大压力的前提下，保留并分析工作流历史？

本文会带你走一遍：如何把 DBOS 配上 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres)，并用 [WalShadow](https://github.com/ClickHouse/walshadow) 把工作流数据复制进 ClickHouse，以获得可扩展的分析能力和长期审计能力——即便工作流已经从 Postgres 中删除，历史也依然保留。

## 什么是 DBOS？ {#what_is_dbos}

DBOS 是一个开源的、Postgres 原生的[持久执行](https://www.dbos.dev/durable-execution)库，用于构建可靠的 AI agent、后台任务与工作流。它提供故障恢复、持久队列、调度和高吞吐执行能力，且不需要一个独立的编排服务器。

在架构上，DBOS 刻意保持简单。它没有把可靠性推给外部编排器，而是直接运行在你的应用进程内，并把执行状态存进 Postgres，包括工作流与 step 的 checkpoint、队列、调度、消息和应用版本：

![DBOS 架构：可靠性内建在应用进程里，执行状态存在 Postgres](https://clickhouse.com/uploads/dbos_nov2026_architecture_c855da90b3.png)

Postgres 既是执行状态的真相来源，也是恢复机制：如果应用进程失败或重启，DBOS 会从最后一个已完成的 step 恢复其工作流，而不是重新开始。要横向扩展，你只需增加更多进程，而不必在关键路径上引入一个独立的编排服务器。

借助 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres)，你可以在托管 Postgres 基础设施上以快速的 NVMe 性能运行 DBOS，同时把工作流执行状态留在同一个熟悉的数据库里。

## DBOS 与 ClickHouse Managed Postgres 上手 {#getting_started_with_dbos_and_clickhouse_managed_postgres}

本教程使用 DBOS 的 Python [快速上手](https://docs.dbos.dev/quickstart)。DBOS 也支持 TypeScript、Go、Java 和 Rust（预生产阶段）。

### 1. 创建一个 DBOS 应用

首先创建并激活一个 Python 虚拟环境：

```bash
python3 -m venv dbos-app-starter/.venv
cd dbos-app-starter
source .venv/bin/activate
```

安装 DBOS 和 FastAPI（示例应用会用到）。然后初始化起始应用：

```bash
pip install dbos 'fastapi[standard]'
dbos init --template dbos-app-starter
```

### 2. 连接 ClickHouse Managed Postgres

在 ClickHouse Cloud 控制台中打开你的 Managed Postgres 服务，进入「Connect」。复制 Postgres 连接串，包含密码。

![在 ClickHouse Cloud 控制台获取 Managed Postgres 连接串](https://clickhouse.com/uploads/dbos_nov2026_postgres_connection_9e417580b4.png)

把 `DBOS_SYSTEM_DATABASE_URL` 环境变量设置为你的连接串：

```bash
export DBOS_SYSTEM_DATABASE_URL="<your connection string>"
```

DBOS 会用这个数据库持久地存储并恢复工作流执行状态。

### 3. 运行你的第一个持久工作流

现在启动你的 DBOS 应用：

```bash
python3 main.py
```

它应该能成功连上数据库，并在启动时打印掩码后的数据库 URL。打开 [`http://localhost:8000/`](http://localhost:8000/) 访问演示应用。

它看起来应该像这样：

![DBOS 演示应用界面](https://clickhouse.com/uploads/dbos_nov2026_demo_application_613d2e1f19.png)

现在你可以自己测试持久执行：

- 启动一个工作流，看它执行三个 step。
- 在工作流运行期间停掉应用。
- 用 `python3 main.py` 重启它。
- 观察 DBOS 从最后一个已完成的 step 恢复该工作流，而不重复那些已经做过 checkpoint 的 step。

你也可以切换到其他标签页，探索 DBOS 的调度/定时任务、队列，以及工作流通信与 human-in-the-loop。

### 4. 在 Postgres 中检查工作流状态

回到 ClickHouse Cloud 控制台，打开你 Postgres 服务的 SQL 控制台。选中 `dbos` schema，探索 DBOS 用来持久化工作流状态、step 结果和执行元数据的那些表。

![在 Postgres 的 dbos schema 中查看工作流状态](https://clickhouse.com/uploads/dbos_nov2026_postgres_workflow_state_cf2048faf5.png)

每个工作流的进度都被持久记录在 Postgres 中，使应用失败后依然能够恢复。

> 💡 **译注**：为什么「checkpoint 写在业务库里」比「引入一个编排服务」更适合很多团队？引入编排服务意味着多一套需要部署、监控、升级、备份的有状态系统，而且它和你的业务数据处在不同的故障域——编排器活着但数据库挂了，或反之，都会产生难以推理的不一致。把 checkpoint 写进 Postgres 则复用了同一套事务保证：step 的结果与业务写入在同一个事务边界内提交，恢复时读到的状态天然是自洽的。代价是 Postgres 的负载与容量成了上限，这也正是后文要引入 WalShadow 的原因。

## 用 WalShadow 与 ClickHouse 保留工作流历史 {#retaining_workflow_history_with_walshadow_and_clickhouse}

到目前为止，我们看到 DBOS 如何用 ClickHouse Managed Postgres 持久地执行工作流并从失败中恢复。但随着应用扩展，工作流历史也在增长。Postgres 非常适合管理活跃的工作流，但保留多年的执行历史会推高存储与维护开销。为了控制存储增长，DBOS 用户可以在 Conductor 中配置[保留策略](https://docs.dbos.dev/conductor/retention)，自动移除旧的、已完成工作流的历史（运行中、排队中或延迟中的工作流永远不会被删除），也可以在开源库里使用 `DBOS.delete_workflows`。

然而，业务可能需要在更长时间内保留历史工作流记录（比如三年），以满足内部审计或监管要求。通常这需要构建并维护一条自定义的数据导出管道。对于工作流吞吐高、会产生大量执行数据的应用来说，这更是难上加难。

WalShadow（目前处于 private preview）通过把工作流数据自动从 Postgres 复制到 ClickHouse 简化了这件事。它直接读取 Postgres 的 WAL，专为低延迟、高吞吐复制而构建，因此没有需要构建或维护的自定义导出管道。你可以[申请 private preview 的访问权限](https://clickhouse.com/cloud/postgres/walshadow)，或者在这期间使用 ClickPipes 把 Postgres 数据复制到 ClickHouse。

WalShadow 一个很有用的特性是软删除。WalShadow 会给每一行被复制的数据追加四个元数据列：`_lsn`、`_xid`、`_commit_ts` 和 `_is_deleted`。Postgres 中的一次 DELETE 到达 ClickHouse 时，会表现为该行的一个新版本，其中 `_is_deleted = 1`，`_commit_ts` 设为那次删除事务的提交时间。默认情况下，目标表是一个 `ReplacingMergeTree`，它会在 `FINAL` 处理时丢掉这些版本，于是该行在 ClickHouse 里也会消失。启用软删除后，墓碑行反而会被保留为最新版本。这样一来，针对活跃工作流的查询就需要加上 `WHERE _is_deleted = 0`；不带这个过滤条件的查询也会看到已删除的工作流。

这个特性让你即便已经把工作流数据从 Postgres 删除，仍能在 ClickHouse 中保留它用于审计和分析。例如，你可以配置 DBOS 只把已完成工作流的记录保留七天，同时在 ClickHouse 中保留三年的复制历史。对于需要调查历史工作流执行、分析失败模式或为合规审查保留记录的应用，这尤其有用。

下面是一个如何设置 WalShadow 复制并查询历史工作流数据的例子。

### 配置到 ClickHouse 的复制

在 ClickHouse Cloud 控制台中，从你的 Postgres 服务打开「Sync to ClickHouse」，点击「Replicate data in ClickHouse」。选择 WalShadow 作为复制引擎，保留默认的「Initial load + CDC」复制方式，选择你的 DBOS 应用所使用的 Postgres 数据库，并选中 `dbos` schema 里的那些表。软删除是 WalShadow 的一个设置项（`soft_delete = true`，见 [https://github.com/ClickHouse/walshadow/blob/main/docs/destination-tables.md#keep-delete-history](https://github.com/ClickHouse/walshadow/blob/main/docs/destination-tables.md#keep-delete-history)）；在 private preview 期间，需要请 ClickHouse 团队在为你开通 WalShadow 服务时启用它。

一旦管道状态显示 Running 且 Backfills pending 为 0，DBOS 的表就已经在 ClickHouse 里了，并且新变更会持续到达。

![WalShadow 复制管道状态](https://clickhouse.com/uploads/dbos_nov2026_walshadow_replication_0bf33dcf81.png)

### 在 ClickHouse 中查询历史工作流

打开你 ClickHouse 服务的 SQL 控制台，探索被复制的 DBOS 工作流数据。你可以查询工作流记录和队列，还可以查清哪些工作流被保留策略从 Postgres 中移除、以及是何时移除的。每条墓碑行都带有工作流 ID 和删除的提交时间，这给了你一条审计轨迹，记录下每一个曾存在的工作流以及它被移除的时间——即便 Postgres 早已遗忘。

示例查询：

```sql
-- which workflows retention removed, and when
SELECT workflow_uuid, _commit_ts AS deleted_at
FROM dbos_workflow_status FINAL
WHERE _is_deleted = 1;
```

![在 ClickHouse 中查询被保留策略删除的工作流](https://clickhouse.com/uploads/dbos_nov2026_deleted_workflows_188ec96f44.png)

由于 ClickHouse 本身就是为大规模分析查询设计的，你还可以用这些数据搭建看板、调查工作流失败，并在海量工作流上分析执行模式。

{{< figure src="/images/posts/clickhouse/blog-0437-dbos-clickhouse-managed-postgres-durable-workflows/01-flow.svg" caption="职责分离：DBOS 把每个 step 的 checkpoint 写进 Managed Postgres 作为执行状态的真相来源，WalShadow 读取 WAL 增量复制到 ClickHouse，墓碑行以 ReplacingMergeTree 的版本形式保留，于是删除后的历史仍可审计。" >}}

## 构建可靠工作流而不丢失历史 {#build_reliable_workflows_without_losing_history}

持久执行和长期可观测性对生产应用来说都不可或缺。

DBOS 让工作流变得持久。ClickHouse Managed Postgres 提供运营数据库，而 WalShadow 与 ClickHouse 让大规模分析和保留工作流数据变得更容易。两者结合，让开发者可以直接在 Postgres 上运行持久工作流，同时为分析和审计保留执行历史，全程无需构建一条独立的数据导出管道。

---

## 今天就开始使用 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-3140-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=3140)

---

## 总结

- **DBOS 的可靠性来自「不留外部依赖」**：checkpoint、队列、调度、消息都在 Postgres，扩缩容是加减进程；关键路径上没有第二个有状态服务，故障域因此只有一个。
- **Postgres 与 ClickHouse 的分工由访问模式决定**：活跃工作流需要点查、事务和小体量数据，历史审计需要大范围扫描与多年留存。把后者搬走，前者的容量压力与 VACUUM/维护负担同时下降。
- **复制靠 WAL，不靠导出脚本**：WalShadow 直接读 Postgres 预写日志做初始加载 + CDC，省掉了自建 ETL 的运维，也避免了「按批导出」带来的时间空洞。
- **软删除是审计方案的总开关**：`_is_deleted = 1` 的墓碑行保留了「谁在何时被删」这个信息，而默认的 `ReplacingMergeTree` 会把它合并掉。要审计就必须显式打开 `soft_delete = true`，并在开通服务时就提出。
- **打开软删除会改变查询语义**：查活跃工作流要写 `WHERE _is_deleted = 0`；漏掉这个条件，被删掉的工作流会重新出现在结果里，这是最容易在生产里踩到的坑。
- **当前边界**：WalShadow 仍是 private preview，未开通前可以先用 ClickPipes 复制 Postgres 数据；软删除的开启方式在预览期是「请 ClickHouse 团队开通时启用」。
