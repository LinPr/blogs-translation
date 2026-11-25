# Vitess 20 正式发布（GA）

> 原文标题：Vitess 20 is now Generally Available
> 原文链接：https://www.cncf.io/blog/2024/06/27/vitess-20-is-now-generally-available/
> 发布日期：2024-06-27

---

## 核心要点

- Vitess 20 与 Vitess Kubernetes Operator 2.13.0 同时发布，主线是「提升易用性、把既有特性做成熟」，而非堆新功能。
- 查询兼容性大幅补齐 DML：支持 Vindex hints、带 LIMIT 的分片 update、多表 update、子查询与多目标 delete。
- VReplication 新增多租户导入（实验特性），通过 `--shards` 与 `--tenant-id` 两个新 flag 把「每租户一个库」搬进单个分片 keyspace。
- Online DDL 支持 `enum` 定义重排、`INSTANT` DDL 预判（`--prefer-instant-ddl`）、范围分区迁移；VDiff 可在 cut-over 前对进行中的 workflow 执行。
- 20.0 正式弃用 `gh-ost`：vttablet 二进制不再内置 `gh-ost`，CI/端到端测试也不再覆盖它。
- Operator 2.13.0 提供实验性的自动与定时备份能力。

## 导读

这是 Vitess 20 的发布公告，篇幅不长但信息密度集中在两处：一是 DML 兼容性，二是 VReplication 与 Online DDL 的演进。文章先给出一页式的特性摘要，再逐项展开每条特性的具体场景——Vindex hints 怎么影响分片路由、多租户导入为什么要用一次 workflow 搬一个租户、为什么选择继续押注基于 VReplication 的迁移而放弃 `gh-ost`。读完后你能判断这次升级对自己是否有实质影响，以及升级前该先读哪几份文档。

---

