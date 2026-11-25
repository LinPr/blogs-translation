# Vitess 11 正式发布

> 原文标题：Announcing Vitess 11
> 原文链接：https://www.cncf.io/blog/2021/07/29/announcing-vitess-11/
> 发布日期：2021-07-29
> 原文作者：Alkin Tezuysal

---

## 核心要点

- Vitess 11（v11.0.0）正式 GA，主要投入在基准测试、VTAdmin、Schema Tracking、Online DDL 与性能优化五个方向。
- Schema Tracking 让数据库层的 schema 变化自动同步到 VTGate，不再需要人工把列信息单独喂给 VTGate，查询规划器能规划的查询变多、MySQL 兼容性提升（该特性仍属实验性）。
- Online DDL 在 v10 基础上新增 `rows_copied`、`progress`、`eta_seconds` 三个迁移进度指标，并通过 `SHOW VITESS_MIGRATION '…' LOGS` 保留最长 24 小时的迁移日志。
- Online DDL 改为直接访问 tablet，弃用经由 **topo** 的路径；`vtctl OnlineDDL revert`、`vtctl VExec` 均被弃用，v12 完成移除。
- 性能提升来自 GRPC 与 ProtoBuf 依赖升级，配合自研的 Protocol Buffers 编译器，在不牺牲序列化速度的前提下降低了请求延迟与 CPU/内存占用。
- VReplication 的 v2 CLI flow 成为默认（仍标为实验性），v1 可通过 `-v1` 参数在 MoveTables 与 Reshard 上继续使用；benchmark 网站 arewefastyet 已完成主要开发，可在线对比 10.0.0 与 11.0.0 的性能差异。

## 导读

这是一篇版本发布说明，回答「Vitess 11 相比 10 改了什么、升级时要注意什么」。文章按主题分块：Schema Tracking 解决的是 VTGate 与底层 schema 不同步的老问题；Online DDL 增强了可观测性并把 topo 从链路里摘掉；性能优化靠依赖升级加自研 protobuf 编译器；VTAdmin 与 VReplication 则是延续性改进。对正在跑 Vitess 的团队，最需要关注的是第二条——topo 路径的弃用意味着既有运维脚本里的 `vtctl OnlineDDL revert` 和 `vtctl VExec` 会在 v12 彻底失效。读完你能列出一份升级前的检查清单。

---

