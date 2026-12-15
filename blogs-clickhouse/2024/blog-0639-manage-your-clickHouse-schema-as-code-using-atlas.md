# 用 Atlas 把 ClickHouse schema 当代码管理

> 原文标题：Manage your ClickHouse Schema-as-Code using Atlas
> 原文链接：https://clickhouse.com/blog/manage-your-clickHouse-schema-as-code-using-atlas
> 发布日期：2024-03-11

---

## 核心要点

- Atlas 是一个开源的 database schema-as-code 工具，已支持 ClickHouse；用户只需提供**期望状态的 DDL 文件**，Atlas 负责算出迁移计划。
- 工作方式是三步：读取目标库的 information schema → 与期望状态做 diff → 生成并展示 `ALTER` 计划，确认后执行。
- 与 Django 等 ORM 自带的迁移能力不同，Atlas 不绑定语言和框架，且能管理视图、物化视图、存储过程等 ORM 通常不管的对象。
- 演示仅用一条 `docker run` 起一个本地 ClickHouse 实例，`atlas schema apply` 首次建表、二次运行返回 `Schema is synced, no changes to be made`。
- 加一列只需在 `schema.sql` 里改一行，Atlas 自动推导出 `ALTER TABLE users ADD COLUMN email_address String`。
- 每次 apply 都带 `--dev-url`，Atlas 会用一个临时 dev 数据库验证迁移计划，避免在生产库上试错。

## 导读

过去十几年数据库 schema 管理的钟摆从「无 schema」摆回「强 schema」，但维护 schema 变更这件事本身并没有变简单——现代数据库给出的仍然只有命令式的 DDL。Atlas 把 Infrastructure-as-Code 的思路搬到 schema 上：你写「库里应该有什么」，工具算出「该怎么改」。这篇文章用一次完整的本地演示走通建表、验证、加列三个阶段，读完你能判断这套方式是否适合自己团队的 ClickHouse 环境。

---

