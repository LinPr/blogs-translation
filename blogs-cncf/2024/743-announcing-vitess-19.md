# Vitess 19 发布

> 原文标题：Announcing Vitess 19
> 原文链接：https://www.cncf.io/blog/2024/03/06/announcing-vitess-19/
> 发布日期：2024-03-06

---

## 核心要点

- Vitess 19 正式**放弃 MySQL 5.7 支持**（Oracle 已于 2023 年 10 月将其 EOL），但仍支持从 MySQL 5.7 导入数据；升级路径建议先在 Vitess 18 上把 MySQL 升到 8.0。
- 破坏性变更：`ExecuteFetchAsDBA` 拒绝多语句输入，因为此前只有第一条语句的报错会被返回，后续语句的错误被静默丢弃，且连接状态不受控。
- Tablet 的 MySQL 连接池被**完全重写**，基于多个无锁栈，显著降低查询延迟、让等待时间更短更公平。
- VIndex 文本列哈希从 `x/text/collate` 换成自研的向后兼容实现，内存开销从「与列长线性相关」变为**常量**。
- 跨分片聚合引入 **Tiny Weights**，把上游分片的排序权重压缩成常量大小的形式，实现常量时间比较。
- Tablet throttler 的进程间通信只走 gRPC，HTTP 通道被移除，堵住一个潜在攻击面。

## 导读

Vitess 19 是一次「清理 + 提速」型的发布：一边砍掉 MySQL 5.7、废弃一批 VTTablet flag、改掉 `EXPLAIN` 的输出格式，一边在性能上做三处硬核改造——重写连接池、换掉文本列哈希、给跨分片聚合加 Tiny Weights。这篇文章按「新增 / 废弃 / 破坏性变更」把改动列全，然后挑出重点逐条展开，包括 Online DDL 的退避与强制 cut-over、增量备份的新语义、以及表生命周期的加速清理。如果你正在规划从 Vitess 18 升级，这篇能让你提前知道哪些地方会「疼」。

---

我们很高兴宣布 Vitess 19 发布。这是我们的最新版本，满是旨在提升数据库系统可扩展性、性能与易用性的增强。通过这次发布，我们继续践行承诺：为 MySQL 提供一个强大、可扩展且可靠的数据库集群方案。

## Vitess 19 有什么新东西

- **放弃对 MySQL 5.7 的支持**：由于 Oracle 已将 MySQL 5.7 标记为 2023 年 10 月终止支持（EOL），我们也同步向前走，放弃对 MySQL 5.7 的支持。我们建议用户在跳到 Vitess 19 之前，先在 Vitess 18 上把 MySQL 升级到 8.0。不过，Vitess 19 仍然支持从 MySQL 5.7 导入数据。
- **废弃项**：我们在清理门户，以精简供给、提升可维护性。这包括废弃若干 VTTablet flag、Docker 镜像 `vitess/lite` 中 MySQL 相关的 tag，以及对 `EXPLAIN` 语句格式的改动。
- **破坏性变更**：值得注意的是，`ExecuteFetchAsDBA` 现在会拒绝多语句 SQL，以强制执行更严格的安全与稳定性实践。
- **新指标**：我们为流式合并（stream consolidation）引入了新指标，并把构建版本号加进 `/debug/vars`，以提供更深入的洞察与可追溯性。
- **更强的查询兼容性**：本次发布支持多表 delete 操作、新增 `SHOW VSCHEMA KEYSPACES` 查询，以及若干其他 SQL 语法增强，拓宽了 Vitess 与 MySQL 的兼容范围。
- **Apply VSchema 增强**：我们给 `ApplyVSchema` 命令新增了 `--strict` 子 flag 与对应的 gRPC 字段，确保 Vindex 中只使用已知参数，强化了错误检查与配置校验。
- **Tablet Throttler**：限流器之间现在只通过 gRPC 通信。HTTP 通信不再使用。这关闭了一个可能的漏洞利用面。
- **Online DDL**：在遇到锁的情况下支持 cut-over 尝试的退避。支持强制 cut-over。
- **增量备份**：支持备份名与空备份。
- **表生命周期**：更快的清理流程。
- **性能改进**：包括为 Tablet 引入新连接池、分片 Vitess 集群中更快的哈希，以及 Gate 中更快的聚合。

## 深入看看

我们来仔细看看其中一些关键特性。

### 查询兼容性增强

Vitess 19 引入了若干 SQL 语法改进与兼容性特性，包括：

- 在分片 keyspace 上支持 `AVG()` 聚合函数，其实现结合了 `SUM` 与 `COUNT`。
- 支持非递归的公共表表达式（CTE），允许构造更复杂的查询。

> 💡 **译注**：为什么 `AVG()` 在分片场景下需要特殊处理？单机上 `AVG(x)` 是一趟扫描；但分片后如果各分片各自算出均值再求平均，结果会错——因为每个分片的行数不同，均值不能直接再平均。正确做法是让每个分片返回 `SUM(x)` 与 `COUNT(*)`，在 VTGate 层汇总成 `SUM(SUM)/SUM(COUNT)`。这也是 Vitess 只支持**非递归** CTE 的原因：递归 CTE 的执行计划无法拆成「各分片独立算一部分、再汇总」这种形态，跨分片递归会把数据一致性假设打破。

### Tablet throttler

限流器之间的通信现在完全基于 gRPC。不再支持 HTTP 通信。

### Online DDL

Vitess 的迁移 cut-over 现在面对表锁时会使用退避。如果无法完成 cut-over，后续尝试的时间间隔会递增。这减少了对一个已经过载的生产系统的影响。

