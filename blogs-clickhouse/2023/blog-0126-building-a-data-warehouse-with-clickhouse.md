# 我们如何用 ClickHouse 构建内部数据仓库

> 原文标题：How we built the Internal Data Warehouse at ClickHouse
> 原文链接：https://clickhouse.com/blog/building-a-data-warehouse-with-clickhouse
> 发布日期：2023-07-17

---

## 核心要点

- 场景规模：约 **10** 个数据源、数百 TB 数据、约 **100** 名 BI 与即席用户，全部跑在 ClickHouse Cloud 上；仓库不收集、不存储、不处理任何客户数据，查询分析只留函数列表、运行时长、内存等元信息，从不保留查询文本。
- 栈只有四件：ClickHouse Cloud 作主库、Airflow 作调度、S3 作 RAW 层的中间存储、Superset 作 BI 与即席查询工具；变换全部用 SQL 在库内完成，不在库外做 ETL。
- 幂等靠 `ReplicatedReplacingMergeTree`：同 key 的记录只留最后一条，因此同一个小时的数据可以重复插入任意多次，下游变换再配合 `FINAL` 保证 `sum()` 不重复计算。
- 一致性靠 `insert_quorum=3`（三节点集群），不使用 `auto`——`auto` 在单节点宕机时会退化成两副本仍接受写入，重启节点回来后会有一段时间缺数据；宁可拿到 `TOO_FEW_LIVE_REPLICAS` 让 Airflow 重试。
- 最初「只要 RAW + MART 两层」的假设被证伪：需要回填、且依赖 5 个以上数据源的复杂指标催生了第三层 DDS（Detail Data Store），存放 account/organization/service 这类内部业务实体，用来切断 mart 之间的（甚至递归的）依赖。
- 一年后的实际水位：**70+** 月活用户、上千张图表、每天约 **40,000** 次查询；约 **150** 张表里存着约 **115 TB** 未压缩数据，压缩后实际落盘仅约 **13 TB**；基础设施（8 台 EC2 + S3）月成本约 **1,500 美元**。

## 导读

这是一篇少见的「自己用自己产品」的架构复盘：ClickHouse 的内部数据仓库要回答的是客户怎么用服务、成本花在哪、定价是否合理，而它的实现方式几乎是把 ClickHouse 的全部关键特性各点了一遍——ReplacingMergeTree 做幂等、`insert_quorum` 做一致性、S3 表函数做批量导入、SQL 做变换、行级权限配合 Google 组做数据分级。文章后半段还坦白了三件没做好的事：两层模型不够、调度器缺 DBT、命名规范欠债。想在生产里搭一套 ClickHouse 数仓的人，可以直接把这里的取舍当清单来读。

---

在 ClickHouse，我们把自己的使命理解为：为客户和用户提供一个极快的云分析数据库，既能用于内部报表，也能用于面向客户的分析。[ClickHouse Cloud](https://clickhouse.cloud/signUp) 让客户可以存储和处理几乎无限量的数据，从而做出数据驱动的决策。基于事实而不是假设做决策，对今天大多数成功的企业来说至关重要。

当然，我们团队内部也遵循同样的方式。开发和运营我们的云数据库产品会产生海量数据，这些数据可以用于容量规划、定价、更好地理解客户需求以及财务报告。几十个数据源、数百 TB 数据、大约一百名 BI 与即席查询用户……你猜怎么着——我们用的是 ClickHouse Cloud 来处理这些 :)

在这篇文章里，我会分享我们的内部数据仓库（DWH）是怎么构建的、用了什么技术栈，以及接下来几个月它准备怎么演进。

## 需求与数据源