我们很高兴宣布 [Vitess 20](https://github.com/vitessio/vitess/releases/tag/v20.0.0) 发布，同时发布的还有 Vitess Kubernetes Operator 的 [2.13.0 版本](https://github.com/planetscale/vitess-operator/releases/tag/v2.13.0)。

版本 20 聚焦既有特性的易用性与成熟度，并在前几个版本已经建立的可扩展性与性能基础上继续推进。我们始终致力于为你的数据库扩缩容需求提供强大、可扩展且可靠的解决方案。

## Vitess 20 有哪些新东西

- **查询兼容性**：增强 DML 支持，包括改进的查询兼容性、Vindex hints，以及对各类分片 `update` 与 `delete` 操作的扩展支持。
- **VReplication**：多租户导入（实验特性）。
- **Online DDL**：改进对多种 schema 变更场景的支持，同时放弃对 `gh-ost` 的支持。
- **Vitess Operator**：自动化与定时备份。

## 深入看看

我们来看本次发布的一些关键亮点。

### 查询兼容性

最新的 Vitess 版本通过 Vindex hints、带 limit 的分片 update、多表 update 以及更高级的 delete 操作等特性，增强了 DML 支持。

Vindex hints 让用户能够影响分片路由：

```
SELECT * FROM user USE VINDEX (hash_user_id, secondary_vindex) WHERE user_id = 123;
SELECT * FROM order IGNORE VINDEX (range_order_id) WHERE order_date = '2021-01-01';
```

带 limit 的分片 update 现在已支持：

```
UPDATE t1 SET t1.foo = 'abc', t1.bar = 23 WHERE t1.baz > 5 LIMIT 1;
```

多表 update 与多目标 update 增强了灵活性：

```
UPDATE t1 JOIN t2 ON t1.id = t2.id JOIN t3 ON t1.col = t3.col SET t1.baz = 'abc', t1.apa = 23 WHERE t3.foo = 5 AND t2.bar = 7;
UPDATE t1 JOIN t2 ON t1.id = t2.id SET t1.foo = 'abc', t2.bar = 23;
```

支持带子查询和多目标的高级 delete 操作：

```
DELETE FROM t1 WHERE id IN (SELECT col FROM t2 WHERE foo = 32 AND bar = 43);
DELETE t1, t3 FROM t1 JOIN t2 ON t1.id = t2.id JOIN t3 ON t1.col = t3.col;
```

这些特性为管理分片数据提供了更强的控制力与更高的效率。更多细节请参考 Vitess 与 MySQL 的文档。

> 💡 **译注**：为什么一个 MySQL 分片中间件要专门做 Vindex hints？因为分片路由一旦「猜错」，一条本可单分片完成的查询会被广播到所有分片，再在 vtgate 聚合，延迟和资源消耗都会成倍上升。`USE VINDEX` 是显式告诉路由层按哪个 Vindex 算分片，`IGNORE VINDEX` 则是排除某个 Vindex 以免被错误命中——它们的作用是让开发者用 SQL 注释式语法把「我知道数据怎么分布」这件事传达给查询计划器，减少 scatter 查询。

### VReplication：多租户导入（实验特性）

许多 Web 级应用采用多租户架构，每个租户拥有自己的数据库（schema 完全相同）。这种做法有几项挑战，比如要创建和扩展可能数以万计的数据库，以及在这些数据库上统一更新 schema。

对这类系统来说，一个分片的 Vitess [keyspace](https://vitess.io/docs/concepts/keyspace/) 是很好的选择：用单个逻辑数据库服务所有租户。Vitess 20 新增了从这种多租户环境导入数据到单个 Vitess [keyspace](https://vitess.io/docs/concepts/keyspace/) 的能力，为 [MoveTables workflow](https://vitess.io/docs/reference/vreplication/movetables/) 增加了新的 [`--shards` 与 `--tenant-id` flag](https://vitess.io/docs/reference/programs/vtctldclient/vtctldclient_movetables/vtctldclient_movetables_create/)。你需要为每个租户运行一个这样的 workflow，导入后的租户由 Vitess 集群提供服务。

### Online DDL

Vitess 迁移现在支持 `enum` 定义重排。Vitess 选择按别名（即其字符串表示）使用 `enum`，而不是按序数值（即内部整数表示）。

Vitess 现在对 `INSTANT` DDL 场景有了更好的分析能力，通过 `--prefer-instant-ddl` 这个 DDL [策略 flag](https://vitess.io/docs/20.0/user-guides/schema-changes/ddl-strategy-flags/) 启用。它能够预测某次迁移是否可以由 `INSTANT` 算法完成，并在可以时使用该算法。

它还改进了对范围分区迁移的支持，并在合适的情况下优先使用直接的分区查询，而不是 Online DDL。

VDiff 现在可以对仍在进行中（即尚未 cut-over）的 Online DDL Workflow 运行。

20.0 版本放弃了对 Online DDL 的 `gh-ost` 支持，因为我们会继续投入基于 VReplication 的 `vitess` 迁移。`gh-ost` 策略仍能被识别，但：

- Vttablet 二进制不再内置 `gh-ost` 二进制。用户需要自备 `gh-ost` 二进制，并通过 `vttablet --gh-ost-path` 指定。
- Vitess 不再在 CI/端到端测试中测试 `gh-ost`。

> 💡 **译注**：弃用 `gh-ost` 的实质原因是维护成本与能力边界。`gh-ost` 是外部二进制，Vitess 只能调用它，无法控制它的分片、限流和 cut-over 时机；而基于 VReplication 的迁移是 Vitess 自己的组件，可以和 VReplication 的 workflow、VDiff、限流机制整合。代价是从 `gh-ost` 方案迁移过来的用户需要显式提供二进制，且失去了官方测试覆盖——这条路径此后相当于「能用但不再保证」。

### Vitess-operator

自动化与定时备份现在作为实验特性在 v2.13.0 中提供。我们为该特性新增了[一份用户指南](https://vitess.io/docs/20.0/user-guides/operating-vitess/backup-and-restore/scheduled-backups/)。

## Vitess 与社区

作为一个开源项目，Vitess 的成长依靠社区的贡献、洞察与反馈。你的经验和意见对塑造 Vitess 的未来极为宝贵。我们鼓励你在 [GitHub](https://github.com/vitessio/vitess) 或我们的 [Slack 社区](http://vitess.io/slack)分享故事、提出问题。

## 快速上手

为了平稳过渡到 [Vitess 20](https://github.com/vitessio/vitess/releases/tag/v20.0.0)，我们强烈建议先阅读[详细的 release notes](https://github.com/vitessio/vitess/blob/main/changelog/20.0/20.0.0/release_notes.md)。此外，你可以查阅[我们的文档](https://vitess.io/docs/20.0/)，里面有指南、最佳实践和充分利用 Vitess 20 的技巧。无论你是从旧版本升级，还是第一次运行 Vitess，我们的资源都旨在全程为你提供支持。

感谢你对 Vitess 项目的支持与贡献！

---

*The Vitess Team*

---

## 总结

- **发布节奏**：Vitess 20 与 Operator 2.13.0 同一批次，主线是打磨既有能力，属于升级友好型版本。
- **DML 兼容性是最实际的变化**：如果你的业务里有大量多表 update、带 LIMIT 的 update 或子查询 delete 在分片环境下报错或被拒绝，20.0 值得优先评估。
- **多租户导入仍是实验特性**：`--shards` 与 `--tenant-id` 一次搬一个租户，规模上万个库时意味着上万个 workflow，规划时要考虑编排与进度管理。
- **`gh-ost` 用户需要提前动作**：自备二进制并显式传 `--gh-ost-path`，同时接受这条路径不再有官方 CI 覆盖；长期应迁到基于 VReplication 的迁移。
- **Operator 的定时备份是实验特性**，生产使用前应先在非关键集群验证备份与恢复闭环。
- **升级前必读**：20.0.0 的 release notes 与 20.0 文档，尤其是 DDL 策略 flag 的语义变化。
