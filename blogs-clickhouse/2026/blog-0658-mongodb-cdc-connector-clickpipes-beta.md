# ClickPipes 的 MongoDB CDC connector 进入 Public Beta

> 原文标题：MongoDB CDC connector for ClickPipes is now in Public Beta
> 原文链接：https://clickhouse.com/blog/mongodb-cdc-connector-clickpipes-beta
> 发布日期：2026-01-13
> 原文作者：Marta Paes

---

## 核心要点

- ClickPipes 的 **MongoDB CDC connector** 从 Private Preview 进入 **Public Beta**，全服务等级均可使用。
- 新增**分片集群（sharded cluster）**与 **Amazon DocumentDB** 支持，覆盖从单副本集到多分片分布式部署的常见 MongoDB 拓扑。
- 连接侧补齐 **AWS PrivateLink**、**SSH tunneling** 和 **X.509 证书认证（mTLS）**，满足生产环境连入私有网络的要求。
- 重写了 initial snapshot 的批处理逻辑，改为按**未压缩数据大小**分批，解决大集合因 MongoDB 高 JSON 压缩比导致的 **OOM**。
- 复制链路基于 MongoDB 原生 **Change Streams**，落库到 ClickHouse **native JSON 类型**，官方给出的分析查询提速量级是 **100 倍**。
- Beta 期间 MongoDB CDC ClickPipes **不计费**，GA 前会提前通知用户核对用量。

## 导读

这篇文章宣布 ClickPipes 的 MongoDB CDC connector 结束 Private Preview、进入 Public Beta，并逐条列出这一轮补上的能力。Private Preview 期间团队跟几十家 early access 客户一起踩坑，结论集中在三件事上：拓扑要覆盖得够全（分片集群 + DocumentDB）、生产要连得进去（PrivateLink / SSH / mTLS）、大集合初始化要撑得住（新的分批逻辑防 OOM）。读完你能判断这套 connector 是否已经够格接你的 MongoDB 生产流量，以及 GA 之前还有哪些坑它尚未填。

---

具体来说：在 Private Preview 阶段与几十家 early access 客户合作之后，我们补上了**分片集群（sharded clusters）**和 **Amazon DocumentDB** 支持，提升了生产负载下的**可靠性**，并让**安全连接**私有部署的 MongoDB 变得更容易。

无论你是在做一次性迁移，还是持续复制业务数据用于分析，这个 connector 都能带来最高 **100 倍**的查询提速，同时不必自己维护一套定制管道。

