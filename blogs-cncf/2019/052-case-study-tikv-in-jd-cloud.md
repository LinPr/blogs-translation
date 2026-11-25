# 案例研究：JD Cloud 中的 TiKV

> 原文标题：Case study: TiKV in JD Cloud
> 原文链接：https://www.cncf.io/blog/2019/11/26/case-study-tikv-in-jd-cloud/
> 发布日期：2019-11-26
> 原文作者：Can Cui（京东云基础设施专家）

---

## 核心要点

- JD Cloud 的对象存储 OSS 原先用 MySQL 存元数据，业务增长后单桶对象数暴涨，桶从 4 个重划到 400 个，rehash 与再均衡极其麻烦，且 MySQL 容量有上限、无法水平扩展。
- 最终选型是 TiKV：全局有序 key-value、可水平扩展、代码比 TiDB server 简单便于二次开发，且已是 CNCF 孵化级项目。
- 迁移策略是「双写 + 每日静态化比对」：生产数据全量开双写，历史数据置只读后迁入 TiKV，每天把前一天增量静态化并与 MySQL 逐条比对。
- 生产现状：部署 10+ 个 TiKV 集群，单集群峰值 QPS 4 万（读写各半），最大集群 200 亿+ 行、50 万+ Region，延迟约 10 毫秒。
- 下一阶段三件事：把容灾从应用层下沉到 TiKV 层、用更大更便宜的磁盘降本、优化 Region 调度以应对数据暴涨。

## 导读

这篇案例回答的是「元数据量涨到百亿行、还会涨到万亿行时，存储底座该怎么换」。JD Cloud 的 OSS 最初沿用业界常见的 MySQL + 哈希分桶方案，问题不在性能而在增长不可预期：桶数从 4 个一路重划到 400 个，每次都要 rehash 与再均衡。文章完整记录了从痛点、选型、测试到 MySQL→TiKV 迁移的每一步，包括双写、流量三段切换与每日数据校验的具体做法。读完你能拿到一份可复用的「分布式 KV 替换单机 MySQL」迁移检查表，也能看清 TiKV 里 Store / Region / Raft group / PD 这几个概念的实际分工。

---