Online DDL 还支持强制 cut-over，可在预设超时或按需触发。强制 cut-over 把「完成 cut-over」的优先级置于生产流量之上，会终止与 cut-over 冲突的查询和事务。

参见 [vitessio/vitess#14546](https://github.com/vitessio/vitess/pull/14546)。

### 增量备份

flag `Backup|BackupShard --incremental-from-pos` 接受一个备份名作为增量备份的起点。

现在允许空的增量备份，`Backup|BackupShard` 命令会以成功错误码返回，尽管不会创建任何备份 manifest 或其他产物。

### 表生命周期

表 GC 机制现在对需要被垃圾回收的表响应更及时，并且能够观察到产生 GC 表的那些操作。例如，它可以捕获 `ALTER VITESS_MIGRATION … CLEANUP` 命令的结果，并在数秒内而非数分钟或数小时内把表推进到相关阶段。

### 破坏性变更：`ExecuteFetchAsDBA`

命令 `ExecuteFetchAsDBA` 现在拒绝多语句输入。此前，多语句输入的结果被隐式允许，但会导致未定义且不期望的行为：只会报告第一条语句的错误，后续语句的错误被静默丢弃。连接被留在未定义状态，并可能把结果泄漏给连接池的下一个使用者。在连接被关闭之前，schema tracker 不会被告知变更。我们将在未来版本中引入正式的多语句支持。

### 性能改进

延续过去三年的趋势，这个新版本在我们于 [Arewefastyet](https://benchmark.vitess.io/status) 跟踪的**所有**基准测试中都比上一个版本更快。我们修复了若干来自 Vitess 18 的性能回退，并引入了显著的性能提升。

#### 新连接池

Tablet 中用于 MySQL 连接的连接池已从零重写。新连接池构建在多个无锁栈之上，提供显著更低的查询延迟、更低且更公平的等待时间，以及更高效的空闲连接利用。这在有外部 Tablet 的 Vitess 集群（即 Tablet 与 MySQL 实例部署在不同主机上的集群）以及有大量点查询的繁忙 Vitess 集群中尤其明显。

#### 分片 Vitess 集群中更快的哈希

VIndex 针对文本列的哈希器此前用 `x/text/collate` 包实现，它会根据被哈希列的长度分配线性量的内存。我们用一个自定义的、向后兼容的实现替换了它，既更快，又只使用常量内存。对于使用大文本列作为分片键的分片表，这是非常显著的性能提升。

#### 跨分片聚合中更快的比较

使用 `ORDER` 或 `GROUP BY` 限定符的跨分片聚合性能，通过引入 Tiny Weights 得到了极大改善。VTGate 中的查询执行器现在会为来自上游分片的所有 SQL 值打上其权重字符串的压缩形式，从而在执行聚合时实现常量时间比较。

> 💡 **译注**：Tiny Weights 解决的是「跨分片归并排序太贵」的问题。跨分片 `ORDER BY` 时，VTGate 要对每个分片返回的行做归并，而比较两个字符串列的排序值需要按 collation 逐字符比，成本随列长增长——在每行都要比较一次的归并循环里，这就是主要开销。Tiny Weights 的做法是提前把排序键编码成一个短的、定长的、且保持原顺序的字节串（类似 memcomparable encoding），之后比较两个值只需比较定长字节，与原始列宽无关。注意它只加速**比较**，不改变分片路由或结果语义。

### 对社区的呼吁

我们很期待看到你如何用 Vitess 19 扩展你的数据库系统。和往常一样，我们渴望听到你的反馈与经验。来我们的 [GitHub](https://github.com/vitessio/vitess) 或 [Slack 频道](http://vitess.io/slack)，分享你的故事、提出问题，与 Vitess 社区建立联系。

### 开始使用

升级到 Vitess 19 很直接，但我们建议先阅读[详细的发布说明](https://github.com/vitessio/vitess/blob/main/changelog/19.0/19.0.0/release_notes.md)，以便平滑过渡。查阅我们的[文档](https://vitess.io/docs/)获取完整指南与技巧。

感谢你一直以来对 Vitess 项目的支持与贡献。为 Vitess 19 让数据库扩展变得更简单、更高效干杯！

---

*The Vitess Team*

---

## 总结

- **升级顺序不能乱**：先在 Vitess 18 上把 MySQL 升到 8.0，再升 Vitess 19；Vitess 19 只是不再运行 MySQL 5.7，但从 5.7 导入数据仍被允许。
- **最可能踩的坑是 `ExecuteFetchAsDBA`**：任何依赖「一次发多条语句」的运维脚本或备份工具都会直接失败，需要拆成单条调用。
- **三处性能改进指向三个不同的瓶颈**：连接池重写针对延迟与等待公平性（外部 Tablet 与点查询场景最明显）、VIndex 哈希针对分片键的内存占用（线性变常量）、Tiny Weights 针对跨分片排序比较（与列宽解耦）。
- **安全面在收窄**：throttler 只走 gRPC、`ApplyVSchema --strict` 只接受已知参数、`ExecuteFetchAsDBA` 拒绝多语句，三处都在减少「未定义行为」的空间。
- **运维体验的改进**：Online DDL 的退避降低了对过载系统的影响、表 GC 从分钟级缩到秒级、空增量备份不再报错。
- 一句话概括：Vitess 19 是一次以「去掉历史包袱 + 精准提速」为主线的发布，升级前最该检查的是那些发多语句的运维脚本。
