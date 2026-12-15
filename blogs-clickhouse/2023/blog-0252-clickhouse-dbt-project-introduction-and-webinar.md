# ClickHouse 与 dbt：来自社区的礼物

> 原文标题：ClickHouse and dbt - A Gift from the Community
> 原文链接：https://clickhouse.com/blog/clickhouse-dbt-project-introduction-and-webinar
> 发布日期：2023-02-01
> 原文作者：ClickHouse

---

## 核心要点

- `dbt-clickhouse` 插件最初由社区成员 Dmitriy Sokolov 在 **2021 年初**为满足自身需求而写并开源，一年多后转入 ClickHouse 官方维护，成为厂商支持的插件。
- dbt 只做 ELT 里的 **T**：用户写 `SELECT` 定义模型，dbt 负责按 DAG 依赖顺序把模型物化成表或视图，连接用的样板 SQL 自动生成。
- 四种物化方式中，**增量物化（incremental）** 在 ClickHouse 上最难实现，历史方案要靠 `ALTER TABLE ... DELETE` 这类 mutation，会重写受影响的全部 data part。
- ClickHouse **22.8** 引入 lightweight delete（实验特性），只给被删行打 tombstone、查询时排除、后续 merge 时清掉，不必重写 part，因此 `dbt-clickhouse` 能加出 `delete+insert` 策略。
- `delete+insert` 有三条硬约束：需开启 `allow_experimental_lightweight_delete`；功能仍是实验性，只应用于易于重建的数据集；直接操作目标表，中途失败会让增量模型处于无效状态。

## 导读

dbt 已经成了分析工程的事实标准，但它在 ClickHouse 上的表现取决于适配器怎么写。这篇文章把「为什么 dbt 适合 ClickHouse」和「ClickHouse 的更新语义如何限制 dbt」这两件事一起讲了：前半段是 dbt 的基本概念与四类物化方式，后半段是增量模型这个真正的难点——从早期「复制整表 + 原子换表」的笨办法，到借助 lightweight delete 的 `delete+insert`。如果你正打算用 dbt 管 ClickHouse 里的宽表与汇总表，后半段关于三种策略的取舍（含它们各自的失败模式）是最值得读的部分。

