# Apache Airflow 官方 ClickHouse Provider 现已可用

> 原文标题：The official ClickHouse provider for Apache Airflow is now available
> 原文链接：https://clickhouse.com/blog/clickhouse-airflow-provider
> 发布日期：2026-09-18

---

## 核心要点

- Airflow 现在有了上游官方 ClickHouse provider：`apache-airflow-providers-clickhousedb`，走 ClickHouse Connect over HTTP(S)，可与 Airflow 通用 SQL operator 直接配合。
- 用法上没有新概念要学：配置一个 `clickhouse` 类型的 connection，然后在 DAG 里用标准 `SQLExecuteQueryOperator` 跑 DDL、DML 和分析查询。
- TLS 场景（ClickHouse Cloud 或任何启用 TLS 的集群）只需两件事：`secure` 设为 `true`、端口用 `8443`。
- 需要批量插入或客户端专有能力时，用 `ClickHouseHook` 直接触达底层，`bulk_insert_rows` 走原生列式插入路径。
- 官方 provider 的前身是社区插件 `airflow-clickhouse-plugin`（作者 Anton Bryzgalov），它曾是 PyPI 上下载量前 1% 的包，其约定甚至影响了 ClickHouse 内部数仓工具。
- 规模参考：ClickHouse 内部数仓用 Airflow 调度 76 个 DAG、覆盖 40+ 数据源、每天搬约 60 亿行；Chartmetric 的播放列表缓存流水线每 5 分钟摄取超过 1500 万行。

## 导读

以前想把 Airflow 和 ClickHouse 接起来，要么装社区插件，要么自己写胶水代码。现在官方 provider 进了 Airflow 上游仓库，这篇公告说明了它为什么值得换、装与配的两步操作、以及同一份 DAG 如何原样跑在自建 Airflow 和 Astronomer 上。读完你能判断迁移是否只是「机械操作」，也能看到几个真实客户和 ClickHouse 自己把 Airflow + ClickHouse 用在什么规模上。

---

## 摘要

ClickHouse 现在与 Apache Airflow 有了官方集成，团队在任何地方运行 Airflow，都能更容易地编排和管理 ClickHouse 数据工作流。许多 ClickHouse 客户今天已经在生产中使用这个新的 Apache Airflow provider。

## 引言 {#introduction}

