# Vitess 21 发布

> 原文标题：Announcing Vitess 21
> 原文链接：https://www.cncf.io/blog/2024/10/29/announcing-vitess-21/
> 发布日期：2024-10-29

---

## 核心要点

- Vitess 21 与 Vitess Kubernetes Operator **v2.14.0** 同步发布，主线是查询兼容性、集群管理与 VReplication 能力扩展。
- 两项实验性能力最值得关注：**原子分布式事务**（重新设计、配置大幅简化）与**递归 CTE**。
- 多指标 throttler 上线，可同时基于多个指标限流，且与 v20 双向兼容——但这份兼容会在 **v22 移除**。
- 备份恢复新增实验性的 **mysqlshell** 引擎（由 Slack 工程团队贡献），支持全量、增量备份与 PITR。
- `vexplain` 拆出两条新命令：**trace** 输出 JSON 执行轨迹，**keys** 分析列在过滤/分组/join 中的使用情况。
- Operator 侧加入 VTGate 的 HPA 水平扩缩容、按 keyspace 选镜像，并升级支持 **Kubernetes 1.31**。

## 导读

这是一篇版本发布公告，但它比大多数 release note 更有信息量：除了罗列特性，还交代了每项改动的**动机与向后兼容边界**。核心叙事有两条——一是把过去依赖全局 flag 的行为下沉到工作流级别（动态配置、多指标限流），二是补齐分布式事务与递归 CTE 这两块长期缺失的 SQL 能力。读的时候要特别注意标注「experimental」的部分：它们能用，但接口与语义仍可能变。文章的兼容性说明（尤其 throttler 在 v22 的断代）是升级决策的关键依据。

---

