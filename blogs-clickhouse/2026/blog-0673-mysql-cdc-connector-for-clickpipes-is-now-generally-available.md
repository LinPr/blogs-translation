# ClickPipes 的 MySQL CDC 连接器正式可用

> 原文标题：MySQL CDC connector for ClickPipes is now Generally Available
> 原文链接：https://clickhouse.com/blog/mysql-cdc-connector-for-clickpipes-is-now-generally-available
> 发布日期：2026-10-21
> 原文作者：Marta Paes

---

## 核心要点

- ClickPipes 的 **MySQL CDC 连接器正式可用（GA）**：支持从 MySQL 与 MariaDB 复制到 ClickHouse Cloud，并补齐**并行快照、可靠性/可观测性、以及程序化配置**（Cloud API、Terraform）。
- 这条发布背后已经搬了 **超过 1PB** 数据、服务了**数百个生产客户**，这是团队判断可以 GA 的依据，而不是功能清单打勾。
- 并行快照从「需要手动挑一个数值或时间类型的分区键」变成**自动从主键推断**（现在也支持字符串与 UUID 类型）：**1TB 快照**在单线程上要一天多，分给 **32 个 worker** 约一小时完成。
- 生产安全默认值收紧为两条硬性要求：**强制 GTID 复制**、**binlog 至少保留 72 小时**，两者在创建 Pipe 时校验。
- 可观测性补齐到**资源利用率**（CPU、内存、网络接收带宽）与**延迟三段拆解**（Source lag、Destination lag、End-to-end lag），指标同时出现在 ClickPipes UI 与 [Cloud 的 Prometheus 端点](https://clickhouse.com/docs/integrations/clickpipes/monitoring)。
- 从 **2026 年 9 月 1 日**起开始计费：按数据量计价的固定模型，每个服务一份固定计算成本由该服务下**所有类型**的 CDC ClickPipes 共享；相比第三方 ETL 工具**性价比高 5–10 倍**。

## 导读

这是一则 GA 公告，但信息密度不低：它把「从 Beta 到正式可用」实际改了什么讲清楚了。核心是三件事——快照从手动指定分区键变成自动推断并默认并行（1TB 从一天多缩到约一小时）、为了减少「必须全量重同步」的失败模式而强制 GTID 与 72 小时 binlog 保留、以及把延迟拆成 Source/Destination/End-to-end 三段让排障有方向。文章还给了计价起点（2026 年 9 月 1 日生效、按数据量、5–10 倍于第三方 ETL）和一条客户引述。对正在评估 MySQL→ClickHouse 链路的团队，这篇最该带走的是那两条**会被创建时校验**的硬性前置条件，因为它们需要在源库侧提前配置。

---

## TL;DR

几次点击即可把 MySQL 与 MariaDB 的数据复制到 ClickHouse Cloud，用于极快的分析。现在具备并行快照、更好的可靠性与可观测性，以及程序化配置（Cloud API、Terraform）。

在 ClickHouse，我们非常信奉「对的事用对的工具」。在 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 推出第一个原生 Change Data Capture（CDC）连接器（Postgres）之后不久，我们就在做同一件事：服务那些分析负载已经超出 MySQL 承载能力的客户——让 OLTP 继续专注承载关键业务运营负载，把复杂的分析查询、报表与 BI 负载卸载到 OLAP，以 ClickHouse 的速度跑。

挑战在哪？为一个完全不同的源数据库新建 CDC 连接器没有现成模板可套，所以功能完备与稳定化不仅需要时间，还需要生产环境的里程。在为**数百个生产客户**搬完**超过 1PB** 数据之后，我们可以宣布：MySQL CDC 连接器现在正式可用！

> 「对 Kit 来说，ClickHouse 一直是市面上最快的数据库，而且领先幅度很大。如果你的应用跑在 MySQL 上，你怎么办？你可以花一年搭一条 ETL 管道，然后永远维护它。或者，在 ClickPipes 里按一个按钮，你就在用生产数据以 ClickHouse 的速度跑分析负载了。附带的好处是，你还免费拿到了审计日志和软删除。」
>
> —— Matthew Severini，[Kit](https://kit.com/) 高级软件工程师

---

## 今天就开始

现在就注册 ClickHouse Cloud，试用 ClickPipes 的 MySQL CDC 连接器！

[注册](https://console.clickhouse.cloud/signup?loc=blog-cta-2758-get-started-today-sign-up&utm_blogctaid=2758)

---

## 有什么新东西？ {#whats_new}

### 并行快照，让首次加载与重新同步更快

快照是保证 CDC 管道数据一致性的关键操作，但它往往意味着要从生产实例上读取并摄取数百 GB 的数据。你希望它**快**——这样能快速起来、也能快速从故障中恢复——同时又希望它对上游的影响尽可能小。

在最初的实现里，想要**快**的快照，你得手动挑一个特定类型（数值或时间）的逻辑分区键列，才有机会并行处理；其他所有场景都会退回慢速的单线程扫描。这些现在都过去了：ClickPipes 会**自动**从表的主键中识别出合适的逻辑分区键（现在也包含字符串与 UUID 类型），并把工作分发出去，让你的快照默认就是**快**的。在我们的基准测试里，这就是 **1TB 快照在单线程上要花一天多、而分布在 32 个 worker 上约一小时完成**的差别。

![](https://clickhouse.com/uploads/mysql_cdc_sep2026_image1_0f74b35883.png)

### 生产环境更安全的默认值

CDC 是一头温顺的野兽，但有很多失败模式会轻易导致复制无法恢复、只能做一次完整重同步。为了降低这种风险，MySQL CDC ClickPipes 现在要求：

* **基于 GTID 的复制：** 在 MySQL CDC ClickPipes 最初的实现里，这项配置是可选的，现在它是新建 ClickPipes 的默认值。为什么要做这个改动？[基于文件位置的复制](https://dev.mysql.com/doc/refman/8.0/en/binlog-replication-configuration-overview.html)是 MySQL 里的遗留机制，它把「从哪里续读」绑死在某台服务器上某个具体的 `(binlog 文件, 偏移量)`，一旦发生 failover 就失效，需要人工干预。从 MySQL v5.6.5（以及 MariaDB 10.0.2）起，有一种更可靠、且与拓扑无关的机制可用，它基于[全局事务标识符（GTID）](https://dev.mysql.com/doc/refman/9.7/en/replication-gtids-concepts.html)，允许在 failover 场景之后自动恢复复制。

* **（至少）72 小时的 binlog 保留：** MySQL CDC ClickPipes 只有在「包含它最后处理的 GTID 的那个 binlog 段尚未被 purge」时才可能恢复复制。我们观察到许多本可避免的不可恢复错误，原因都是 binlog 在故障场景或长时间暂停期间过早轮转，把管道恢复所需的那一段清掉了。至少 72 小时，能给一个 ClickPipe 足够的余量，在最坏的中断情况下恢复过来，或者在 ClickHouse 侧出现反压时撑过去——否则就只能强制做一次完整重同步。

> 💡 **译注**：为什么这两条要在**创建 Pipe 时**就校验，而不是运行期再提醒？因为 CDC 的可恢复性是一个**时间窗口**性质的问题：只有当「管道最后处理到的 GTID」仍落在源库尚未清理的 binlog 区间内，续读才成立。GTID 决定了「续读点能不能搬到新拓扑上」，binlog 保留时长决定了「那个续读点还在不在」。两者缺一，故障之后唯一的出路就是全量重新快照——而全量快照恰恰是对生产实例压力最大的操作。所以这不是两条风格建议，而是把「最坏情况下的恢复成本」前移到建链时的准入条件。

这两条要求在**创建 Pipe 时**都会被校验，因此你需要确保上游配置在你创建新 ClickPipe 之前已经匹配。如果你在某个活跃的 MySQL CDC ClickPipe 里用的还是基于文件位置的复制，我们强烈建议把它迁移到基于 GTID 的复制，并且新建 ClickPipe 时都采用新的 GTID 默认值。需要说明的是，配置 GTID **不会**影响仍在用遗留机制的已有管道；两者可以共存。

### 更好的可观测性，排障更容易

虽然这个连接器从一开始就完整集成进了 ClickHouse Cloud 的体验，但 CDC ClickPipes 在可观测性方面是欠发达的：调试一条慢速 CDC 管道，过去多少要靠猜，或者提一张支持工单去确认瓶颈是在上游的 MySQL、下游的 ClickHouse、还是在两者之间。

为了 GA，我们扩展了**内置指标与监控**，让它也报告**资源利用率**与**延迟**。以下指标现在可以在 ClickPipes UI 与 [ClickHouse Cloud 的 Prometheus 端点](https://clickhouse.com/docs/integrations/clickpipes/monitoring)里看到：

#### 资源利用率

现在你可以独立地排查这些场景：CDC ClickPipes 是否可能需要扩缩（*例如*在快照或流量尖峰期间）、排除「资源饱和」作为复制延迟的根因，以及其他基础排障流程。

![](https://clickhouse.com/uploads/mysql_cdc_sep2026_image3_pad20_transparent_1c4dcac882.png)

**CPU 使用率：** 该服务下所有 CDC ClickPipes 相对其配额消耗的核数，*或者说是 pull 与 push 进程此刻用了多少算力*。

**内存使用量：** 该服务下所有 CDC ClickPipes 相对其配额消耗的内存，*或者说是 pull 与 push 进程此刻占着多少 RAM*。

**网络接收带宽：** 管道上的入向吞吐，*或者说是每秒从源端拉取多少数据*。

#### 复制延迟

现在也更容易判断你的数据有多新鲜，以及复制延迟是在源端、ClickHouse 侧、还是两者之间。

![](https://clickhouse.com/uploads/mysql_cdc_sep2026_lag_pad20_transparent_fd16e11886.png)

**Source lag：** pull 进程落后 MySQL 实时 binlog 多少，*或者说是 MySQL 里发生变更到 ClickPipes 把它拉过来之间的时间*。
**Destination lag：** 拉过来的变更落到 ClickHouse 需要多久，*或者说是变更被拉取到它在目标端可查询之间的时间*。
**End-to-end lag：** 上面两个指标之和，*或者说是从 MySQL 中发生变更到它在 ClickHouse 中出现所需的总时间*。

### Terraform 与 OpenAPI 支持

ClickOps（*也就是*在用户界面里点按钮）对上手很有用，但真正管生产部署的团队需要 Terraform 这类标准工具，以安全、确定、可版本化的方式来创建和管理资源。与其他类型的 ClickPipes 一样，MySQL CDC ClickPipes 可以用 [Open API](https://clickhouse.com/docs/integrations/clickpipes/programmatic-access/openapi) 与 [Terraform](https://clickhouse.com/docs/integrations/clickpipes/programmatic-access/terraform)（[v3.14.0+](https://github.com/ClickHouse/terraform-provider-clickhouse/releases/tag/v3.14.0)）来管理。如果你想把已有的 ClickPipes 纳入源码管理，可以按[这篇博客](https://clickhouse.com/blog/terraform-ga#how-to-import-existing-clickpipes)里的步骤把这些资源导入你的 Terraform state。

---

让 MySQL CDC 连接器达到 GA 标准的工作，并不是每一件都能塞进一个漂亮的标题：从数据类型保真到各项更小的可靠性修复，团队投入了无数小时，才让这个连接器达到生产级与企业级。如果你好奇更细的粒度，我们建议你把 agent 指向 [PeerDB 仓库](https://github.com/PeerDB-io/peerdb)，那里有完整的变更概览。🤖

## 计价 {#pricing}

作为这次转变的一部分，MySQL CDC ClickPipes 的计费已于 **2026 年 9 月 1 日**起生效，并会体现在你 ClickHouse Cloud 账号的下一个计费周期里。这个连接器有一套可预测的、按数据量计价的模型，每个服务有一份固定的计算成本，由该服务下**任何类型**的所有 CDC ClickPipes 共享。MySQL CDC 连接器比使用第三方 ETL 工具**性价比高 5–10 倍**，这也体现了我们把 ClickPipes 做成连接 ClickHouse Cloud 与各类数据源的无缝、可负担选项的承诺。更多细节见 [ClickPipes 计费文档](https://clickhouse.com/docs/products/cloud/reference/billing/clickpipes/clickpipes-for-cdc)。

## MySQL CDC 连接器上手指南 {#getting_started_with_the_mysql_cdc_connector}

MySQL CDC 连接器对所有 **ClickHouse Cloud 服务层级**的新老客户开放。开始使用：在 ClickHouse Cloud 控制台进入 *Data Sources* 标签，配置你的 MySQL 或 MariaDB 数据库连接信息，就可以开工了！

<iframe width="768" height="432" src="https://www.youtube.com/embed/E-GLHehbn2I" frameborder="0" allowfullscreen></iframe>

分步说明、常见问题与坑，请看 [MySQL ClickPipes 文档](https://clickhouse.com/docs/integrations/clickpipes/mysql)。

---

## 准备加速 MySQL 数据上的分析？

现在就试用 MySQL CDC 连接器，体验与 ClickHouse Cloud——世界上最快的分析型数据库——完全托管、原生的集成体验。

[今天就试用 MySQL CDC 连接器](https://clickhouse.com/cloud/clickpipes/mysql-cdc-connector?loc=blog-cta-2759-ready-to-accelerate-analytics-on-mysql-data-try-the-mysql-cdc-connector-today&utm_blogctaid=2759)

---

## 总结

- **GA 的门槛是生产里程而不是功能数量**：超过 1PB 数据、数百个生产客户，是这次宣布正式可用的底气；代价是「为一个完全不同的源数据库新建连接器没有模板可套」。
- **快照默认就该是并行的**：自动从主键推断逻辑分区键（含字符串与 UUID），1TB 从单线程一天多变成 32 worker 约一小时；手动指定分区键不再是快照变快的前提。
- **两条硬性前置条件要提前在源库配置**：强制 GTID（让续读点在 failover 后仍有效）、binlog 至少保留 72 小时（让续读点还在），两者在创建 Pipe 时校验，不满足就建不起来。
- **延迟要分段看**：Source lag 指向源端或拉取侧，Destination lag 指向 ClickHouse 侧写入，End-to-end 是两者之和；配合 CPU/内存/网络接收带宽三项资源指标，可先排除「资源饱和」这条根因。
- **运维路径已经程序化**：Open API 与 Terraform provider v3.14.0+ 可管理 MySQL CDC ClickPipes，已有资源也能 import 进 state。
- **成本模型变了**：2026 年 9 月 1 日起计费，按数据量计价，计算成本按服务固定并由该服务下所有类型的 CDC ClickPipes 共享；官方口径是比第三方 ETL 便宜 5–10 倍，实际节省仍取决于数据量与管道数量。
