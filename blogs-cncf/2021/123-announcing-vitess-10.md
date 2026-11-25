# Vitess 10 发布

> 原文标题：Announcing Vitess 10
> 原文链接：https://www.cncf.io/blog/2021/04/27/announcing-vitess-10/
> 发布日期：2021-04-27
> 原文作者：Alkin Tezuysal

---

## 核心要点

- Vitess 10 正式发布；兼容性仍是最优先事项，同时首次系统性地投入 benchmark 与性能优化。
- 里程碑式结论：未分片的 Vitess 通过了 Ruby on Rails 框架的全部自动化端到端测试。
- 迁移侧：VReplication 工作流引入 Freno 风格限流，源端与目标端 tablet 都可按对应分片的复制延迟被限速；新增 `Mount` 与 `Migrate` 命令，用于从另一个 Vitess 集群导入数据。
- Online DDL 在 v9 之上继续演进：新增 `SHOW VITESS_MIGRATIONS` / `ALTER VITESS_MIGRATION` / `REVERT VITESS_MIGRATION` 语句，引入基于 VReplication 的 `@@ddl_strategy='online'`、可回滚迁移与声明式 schema 变更。
- 性能：query plan 缓存改用 LFU 淘汰以抵抗缓存污染，SQL Parser 的解析速度与内存分配显著改善，AST 操作改为按需分配内存。
- 新增实验性多集群管理 API 与 Web UI（VTAdmin），完全 opt-in，且依赖新的 `VtctldServer` API。

## 导读

这是 Vitess 10 的版本发布公告，信息集中在四条主线：兼容性、迁移、Online DDL、性能。它回答的问题是「v10 相对 v9 补上了哪些生产可用的缺口」——最值得记住的一条是未分片 Vitess 通过了 Rails 的全部自动化端到端测试，这意味着它可以开始被当作 MySQL 的 drop-in 替代品来评估。对已经在用 Vitess 的团队，重点该看 Online DDL 的新语法与可回滚能力，以及 query plan 缓存换用 LFU 对病态场景的改善。读完你能判断升级前需要验证哪些点。

---

