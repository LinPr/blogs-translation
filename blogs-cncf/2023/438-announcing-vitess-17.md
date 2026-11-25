# Vitess 17 正式发布

> 原文标题：Announcing Vitess 17!
> 原文链接：https://www.cncf.io/blog/2023/06/27/announcing-vitess-17/
> 发布日期：2023-06-27
> 原文作者：Vitess Maintainers

---

## 核心要点

- Vitess 17 正式 GA，安装包与发布说明见 `v17.0.0` tag；两个重量级特性转为**默认开启**：VTTablet settings 连接池与基于 Topology Service 的 Tablet Throttler（即 lag throttler）。
- MySQL 兼容性补齐 `Prepare` / `Execute` / `Deallocate` 等语句与一批函数；查询评估引擎性能提升**超过 2 倍**，新的虚拟机式执行引擎已合入但**在 v17 默认不启用**。
- 复制侧新增 `binlog_row_image=noblob` 与 MySQL 8.0 的 binlog 事务压缩（Zstandard），二者可叠加，大幅压缩 binlog 体积，从而省下磁盘、网络与 CPU。
- 事务限流器现在能限流 **autocommit 模式下的 DML**（此前只对显式 `BEGIN` 生效），并新增 `--tx-throttler-tablet-types` 用于指定哪些类型的 tablet 参与限流决策。
- `vtadmin-web` 从 create-react-app 迁移到 Vite，依赖可以更容易保持最新、免于已知漏洞。

## 导读

这是一份标准的版本发布公告，但信息密度不低：Vitess 17 把两个已经跑了两个版本的功能（settings 连接池、Tablet Throttler）正式转为默认开启，同时在兼容性、执行引擎和复制链路上各推进了一步。对 DBA 和平台团队来说，最值得关注的是复制侧的 `binlog_row_image=noblob` 与 binlog 压缩——它们直接决定 binlog 存储与网络成本，也决定了你能不能把 binlog 保留更久。文章末尾还附了升级入口和反馈渠道。

---