我们很高兴宣布 [Vitess 21](https://github.com/vitessio/vitess/releases/tag/v21.0.0) 发布，同时带来 Vitess Kubernetes Operator 的 [2.14.0 版本](https://github.com/planetscale/vitess-operator/releases/tag/v2.14.0)。

版本 21 聚焦于增强查询兼容性、改进集群管理、扩展 VReplication 能力，并为原子分布式事务与递归 CTE 提供实验性支持。关键特性包括参考表物化（reference table materialization）、多指标 throttler 支持，以及增强的 online DDL 功能。备份与恢复流程受益于新的 **mysqlshell** 引擎，而 **vexplain** 现在能提供详细的执行轨迹与 schema 分析。Vitess Kubernetes Operator 引入了 VTGate Pod 的水平自动扩缩容与 Kubernetes 1.31 支持，提升了整体可伸缩性与部署灵活性。

## Vitess 21 有哪些新东西

- **查询兼容性：** 实验性支持原子分布式事务与递归 CTE
- **VReplication**：参考表物化、动态工作流配置
- **集群管理与 VTOrc：** VTOrc 中新增更多指标以跟踪 errant GTID
- **Throttler**：多指标支持
- **Online DDL：** 多项改进
- **备份与恢复：** 实验性 mysqlshell 引擎
- **Vitess Operator：** VTGate 扩缩容、自定义镜像、Kubernetes 1.31 支持
- **VTAdmin**：VReplication 工作流的创建与管理、分布式事务管理
- **VExplain**：**vexplain trace** 用于深入洞察查询执行，**vexplain keys** 用于分析分片键使用情况并优化查询性能

## 深入看看

我们来细看本次发布中的几处关键亮点。

### 查询兼容性

#### 原子分布式事务

我们重新引入了原子分布式事务，采用经过重构、韧性更强的设计。该特性如今与 Vitess 的核心组件和工作流（例如 OnlineDDL 与 VReplication，包含 **MoveTables**、**Reshard** 等操作）有了更深的集成。我们也大幅简化了使用原子分布式事务所需的配置。该特性目前处于实验状态，我们鼓励你试用并反馈意见，帮助我们进一步改进。

#### 递归公共表表达式（CTE）

Vitess 21 引入了对递归 CTE 的实验性支持，可以表达更复杂的层级查询与图遍历。这一特性提升了查询灵活性，尤其适用于处理组织架构、树状数据这类父子关系。由于该功能仍属实验性质，我们鼓励你试用并提供反馈，帮助我们继续完善。

### 集群管理与 VTOrc

我们在 VTOrc 中新增了一个指标，展示所有 tablet 中 errant GTID 的数量，以便更好地观察与告警。这将帮助运维人员在整个集群范围内跟踪和管理 errant GTID。

> 💡 **译注**：errant GTID 指某个 replica 上存在、但本不该属于它的 GTID 事务——通常由误操作写入、故障切换残留下产生。它的危害在于这条 replica 一旦被提升为 primary，就会把「多出来的」事务扩散出去，造成数据不一致。所以 VTOrc 不是简单地把 errant GTID 删掉，而是先把它做成**可观测的指标**，让运维判断是 purge 还是重建该 tablet。

### VReplication

#### 参考表物化

Vitess 提供 **Reference Tables** 机制，用于把常用的查找表从非分片 keyspace 复制到分片 keyspace 的所有分片。这类表可能存放国家、州、邮编等列表，它们常与分片 keyspace 中的其他表做 join。使用参考表可以让 Vitess 在每个分片上并行执行 join，从而避免跨分片 join。此前我们建议为参考表创建 Materialize 工作流，但没有提供简便的方式。在 v21 中，我们为 **Materialize** 命令增加了显式支持，用于把一组参考表复制进分片 keyspace。

{{< figure src="/images/posts/cncf/993-announcing-vitess-21/01-reference-table.svg"
    caption="参考表物化的数据流向：查找表留在非分片 keyspace，由 Materialize 工作流复制到 sharded keyspace 的每个分片，之后 join 在各分片内并行完成。" >}}

#### 动态工作流配置

此前，VReplication 工作流的许多配置项由 VTTablet 的 flag 控制。这意味着任何改动都需要重启所有 VTTablet。现在我们允许在创建工作流时覆盖这些配置，或在工作流运行过程中动态更新。

### Throttler：多指标支持

tablet throttler 经过重新设计，具备[新的多指标支持](https://vitess.io/docs/21.0/reference/features/tablet-throttler/)。现在 throttler 不再只处理复制延迟或自定义查询，而是可以同时处理多个指标，并为不同客户端或不同工作流检查不同的指标。这让用户对 throttler 有更好的控制力，可以基于自己的具体生产要求精细调整其行为。

v21 引入了若干新指标，并计划在后续版本中扩展可用指标列表。

v21 的多指标 throttler 与 v20 的 throttler 向后兼容。可以让一个 v20 的 primary tablet 从 v21 的 replica tablet 收集 throttler 数据，反过来也成立。这项向后兼容将在 v22 中移除，届时所有 tablet throttler 都将以多指标方式通信。

{{< figure src="/images/posts/cncf/993-announcing-vitess-21/02-throttler-multi-metric.svg"
    caption="多指标 throttler 的判定流程：多个指标各自求值，取最严格的结果作为最终决定；v20 与 v21 tablet 之间仍可互换通信，v22 起只保留多指标协议。" >}}

其他重要的 throttler 变更：

- 伴随着上述改动，`UpdateThrottlerConfig` 命令的子 flag `--check-as-check-self` 与 `--check-as-check-shard` 已废弃，并计划在未来版本中移除。
  同样，`SHOW VITESS_THROTTLER STATUS` 与 `SHOW VITESS_THROTTLED_APPS` 查询，以及所有 `/throttler/` API 访问点（`/throttler/check` 除外）都已废弃，并计划在 v22 移除。
- 启用后，即使 heartbeat 配置在其他地方未设置，throttler 也会确保自己租用 heartbeat 更新。换句话说，当 throttler 需要 heartbeat 信息时，它会覆盖原有配置。
- throttler 的检查响应现在包含一段人类可读的摘要，详细说明请求为何被拒绝（如果被拒绝）。

### Online DDL

若干 bug 修复与改进，包括：

- 新增对 `ALTER VITESS_MIGRATION CLEANUP ALL` 命令的支持。
- 对 `INSTANT` DDL 场景做了更多分析，进一步超出文档中记载的限制范围。
- 在列发生字符集变更的 schema 变更中，Online DDL 现在以程序化方式转换文本，而不再使用 `CONVERT(… USING utf8mb4)` 子句，从而在此类列属于主键或迭代键时提升性能。
- 内部更多 schema 与 diff 分析被委托给 `schemadiff` 库，这意味着更强的程序化能力与更好的可测试性。
- 修复了自引用外键表的问题（仅在使用 PlanetScale MySQL 构建时相关）。

### 备份与恢复

引入实验性的 [**mysqlshell** 引擎](https://vitess.io/docs/21.0/user-guides/operating-vitess/backup-and-restore/creating-a-backup/#using-mysqlshell-experimental)。使用该引擎可以执行逻辑备份与恢复。mysqlshell 引擎可用于创建全量备份、增量备份以及时间点恢复（PITR）。它也可以与 Vitess Kubernetes Operator 配合使用。

mysqlshell 引擎的工作由 Slack 工程团队贡献。

### VExplain 增强

#### VExplain Trace

新的 **vexplain trace** 命令通过捕获详细的执行轨迹，提供对查询执行路径的深入洞察。这帮助开发者与 DBA 分析性能瓶颈、审视查询计划，并看清 Vitess 如何在分布式节点之间处理查询。trace 的输出以 JSON 对象形式交付，便于与外部分析工具集成。

#### VExplain Keys

新的 **vexplain keys** 特性帮助你分析查询与 schema 的交互方式，展示哪些列被用于过滤、分组以及跨表 join。无论你用的是 Vitess 还是独立的 MySQL 部署，这个工具在识别可索引、可分片或可优化的候选列时都特别有用。通过清晰呈现列的使用情况，**vexplain keys** 让调优数据库变得更简单，与你的后端基础设施无关。

### Vitess Kubernetes Operator

Vitess v21.0.0 伴随发布了 [vitess-operator v2.14.0](https://github.com/planetscale/vitess-operator/releases/tag/v2.14.0)。在 v2.14 中，我们新增了使用 HPA 对 VTGate 部署做水平扩缩容的能力。我们把支持的 Kubernetes 版本升级到最新（v1.31）。我们还新增了一项特性，允许用户按 keyspace 选择 Docker 镜像，而不再是对整个集群用同一个设置。

### VTAdmin

VTAdmin 新增了用于创建、监控和管理 VReplication 工作流的页面。我们还新增了一个仪表盘，用于查看和了结分布式事务。

## Vitess 与社区

作为一个开源项目，Vitess 的成长依赖于社区的贡献、洞见与反馈。你的经验与意见对塑造 Vitess 的未来极为宝贵。我们鼓励你在 [GitHub](https://github.com/vitessio/vitess) 或我们的 [Slack 社区](http://vitess.io/slack) 分享故事、提出问题。

## 开始使用

为了平滑过渡到 [Vitess 21](https://github.com/vitessio/vitess/releases/tag/v21.0.0)，我们强烈建议先阅读[详细的 release notes](https://github.com/vitessio/vitess/tree/main/changelog/21.0)。此外，你可以查阅我们的文档，获取指南、最佳实践与技巧，从而充分利用 Vitess 21。无论你是从旧版本升级，还是第一次运行 Vitess，我们的资源都旨在全程为你提供支持。

感谢你对 Vitess 项目的支持与贡献！

*Vitess 维护者团队*

---

## 总结

- **发布节奏**：Vitess 21 与 vitess-operator v2.14.0 捆绑发布，升级时两者要一起看，Operator 侧的 HPA 与按 keyspace 选镜像是这次运维体验的主要增量。
- **实验性能力的边界**：原子分布式事务、递归 CTE、mysqlshell 备份引擎都标着 experimental——可以评估，但不要在生产路径上把接口当契约。
- **兼容性断点要提前规划**：多指标 throttler 与 v20 双向兼容只在 v21 成立，v22 会强制多指标协议；`/throttler/` 下除 `check` 外的 API 也会在 v22 移除，依赖这些端点的自动化脚本需要现在就改。
- **配置从全局下沉到工作流**：动态工作流配置让 VReplication 参数不必再靠重启 VTTablet 生效，这是可运维性的实质改善。
- **可观测性补强**：`vexplain trace` 给执行路径、`vexplain keys` 给列使用情况、VTOrc 给 errant GTID 计数，三者覆盖了查询层与集群层最常见的「说不清问题在哪」。
- 一句话概括：v21 的方向是「把过去需要重启或靠外部工具完成的事，收进 SQL 命令与工作流配置里」。