> 今天我们欢迎来自 [ariga](https://ariga.io/) 的 Rotem Tamir，他维护着把数据库 schema 当代码管理的 open-core 工具 [atlas](https://atlasgo.io/)。Rotem 深入细节，并展示近期对 ClickHouse 支持的价值。

## 无 schema 技术的兴衰

2010 年代初，Python、Javascript 这类动态类型语言，以及 MongoDB、Elasticsearch 这类 NoSQL 数据库，标志着人们开始摆脱僵化的、事前的 schema 规划。所有这些技术，凭借更简洁的语法和更强的灵活性，承诺更快的开发周期和更容易的原型验证，因而成为追求快速进入市场的创业公司与新项目的首选。

然而，随着项目和组织的规模与复杂度增长，这些技术最初的优点开始暴露出显著的取舍。缺少 schema 约束导致数据不一致，使得随着应用演进，保证数据质量与完整性变得更难。没有严格的类型系统，加上无 schema 数据库的灵活本性，让调试和维护大型代码库变得越来越困难。

人们对 ClickHouse 这类关系型存储技术的兴趣日益增长，标志着业界在数据管理方法上的一次微妙转向。现代数据系统需要处理多样的数据集，其中有时确实需要非结构化的处理方式；但与此同时，人们越来越认可强类型、结构化数据处理方法所带来的效率与条理性。

## 管理 schema 依然很痛

NoSQL 运动的一大动力是：许多开发者想要不惜一切代价回避管理数据库 schema 的痛苦。schema 变更（也叫迁移）需要技术专长才能安全、高效地完成。现代数据库提供的只是一种有限的、**命令式**的改 schema 手段，也就是 DDL 语句。

如果我们不放弃 schema 及其好处，而是让管理 schema 变成一个无需额外努力的无缝过程，会怎样？管理数据库 schema 无疑需要技术专长，但它并不是一个无限复杂的问题。因此可以构建自动化工具，替非专家简化这件事。

## 数据库 Schema-as-Code

![atlas_declarative_vs_imperative.png](https://clickhouse.com/uploads/atlas_declarative_vs_imperative_ffff9cd809.png)

近年来，随着云资源管理通过 [Infrastructure-as-Code](https://developer.hashicorp.com/terraform/tutorials/aws-get-started/infrastructure-as-code) 这一方式取得巨大进步，一种管理数据库 schema 的新方式正在兴起。这种方式被称为 [「Database Schema-as-Code」](https://atlasgo.io/blog/2024/01/24/why-schema-as-code)，并由 [Atlas](https://atlasgo.io) 和 [Skeema](https://www.skeema.io/) 这样的项目所体现，目标是给工程师一个具备**声明式**数据库交互 API 的工具，从而极大简化 schema 管理。

声明式 API 的工作方式是：把系统的**期望状态**交给工具，让工具自己算出把**当前状态**与期望状态对齐所需的操作。放到数据库 schema 管理的语境下，用户把希望数据库拥有的 schema 交给工具，工具去检查当前数据库的 information schema，然后自动生成迁移计划。

当然，自动生成迁移计划并不是新概念。应用开发框架和 ORM（例如 Django）多年来就提供类似能力。在 ORM 层做迁移自动化的麻烦在于，它们只能在自己的特定语境里使用，无法通用地适用于每一种技术栈。此外，ORM 往往只覆盖数据库特性的一小部分，例如表、列、外键和索引，而无法管理视图、物化视图、存储过程等更高级的对象。

## 它是怎么工作的

我们来看看 Database Schema-as-Code 与声明式迁移在实践中如何运作。演示使用 [Atlas](https://atlasgo.io)，一个 open-core 的 database schema-as-code 工具（免责声明：我是它的创建者之一）。入门与安装说明见 [Atlas 文档](https://atlasgo.io/getting-started)。

作为演示的前置条件，先用 Docker 跑起一个本地空 ClickHouse 实例：

```bash
docker run --rm -d --name atlas-demo -e CLICKHOUSE_DB=demo -p 9000:9000 clickhouse/clickhouse-server:latest
```

与传统做法相反，在声明式迁移里我们总是从数据库的期望状态出发。创建一个名为 `schema.sql` 的文件，内容如下：

```sql
CREATE TABLE `users` (
   `id` UInt64,
   `name` String)
ENGINE = MergeTree
PRIMARY KEY (`id`)
ORDER BY `id`;
```

现在，我们可以用 `atlas schema apply` 命令把这个 schema 应用到目标数据库：

```bash
atlas schema apply \
-u "clickhouse://localhost:9000/demo" \
--to file://schema.sql \
--dev-url "docker://clickhouse/23.11/demo"
```

这条命令告诉 Atlas：我们要把 `schema.sql` 里定义的 schema 应用到 `localhost:9000/demo` 这个 ClickHouse 数据库（也就是我们刚用 Docker 本地拉起的那个）。

Atlas 连上目标库，查看它的 information schema，算出当前状态与期望状态的差异，然后提示我们批准迁移计划：

```bash
-- Planned Changes:
-- Create "users" table
CREATE TABLE `users` (
  `id` UInt64,
  `name` String
) ENGINE = MergeTree
 PRIMARY KEY (`id`) SETTINGS index_granularity = 8192;
? Are you sure?:
  ▸ Apply
    Lint and edit
    Abort
```

计划看着没问题，于是我们选「Apply」把变更应用到数据库。

成功执行 Atlas 为我们规划的迁移之后，我们可以重跑一次 `schema apply` 命令，确认数据库处于期望状态：

```bash
atlas schema apply \
-u "clickhouse://localhost:9000/demo" \
--to file://schema.sql \
--dev-url "docker://clickhouse/23.11/demo"
```

Atlas 再一次连上 ClickHouse 实例、检查它、计算差异，这次告诉我们：

```bash
Schema is synced, no changes to be made
```

接下来，我们对期望状态做一个小改动，以展示声明式迁移可以在一个已有 schema 的在线数据库上工作。给 `users` 表加一个新列 `email_address`。编辑 `schema.sql`，加入下面这一列：

```sql
CREATE TABLE `users` (
    `id` UInt64,
    `name` String,
+    `email_address` String
)
 ENGINE = MergeTree
 PRIMARY KEY (`id`)
ORDER BY `id`;
```

接着重跑 `schema apply` 命令，看看 Atlas 如何为我们规划迁移：

```bash
-- Planned Changes:
ALTER TABLE `users` ADD COLUMN `email_address` String;
? Are you sure?:
  ▸ Apply
    Lint and edit
    Abort
```

很好！Atlas 检测到了已存在的表，并规划出把缺失的列加到目标数据库的迁移。我们点 `Apply` 把数据库带到期望状态。

{{< figure src="/images/posts/clickhouse/blog-0639-manage-your-clickHouse-schema-as-code-using-atlas/01-flow.svg" caption="声明式迁移的执行路径：schema.sql 描述期望状态，Atlas 读取目标库元数据做 diff，生成可审阅的 DDL 计划，确认后才执行。" >}}

> 💡 **译注**：`--dev-url` 是这套流程里最容易被忽略、也最关键的参数。ClickHouse 的很多 DDL 无法只靠文本比对推导——比如物化列的表达式、代码列的编码、索引类型是否等价，都必须真正建一次表才能确认。Atlas 会在这个临时 dev 数据库里把「期望状态」完整建出来，再拿它和「当前状态」比，从而把「计划出错」的风险挡在 `Apply` 之前，而不是在你的生产库上试出来。

## 小结

2010 年代业界倾向无 schema 数据库，是因为开发者想回避 schema 管理的复杂性；但随着系统扩展，这种转向带来了数据一致性与维护上的挑战。吸取过去的教训，技术行业现在对关系型技术表现出重新燃起的兴趣。

不过，开发者在 schema 管理上面对的仍然是和过去同样的问题。像 [Atlas](https://atlasgo.io) 这样的 Database Schema-as-Code 工具作为解决方案出现，提供简化与流程化的 schema 操作，弥合「开发效率诉求」与「结构化数据完整性需求」之间的缺口。

本文只展示了 Atlas 能力的一角，绝非一份完整指南。面向 ClickHouse 用户的更完整的「Getting Started with Atlas」见 [Atlas 文档站](https://atlasgo.io/guides/clickhouse)。

---

## 总结

- **声明式迁移的核心是把「怎么改」交给工具**：你只维护一份 `schema.sql`，任何变更都先改文件、再由 Atlas 算出 diff 并生成 DDL。这让 schema 进入 Git、走 code review，而不是靠人在生产库上手工敲 `ALTER`。
- **它比 ORM 自带迁移更通用**：不绑定语言与框架，也不局限于表/列/外键/索引，视图、物化视图、存储过程这类 ORM 通常不管的对象同样在管理范围内。
- **`--dev-url` 不是可选项**：迁移计划需要在一个真实的临时实例上验证，尤其是表达式、编解码、索引这类无法纯文本比对的属性。省掉它等于把风险留给生产库。
- **`Apply` 前有审阅环节**：Atlas 会打印完整的 Planned Changes 并让你选 Apply / Lint and edit / Abort；把 `Lint and edit` 纳入流程，可以在执行前人工修正自动推导出的 DDL。
- **适用边界**：这篇文章是 2024 年 3 月的入门演示，只覆盖建表与加列。真实的 schema 演进还会碰到重命名（需要 hint，否则会被推导成「删旧建新」并丢数据）、大表 `ALTER` 的锁与耗时、以及 ClickHouse 特有的 `ON CLUSTER` 场景，这些都需要查对应版本的 Atlas 文档而不是照搬这个 demo。
