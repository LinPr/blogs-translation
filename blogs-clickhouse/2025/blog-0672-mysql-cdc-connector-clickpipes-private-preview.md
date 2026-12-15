# ClickPipes 的 MySQL CDC 连接器进入私有预览

> 原文标题：MySQL CDC connector for ClickPipes is now in Private Preview
> 原文链接：https://clickhouse.com/blog/mysql-cdc-connector-clickpipes-private-preview
> 发布日期：2025-04-09
> 原文作者：Sai Srirampur

---

## 核心要点

- ClickPipes 新增 [MySQL](https://www.mysql.com/) Change Data Capture（CDC）连接器，进入**私有预览**：几次点击即可把 MySQL 复制到 ClickHouse Cloud，同时支持**持续复制**与**一次性迁移**。
- 源端位置不限：云上（RDS、Aurora、CloudSQL、Azure 等）或自建环境都可以。
- 首次全量（Backfill）可把**数百张表、TB 级**存量数据在**一天内**迁完，并行线程数可配；后续增量复制包括全部 DML（INSERT/UPDATE/DELETE），延迟可**低至数秒**。
- 支持 MySQL 原生特性：**JSON、向量类型、无符号整数、地理空间类型**；复制模式同时支持**基于 GTID** 与**基于 binlog 文件位置（POS）**。
- 兼容 **MySQL 8.0.1 及以上所有版本**；支持表级/列级过滤（例如排除 PII）、DDL 变更（ADD COLUMN、DROP COLUMN）自动同步、以及**零停机**地就地编辑已有 Pipe。
- 企业级接入方式：SSH tunnel、AWS PrivateLink、IP 白名单；内置指标、日志、监控与高可用由托管服务承担。私有预览**完全免费**。

## 导读

这是 ClickPipes MySQL CDC 连接器开放私有预览的公告。它回答的是「已经在 MySQL 上跑交易负载、但分析查询越来越吃力的团队，怎样把分析搬到 ClickHouse 而不自己维护 ETL」。给出的方案是 ClickHouse Cloud 内置的 ClickPipes 直接读 MySQL binlog，免掉外部 ETL 的部署与运维成本，底层由开源项目 PeerDB 驱动。文章列了十项能力清单，其中最能决定适用性的三条是：TB 级存量一天内迁完、增量延迟低至数秒、以及表级/列级过滤能把 PII 挡在链路之外。需要注意的是它仍是**私有预览**，需要申请、可能排队；表内并行回填也在计划中而尚未提供。

---

今天，我们很高兴宣布 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 里的 [MySQL](https://www.mysql.com/) Change Data Capture（CDC）连接器进入私有预览！这让客户只需几次点击就能把 MySQL 数据库复制到 [ClickHouse Cloud](https://clickhouse.cloud/)，并利用 ClickHouse 做极快的分析。无论你的 MySQL 跑在云上（RDS、Aurora、CloudSQL、Azure 等）还是自建环境，都可以用这个连接器做持续复制或一次性迁移。

整个体验通过 ClickPipes——ClickHouse Cloud 内置的摄取服务——原生集成进 ClickHouse Cloud。这省掉了对外部 ETL 工具的需求，而那些工具往往既昂贵，配置与管理又要投入大量精力。这个连接器由 [**PeerDB**](https://github.com/PeerDB-io/peerdb) 驱动，那是 ClickHouse 完全开源的一个数据库复制项目——所以不存在 lock-in，其价值同样延伸到自建 ClickHouse 的用户。

[**你可以通过这个链接注册私有预览。**](https://clickhouse.com/cloud/clickpipes/mysql-cdc-connector)

几个月前我们上线了 Postgres CDC 连接器——它的采用率增长很快——之后客户对为 MySQL 数据源提供类似能力的需求非常强烈。这些反馈我们都听到了，现在就在 ClickPipes 里推出 MySQL 连接器。

<iframe width="768" height="432" src="https://www.youtube.com/embed/9d8EMVHrKkc?si=iSdrgQpS25AnTMKB" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

## 专为 MySQL 与 ClickHouse 打造

ClickPipes 的关注点一直是质量而非数量，所以我们添加的每个连接器都是按可规模化来建的。MySQL CDC 连接器也是一样——它被设计成能处理 TB 级数据，提供极快的性能，复制延迟可低至几秒。它支持 MySQL 原生特性，包括 JSON 与向量类型的复制，也支持灵活的复制模式，包括基于 GTID 与基于 binary log 位置（POS）两种选项。

## 关键特性

[MySQL CDC 连接器](https://clickhouse.com/docs/integrations/clickpipes/mysql)内置了一整套特性，让从 MySQL 到 ClickHouse Cloud 的复制易于启动与管理。以下是关键能力清单：

* **极快的首次加载（Backfill）：** 一天之内把数百张 MySQL 表里的 TB 级存量数据迁移到 ClickHouse。你可以配置并行线程数，同时迁移多张表。我们计划很快支持表内并行——用多个线程迁移单张大表。

* **持续复制（CDC）：** 首次加载之后，持续把变更——包括全部 DML 操作（INSERT、UPDATE、DELETE）——从 MySQL 复制到 ClickHouse，延迟可**低至几秒**。

* **表级与列级过滤：** 只选择性地复制你需要的表和列——这有助于降低传输与存储开销，同时满足合规与隐私需求，例如排除 PII。

 ![tableselector (1).png](https://cms.clickhouse-dev.com:1337/uploads/tableselector_1_ca659eded9.png)

* **Schema 变更：** 在 CDC 过程中自动同步 schema 变更，包括 MySQL 上的 ADD COLUMN、DROP COLUMN 这类 DDL 命令。

* **灵活的复制模式：** 连接器依赖 MySQL 的 binary log 做复制，同时支持基于文件位置（POS）与基于 GTID 两种模式。

* **原生数据类型支持：** 完整支持 MySQL 原生数据类型——包括向量、无符号整数、地理空间类型、JSON 等。

* **MySQL 版本兼容性：** 支持 MySQL 8.0.1 及以上的所有版本。

* **就地编辑：** 修改已有的 MySQL CDC Pipe 来新增表、调整同步间隔（数据新鲜度）或更新配置——全部无需停机。

![editsettings (1).png](https://cms.clickhouse-dev.com:1337/uploads/editsettings_1_debffc96f2.png)

* **企业级安全：** 通过 SSH 隧道、AWS PrivateLink 与基于 IP 的访问控制，安全连接 MySQL 源端。

* **内置指标与监控：** 一套完全托管的复制方案，自带监控、指标、日志与高可用——省掉团队的运维负担。

![metrics (1).png](https://cms.clickhouse-dev.com:1337/uploads/metrics_1_523cd3d942.png)

## 如何注册私有预览？

你可以填写[本页面的表单](https://clickhouse.com/cloud/clickpipes/mysql-cdc-connector)来注册私有预览。我们的团队会在几天内联系你，并与你紧密配合提供早期访问。考虑到预期需求，可能会有小幅延迟，但我们会确保尽快与你取得联系。

> 💡 **译注**：为什么复制模式里要提供 GTID 与 POS 两套选项？POS 模式记录的是「某个 binlog 文件的某个偏移量」，一旦主库切换或文件被 purge，这个坐标在新的拓扑上就没有意义，续读只能靠人工干预；GTID 是全局唯一的事务标识，与具体服务器和文件无关，所以能在 failover 之后自动续上。这里的「灵活」是兼容性妥协——老实例可能没开 `gtid_mode`，因此两者都留着；但在生产上 GTID 才是应该优先选的那一个。

私有预览不产生任何费用，完全免费。这是一个亲身体验 ClickHouse Cloud 原生 MySQL 集成、并直接影响路线图的好机会。期待你的加入！

---

## 总结

- **定位清晰**：这是 ClickHouse Cloud 内置摄取服务 ClickPipes 的第 2 个 CDC 连接器（继 Postgres 之后），免掉外部 ETL 的部署与维护成本。
- **两个阶段各有卖点**：存量靠可配并行线程的回填，数百张表、TB 级数据一天内迁完；增量靠读 binlog 覆盖全部 DML，延迟低至数秒。
- **过滤与 DDL 是生产准入点**：表级/列级过滤能把 PII 挡在链路之外，ADD/DROP COLUMN 自动同步避免源端演进后 schema 漂移；这两条往往决定能不能上生产，而不是速度。
- **接入与运维由托管层承担**：SSH 隧道、AWS PrivateLink、IP 白名单覆盖安全边界；指标、日志、监控与高可用是内置的，不需要自建监控栈。
- **边界要看清**：私有预览需申请、可能排队，能力与行为仍会变；表内并行（单张大表多线程）尚未提供，超大单表的回填时间要按单线程估算。
- **没有 lock-in**：复制引擎 PeerDB 是开源的，自建 ClickHouse 也能用同一套逻辑。