我代表 Vitess 维护者，很高兴宣布 [Vitess 10](https://github.com/vitessio/vitess/releases/tag/v10.0.0) 正式可用。

## **主要主题**

在这个版本里，Vitess 维护者继续把重点放在兼容性上。它仍然是 Vitess 作为 MySQL 生态一员最关键的组成部分。我们也开始着手 benchmark 与性能优化。这些改进给了我们一个清晰的视野：Vitess 的哪些方面还有性能提升空间。

请花点时间过一遍 Release Notes。请仔细阅读，并通过 [GitHub](https://github.com/vitessio/vitess/issues) 报告任何问题。

### **兼容性（MySQL、框架）**

我们开始认真投入、确保 Vitess 能成为 MySQL 的 drop-in 替代品，到现在已经一年多一点了。我们在 Vitess 的每一层都做了工作——从 TCP 包长什么样，到解析与查询规划。

从今年年初开始，我们推动为某个流行数据库框架建立自动化测试。测试过程中我们发现并修复了各种问题，这些问题本来会让大多数用户无法在该框架下使用 Vitess。

随着 V10.0 发布，我们可以自豪地说：Vitess（未分片）通过了 Ruby on Rails 框架的全部自动化端到端测试。

即便你不用 Rails，这些改进也可能仍然有利于你。各框架在发起什么类型的查询、以及对返回结果有什么期望上，存在大量重叠。

Rails 只是开始——我们会继续为更多框架添加测试，这应当能暴露出 MySQL 与 Vitess 之间需要我们处理的差异。

我们会继续这项工作，确保凡是能用 MySQL 的地方，都能把 Vitess 当数据库来用。

### **迁移**

VReplication 工作流加入了 Freno 风格的限流。源端与目标端 tablet 都可以依据对应分片的复制延迟被限流。

新增 `Mount` 与 `Migrate` 命令，让你可以从另一个 Vitess 集群导入数据。

本次发布还包含改进的指标、bug 修复，以及对 VReplication V2 用户命令的微调。

### **Schema 管理**

### Online DDL 在版本 9 的基础上继续演进。值得关注的新增内容：

- 改进的 SQL 语法：
  - **SHOW VITESS\_MIGRATIONS**
  - **SHOW VITESS MIGRATIONS LIKE ‘\<uuid\>’**
  - **SHOW VITESS MIGRATIONS LIKE ‘\<migration-context\>’**
  - **SHOW VITESS MIGRATIONS LIKE ‘\<state\>’**
  - **ALTER VITESS\_MIGRATION ‘\<uuid\>’ CANCEL**
  - **ALTER VITESS\_MIGRATION ‘\<uuid\>’ RETRY**
  - **REVERT VITESS\_MIGRATION ‘\<uuid\>’（见下文）**
  - <https://vitess.io/docs/user-guides/schema-changes/audit-and-control/>
- 引入基于 VReplication 的迁移，通过 **@@ddl\_strategy='online'** 启用
  VReplication 是 resharding、materialized views、MoveTables 等背后的底层机制。它现在也能运行 schema 迁移。
  - <https://vitess.io/docs/user-guides/schema-changes/ddl-strategies/#onlinevreplication>
- 可回滚的 Online DDL：对已完成的迁移做无损、在线回滚
  - 通过 **REVERT VITESS\_MIGRATION ‘\<uuid\>’** 语句支持
  - 在所有 online DDL 策略下支持 **CREATE TABLE** 语句（回滚一个 **CREATE TABLE** 相当于把该表隐藏起来）
  - 在所有 online DDL 策略下支持 **DROP TABLE** 语句（回滚一个 **DROP TABLE** 会把表连同全部数据恢复回来）
  - 在 **online**（VReplication）策略下支持 **ALTER TABLE**。回滚一个 **ALTER TABLE** 是无损的，并且会保留迁移完成后对表所做的改动。该操作很快，只需要追上迁移完成以来的 binlog 事件。
  - <https://vitess.io/docs/user-guides/schema-changes/revertible-migrations/>
- 声明式 schema 变更
  - 通过 **@@ddl\_strategy='online|gh-ost|pt-osc -declarative'** 启用
  - 按表操作，提供 **CREATE TABLE** 或 **DROP TABLE** 语句，但绝不要提供 **ALTER TABLE**
  - Vitess 自动判断当前 schema 是否与要求的 schema 一致，或着手向它靠拢
  - 声明式 schema 变更是幂等的
  - <https://vitess.io/docs/user-guides/schema-changes/declarative-migrations/>

> 💡 **译注**：为什么 v10 会同时出现「可回滚」和「声明式」这两个看起来方向相反的特性？因为它们解决的是运维流程里两个不同的痛点。*可回滚*针对的是「迁移已经执行完、事后才发现不对」这种情形——注意它对 `ALTER TABLE` 的承诺是有条件的：只在 `online`（VReplication）策略下无损，且依赖 binlog 追上迁移完成后的改动，所以它并不是「任何 DDL 都能一键撤销」的银弹。*声明式*针对的则是「不知道该写 ALTER 还是 CREATE、也不确定当前状态」这种幂等性需求：你只声明期望终态，由 Vitess 计算差异。前者是事后逃生门，后者是事前收敛；两者一起用，才让 schema 变更从一次性手工操作变成可重复的流水线步骤。

### **性能优化**

Vitess 的这个新版本特别关注性能优化。一些亮点包括：

- 我们为查询计划新增了一个性能更好的[缓存实现](https://github.com/vitessio/vitess/pull/7439)。新缓存采用 LFU 淘汰算法，从而对缓存污染更有韧性，因此在病态场景（例如向活跃数据库做批量插入）下表现尤其更好，同时在正常运行时响应更快、命中率更高。
- Vitess SQL Parser 的性能大幅提升，既体现在解析速度上，也体现在内存分配的减少上。这会带来 *vtgate* 实例更低的 CPU 占用、更快的查询时间和更少的 GC 抖动。依赖 Vitess parser 的第三方应用只要升级到我们的最新版本，也能获得这些收益——对外 API 基本未变。
- Vitess 对 SQL 语法树执行的许多 AST 操作已被重新设计，除非绝对必要否则不分配内存。这会带来 *vtgate* 进程内存占用的明显下降，在繁忙的 Vitess 集群中尤其如此。
- 大部分改进集中在 vtgate 的 CPU 与内存占用上。我们正在对延迟与吞吐的影响做 benchmark，有结果后会发布。

### **用户界面**

Vitess 10.0 引入了一个实验性的多集群管理 API 与 Web UI，名为 VTAdmin。部署 vtadmin-api 与 vtadmin-web 组件完全是可选的。如果你有兴趣试用并提供早期反馈，来 Vitess slack 的 #feat-vtadmin 找我们。注意 VTAdmin 依赖新的 VtctldServer API，因此你必须在自己的 vtctld 上运行新的 grpc-vtctld 服务才能使用它。

### **Benchmarking**

为了确保 Vitess 给用户带来高性能，自 Vitess 9.0 起我们就一直在改进 benchmark 与性能监控手段。项目 [arewefastyet](https://github.com/vitessio/arewefastyet) 是这些手段的核心，目前仍在开发中，其目标是自动化地测量与观察 Vitess 的性能。

自 Vitess 9.0 发布以来，它经历了重大改进，包括：

- 支持 Vitess 的 microbenchmark。
- 增强 benchmark 的可配置性与可复现性。
- 对 Vitess 做 profiling。
- 记录 Vitess 与 MySQL 的指标。

我们将在 KubeCon EU 2021 的一场 [lightning talk](https://sched.co/iaAj) 上介绍 arewefastyet。

本次发布有一份简短的不兼容变更清单。我们建议你花点时间读一下 release notes，看看其中是否有会影响你的项。

请下载 [Vitess 10](https://github.com/vitessio/vitess/releases/tag/v10.0.0) 试用！

---

## 总结

- v10 的核心叙事是「兼容性从功能走向可信」：Rails 全部端到端测试通过这件事，把「Vitess 能否替代 MySQL」从口头承诺变成了一条可复现的验证标准。
- 升级前该验证的三件事：Rails 之外的框架行为（作者明说 Rails 只是开始，重叠部分不完全覆盖）、query plan 缓存换用 LFU 后的命中率、以及那份不兼容变更清单。
- Online DDL 的能力矩阵需要按策略读：`REVERT` 对 `CREATE`/`DROP` 在所有 online 策略下都支持，但对 `ALTER` 只在 `online`（VReplication）策略下无损。写运维手册时不要把这三者混为一谈。
- 声明式迁移的隐含约束值得留意：只能给 `CREATE TABLE` 或 `DROP TABLE`，绝不能给 `ALTER TABLE`——这正是它能做到幂等的原因，也是它对已有表结构调整无能为力的原因。
- VTAdmin 明确是实验性且 opt-in，还额外要求 vtctld 跑上新的 grpc-vtctld；把它放进生产前先确认这条依赖。
- 性能提升目前集中在 vtgate 的 CPU 与内存，官方尚未给出延迟与吞吐的 benchmark 结果——评估升级收益时应以自己集群的实测为准。