[JD Cloud](https://www.crunchbase.com/organization/jd-cloud) 是一个全服务云计算平台和一体化云服务提供商。和 Microsoft Azure 一样，我们提供从基础设施建设、战略咨询到业务平台开发与运维的全套云计算服务。截至 2018 年 11 月，我们已在 120 多个云计算产品和服务上完成技术创新，注册用户超过 33 万。2018 年，全球知名研究与咨询机构 Forrester 从产品能力、战略布局、市场表现等因素出发对我们进行评估，认定 JD Cloud 为「[Strong Performer](https://www.jdcloud.com/en/news/detail/376)」。

我们的[对象存储服务](https://www.jdcloud.com/en/products/object-storage-service)（OSS）面向企业和个人开发者提供高可用、低成本、强安全的云存储服务。此前我们用 MySQL 存储 OSS 元数据，但随着元数据快速增长，单机 MySQL 已无法满足存储需求——我们预期未来会达到 1000 亿甚至 1 万亿行。面对不断飙升、前所未见的数据量，我们遇到了严峻挑战。

本文会深入讲 [TiKV](https://tikv.org/)（一个开源分布式事务型 key-value 数据库）如何用简单且可水平扩展的架构，帮我们管住海量 OSS 元数据。我会说明为什么选 TiKV、我们怎么用它，以及对未来计划的一些思考。

## 我们的痛点

JD Cloud 的 OSS 提供文件上传、存储、下载、分发、在线处理等完整能力。我们的目标是为用户提供安全、稳定、海量、便捷的对象存储服务。

本节详细讲讲我们在存储 OSS 元数据时遇到的挑战，以及为重新设计元数据存储系统所做的探索。

### 数据快速增长带来的挑战

如下图所示，我们此前用 MySQL 存储 OSS 元数据（例如图片大小）。元数据按 bucket 分组，bucket 类似命名空间。

*基于 MySQL 的原始 OSS 元数据存储系统*

很多同类系统都采用这种设计。但面对元数据随业务暴涨，我们被以下问题困扰：

**单个 bucket 内的对象数预期会变得极大。**

我们预计单个 bucket 内的对象数会增长到很大规模，并认为基于哈希的分片加扫描合并可以解决这个问题。

**单个 bucket 内的对象数** ***出乎意料地*** **快速增长。**

早期我们的元数据很少，可能只需要 4 个 bucket 就够了。但随着业务发展，元数据以远超预期的速度激增，于是我们不得不把元数据重新划分到 400 个 bucket 中。

这种情况下我们必须 rehash 并再均衡数据，而数据 rehash 的过程非常复杂、非常麻烦。

**此前元数据存储系统的容量有限，且无法水平扩展。**

我们希望元数据存储数据库可以无限扩展，比如容纳 1000 亿甚至 1 万亿行数据。但事实并非如此。

{{< figure src="/images/posts/cncf/052-case-study-tikv-in-jd-cloud/01-compare.svg" caption="旧方案把「能存多少」押在分桶数量上，桶数一改就要 rehash 全量数据；TiKV 把「能存多少」交给 Region 自动分裂与调度，加机器即可扩容，这正是 JD Cloud 换存储底座的根本动机。" >}}

### 我们的探索

为解决上述困难，我们按下图重新设计了元数据存储系统：

*重新设计 OSS 元数据存储系统*

该方案的核心技术是让尽可能多的数据变成静态数据，因为静态数据容易存储、迁移和切分。每天我们把前一天写入的数据置为静态，并把静态数据合并进历史数据。

然而如下图所示，这个方案有两个问题：

- 数据分布复杂，难以管理。
- 数据调度不灵活，系统维护更难。

*元数据存储系统的复杂性*

于是我们开始寻找新方案：一个**全局有序的 key-value** 存储，具备**大容量**与**弹性扩展**能力。最终我们找到了 TiKV，事实证明它与海量数据存储场景完美匹配。

> 💡 **译注**：为什么这里反复强调「全局有序」？哈希分桶的 key 在物理上被打散到不同实例，范围扫描（比如列出某个前缀下的全部对象）只能退化成「扫所有桶再合并」，所以每次调整分片都要 rehash 全量数据。全局有序的 KV 把 key 按范围切成 Region，前缀查询天然落在相邻 Region 上，扩容时只需搬 Region、不需要重算所有 key 的落点——这就是「分片变化不再触发全量 rehash」的原因。

## TiKV 是什么

TiKV 是一个分布式事务型 key-value（KV）数据库，最初由 [PingCAP](https://pingcap.com/en) 创建，用来配合 [TiDB](https://en.wikipedia.org/wiki/TiDB)——一个开源、兼容 MySQL 的 NewSQL HTAP（混合事务/分析处理）数据库。

作为[云原生计算基金会](https://en.wikipedia.org/wiki/Linux_Foundation#Cloud_Native_Computing_Foundation)（CNCF）的孵化中项目，TiKV 定位是充当统一的分布式存储层。TiKV 擅长处理海量数据，可支撑 PB 级部署、跨越万亿行。

TiKV 与 [etcd](https://etcd.io/) 等其他 CNCF 项目技术互补——etcd 适合小容量元数据存储；你也可以用[无状态查询层](https://tikv.org/docs/3.0/reference/query-layers)来扩展 TiKV，让它支持其他协议。

### TiKV 架构

TiKV 的整体架构如下图所示：

TiKV 与客户端相连。要理解 TiKV 如何工作，需要先弄清几个基本术语：

- Store：一个 store 指一个 tikv-server 实例，作为集群中的存储节点。每块磁盘上可以有一个或多个 store。
- Region：Region 是数据移动的基本单位，通过 [Raft 协议](https://raft.github.io/)做复制。每个 store 内有许多 Region，每个 Region 会被复制到若干节点上。
- Raft group：Raft group 由同一个 Region 在不同节点上的副本组成。
- Placement Driver（PD）：PD 负责在不同 TiKV 节点之间调度数据负载均衡。

{{< figure src="/images/posts/cncf/052-case-study-tikv-in-jd-cloud/02-flow.svg" caption="写请求只落在某个 Region 的 leader 上，leader 把日志并发复制给同 group 的其他副本，多数派确认后才算提交。PD 不在这条通路上——它只决定 leader 归属、以及 Region 该不该拆或搬到别的 store。" >}}

### TiKV 的特性

TiKV 具备以下[特性](https://tikv.org/docs/3.0/concepts/features/)：

- [跨地域复制](https://tikv.org/docs/3.0/concepts/architecture)
- [水平扩展](https://tikv.org/docs/3.0/concepts/architecture)
- [一致的分布式事务](https://tikv.org/docs/3.0/concepts/architecture)
- [Coprocessor 支持](https://tikv.org/docs/3.0/concepts/architecture)
- [自动分片](https://tikv.org/docs/3.0/concepts/architecture)
- [Region 均衡](https://tikv.org/docs/3.0/concepts/architecture)
- [动态成员变更](https://tikv.org/docs/3.0/concepts/architecture)
- [滚动在线升级](https://tikv.org/docs/3.0/concepts/architecture)
- [丰富的指标集](https://tikv.org/docs/3.0/concepts/architecture/)
- [灵活的 API](https://tikv.org/docs/3.0/concepts/architecture)

## 为什么我们选择 TiKV

在调研了众多数据库产品之后，我们选择 TiKV，因为它有以下优势：

- TiKV 支持全局有序的 key-value 存储，且易于水平扩展，满足我们 OSS 的元数据存储需求。
- 经过严格测试，TiKV 表现出色，满足了我们应用的性能要求。
- TiKV 拥有活跃的社区，[文档](https://tikv.org/docs/3.0/concepts/overview/)完整，生态[工具](https://tikv.org/docs/3.0/reference/tools/introduction/)齐备。
- TiKV 是 CNCF 的[孵化级托管项目](https://www.cncf.io/blog/2019/05/21/toc-votes-to-move-tikv-into-cncf-incubator/)，迭代快速，功能仍在快速开发中。
- 相比 TiDB server 的代码，TiKV 的代码更简单，我们可以按自身需求进一步开发 TiKV。

除上述优势外，TiKV 还通过了我们的一系列测试：

- **功能测试**。我们测试 TiKV 的主要功能是否满足应用需求。
- **性能测试**。我们测试每秒查询数（QPS），以及平均、90 分位、99 分位查询延迟是否理想。
- **故障注入测试**。专注数据存储的工程师更关注异常条件下系统的行为，而不是性能指标；此外分布式存储比单机存储更复杂。因此我们模拟了各种机器、磁盘、网络故障，甚至随机组合这些故障，在系统中触发异常，以检验系统行为。
- **预发环境测试**。在大规模把 TiKV 部署到生产环境之前，我们先在一批不太重要的生产应用上运行 TiKV，收集了一批可优化的问题。

测试结果表明 TiKV 满足我们对系统性能与安全的要求。随后我们按下图把 TiKV 应用到 OSS 元数据存储系统中：

*基于 TiKV 的 OSS 元数据存储系统*

## 从 MySQL 迁移数据到 TiKV

很多 TiDB 用户有过从 MySQL 迁移到 TiDB 的经验，但迁移到 TiKV 的案例少得多。我们从 MySQL 到 TiKV 的数据迁移中获得了一手经验。

本节介绍我们如何把数据从 MySQL 迁移到 TiKV，包括迁移策略、流量切换流程，以及如何校验数据。

### 数据迁移策略

下图展示了我们的数据迁移策略：

*数据迁移策略*

该策略的要点如下：

- 为保证数据安全，我们为所有生产数据启用了双写缓冲（doublewrite buffer）。
- 我们把存量数据置为只读并迁移到 TiKV。迁移期间，增量数据直接写入 TiKV。
- 每天我们把前一天产生的增量数据置为静态，将 TiKV 中的这份数据与 MySQL 中的比对以做数据校验。如果某次双写失败，我们会以 MySQL 中的数据为准。

> 💡 **译注**：为什么「静态化」是这套迁移方案的关键？只有数据不再变动，比对才有确定结论——否则一边扫 TiKV 一边扫 MySQL，期间又有新写入，差异到底来自丢失还是来自时间窗，无法区分。把当天增量冻结成一份不可变快照再比对，等于把「在线迁移」这个连续问题切成一堆「离线对账」的离散问题，出错就能定位到具体哪一天、哪条 key。

### 流量切换

整个流量切换过程分三步：

1. **把存量流量切到 TiKV，并校验读。**

为了切换存量流量，我们把存量数据置为静态，以简化数据迁移、数据比对和回滚流程。

2. **把增量流量切到 TiKV，并校验读写。**

为了切换增量流量，我们把增量数据双写到 TiKV 和 MySQL。一旦出现异常，就把应用回滚到 MySQL，这不会影响线上应用。

3. **在确认 TiKV 中的数据无误后，下线 MySQL。**

TiKV 在测试环境中表现优异，因此在双写期间我们直接把 TiKV 当作主库使用。

### 数据校验

数据校验中最棘手的是增量数据，因为增量数据每天都在变化。于是我们决定把数据双写到 TiKV 和 MySQL，每天把增量数据置为静态，再用 TiKV 中的数据与 MySQL 中的数据比对，确认 TiKV 中的数据可靠（无丢数据、无不一致）。

不过这种情况下可能遇到一个问题：写 TiKV 成功，但写 MySQL 失败。两次写入在不同事务中执行，因此不一定同时成功或同时失败，尤其在读写频繁时。遇到这种情况，我们会查看应用层的操作记录，判断问题出在 TiKV 还是应用层。

## 应用现状

目前 TiKV 已是我们 OSS 元数据存储应用的主数据库，我们计划在 2019 年底下线 MySQL。

当前应用状态如下：

- 我们已部署超过 **10 个 TiKV 集群**。
- 在生产环境中，单集群**峰值 QPS 达到 40,000**（读写各半）。
- 最大集群的数据量达到 **200 亿+ 行**，包含 **50 万+ Region**。
- 延迟约 **10 毫秒**。

我们正在测试 TiKV 3.0，预计在 2019 年第四季度部署到生产环境。

## 下一步

得益于 TiKV 的水平扩展能力，我们可以在比过去更简单的存储架构下处理海量 OSS 元数据。

未来我们会从以下几方面优化 TiKV：

- 在 TiKV 层实现容灾。目前我们在应用层做容灾，后续会下沉到 TiKV 层，也期待 TiKV 后续版本支持该特性。
- 优化集群硬件资源。由于对象元数据存储是存储密集型应用，我们希望降低硬件成本，例如使用更大的磁盘（8 TB 或 10 TB）或更便宜的磁盘。我们会与 PingCAP 工程师一起优化硬件资源。
- 优化 Region 调度机制。目前 TiKV 的调度机制比较复杂，这对拥有海量数据的存储密集型应用是个麻烦。我们会优化 Region 调度流程，让数据激增时不必把数据迁移到另一台机器。

中文版：TiKV 在京东云对象存储元数据管理的实践

## 总结

- 元数据存储的瓶颈往往不是当下性能，而是**增长不可预期**：分片数从 4 到 400 的重划成本，远高于一开始就选一个能自动分裂的 KV。
- 判断「全局有序」是否必要，看你的访问模式里有没有范围扫描；只有单点 get 的话，哈希分片的简单性反而更划算。
- 迁移的安全带是双写 + 每日静态化对账，代价是必须处理「一边成功一边失败」的窗口，并保留以旧库为准的回滚路径。
- 容灾和成本优化可以后置：先用应用层容灾把业务跑起来，再等存储层能力成熟后下沉。