我代表 Vitess 维护者团队，很高兴宣布 [Vitess 11](https://github.com/vitessio/vitess/releases/tag/v11.0.0) 正式可用。

## 主要主题

在这个版本中，Vitess 维护者在多个方向上取得了显著进展，包括基准测试（Benchmarking）、VTAdmin、Schema Tracking、Online DDL 和性能改进。Schema Tracking 仍是实验性的，但 Gen4 查询规划器的演进同样让我们非常兴奋。

请花点时间阅读 Release Notes。务必仔细阅读，并通过 [GitHub](https://github.com/vitessio/vitess/issues) 报告任何问题。

### Schema Tracking

在此之前，某些查询要求 VTGate 额外获得权威的列信息，哪怕这些信息在单个数据库层面已经存在。Schema tracking 会把数据库层面的 schema 变化告知 VTGate，因此不再需要人工执行一个额外步骤来保持 VTGate 对底层 schema 的视图同步。这让查询规划器能规划更多查询，也提升了我们与 MySQL 的兼容性。

[开启该特性的链接](https://vitess.io/docs/reference/features/schema-tracking/)。

### Schema 管理

### Online DDL 在 v10 的基础上继续演进。值得关注的新内容：

- 在整个迁移过程中上报 **rows\_copied、progress、eta\_seconds**。
- **SHOW VITESS\_MIGRATION '…' LOGS**：Vitess 现在会在迁移完成/失败后最长保留 24 小时的迁移日志，并可按需获取。
- 弃用 topo flow：Online DDL 现在直接访问 tablet。我们正在弃用 **topo** 的介入，v12 将完成这一弃用。
  - 命令 `vtctl OnlineDDL revert …` 已弃用。请改用 `vtctl ApplySchema -sql "REVERT VITESS_MIGRATION …"`。
  - 命令 `vtctl VExec` 已弃用。
    要查看 online DDL 迁移状态，请使用 `SHOW VITESS_MIGRATIONS LIKE '...'`。
  - 要控制 online DDL 迁移，请使用 `ALTER VITESS_MIGRATION '...' CANCEL|RETRY` 或 `ALTER VITESS_MIGRATION CANCEL ALL`。

> 💡 **译注**：为什么要把 topo 从 Online DDL 链路里摘掉？topo（拓扑服务，通常是 etcd 或 ZooKeeper）原本在 VTGate 与 tablet 之间充当中转，迁移状态与命令都写在那里再被各 tablet 轮询。这条路径的问题是：多一层间接就多一次一致性窗口，而且 schema 变更本身是「必须落在具体 tablet 上」的动作，让 topo 参与只会放大状态不一致的概率。直连 tablet 之后，`SHOW VITESS_MIGRATIONS` 与 `ALTER VITESS_MIGRATION` 变成了对表的直接查询与 DDL，语义更贴近 MySQL 原生，代价是工具链需要改造——所以这两个命令的弃用被留到 v12 才彻底完成。

### 性能优化

新版本的 Vitess 在规模化提供查询服务时，请求延迟更短，CPU 和内存占用显著下降，这得益于新升级的 GRPC 与 ProtoBuf 依赖。[我们开发了一个自定义的 Protocol Buffers 编译器](https://vitess.io/blog/2021-06-03-a-new-protobuf-generator-for-go/)，从而能在不牺牲序列化速度的前提下，享受最新版本 GRPC 带来的性能改进。

### VTAdmin

Vitess 10.0 引入了一个实验性的多集群管理 API 与 Web UI，名为 VTAdmin，此后持续改进，重点放在管理 Resharding 工作流上。关于运行和配置 VTAdmin 的更多文档，见 [README](https://github.com/vitessio/vitess/blob/407de8b63771471af8e71b0862aa44b9d4495bf1/go/vt/vtadmin/README.md)、[文档目录](https://github.com/vitessio/vitess/tree/407de8b63771471af8e71b0862aa44b9d4495bf1/doc/vtadmin) 和 [示例配置](https://github.com/vitessio/vitess/blob/407de8b63771471af8e71b0862aa44b9d4495bf1/doc/vtadmin/clusters.yaml)。

部署 vtadmin-api 与 vtadmin-web 组件完全是可选的。如果你有兴趣试用并提供早期反馈，请到 Vitess slack 的 #feat-vtadmin 频道找我们。注意 VTAdmin 依赖新的 VtctldServer API，因此你必须在 vtctld 上运行新的 grpc-vtctld 服务才能使用它。

### VReplication

v2 CLI flow 现在是默认选项。在看到更广泛的使用之前，我们仍将其标记为实验性。通过给 MoveTables 和 Reshard 传 `-v1` 参数，仍然可以运行 v1 工作流。本地示例已经更新为使用 v2 flow。

CPU 利用率和内存占用都有所改善，这既来自上文提到的性能优化，也来自 VReplication 自身的改进。

在过去几个月中，已有多个规模化的 MoveTables、Resharding 和 VStream API 部署成功运行。一些边界场景暴露了 bug，这些 bug 已被修复，也表明需要额外的指标或功能，这些也已补上。

**Benchmarking**

自上一个版本以来，Vitess 的持续基准测试工具 [arewefastyet](https://benchmark.vitess.io/) 已完成主要开发阶段，并通过一篇[博客文章](https://vitess.io/blog/2021-07-08-announcing-vitess-arewefastyet/)对外公布。那篇文章详细描述了 arewefastyet 的实现与 UI。

现在可以在 arewefastyet 网站上直观看到 10.0.0 与 11.0.0 之间的性能提升。完整对比如在[这里](https://benchmark.vitess.io/macrobench?ltag=10.0.0&rtag=11.0.0)。

欢迎下载 [Vitess 11](https://github.com/vitessio/vitess/releases/tag/v11.0.0) 试用！

---

## 总结

- **升级前先排查命令**：`vtctl OnlineDDL revert` 与 `vtctl VExec` 已弃用，替代方案是 `vtctl ApplySchema -sql "REVERT VITESS_MIGRATION …"` 以及 `ALTER VITESS_MIGRATION ... CANCEL|RETRY`。v11 还能跑，v12 就彻底没了，运维脚本要提前改。
- **Schema Tracking 值得开，但要认清实验性**：它省掉的是「人工把列信息同步给 VTGate」这一步，收益体现在规划器能规划的查询更多、MySQL 兼容性更好；但特性本身仍标实验，生产开启前要先在自己的查询集合上验证。
- **Online DDL 的可观测性显著变好**：迁移期间能持续拿到 `rows_copied`、`progress`、`eta_seconds`，失败后还有最长 24 小时的日志可查，长表 DDL 的排障成本明显下降。
- **性能收益的来路要说清**：不是单点优化，而是 GRPC/ProtoBuf 依赖升级 + 自研 protobuf 编译器；后者的存在是为了避免升级依赖时被迫接受官方生成器的序列化开销。
- **VReplication 的 v2 是默认但仍标实验**：v1 可通过 `-v1` 回落，属于「先用着、别当作稳定契约」的状态。

一句话概括：v11 是一次以运维体验和内部效率为主的版本，最该动手改的是那些依赖 topo 的 Online DDL 脚本。