我们在 2022 年 5 月以 Private Preview 形式[发布](https://clickhouse.com/blog/building-clickhouse-cloud-from-scratch-in-a-year)了 ClickHouse Cloud，同时我们意识到：我们想更好地理解客户——他们怎么用我们的服务、遇到什么困难、我们怎么帮他们，以及怎么让定价对他们既负担得起又合理。为此，我们需要从多个内部数据源收集并处理数据：Data Plane 负责运行客户的数据库 pod，Control Plane 负责面向客户的 UI 和数据库操作，AWS Billing 则给出运行客户工作负载的确切成本。

有一小段时间，我们的产品副总裁 Tanya Bragin 每天用 Excel 加各种 lookup 手工分析客户工作负载。作为一名前 DWH 架构师，看到她得这样苦苦挣扎，我实在觉得难堪——内部 DWH 的第一个概念就是这样诞生的。

在设计系统时，我们有若干关键任务要支撑内部干系人，下面列出一部分。

|        内部团队        |                                            任务                                            |
|:---------------------:|:------------------------------------------------------------------------------------------:|
| 产品团队               | 跟踪转化率与留存率、功能使用情况、服务规模与用量，找出最常见的问题；做深度即席分析 |
| 运营团队               | 跟踪大致收入，并以只读方式向公司大部分人提供部分 Salesforce 数据的访问权限 |
| 销售团队               | 查看特定客户的配置与用量：有多少服务、多少数据、常见问题等 |
| 工程团队               | 调优 autoscaler，跟踪查询错误率与数据库功能使用情况 |
| 支持团队               | 查看特定客户的配置：服务、用量、数据量等 |
| 市场团队               | 跟踪漏斗顶部转化率、客户获取成本以及其他市场指标 |
| 成本节约团队           | 分析我们的 CSP 成本，主动优化 CSP 承诺用量 |
| CI-CD 团队             | 跟踪 CI-CD 成本 |

**注意：在我们的内部数据仓库中，我们不收集、存储或处理客户数据的任何部分（其中大部分是加密的），例如表数据、查询文本、网络数据等。举例来说，做查询分析时我们只收集所用函数的列表、查询运行时长、占用内存以及其他一些元信息。我们从不收集查询数据或查询文本。**

为实现这些目标，我们规划了从几十个来源摄取数据的方案，其中包括下面这些。

| 数据源 | 类型与规模 | 数据 |
|---|---|---|
| Control Plane | **DocumentDB** 约 5 个 collection，每小时约 500 Mb | 数据库服务的元信息：类型、大小、CSP 区域、状态、财务计划、扩缩容设置等 |
| Data Plane | **ClickHouse Cloud** 约 5 张表，每小时约 15 Gb | 数据库系统信息：指标统计、查询统计、表统计、pod 分配等 |
| [AWS CUR](https://docs.aws.amazon.com/cur/latest/userguide/what-is-cur.html) | **S3 桶** 1 张表，每小时约 1 Gb | 我们运行服务所用 AWS 基础设施的成本与用量 |
| [GCP Billing](https://cloud.google.com/billing/docs/how-to/export-data-bigquery) | **BigQuery** 1 张表，每小时约 500 Mb | 我们运行服务所用 GCP 基础设施的成本与用量 |
| [Salesforce](https://www.salesforce.com/)（CRM） | **定制** 约 30 张表，每小时约 1 Gb | 客户账户、用量计划、订阅、折扣、区域、线索与支持问题等信息 |
| [M3ter](https://www.m3ter.com/)（计量软件） | **定制 API** 2 个 API，每小时约 500 Mb | 精确的用量信息与账单 |
| Galaxy | **ClickHouse Cloud** 1 张表 | Galaxy 是我们为 Control Plane / UI 层搭建的基于事件的可观测性与监控系统 |
| [Segment](https://segment.com/) | **S3 桶** 1 张表 | 一些额外的市场数据 |
| [Marketo](https://business.adobe.com/africa/products/marketo/adobe-marketo.html) | **定制** | 已发送邮件的元信息 |
| [AWS 公开价格](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/price-changes.html) | **定制 API** 3 张表 | 每个 AWS SKU 在每个区域的价格 |
| [GCP 价格](https://cloud.google.com/billing/docs/how-to/pricing-table) | **CSV 文件** | 每个 GCP SKU 在每个区域的价格 |

基于主要目标，我们做了几个假设：

* 在当前阶段，数据有一小时的粒度就够了。也就是说，我们可以按小时收集并存储聚合结果。
* 目前不需要用 CDC（change data capture）方案，因为它会让 DWH 基础设施贵很多。传统的直接加载 / ETL 应该能满足需求。如果这些数据源会有更新，我们可以做一次完整重载。
* 既然我们有一个可扩展且快速的数据库，就不需要在库外做 ETL 变换。我们直接用 ClickHouse 通过 SQL 完成变换，效果很好。
* ClickHouse 人天生是开源的，所以我们希望整套栈只包含开源组件。我们也乐于贡献。
* 由于数据源类型差别很大，我们需要多种工具和方法来抽取数据；同时，我们需要一个标准化的中间存储。

不过，我们另一个初始假设被证明是错的。我们曾假设，因为数据结构不算复杂，DWH 里只保留两个逻辑层就够了——RAW 层和一个「data mart」层。这是个错误。现实中，我们需要第三个中间层来存放内部业务实体。下面会解释。

## 架构

最终我们得出了这样的架构：

![dwh_architecture_v2.png](https://clickhouse.com/uploads/dwh_architecture_v2_40c61f64f6.png)

1. 从高层看，我们的栈可以这样描述：
    * **[ClickHouse Cloud](https://clickhouse.cloud/signUp)** 作为主数据库
    * **[Airflow](https://airflow.apache.org/)** 作为调度器（一个开源调度工具）
    * **AWS S3** 作为 RAW 数据的中间存储
    * **[Superset](https://superset.apache.org/)** 作为内部 BI 与即席查询工具
2. 我们用不同的工具和方法把数据从数据源捕获到多个 S3 桶：
    * 对 Control Plane、Data Plane、Segment 和 AWS CUR，我们使用数据源自带的功能导出数据
    * 对 GCP billing，我们用 BigQuery 的[导出查询](https://cloud.google.com/bigquery/docs/reference/standard-sql/other-statements)把数据导出到 GCS，再从那里用 [ClickHouse 的 S3 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/s3)摄取
    * 对 Salesforce，我们使用 [AWS AppFlow](https://docs.aws.amazon.com/appflow/latest/userguide/salesforce.html)
    * 对 M3ter，我们自己写了一个应用。最初用 Kotlin，后来迁到了 Python
    * 对 Galaxy（它本身就是一个 ClickHouse Cloud 集群），我们用 [ClickHouse 的 S3 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/s3)把数据导出到 S3
    * 对 Marketo，我们使用 [Fivetran](https://fivetran.com/docs/applications/marketo)
    * 最后，由于 AWS 和 GCP 的价格极少变动，我们决定不自动化加载，而是写了几个脚本，需要时手工更新 CSP 价格
3. 对于大的事实表，我们按小时收集增量。对于字典类和那些不仅会有新行、还会被更新的表，我们用「替换」方式（也就是每小时下载整张表）。
4. 每小时的增量采集到 S3 桶之后，我们使用 [ClickHouse s3 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/s3)把数据导入 ClickHouse 数据库。S3 表函数可以跨副本扩展，在大数据量上表现很好。
5. 数据从 S3 桶插入库内的 RAW 层。这一层的表结构与源系统一致。
6. Airflow 跑一系列变换（包括 join）之后，数据从 raw 表插入 MART 表——这些表代表业务实体，满足内部干系人的需求。

    做变换时会用到很多临时表。事实上，大多数变换结果会先写入一张 staging 表，然后再插入目标表。这种做法虽然引入了一些复杂度，但也给了我们复用增量数据所需的灵活性：一份增量可以多次使用，既不必重算，也不必重扫目标表。staging 表在每次 Airflow [DAG](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dags.html)（有向无环图）运行时都有唯一的名字。
7. 最后，Superset 这个 BI 工具让内部用户可以查询 MART 表，也可以搭建图表和看板：

![superset_dwh.png](https://clickhouse.com/uploads/superset_dwh_22240649f0.png)

_一个 Superset 看板示例。注意：为演示目的，这里展示的是带假数字的样本数据。_

{{< figure src="/images/posts/clickhouse/blog-0126-building-a-data-warehouse-with-clickhouse/01-flow.svg" caption="内部 DWH 的摄取链路：多种抽取工具把每小时的增量倒进 S3 作为统一中间存储，ClickHouse 用 s3 表函数把数据灌进 RAW 层，再由 Airflow 驱动 SQL 变换生成 MART 表供 Superset 查询。" >}}

### 幂等

我们在 ClickHouse 里用的表大多采用 [ReplicatedReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree) 引擎。这个引擎让我们不必操心表里的重复数据——相同 key 的记录会被合并掉，只保留最后一条。这也意味着，某个小时的数据我们可以按需插入任意多次，最终只有每一行的最后一个版本存活。当表被用于后续变换时，我们还会用到 ClickHouse 的 [FINAL](https://clickhouse.com/docs/en/sql-reference/statements/select/from) 特性来保证一致性，比如让 `sum()` 不会把同一行算两次。

配合对「同一时间段重复运行」容忍的 Airflow job / DAG，我们的管道是完全幂等的，可以安全地重复执行而不会产生重复数据。关于内部 Airflow 设计的更多细节，下面会讲。

### 一致性

默认情况下，ClickHouse 提供的是最终一致性。也就是说，一条 insert 查询成功返回，并不保证新数据已经落在所有 ClickHouse 副本上。这对实时分析够用，但对 DWH 场景不可接受。想象一下：你往一张 staging 表插入数据，insert 成功返回，你的 ELT 流程开始执行下一条从 staging 表读取的查询……结果只读到了部分数据。

不过 ClickHouse 为那种「一致性比数据在第一个节点上立刻可见更重要」的场景提供了另一种模式。为了保证 insert 查询在所有副本都拿到数据之前不返回「成功」，我们所有的 insert 都带上 `insert_quorum=3`（我们的集群有三个节点）。我们不用「auto」设置，因为当某个节点宕机时（比如在做 ClickHouse 升级），剩下两个节点仍然可以接受写入。等重启的节点恢复可用，它可能还会有一段时间缺数据。所以对我们来说，在副本不足三个时插入就报错（`Number of alive replicas (2) is less than requested quorum (3/3).. (TOO_FEW_LIVE_REPLICAS`）反而更好。由于升级导致的重启相当快，Airflow 在报错后重试通常就成功了。

当然，这种做法并不能保证此前失败的 insert 留下的未提交 part 对查询不可见，但这不成问题，因为如上一节所述，我们支持幂等。另一种方案是所有 ELT 流程只跑在一个副本上，但那会限制性能。

### 内部基础设施设计

考虑到我们的规模，DWH 基础设施必须简单、易运维、易扩展。在 AWS EC2 上直接跑了一个内部 PoC 之后，我们把所有基础设施组件都迁到了 Docker。

![internal_infra_design_v2.png](https://clickhouse.com/uploads/internal_infra_design_v2_e508dc1279.png)

* 我们为 Airflow web server、Airflow worker 和 Superset 分别准备了独立机器。所有组件都打包在 Docker 容器里
* 在 Airflow 机器上，我们另外运行一个每 5 秒执行一次的容器，把存放 DAG 代码、ELT 查询和一些配置文件的仓库同步到机器上的某个目录
* 我们用到了 Superset 的看板和告警功能，所以 Superset 也有自己的 scheduler 和 worker 容器
* 所有 Airflow 和 Superset 组件通过一个跑在独立机器上的 Redis 实例同步。Redis 保存 Airflow 的 job 运行状态与 worker 代码、Superset 的查询结果缓存，以及一些其他服务信息
* 我们用 AWS RDS for PostgreSQL 作为 Airflow 和 Superset 的内部数据库
* 我们有两个独立运行的环境，各自拥有自己的 ClickHouse Cloud 实例、Airflow 和 Superset 安装，位于不同区域
* 虽然一个环境叫 Preprod、另一个叫 Prod，但我们让 Preprod 保持一致，以便 Prod 不可用时可以切过去

这样的设置让我们能安全、轻松地发版：

1. 开发者从 dev 或 production 分支拉出一个分支
2. 开发者做修改
3. 开发者向 Preprod 分支提一个 PR
4. PR 评审通过后，改动进入 Preprod 的 Airflow 实例，在那里接受测试
5. 改动准备好上生产后，再从 Preprod 向 Prod 分支提一个 PR

### Airflow 内部设计

最初，我们想创建一个有很多依赖关系的复杂 DAG 系统。不幸的是，现有的 DAG 依赖机制都配合不了我们想要的架构（这在 Airflow 里是个相当常见的问题）：

* Airflow 不允许 dataset 名称在执行之间变化。[新引入的 dataset](https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/datasets.html) 因此无法使用临时名称。如果 dataset 名是静态的，下游 DAG 就只会针对最后一个增量运行一次。
* Trigger 可以为我们所用，但用 trigger 会让整套设置复杂太多。有 10–20 个带 trigger 的 DAG，从运维角度看简直是依赖地狱。

于是我们最终得到这样的结构：

* 把数据从数据源加载到 S3 的独立 DAG（例如 M3ter -> S3）
* 一个巨大的主 DAG，在数据送达 S3 之后完成所有变换

![dwh_dag_v2.png](https://clickhouse.com/uploads/dwh_dag_v2_a3808e90b0.png)

这种做法的主要优点是：既能在主 DAG 的任务里清晰列出所有必需的依赖，又能构建与失败数据集无关的实体。

### 安全

由于内部 DWH 系统存储敏感数据（包括 PII 和财务信息），安全必须是架构的基础。为此我们实现了一些基本规则，以及一套运维 DWH 的框架。

#### 通用规则

* 不同数据必须按公司的角色模型对不同用户可访问，而且这件事应该自动完成
* 权限隔离应该在**数据库**层完成（而不是在 BI 侧！）
* 所有层级都应该有网络访问限制（从 BI 工具使用 Okta 到 IP 过滤）

#### 实现

我们用 Google 组来控制内部用户权限。这样可以复用公司已有的内部组，也让组的所有者（可能是完全不关心 SQL 的非技术同事）来控制不同数据的访问。组可以嵌套。例如：

* general_data@clickhouse.com
    * company@clickhouse.com
* financial_data@clickhouse.com
    * thor@clickhouse.com
    * ironman@clickhouse.com
    * thehulk@clickhouse.com
    * scrooge@clickhouse.com
* hr_data@clickhouse.com
    * captain_clickhouse@clickhouse.com
    * chip@clickhouse.com
    * superman@clickhouse.com

为了把 Google 组和精确权限对应起来，我们用一张系统表关联：

* Google 组名
* 数据库名
* 表名
* 列的数组
* 过滤条件（例如 `where organization='clickhouse'`）
* 访问类型（SELECT、INSERT）

我们还有一个脚本做这些事：

1. 递归地拿到组和用户的列表
2. 在数据库里创建（实际上是替换）这些用户，并分配唯一密码
3. 创建与 Google 组对应的 role
4. 把 role 分配给用户
5. 按权限表给 role 授权，并带 `WITH REPLACE OPTION` 子句——这会移除所有其他可能因某些原因被手工授予的权限

在 Superset 一侧，我们用 [DB_CONNECTION_MUTATOR](https://github.com/apache/superset/blob/b544993048583f77b2472bf4654b7abec7f8eaed/superset/config.py#L1042) 函数，在查询发往数据库时把数据库用户名替换成 Superset 用户名。我们还在 Superset 里启用了 Google OAuth。这意味着在 DB_CONNECTION_MUTATOR 里我们拥有让 Superset 以期望的用户名和密码连接所需的一切：

```python
def DB_CONNECTION_MUTATOR(uri, params, username, security_manager, source):
    # Only enable mutator on clickhouse cloud endpoints
    if not uri.host.lower().endswith("clickhouse.cloud"):
        return uri, params
    user = security_manager.find_user(username=username)

    generated_username = str(user.email).split('@')[0] + '--' + str(user.username)
    uri.username = generated_username
    # Password generation logic - hidden in this example
    uri.password = ...
    return uri, params
```

上面的做法意味着，Superset 为每个用户使用一个唯一的数据库用户名，并配一套由 Google 组控制的唯一权限集合。

### GDPR 合规

ClickHouse Cloud 的用户可以要求我们删除他们的全部个人数据，包括姓名、邮箱和其他信息。当然，这种情况下我们也会把信息从 DWH 里删掉。这里最妙的一点是：我们不需要在 ClickHouse 表里执行任何 update 或 delete。因为我们的引擎对每个 key 只保留最后一条记录，所以我们只要插入一行「用户数据已删除」的新版本即可。旧行消失需要几个小时，但 GDPR 标准根据场景给了 3 到 30 天。所以完整算法是：

1. 在某个源系统里找到一个特殊标记，表示这个 ID 应该被掩码/删除
2. 从表中选出这个 ID 的所有记录
3. 对需要的字段做掩码
4. 把数据插回表里
5. 执行 `optimize table … final` 命令，确保旧记录已从磁盘删除
6. 当新的小时增量到来时，与已删除 ID 列表做一次 join。这意味着如果出于某种原因用户的 PII 还没被完全清除，我们会自动把这份数据掩码

## 改进与未来计划

虽然总体上我们对这套 DWH 满意，但未来几个月有些东西准备改：

### 第三个逻辑层

「只保留两个逻辑层」这个想法不幸行不通。我们发现，要计算那些可以回填、且需要来自 5 个以上数据源的数据的复杂指标，就必须在不同的 mart 之间建立依赖。有时甚至会出现递归依赖。为解决这个问题，我们需要引入一个叫 Detail Data Store（DDS）的中间层。它将存储一些内部业务实体，比如 account、organization、service 等。这一层不对最终用户开放，但它能帮我们消除 mart 之间的依赖。

{{< figure src="/images/posts/clickhouse/blog-0126-building-a-data-warehouse-with-clickhouse/02-layers.svg" caption="三层逻辑模型：RAW 只做落地，MART 面向干系人，中间新增 DDS 存放 account/organization/service 这类内部业务实体以切断 mart 之间的依赖。" >}}

### DBT

Airflow 是个好调度器，但我们还需要一个工具来处理其他很多事：按需完整重载 data mart、QA、数据描述与文档等等。为此，我们计划把 Airflow 与 DBT 集成。由于所有数据基础设施都跑在 Docker 容器里，为我们的需求单独建一个 DBT 容器并由 Airflow DAG 触发，是很容易的。

### 命名规范

虽然一开始我们就知道在表、字段和图表的命名上必须遵循一些规则，但并没有投入太多资源。结果就是现在命名相当混乱，用户无法理解某张表或某个字段的用途。我们需要让它更清晰。

## 资源

ClickHouse 是一家相对年轻的公司，所以我们的 DWH 团队也相对小，只有 3 名成员：

* 数据工程师——构建并维护基础设施
* 产品分析师——帮用户获取洞察、搭建图表、理解数据
* 团队负责人——只在 DWH 任务上投入约 30% 的时间

基础设施方面，我们使用两个环境，各自有独立的 ClickHouse Cloud 服务。每个服务有 3 个节点（也就是副本，但所有副本都接受查询）。我们 ClickHouse 服务的内存使用约为 200 Gb。由于我们属于 ClickHouse Cloud 团队，这些服务不用付费，但我们研究过竞品的定价和性能，相信在我们的场景下，换成另一个云分析数据库会贵得多。

此外，我们的基础设施还包括 8 台 EC2 机器和一个存放原始数据的 S3 桶。总计这些服务每月花费约 1,500 美元。

## 总体成果

我们的 DWH 已经运行了一年多。我们有 **70+** 月活用户、数百个看板、数千张图表。用户合计每天跑约 **40,000** 次查询。下面这张图展示每天的查询数，并按用户拆分，已排除系统用户与 ELT 用户：

![dwh_usage.png](https://clickhouse.com/uploads/dwh_usage_68b88d8640.png)

_是的，我们的用户在周末也在干活_

我们在约 **150** 张表里存了约 **115 TB** 未压缩数据，但得益于 ClickHouse 高效的压缩，实际存储的数据只有约 **13 TB**。

![dwh_data_size.png](https://clickhouse.com/uploads/dwh_data_size_69b018b167.png)

_我们 DWH 中数据量的周环比增长。2 月的尖峰是一次内部实验，需要把所有数据复制一份。_

> 💡 **译注**：为什么「幂等 + `insert_quorum`」这两个看似无关的特性必须一起用？因为幂等只解决「重复写入不会导致重复计数」，它假设失败的批次事后会被重跑；而 `insert_quorum` 解决的是「重跑之前，这次写入到底算不算成功」。如果只有幂等、没有 quorum，一次部分成功的插入会让 ELT 在数据尚未落到全部副本时就开始读 staging 表，读到半份数据算出错误结果——而幂等的 ReplacingMergeTree 并不能纠正一个算错的下游聚合值。反过来，只有 quorum 没有幂等，Airflow 的重试就会产生重复行。所以文中才会说「这种做法不保证未提交 part 不可见，但这不成问题，因为支持幂等」——两者是互相兜底的关系，缺一个都不成立。

## 总结

- 选型逻辑很朴素：变换用 SQL 在库内完成、中间存储用 S3、调度用 Airflow、BI 用 Superset，四件套全部开源，避免在库外再拖一条 ETL 链。
- 幂等由表引擎承担：`ReplicatedReplacingMergeTree` 让「同一小时重跑任意次」安全，配合 `FINAL` 保证下游聚合不重复计数，这是整条管道可以随意重试的前提。
- 一致性要显式选择：`insert_quorum=3` 用「宁可报错」换取「插入成功即全副本可见」，`auto` 在节点重启窗口会静默降级，不适合 DWH。
- 分层是演进出来的：两层的假设在「需要回填 + 多源依赖」的复杂指标面前失效，DDS 中间层的作用是切断 mart 之间的递归依赖，而不是多存一份数据。
- 安全做在数据库层：用 Google 组映射到 role 与列/行级权限，Superset 侧用 `DB_CONNECTION_MUTATOR` 把用户身份透传下去，避免「BI 侧看起来隔离、底层其实一个超级账号」的常见坑。
- 成本与团队规模同样值得参考：3 人团队、8 台 EC2 + S3，每月约 1,500 美元支撑 70+ 用户与日均 4 万次查询；但命名规范和元数据治理是明显的欠债，需要在规模变大前补上。