> 现在就[注册 ClickHouse Cloud](https://console.clickhouse.cloud/signup)，试用 [ClickPipes 的 MongoDB CDC connector](https://clickhouse.com/cloud/clickpipes)！

这里引用一位客户的反馈：

> 用 ClickPipes 之前，我们靠好几个工具把 MongoDB 数据复制到 ClickHouse，其中很多都需要持续维护或者人工介入。换成 ClickPipes 里的 MongoDB connector 之后，这些问题都没了：初始配置很简单，配好之后就不需要再管。用 materialized view 让数据建模既灵活又容易演进。
>
> 总的来说，ClickPipes 大幅降低了运维负担，每天为分析负载复制数 TB 的业务数据，表现很好。—— [Rapidata](https://www.rapidata.ai)

## Public Beta 带来了什么

### 更广的平台兼容性

MongoDB CDC connector 最初只支持单个[副本集（replica set）](https://www.mongodb.com/docs/manual/core/replica-set-members/)。现在我们把支持扩展到了[**分片集群**](https://www.mongodb.com/docs/manual/core/sharded-cluster-components/)，任何规模的常见 MongoDB 拓扑都能复制——无论你跑的是单个副本集，还是数据分散在多个 shard 上的分布式部署。

我们还加上了对 **Amazon DocumentDB** 的兼容，这是一个与 MongoDB API 兼容的托管文档数据库服务。配置 DocumentDB 做 change stream 复制的逐步说明，见我们的[新集成指南](https://clickhouse.com/docs/integrations/clickpipes/mongodb/source/documentdb)。

### 安全连接选项

生产环境有一条硬要求：要能安全地连到私有网络里的 MongoDB 实例。现在创建 MongoDB ClickPipe 时，你可以同时配置 **AWS PrivateLink** 和 **SSH tunneling**。我们也加上了对 [X.509 证书认证](https://www.mongodb.com/docs/manual/core/security-x.509/)的支持，让 connector 和你的 MongoDB 部署之间可以走 **mutual TLS（双向 TLS）**。

> 💡 **译注**：PrivateLink、SSH tunnel、mTLS 这三件事解决的其实是三个不同层面的问题，容易混。PrivateLink 解决的是**网络可达性**——不把 MongoDB 暴露到公网，只让 ClickHouse Cloud 的 VPC 通过私有连接访问它；SSH tunnel 解决的是**同样的可达性问题但不需要云厂商配合**，代价是多一个跳板机的运维；mTLS 解决的是**身份验证**——不是「能连上」，而是「连上来的确实是你」。所以三者不是替代关系：数据库在私有子网里、又要求客户端证书校验时，PrivateLink 和 X.509 得一起用。

### 生产就绪

根据 Private Preview 的反馈，我们显著改进了可靠性和可观测性。connector 现在能更优雅地处理**数据类型的边界情况**（比如极大的浮点数、超出标准范围的日期），并用增强的错误分类去**自动重试瞬时失败**——这些失败以前会触发不必要的告警。

我们也优化了 initial snapshot 阶段：新的分批逻辑会更聪明地测量**未压缩数据大小**，从而**避免 out-of-memory（OOM）**。这解决了 early access 阶段我们在大规模部署上发现的最严重的运维问题：MongoDB 的 JSON 压缩比很高，在摄取超大集合时，批次解压后的大小会意外膨胀。

## 主要功能

除了 Public Beta 的上述改进，MongoDB CDC connector 还提供几项核心能力，目的是让 MongoDB 到 ClickHouse Cloud 的实时复制既可靠又有性能：

### 实时复制

connector 利用 MongoDB 原生的 [Change Streams](https://www.mongodb.com/docs/manual/changestreams/) 接口，以低延迟捕获所有文档变更，保证 MongoDB 与 ClickHouse Cloud 之间接近实时的同步。这个组合为需要同时具备运维灵活性和分析性能的现代应用提供了一套有力的架构，分析速度最高提升 100 倍——我们把它叫做 *Document Data Stack*。

![image1.png](https://clickhouse.com/uploads/image1_cba4cd460a.png)

让你的 MongoDB 集群专注于服务关键业务负载——包括高吞吐的 CRUD 操作和高效的文档查找；复杂分析查询、报表和 BI 负载则交给 ClickHouse Cloud，不影响上游性能。

### 高级 JSON 支持

为了保留 MongoDB 丰富的文档结构、做到高保真复制，connector 使用 ClickHouse 强大的[native JSON 数据类型](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)。这让半结构化数据上的分析查询**高性能**，同时**优化压缩、降低存储成本**。

### 全托管体验

connector 完全集成在 ClickHouse Cloud 的体验里：内置**指标与监控**让你看到复制健康状况，**详细日志**用于错误诊断和调试，支持**就地编辑 pipe**，等等。

## 接下来做什么

在走向 GA（General Availability）的过程中，我们聚焦于让 connector 更快、更灵活地支撑生产负载。

* **并行 snapshot 摄取：** 目前 connector 用单线程 snapshot 集合，初始 snapshot 阶段可能非常长。我们正在评估（逻辑上的）分区策略，以改善大集合的初始加载时间。

* **扁平化模式（Flattened mode）：** 我们会加一个选项，自动把文档的顶层字段映射到目标列。这样建模和查询复制过来的数据会更方便，同时保留 schema 演进能力。

* **OpenAPI 与 Terraform 支持：** 对于用 infrastructure as code 管理基础设施的团队，MongoDB ClickPipes 也会通过 Open API 和 Terraform 提供，与其他 ClickPipe 类型一致。

**关于计费：** GA 之前，MongoDB CDC ClickPipes 的使用**免费**。GA 发布前我们会提前通知客户，以便核对并优化 ClickPipes 用量。未来的成本可以参考 [Postgres CDC ClickPipes 的计费方式](https://clickhouse.com/docs/cloud/reference/billing/clickpipes)。

## 开始使用 MongoDB CDC connector

MongoDB CDC connector 面向新老 ClickHouse Cloud 客户开放，覆盖所有服务等级。开始使用：进入 ClickHouse Cloud 控制台的 *Data Sources* 标签页，填好 MongoDB 数据库的连接信息，就可以用了。逐步说明、常见问题和容易踩的坑，见 [MongoDB ClickPipes 文档](https://clickhouse.com/docs/integrations/clickpipes/mongodb)。

---

## 今天就来试用 MongoDB CDC connector

准备好加速 MongoDB 数据上的分析了吗？现在就试用 MongoDB CDC connector，体验与 ClickHouse Cloud——全球最快的分析数据库——原生集成的全托管方案。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-36-try-the-mongodb-cdc-connector-today-sign-up&utm_blogctaid=36)

---

## 总结

- **这一版的关键是补齐生产门槛**：分片集群、DocumentDB、PrivateLink / SSH / mTLS 三项连接能力，都是「能不能上生产」这一层的问题，而不是性能优化。
- **OOM 那个修复值得单独记住**：按未压缩大小分批，而不是按文档条数分批。只要源端有压缩，按条数算批次就是错的——这在任何 CDC 链路上都成立，而且很难在测试环境复现。
- **单线程 snapshot 是当前最大的已知短板**：并行 snapshot 还在评估阶段。如果你的集合是几百 GB 量级，初始加载时间会很难受，上线前要预期这一点。
- **默认走 native JSON，灵活性优先于便利性**：文档原样落进一个 JSON 列，schema 演进不受影响，但扁平化和字段抽取的活得你自己干；自动扁平化要等 GA 之后。
- **Beta 期间免费，但别把它当长期成本模型**：官方建议参考 Postgres CDC ClickPipes 的计费方式估算，说明 GA 之后大概率按数据量计费。