许多 ClickHouse 用户依赖 [Apache Airflow](https://airflow.apache.org/)——编排数据管道、调度摄取、转换和周期性分析任务的开源标准。在此之前，把两者接起来通常意味着安装社区插件，或者自己写集成代码。

现在 Airflow 有了上游 ClickHouse provider：[`apache-airflow-providers-clickhousedb`](https://airflow.apache.org/registry/providers/clickhousedb/1.0.0/)。它通过 HTTP(S) 使用 ClickHouse Connect，能与 Airflow 的通用 SQL operator 配合，并包含一个用于批量和客户端专有操作的 ClickHouse hook。本文展示如何安装、如何配置连接，以及如何让同一份工作流既跑在自建 Airflow 上，也跑在 [Astronomer](https://www.astronomer.io/) 这样的托管平台上。

## 社区起源 {#community_origins}

在这个版本之前，ClickHouse 社区是自己解决这个问题的。Anton Bryzgalov（[bryzgaloff](https://github.com/bryzgaloff)）在 Airflow 还没有原生方式与 ClickHouse 通信时就创建了 [airflow-clickhouse-plugin](https://github.com/bryzgaloff/airflow-clickhouse-plugin)。他维护了多年，把它发展成 Airflow 与 ClickHouse 社区的事实标准，[并成为 PyPI 上下载量前 1% 的包](https://clickpy.clickhouse.com/dashboard/airflow-clickhouse-plugin)。它的约定甚至塑造了我们自己的数仓团队所构建的内部工具。正是这样的贡献造就了今天的 ClickHouse 生态。谢谢你，Anton。

对于想要一个官方维护集成的团队，这个 provider 是自然的升级路径。我们的投入和新特性会落在这里，而迁移大多是机械的：装上 provider，把连接指向 HTTP(S) 端口，在 DAG 里使用标准的 `SQLExecuteQueryOperator`。如果你想迁移到官方支持的 provider，请参考这份[迁移指南](https://clickhouse.com/docs/integrations/connectors/data-ingestion/etl-tools/airflow-migrating-from-airflow-clickhouse-plugin)。

## 为什么要官方 provider {#why_an_official_provider}

我们不断发布新的 ClickHouse 特性，而一个位于上游的官方 provider 能让集成跟上数据库的脚步，而不是总在追赶。

有几个决策塑造了实现：

- **构建在 ClickHouse Connect 之上。** provider 通过 [HTTP 接口](https://clickhouse.com/docs/interfaces/http)使用 [`clickhouse-connect`](https://clickhouse.com/docs/integrations/python) 连接，这是我们自己维护的 Python 客户端。客户端变快或获得新特性时，provider 自动继承。
- **沿用 Airflow 的通用 SQL 框架。** provider 通过 `apache-airflow-providers-common-sql` 暴露 ClickHouse，所以标准的 `SQLExecuteQueryOperator` 就能处理 DDL、DML 和分析查询。没有 ClickHouse 专用的 operator 需要学。
- **其余事情交给 hook。** 对于批量插入、流式写入或 ClickHouse 专属客户端调用，`ClickHouseHook` 给你直接访问权，其中包括使用原生列式插入路径的 `bulk_insert_rows` 方法。

## 客户如何把 Airflow 与 ClickHouse 一起用 {#how_customers_use_airflow_with_clickhouse}

今天我们许多客户都在把 Airflow 与 ClickHouse 一起运行。这对组合出现在我们服务的几乎每一个行业，也出现在我们自己的技术栈里。

与 Astronomer 的关系也是双向的。他们的数据可观测性产品 Astro Observe [构建在 ClickHouse Cloud 之上](https://clickhouse.com/blog/why-astronomer-chose-clickhouse-to-power-its-new-data-observability-platform-astro-observe)，处理数十亿 Airflow 工作流事件，为 Airflow 用户提供实时的管道洞察。为数千家公司运行 Airflow 的那个平台背后的团队，为自己的分析选择了 ClickHouse。

[Chartmetric](https://clickhouse.com/blog/chartmetric-scaling-music-analytics) 追踪流媒体与社交平台上超过 1200 万名艺人，把 Airflow 编排的管道与 ClickHouse Cloud 配对使用，其中一条播放列表缓存流水线每五分钟就摄取超过 1500 万行。

> *「在 SecurityHQ，我们用 Apache Airflow 在 ClickHouse 之上编排安全检测工作流，每天处理 40 亿以上安全事件。官方 ClickHouse provider 让我们的 Airflow 任务能在这个量级上直接读写检测数据，用的还是团队本来就依赖的编排工具，不必增加胶水代码，也不必多维护一个系统。」*
>
> Vikramaditya Tatke，SecurityHQ 首席数据工程师

我们自己也在跑同样的模式。我们的[内部数仓](https://clickhouse.com/blog/building-a-data-warehouse-with-clickhouse)构建在 ClickHouse Cloud 上，由 Airflow 调度插入作业，覆盖 40+ 数据源的 76 个 DAG，每天搬动约 60 亿行。整个公司都依赖它，从审视每周指标的管理层，到回答日常问题的产品、销售和支持团队，以及越来越多建立在我们自己数据之上的 agentic 工作流。Airflow 就是让这一切持续供数的那个部件。

## Apache Airflow 上手指南 {#getting_started_with_apache_airflow}

如果你跑的是开源 Airflow，provider 和其他包一样安装：

```bash
pip install apache-airflow-providers-clickhousedb
```

它会自动拉入 `apache-airflow-providers-common-sql` 和 `clickhouse-connect`。接着创建一个连接。provider 注册了 `clickhouse` 连接类型，所以你可以在 Airflow UI 的 **Admin > Connections** 下配置，也可以把它定义成环境变量：

```bash
export AIRFLOW_CONN_CLICKHOUSE_DEFAULT='{
    "conn_type": "clickhouse",
    "host": "abc123.clickhouse.cloud",
    "port": 8443,
    "login": "default",
    "password": "secret",
    "schema": "my_database",
    "extra": {"secure": true}
}'
```

对于 [ClickHouse Cloud](https://clickhouse.com/cloud) 或任何启用 TLS 的集群，把 `secure` 设为 `true`，端口用 `8443`。

![](https://clickhouse.com/uploads/airflow_sep2026_connection_6e4f1f764f.png)

从那之后，一个 DAG 就是标准的 Airflow：

```python
from datetime import datetime

from airflow import DAG
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator

with DAG(
    dag_id="clickhouse_example",
    start_date=datetime(2026, 1, 1),
    default_args={"conn_id": "clickhouse_default"},
    schedule="@daily",
    catchup=False,
) as dag:
    create_table = SQLExecuteQueryOperator(
        task_id="create_table",
        sql="""
            CREATE TABLE IF NOT EXISTS events_daily (
                day  Date,
                user_id String,
                events UInt64
            ) ENGINE = MergeTree()
            ORDER BY (day, user_id);
        """,
    )

    aggregate = SQLExecuteQueryOperator(
        task_id="aggregate_events",
        sql="""
            INSERT INTO events_daily
            SELECT toDate(ts), user_id, count()
            FROM events
            WHERE toDate(ts) = yesterday()
            GROUP BY toDate(ts), user_id;
        """,
    )

    create_table >> aggregate
```

![](https://clickhouse.com/uploads/airflow_sep2026_dag_5081933f5c.png)

对于不适合用 SQL operator 表达的负载，`ClickHouseHook` 能把你带到下层客户端：

```python
from airflow.providers.clickhousedb.hooks.clickhouse import ClickHouseHook

hook = ClickHouseHook(clickhouse_conn_id="clickhouse_default")
hook.bulk_insert_rows(
    table="events",
    rows=[("user1", "click"), ("user2", "view")],
    column_names=["user_id", "action"],
    batch_size=1000,
)
```

> 💡 **译注**：为什么官方 provider 强调「用 `SQLExecuteQueryOperator` 而不是自己造 operator」？Airflow 的 provider 生态把「连接解析、模板化、hook 生命周期、错误重试」这些横切逻辑放在 `common-sql` 里统一实现，各家数据库只提供 hook。这样 ClickHouse 的 DDL/DML 执行就走与 Postgres、Snowflake 相同的代码路径，升级 Airflow 时不会因为自研 operator 依赖了内部 API 而断掉——这也是社区插件长期维护吃力的根本原因。

完整说明（包括 session 设置、按任务覆盖数据库、连接选项）在我们的[文档](https://clickhouse.com/docs/integrations/airflow)里。如果你想看现场演示，Bentsi Leviav 在我们 5 月的用户大会 [Open House 2026](https://clickhouse.com/blog/open-house-2026-day-2#apache-airflow-native-provider) 的生态演讲中[演示过这个 provider](https://youtu.be/f4jNltAxgIA?t=894)。

## Astronomer 上手指南 {#getting_started_with_astronomer}

[Astronomer](https://www.astronomer.io/) 是我们许多客户在生产中运行的托管 Airflow 平台，而 [Astro CLI](https://www.astronomer.io/docs/astro/cli/overview) 是让本地 Airflow 环境跑起来最快的方式。provider 开箱即用。

首先安装 CLI 并生成项目骨架：

```bash
brew install astro
astro dev init
```

把 provider 加到新项目里的 `requirements.txt`：

```shell
apache-airflow-providers-clickhousedb
```

然后本地启动 Airflow：

```bash
astro dev start
```

这会在你机器上的容器里拉起 Airflow 各个组件。起来之后，打开 `localhost:8080` 的 Airflow UI，进入 **Admin > Connections**，创建一个 **ClickHouse** 类型的连接，指向你的 ClickHouse Cloud 服务或自建集群（记得 TLS 要 `secure: true` 和端口 `8443`）。

把上一节的 DAG 丢进 `dags/` 目录，它就会出现在 UI 里，随时可触发。

如果你跑在 Astro 上，连接还有更省事的路径。Astro UI 里的 [Environment Manager](https://www.astronomer.io/docs/astro/create-and-link-connections) 让你只创建一次 ClickHouse 连接，把凭据存进 Astro 托管的 secrets 后端，再在工作区的每个 deployment 之间共享，需要时可按 deployment 覆盖。Astro CLI 还能[把这些连接拉到本地环境](https://www.astronomer.io/docs/astro/cli/local-connections)，于是你只配置一次 ClickHouse，本地和托管处处可用。

![](https://clickhouse.com/uploads/airflow_sep2026_astronomer_e98964a5d8.png)

准备上生产时，`astro deploy` 会把同一个项目连同 provider 一起发到你的 Astro deployment。ClickHouse 这部分配置在本地和生产之间没有任何变化。

## 下一步 {#whats_next}

provider 今天已经可用，早期采用者已经在生产里大规模使用。我们会根据社区的诉求来排新能力的优先级，所以如果你需要什么，[开个 issue 或 PR](https://github.com/apache/airflow) 告诉我们。

如果你今天正用 Airflow 编排 ClickHouse，我们很想听听进展如何。来 [ClickHouse Community Slack](https://clickhouse.com/slack) 打个招呼；如果你是 ClickHouse 新手，可以在几分钟内[开始使用 ClickHouse Cloud](https://console.clickhouse.cloud/signUp)，并获赠 300 美元额度。我们很期待看到你用它做出什么。

---

## 今天就开始

想看看 ClickHouse 在你自己的数据上表现如何？几分钟即可开始使用 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2220-get-started-today-sign-up&utm_blogctaid=2220)

---

## 总结

- **优先换的理由是「继承」而非「新功能」**：provider 建在自家维护的 `clickhouse-connect` 和 Airflow 的 `common-sql` 之上，客户端或框架一侧的改进会自动落到你手里，而社区插件需要靠维护者追赶。
- **迁移成本确实低**：装上包、把连接指向 HTTP(S) 端口、把原有 operator 换成 `SQLExecuteQueryOperator`；官方提供了专门的迁移指南，社区插件的约定大体可沿用。
- **两处最常踩的坑**：TLS 一定要 `secure: true` + `8443`（用默认 8123 会握手失败）；批量写入要走 `ClickHouseHook.bulk_insert_rows` 的列式路径，而不是拼一条巨大的 `INSERT ... VALUES`。
- **自建与托管无差别**：同一份 DAG、同一个 provider，在开源 Airflow 和 Astro 上行为一致；Astro 上额外的好处是连接可以集中管理并下发到本地。
- **规模已被验证**：从 ClickHouse 内部每天 60 亿行、76 个 DAG，到 Chartmetric 每 5 分钟 1500 万行，Airflow 作为调度器并不构成 ClickHouse 写入路径的瓶颈——瓶颈通常在数据源侧。
