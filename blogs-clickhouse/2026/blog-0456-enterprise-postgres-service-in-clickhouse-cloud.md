# 在 ClickHouse Cloud 中构建企业级 Postgres 服务

> 原文标题：Building an enterprise Postgres service in ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/enterprise-postgres-service-in-clickhouse-cloud
> 发布日期：2026-02-20
> 原文作者：Sai Srirampur

---

## 核心要点

- **跨 AZ 高可用**支持最多 **2 个同步备库**，采用[基于 quorum 的流复制](https://www.postgresql.org/docs/current/runtime-config-replication.html#GUC-SYNCHRONOUS-STANDBY-NAMES)：至少 1 个备库确认即视为写入成功；对成本敏感但也需要 HA 的负载可选 **1 个跨 AZ 备库**。
- HA 备库**不对外提供读流量**——读请求会与 WAL 回放抢资源、拉大复制延迟，还会干扰主库的 VACUUM 与膨胀控制；要读扩展就用**单独的只读副本**。
- CDC 内置**故障转移安全的复制槽**：主库切换、维护或扩缩容后复制槽仍在，不必重建、不必全量重同步；引擎是 ClickPipes/PeerDB。
- 备份用 **WAL-G**（含常驻的 `wal-g` daemon）做全量备份 + 持续 WAL 归档，支持 **PITR**（默认保留 **7 天**）与 **fork**。
- 安全上每个 Postgres 集群跑在**专属隔离 VPC** 里，传输层 TLS、静态数据 **AES-256**，另有 IP allow-listing 与 Private Link；内置 **10+ 核心指标**覆盖系统与数据库两类信号。
- 路线图包括支持 GCP、把复制延迟压到**亚秒级**的 CDC v2、Query Performance Insights（QPI）、存储自动扩缩、OpenAPI/Terraform 等。

## 导读

这篇文章回答的是：当 ClickHouse 要把 Postgres 也纳入托管版图时，一个「企业级」的 Postgres 服务到底需要具备哪些能力。文章按可靠性、备份、安全、可观测性四条线展开，几乎每一条都给出了这里有意为之的取舍——比如 HA 备库坚决不接读、复制槽要能跨故障转移存活。最值得注意的两个设计是：用 quorum 同步复制来同时满足强持久性和可接受的提交延迟，以及用独立 VPC 换取硬隔离。读完你会清楚这套服务的能力边界在哪，以及它为什么把「读扩展」交给另一个产品形态。

---

在构建 [Postgres managed by ClickHouse](https://clickhouse.com/cloud/postgres)——一个由 NVMe 支撑、与 ClickHouse 原生集成的 Postgres 服务——的过程中，我们的最高优先级（P0）是交付一个始终可用、可靠、且运行状态可观测的托管 Postgres 产品。我们认为这是 OLTP 负载的基本门槛！

基于这个愿景，我们一直在大量投入最先进的能力，确保客户获得企业级的 Postgres 体验。在这篇文章里，我们会重点介绍过去几个月发布的几项关键特性，并预览路线图上为继续增强平台成熟度与企业就绪度所做的规划。让我们开始吧！

## 跨 AZ 高可用

Postgres managed by ClickHouse 支持最多两个分布在不同可用区的同步备库，保护你免受节点、机架甚至整个 AZ 故障的影响。配置 2 个备库时，我们采用[基于 quorum 的流复制](https://www.postgresql.org/docs/current/runtime-config-replication.html#GUC-SYNCHRONOUS-STANDBY-NAMES)：只要至少有一个备库确认，写入即被确认。这提供了很强的持久性保证，同时又不至于让每一次提交都背上延迟税。发生故障时，故障转移是自动的，会以最小干扰提升一个备库为主库。

![quorum-based streaming replication](https://clickhouse.com/uploads/552707022_938b77d4_1c8d_4fae_ab97_c0ed6edacee2_92b4642245.jpg)

对于成本敏感、需要高可用但又不属于 tier 0 的负载，你可以灵活选择 1 个跨 AZ 备库。它使用同步复制来提供很强的可用性，但容错能力弱于双备库的 quorum 配置。

> 一个重要的架构细节：我们的 HA 备库不对外提供读访问，这是为了把「故障转移就绪度」和「数据持久性」置于「顺手做读扩展」之上。

HA 备库严格保留给故障转移，不暴露给读流量。备库上的读流量会与 WAL 回放竞争资源，拉大复制延迟，并可能推迟故障转移的就绪时间。副本上长时间运行的查询还会干扰主库上的 VACUUM 与膨胀控制。我们通过让备库只服务 HA 来避开这些取舍。如果你需要读扩展，**我们提供了专门为此设计的独立只读副本**。

> 💡 **译注**：这里把「备库不接读」写成架构约束而不是配置开关，是因为两件事在同一台机器上会互相伤害。一是延迟：备库要持续回放主库的 WAL，一旦有重查询抢走 I/O 与 CPU，回放就落后，而复制延迟直接决定故障转移时丢多少数据。二是就绪度：备库必须随时能接管，若此时还挂着一批长查询，切换就得等它们结束或者被强杀。更隐蔽的是第三点——长查询持有的快照会阻塞主库的 VACUUM 回收旧版本行，导致表膨胀。所以「HA 副本」和「只读副本」在工程上是两个不同的角色，混用省下的机器钱，往往要在故障当天还回来。

{{< figure src="/images/posts/clickhouse/blog-0456-enterprise-postgres-service-in-clickhouse-cloud/01-flow.svg" caption="托管 Postgres 的写入路径：提交只需在 quorum 内被备库确认，WAL 另由 WAL-G 持续归档以支撑 PITR 与 fork，复制槽则把变更送进 ClickPipes。" >}}

## 可靠的 CDC 到 ClickHouse（故障转移安全的复制槽）

该服务内置与 ClickHouse 的原生集成，自带变更数据捕获（CDC），可以把事务数据持续复制进 ClickHouse 做实时分析。这个集成由 ClickPipes/PeerDB 驱动——一个经受住考验、支撑着数百家 Postgres 客户的复制引擎。

> 该服务一项独特的可靠性特性是内置的故障转移复制槽，可避免主库故障转移后的重新同步。

在大多数托管 Postgres 服务里，逻辑复制槽绑定在主实例上。在高可用故障转移、维护事件或扩缩容操作期间，这些槽可能丢失，或者需要人工重建，从而中断 CDC 管道，并可能被迫做全量重同步。

Postgres by ClickHouse 在把数据同步到 ClickHouse 时，内置了故障转移复制槽的基础设施。这些槽在 HA 故障转移和扩缩容操作后依然保留。因此当主库发生变化时，CDC 管道无需人工干预、也无需重建复制槽就能继续运行，从而降低大型数据库上昂贵的重同步风险。

## 备份、PITR 与 Fork

高可用保护你免受基础设施故障影响。备份保护你免受其他一切影响。

每个 Postgres 服务都包含**自动备份**，支持**时间点恢复（PITR）**和 **fork**。我们使用 **WAL-G**——一个被广泛采用的开源工具——来做全量基础备份，并把 WAL 持续归档到对象存储（兼容 S3）。WAL-G 针对全量备份与恢复、以及 WAL 归档与取回都做了并行化的良好调优，以满足大规模负载的高吞吐需求。我们还使用 [`wal-g` daemon](https://github.com/wal-g/wal-g/blob/master/docs/PostgreSQL.md#daemon)，因为它以常驻进程方式运行，消除了每个 WAL 进程的启动开销，并能在持续的写入压力下实现高效、低延迟且可靠的 WAL 传输。

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/backups_e_4d72767073.mp4" type="video/mp4" />
</video>

持续的 WAL 归档让你可以在保留窗口内（默认 7 天）把数据库恢复到精确的某个时间点，而不仅限于最后一个快照。Fork 建立在同一机制之上。你可以从任意恢复点创建一个新的 Postgres 服务，从而轻松测试迁移、调试问题或做数据回填，而不影响生产环境。

与高可用一起，备份提供了第二层保护：不只覆盖基础设施故障，也覆盖人为错误和应用缺陷。

## 零妥协的安全

Postgres managed by ClickHouse 在网络访问、加密与隔离三方面都按实用、生产级的安全控制来设计。

> 一个关键的架构差异点是：**每个 Postgres 集群都运行在自己专属的、隔离的 VPC 内。**

这在客户环境之间提供了硬性的网络层隔离，没有共享运行时，也没有跨数据库干扰。结果是强大的爆炸半径遏制能力和更低的多租户风险。许多托管数据库服务依赖带共享网络层的容器编排平台，而我们为每个集群供给专属环境，默认就提供更高等级的隔离。

![dedicated, isolated VPCs](https://clickhouse.com/uploads/552707023_277c2c51_35a9_4343_9a77_77ee0d1edca1_14eec91d6a.jpg)

在网络层，可以用 [IP 允许列表](https://clickhouse.com/docs/cloud/managed-postgres/security#ip-whitelisting)限制访问，确保只有经过批准的应用服务器、VPN 端点、跳板机或 CI/CD 系统能连接数据库。

所有数据在传输中和静态时都[加密](https://clickhouse.com/docs/cloud/managed-postgres/security#encryption)。客户端连接用 TLS（SSL）保护，以防截获与中间人攻击。加密连接可以被强制要求，对于需要更强认证保证的环境，还可以使用基于证书的客户端验证。静态数据——包括 NVMe 存储，以及用于备份和 WAL 归档的对象存储——使用 **AES-256** 加密，这是被各云厂商广泛采用的行业标准算法。加密密钥由底层云基础设施安全托管。

对于需要更强网络隔离的环境，[Private Link 支持](https://clickhouse.com/docs/cloud/managed-postgres/security#private-link)可以在你的 VPC 与 Postgres 服务之间建立私有连接，确保数据库流量不经过公网。

## 监控

Postgres 服务自带开箱即用的指标，可同时观察系统健康与数据库性能。目前它包含 **10+ 核心指标**，让你可以监控 CPU 使用率、内存消耗、磁盘 I/O、存储增长和网络流量，以及 Postgres 特有的信号，比如连接数、事务吞吐、缓存命中率、行活动和死锁。

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/monitoring_e_47a46f2b86.mp4" type="video/mp4" />
</video>

我们正在积极扩展运行可观测性，包括 Query Performance Insights 和更全面的日志。

## 展望

在**通过结合 Postgres 与 ClickHouse，为 OLTP 和 OLAP 交付统一数据栈这一愿景**下，提供企业级体验是理所当然的！

未来几个季度，我们会继续在可靠性、性能和运维深度三方面提升平台的企业就绪度。其中几项特性包括：支持更多云厂商（GCP）、把复制延迟压到接近亚秒级的 CDC v2，以及用于更深入观察查询行为与数据库内部机制的 Query Performance Insights（QPI）。

我们也在投入核心平台能力，例如存储自动扩缩、面向 IaC 的 OpenAPI 与 Terraform 支持、一键全托管的 Postgres-to-Postgres 迁移、更好的运维可见性（例如扩缩容进度）、内置的直观 SQL 控制台等等。

敬请期待。

---

## 试用 Postgres managed by ClickHouse

ClickHouse + Postgres 已成为可扩展应用的统一数据栈。随着 Managed Postgres 在 ClickHouse Cloud 中可用，这个组合是第一天就该定下的决策。

[获取访问权限](https://clickhouse.com/cloud/postgres?loc=blog-cta-71-try-postgres-managed-by-clickhouse-get-access&utm_blogctaid=71)

---

## 总结

- **HA 备库不做读扩展是刻意的取舍**：备库要随时能接管主库，任何读负载都会污染它的就绪度（WAL 回放被打断、复制延迟上升、影响主库 VACUUM）。要读扩展就单独加只读副本，别混用。
- **quorum 同步复制解决了「要么慢、要么不安全」的两难**：两个同步备库时只需一个确认就返回，单备库故障不影响写入；同时通过备库数量控制容错级别，给成本敏感负载留了「1 个跨 AZ 备库」的中间档。
- **故障转移安全的复制槽是 CDC 场景的关键差异点**：传统托管服务的复制槽绑在主实例上，一次 failover 就可能要重做全量同步。槽能跨故障转移保留，意味着大库不会动不动就重来一遍。
- **备份与 HA 覆盖的是不同故障域**：HA 防基础设施故障，备份防人为失误与应用缺陷。WAL-G 的常驻 daemon 模式是为了在高写入量下不产生每 WAL 进程的启动开销。
- **独立 VPC 是硬隔离而非软隔离**：每个集群一套专属网络环境，没有共享运行时，爆炸半径更小；代价是资源开销更高，这也是它作为「企业级」卖点的原因。
- 选型时要看清单：需要读扩展 → 只读副本；需要亚秒级 CDC → 等 CDC v2；需要跨云 → 目前只有 AWS，GCP 在路线图上。