我们很高兴宣布 [Vitess 17](https://github.com/vitessio/vitess/releases/tag/v17.0.0) 正式可用。

## Vitess 17 的主要主题

在这个版本中，我们引入了若干重要增强，以提升系统的兼容性、性能和易用性。

## GA 公告

[VTTablet settings 连接池](https://vitess.io/docs/17.0/reference/features/connection-pools/#vttablet-settings-pool)特性在 v15 引入，在本版本中已默认开启。这个特性简化了系统设置的管理与配置，给用户带来更顺畅、更省心的体验。

新的、基于 [Topology Service](https://vitess.io/docs/reference/features/topology-service/) 的 [Tablet Throttler](https://vitess.io/docs/17.0/reference/features/tablet-throttler/)（也就是 lag throttler）现已 GA 并[默认开启](https://vitess.io/docs/17.0/reference/features/tablet-throttler/#v17-and-forward)。

> 💡 **译注**：Tablet Throttler 为什么要改成「基于 Topology Service」？因为限流的决策依据是副本延迟，而延迟数据分散在各个 tablet 上。走 Topology Service 相当于把「谁慢、慢多少」放进一个所有组件都能读到的共享视图，于是限流判断不必再依赖单点探测，也能覆盖分片跨多个 cell 的部署形态；这也解释了为什么它能从可选特性变成默认开启——依赖收敛了，部署就不再需要额外配置。

## MySQL 兼容性改进

Vitess 现在支持更多语句，例如 `Prepare`、`Execute` 和 `Deallocate`，还支持了许多额外函数，包括比较运算符、数值函数、日期与时间函数、JSON 函数等等。

查询规划器经历了多项改进，能产出更高效的执行计划，尤其是聚合、分组、排序这类复杂操作——查询性能因此提升。执行查询时使用的评估引擎也有显著改进——性能提升超过 2 倍。我们还新增了一个[基于虚拟机的引擎](https://github.com/vitessio/vitess/pull/12369)，它最终会取代基于 AST 的引擎，带来更大的性能提升（在 v17 中默认不启用）。

本版本还增强了 schema tracking，使 Vitess 的查询规划器能快速感知数据库 schema 的任何变化。这保证了查询与最新的 schema 修改保持同步，从而提升整体数据一致性。

## 复制增强

现在，在每个对应一个 [Vitess shard](https://vitess.io/docs/concepts/shard/) 的副本集内部，Vitess 都支持效率高得多的 [MySQL 复制](https://dev.mysql.com/doc/refman/en/replication.html)。

我们[新增了对](https://github.com/vitessio/vitess/pull/12905) noblob 这种 [binlog_row_image](https://dev.mysql.com/doc/refman/en/replication-options-binary-log.html#sysvar_binlog_row_image) 类型的支持。如果你在用 [TEXT、BLOB](https://dev.mysql.com/doc/refman/en/blob.html) 或 [JSON](https://dev.mysql.com/doc/refman/en/json.html) 列，这能大幅缩减 [binary log](https://dev.mysql.com/doc/refman/en/binary-log.html) 的整体体积，从而减少磁盘 I/O 与存储占用，同时减少网络 I/O 和相关的 CPU 开销。与默认的 `full` 类型不同——在 `full` 下每个行变更事件都包含所有列的完整 BEFORE *和* AFTER 镜像——在 noblob 下，这些大列*只在被修改时*才会出现在事件里。

我们还[新增了对](https://github.com/vitessio/vitess/pull/12950) [MySQL 8.0 引入的 binlog 事务压缩](https://dev.mysql.com/doc/refman/8.0/en/binary-log-transaction-compression.html)的支持。压缩时使用 [Zstandard](https://facebook.github.io/zstd) 对每个 [GTID](https://dev.mysql.com/doc/refman/en/replication-gtids.html) 的内容做压缩，再把压缩后的事件存入 binary log。这同样大幅减少了磁盘 I/O、存储与网络 I/O——代价是读写日志时多消耗一些 CPU 周期。

这些特性还可以组合使用，获得更大的效率提升。除了降低磁盘、网络和 CPU 资源相关的硬件/服务成本之外，这些新特性还让[把 binary log 保留更长时间](https://dev.mysql.com/doc/refman/8.0/en/replication-options-binary-log.html#sysvar_binlog_expire_logs_auto_purge)变得可行。这对备份、恢复和灾难恢复相关操作都有帮助。

## 易用性增强

### 流量限流改进

- 事务限流器现在[即使在 autocommit 模式下也能限流 DML](https://github.com/vitessio/vitess/pull/13040)。此前它只对显式的 `BEGIN` 语句生效。
- 事务限流器新增了 `--tx-throttler-tablet-types` 参数，用于[控制哪些类型的 tablet](https://github.com/vitessio/vitess/pull/12174) 影响限流决策。

### VTorc 改进

- [VTOrc](https://vitess.io/docs/user-guides/configuration-basic/vtorc/) 修复了大量 bug，现在处理 primary 死掉后的恢复比之前快得多。

### VTAdmin 改进

- 我们把 [vtadmin-web](https://vitess.io/docs/17.0/reference/programs/vtadmin-web/) 从 create-react-app 迁移到了 [Vite](https://vitejs.dev/)，这让我们能轻松保持依赖最新、免于已知漏洞。

### 其他改进

完整的修复与改进清单见[发布说明](https://github.com/vitessio/vitess/releases/tag/v17.0.0)。

## 试用

我们对 v17 取得的巨大进展非常满意，也希望你同样满意。我们鼓励所有 Vitess 现有用户以及一直在考虑它的朋友[试用这个新版本](https://github.com/vitessio/vitess/releases/tag/v17.0.0)！我们也期待你的反馈，可以通过 [Vitess GitHub issue](https://github.com/vitessio/vitess/issues/new/choose) 或 [Vitess Slack](https://vitess.slack.com/) 提供。

## 总结

- **两个「老功能」转正，比新功能更值得关注。** settings 连接池（v15 引入）与 Tablet Throttler 在 v17 默认开启，意味着升级后行为会变——如果线上依赖过旧的连接池或限流配置，升级前要对照文档确认差异。
- **性能提升主要来自执行引擎，不是规划器。** 官方给出的「超过 2 倍」是评估引擎的改进；新的 VM 式引擎已合入但默认关闭，想尝鲜需要显式开启，也意味着它还不适合直接上生产。
- **复制侧的收益是乘法不是加法。** `binlog_row_image=noblob` 减少写入量，Zstandard 压缩减少存储体积，两者叠加后 binlog 的体积和 I/O 都会显著下降，代价是读写时多花 CPU。
- **限流的覆盖面变宽了。** 事务限流器现在能管住 autocommit 的 DML——很多应用框架默认就是 autocommit，这条改动让限流真正覆盖到它们。
- **升级路径没有变化。** 按惯例走 `v17.0.0` 的发布说明逐条核对 flags 与默认值即可；有疑问优先在 Vitess Slack 里问，而不是照抄旧版本的配置。