![dbt_clickhouse.png](https://clickhouse.com/uploads/DBT_Post_0e9aeb08ea.png)

## 引言

作为一家信奉开源精神的公司，重要的不仅是接受社区的请求，也要接受社区贡献的功能与新的集成。

上周我们围绕这样一个项目[办了一场网络研讨会](https://www.youtube.com/watch?v=16VBGdNuHv8)——[`dbt-clickhouse`](https://github.com/ClickHouse/dbt-clickhouse) 插件。

这个插件最初由一位社区贡献者为解决自己的需求而创建，并以开源精神发布；随着用户开始在 ClickHouse 上使用 dbt 的能力，它的采用率不断上升。

在这篇博客里，我们探讨 dbt 是什么、它与 ClickHouse 结合后可能带来什么价值，以及一个小故事：如何借助 ClickHouse 最近发布的新能力，逐步支持更高级的特性。

## 什么是 dbt？

**dbt**（data build tool）让分析工程师只写 select 语句，就能完成数据仓库里的数据转换。dbt 负责把这些 select 语句物化成数据库里的对象——表或视图，也就是承担了[抽取、加载与转换（ELT）](https://en.wikipedia.org/wiki/Extract,_load,_transform)中的 T 这一步。用户可以创建一个由 SELECT 语句定义的模型。

在 dbt 内部，这些模型可以互相引用、分层，从而构建更高层的概念。连接模型所需的样板 SQL 会自动生成。更进一步，dbt 会识别模型之间的依赖关系，并用有向无环图（DAG）保证它们按正确顺序创建。

概括地说，用户可以**用 SQL** 定义一个代表某概念的模型，例如「演员出场情况的汇总」。这些模型随后可被物化\*为视图或表，再组合起来产生更复杂的模型。

在最近的网络研讨会上，我们展示了下面这套 IMDB 电影数据的数据模式。基于它，我们用 dbt 创建两个模型：一个汇总导演，另一个提供每位演员的概览，例如出场电影数量、平均评分、合作次数最多的导演等。在这个例子里，演员模型依赖导演模型。dbt 允许用 SQL 语句定义这些模型，并用 Jinja 模板语言来连接与引用它们。注意有些数据源甚至不在 ClickHouse 里：`movie_genres` 表在 S3，`movie_director` 表在 Postgres。最终模型以视图或表的形式在 ClickHouse 里呈现，名为 `actor_summary`。

![model.png](https://clickhouse.com/uploads/model_76d75387fd.png)

## ClickHouse 是如何支持的？

dbt 提供了[适配器插件 API](https://docs.getdbt.com/guides/dbt-ecosystem/adapter-development/1-what-are-adapters)，让用户可以连接到[核心支持列表](https://docs.getdbt.com/docs/supported-data-platforms)之外的数据平台。**2021 年初**，ClickHouse 社区成员 [Dmitriy Sokolov](https://github.com/silentsokolov) 为满足自己的需求[创建了一个插件](https://github.com/clickHouse/dbt-clickhouse)来支持 ClickHouse，并慷慨地开源了自己的工作。随着采用率上升，[一年多之后](https://sql.clickhouse.com?query_id=1IXC5PU4QCXSH5DHGQRU6F)，这个项目被移交给 ClickHouse，正式成为厂商支持的插件。我们持续投入这个插件，以支持 dbt 的最新特性，并运用 ClickHouse 的最佳实践把这些能力暴露出来。

我们针对 ClickHouse Cloud 对这个插件做了严格测试，并确保[当前的 dbt 插件测试套件](https://docs.getdbt.com/guides/dbt-ecosystem/adapter-development/4-testing-a-new-adapter)能全部通过。

## 它对 ClickHouse 用户有什么用处？

我们看到用户主要用 dbt + ClickHouse 做这几类事：

* 数据分析师响应他人对数据视图的请求，例如为业务方出 BI 视图，或为数据科学家提供其最新模型所需的特定视图。管理这些视图与模型、并确保它们被追踪、最小化、测试、文档化和版本化，非常关键。
* 用户的数据分散在 Postgres、MySQL、S3 等不同系统里，希望把这些数据建模成 ClickHouse 中的一组表或视图。借助 ClickHouse 的表函数与引擎，用户编写 dbt 模型来管理这个数据迁移过程，同时也享受到 dbt 把集成任务表达为代码的好处——这些代码同样可以版本化、文档化和测试。
* 用户经常需要[把数据从其他 OLTP 数据库](https://clickhouse.com/blog/migrating-data-between-clickhouse-postgres)（如 Postgres）迁移到 ClickHouse，以支撑实时分析负载。简单的场景可以用原生 [ClickHouse 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/)实现。但当 ClickHouse 侧的宽表由许多需要更新的源表构成时，通常就需要[变更数据捕获（CDC）](https://www.striim.com/blog/change-data-capture-cdc-what-it-is-and-how-it-works/)流程。dbt 可以协助[管理与建模](https://davidsj.substack.com/p/data-activated)该流程所需的查询。
* 用户也可能需要追踪 ClickHouse 中行的变化——一种变更捕获形式——以回答关于数据库先前状态的问题。dbt 提供的[增量模型与快照](https://docs.getdbt.com/blog/change-data-capture)等特性可以协助满足这些需求。

## 模型类型

把模型 SQL 查询的结果持久化的过程称为「物化模型」。模型可以按多种方式物化，`clickhouse-dbt` 插件确保用最合适的 ClickHouse 能力与最佳实践来完成：

* **[视图物化](https://docs.getdbt.com/docs/build/materializations#view)**——最简单、也是默认的方式。模型直接用 [CREATE VIEW AS](https://clickhouse.com/docs/en/sql-reference/statements/create/view/#normal-view) 语法在 ClickHouse 中创建。模型变更后，再次运行 dbt 会重建该视图。
* **[表物化](https://docs.getdbt.com/docs/build/materializations#table)**——模型 SQL 查询的结果通过 [`INSERT INTO table SELECT <model_query>`](https://clickhouse.com/docs/en/sql-reference/statements/insert-into/#inserting-the-results-of-select) 语句流式写入一张具有相应 schema 的新表。用户为把模型表示为表付出存储成本，换取更好的性能。
* **[增量物化](https://docs.getdbt.com/docs/build/incremental-models)**——提供一种把模型物化为表、同时维护更新的方式。后续运行模型时，用唯一键字段与条件（例如基于时间戳）识别源数据中的变更，并确保这些变更反映到 ClickHouse 的目标表里。对于 ClickHouse 常见的**事件型数据**，这一点极为强大。
* **[临时（ephemeral）物化](https://docs.getdbt.com/docs/build/materializations#ephemeral)**——把模型表示为一个 CTE，随后可被其他模型引用。

不同类型的模型可以组合出更复杂的模型，从而让各组件的[组成部分可被测试](https://docs.getdbt.com/docs/build/tests)和[文档化](https://docs.getdbt.com/docs/collaborate/documentation)。网络研讨会上使用的演员模型，其简单的表物化如下所示：

```jinja
{{ config(order_by='director_id', engine='MergeTree()', materialized='table') }}


WITH directors AS (
   SELECT directors.id as director_id, movie_id, first_name, last_name FROM {{ source('imdb', 'movie_directors') }} OUTER JOIN {{ source('imdb', 'directors') }} ON {{ source('imdb', 'movie_directors') }}.director_id = {{ source('imdb', 'directors') }}.id
)

select *
from directors
```

更多细节请参阅[研讨会录像](https://www.youtube.com/watch?v=16VBGdNuHv8)或我们的[文档](https://clickhouse.com/docs/en/integrations/dbt/dbt-intro)，其中有类似的示例。

## 近期进展

增量物化是在 ClickHouse 上实现起来最复杂的模型类型。历史上，ClickHouse 对更新与删除的支持有限，形式是异步的 [mutation](https://clickhouse.com/docs/en/operations/system-tables/mutations/)。这些操作需要[谨慎使用](https://clickhouse.com/docs/en/cloud/bestpractices/avoid-mutations/)，因为它们会重写受影响的全部 data part，因此可能极其消耗 IO。

![model-update.png](https://clickhouse.com/uploads/model_update_663c7ca903.png)

假设我们有一张原始表 `X`，代表一个物化的模型。为实现 dbt 要求的增量语义，`dbt-clickhouse` 默认会先创建一张临时表 `T`，装入由用户指定条件（例如 `select max(updated_at) from {{this}}`）识别出的新记录。然后创建一张与原表同 schema 的新表 `N`。数据通过一条带「排除 `T` 中记录」检查的 `INSERT INTO SELECT`，从原表流入表 `N`。最后，我们再把 `T` 的记录流入 `N`，并对 `X` 与 `N` 做一次原子换表，把新的物化结果暴露出来。下图展示了这一过程：

![incremental-old-generic.png](https://clickhouse.com/uploads/incremental_old_generic_b5b954c847.png)

这个方案能用，但每次 dbt 运行都要完整复制一份数据来捕获变更。理想情况下我们应该避免这种开销，只写入新记录。上述过程之所以复杂，是因为它要同时支持源数据里的重复与更新。如果用户愿意自己在 ClickHouse 里处理重复，或者确信自己的源数据不可变、只追加，就可以[把增量模型配置为 `append-only` 策略](https://github.com/ClickHouse/dbt-clickhouse#the-append-strategy)。此时变更只是在源数据里被识别出来，然后直接流式写入既有表，如下图所示：

在改善一部分场景的同时，对于可能产生重复的场景，我们依然对当前方案不满意。幸运的是，ClickHouse 在 22.8 中把 [lightweight delete](https://clickhouse.com/docs/en/sql-reference/statements/delete/) 作为**实验特性**加了进来。lightweight delete 比 `ALTER TABLE ... DELETE` 快得多，因为它不需要重写 ClickHouse 的 data part。它只是给被删除的行加上「墓碑」（tombstone），让这些记录在查询时被自动排除；这些已删除的记录会在此后的正常 merge 过程中被合并掉。既然有了不消耗大量 IO、也不会威胁集群稳定性的删除手段，我们就可以给增量物化加一种新策略，名为 `delete+insert`。

{{< figure src="/images/posts/clickhouse/blog-0252-clickhouse-dbt-project-introduction-and-webinar/01-delete-insert.svg" caption="delete+insert 策略：先按唯一键筛出变更行写入临时表 T，对目标表 X 发 DELETE（只打墓碑、不重写 part），再把 T 追加进 X。" >}}

概括来说，这个方案是：

1. 创建临时表 `T`，把发生变更的行流式写入。对当前表 `X` 发起一次 `DELETE`，依据 `T` 中的值按 id 删除行。
2. 用 `INSERT INTO X SELECT * FROM T` 把 `T` 中的行插入当前表 `X`。

下图展示了这一过程：

![incremental-new-generic.png](https://clickhouse.com/uploads/incremental_new_generic_8dd05c2454.png)

我们的测试表明，这个方案的表现显著优于「旧版」策略。但使用它有几个重要前提：

* 必须在你的 ClickHouse 服务器上开启 `allow_experimental_lightweight_delete`，或把它写进 ClickHouse profile 的 custom_settings。
* 正如设置名所示，lightweight delete 功能仍是实验性的，尚不能算作生产可用，因此只应作用于那些容易重建的数据集。
* 该策略直接操作受影响的表/关系（不创建任何中间表或临时表），所以如果操作过程中出问题，增量模型的数据很可能处于无效状态。

前两个问题预计很快会随着 lightweight delete GA 而解决，后一个则还需要进一步的开发工作。你可能会问：那事务呢？嗯，这是个好主意……

## 结论

本文介绍了 dbt 与 ClickHouse 插件。我们讲了 dbt 对 ClickHouse 用户的价值，讨论了一些关键特性，然后展示了基于 ClickHouse 新能力的近期进展。更多细节，推荐看[最近的网络研讨会](https://www.youtube.com/watch?v=16VBGdNuHv8)以及[我们文档](https://clickhouse.com/docs/en/integrations/dbt/dbt-intro)里的示例。祝你建模愉快。

> 💡 **译注**：为什么「旧版」增量策略要先建 `N` 再原子换表，而新策略敢直接改 `X`？因为 ClickHouse 的 `RENAME`/`EXCHANGE` 是原子的，而 `DELETE` 与 `INSERT` 是两条独立语句。旧策略把两步都放进一张影子表里完成，最后用一次原子交换对外生效，所以中途失败用户看不到破损状态；新策略省掉了整表复制，代价就是失去了这层保护——这正是原文第三条 caveat 的由来。

---

## 总结

- **dbt 只负责 T**：抽取与加载交给 ClickHouse 的表函数，转换逻辑写在 dbt 模型里，好处是转换逻辑变成可版本化、可测试、有文档的 SQL 代码。
- **四种物化方式按场景选**：视图（默认，最省）、表（换来查询性能）、增量（事件型数据的正解）、ephemeral（只作为 CTE 复用）。
- **增量模型的三种策略对应三种代价**：默认策略复制整表换原子性，`append-only` 最省但要求源数据不可变，`delete+insert` 省掉复制但要接受非原子的失败窗口。
- **`delete+insert` 在生产上要谨慎**：22.8 时期 lightweight delete 仍是实验特性，需要显式开启 `allow_experimental_lightweight_delete`，且只应用于容易重建的数据集。
- 注意插件与文档的演进：文中链接指向旧的 `integrations/dbt/dbt-intro` 路径，且 `dbt-clickhouse` 后来已加入 dbt 官方适配器列表，遇到链接失效时按插件仓库为准。
