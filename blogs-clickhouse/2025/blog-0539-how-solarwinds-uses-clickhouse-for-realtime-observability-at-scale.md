# SolarWinds 如何用 ClickHouse BYOC 支撑大规模实时可观测性

> 原文标题：How SolarWinds uses ClickHouse BYOC for real-time observability at scale
> 原文链接：https://clickhouse.com/blog/how-solarwinds-uses-clickhouse-for-realtime-observability-at-scale
> 发布日期：2025-03-11
> 原文作者：Tony Burke, SolarWinds

---

## 核心要点

- SolarWinds 每秒处理 **300 万条**遥测消息，平均 **550 MB/s**，峰值可以冲到 **1 GB/s**，服务全球 **30 万+** 客户。
- 最难的部分是「热查询数据」——最近 **60 分钟**的遥测，它是实时告警与排障的底座，任何延迟都不可接受。
- 团队发现调主键几乎没用（`tenant`、`namespace`、`hour` 已经是高基数），真正的杠杆是**索引粒度**（index granularity）。
- 把粒度调小后，5 分钟时间窗的查询从 **76 ms** 降到 **28 ms**，提升超 **60%**，读取行数大幅下降。
- 代价是主键索引内存可能从 **10 GB** 涨到 **320 GB**，merge 时间上升近 **50%**；另外把 `pread_threadpool` 换成 `pread` 绕过线程池，配合高速 SSD 进一步提速。
- 最终采用 ClickHouse **BYOC（Bring Your Own Cloud）on AWS**：集群跑在自己的 VPC 里，数据不出网，同时对计算资源独立扩缩。

## 导读

这是一篇来自 2024 年 9 月奥斯汀 meetup 的客户案例，作者是 SolarWinds 的软件工程师 Tony Burke。文章回答的问题是：一套每秒 300 万条遥测、秒级出告警的可观测性平台，在数据「刚写进来还没 merge 完」的那 60 分钟里，怎么把查询从 76 毫秒压到 28 毫秒。结论是主键调优的空间很小，真正的杠杆是索引粒度，而粒度是要用内存和 merge 成本换的——必须同时盯住主键索引内存与 merge 时长。对于任何在 ClickHouse 上跑高基数时间序列的团队，这篇给出了一个完整、带具体数字的取舍过程。

---

2023 年，软件工程师 Tony Burke 加入 SolarWinds 时，已经带来了近三十年解决复杂技术问题、为云与 SaaS 公司设计架构的经验。但即便以 Tony 的功力，SolarWinds 数据业务的规模和其中的高风险，依然构成了一连串独特的挑战。

这家总部位于奥斯汀的公司，二十五年来一直是可观测性与 IT 管理领域的领先者，服务全球超过 **30 万**客户。它那些简单而有力的工具，帮助 IT 团队实时监控从服务器、应用到 Kubernetes 集群的一切，在系统出现异常时提供所需的洞察，让团队能快速行动。

在幕后，SolarWinds 每秒处理 **300 万条**遥测消息，平均 **550 MB/s**，峰值会冲到 **1 GB** 级别的突发流量。这股不间断的数据流驱动着实时看板和告警，IT 团队依靠它们让基础设施平稳运行。Tony 加入 SolarWinds 平台工程团队后的第一批重要任务之一，就是确保这套系统能在不牺牲性能的前提下按需扩展。

在[2024 年 9 月的奥斯汀 meetup](https://www.youtube.com/watch?v=YB12NLAQG5U) 上，Tony 讲述了他和团队如何借助 ClickHouse 应对这些挑战。通过精调系统、为对时间敏感的指标优化查询，SolarWinds 建起了一个既能快速扩展、又能保持精度的数据平台，处理数百万条实时消息而毫不失手。

> 🎬 视频：Tony Burke 在 2024 年 9 月奥斯汀 meetup 上的分享，[点此观看](https://www.youtube.com/watch?v=YB12NLAQG5U)。

## 热数据，烫手

Tony 解释说，管理「热查询数据」——也就是最近 **60 分钟**流入的遥测——是 SolarWinds 运维中要求最高的环节之一。这批数据是实时告警与排障的支柱，每一秒都算数。IT 团队依赖这些洞察定位问题、快速行动，因此任何延迟都不可接受。

然而，正是这批数据的体量与速度，带来了独特的工程挑战。流入的遥测进入 ClickHouse 的 [ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree) 引擎，该引擎把数据组织成一个个称为 part 的小块。随着时间推移，这些小 part 会合并成更大的 part 以提升效率。但数据来得太快，merge 并不总能跟上，于是在查询最新数据时就会出现变慢。

对 Tony 和平台工程团队来说，目标虽然技术上很苛刻，但表述很直接：把 ClickHouse 优化到能给这批关键任务数据提供近乎瞬时的查询性能。哪怕速度上一点点收益，也可能决定 SolarWinds 客户是「快速修复」还是「长时间宕机」。

## 从零开始学 ClickHouse

Tony 刚加入 SolarWinds 时，对 ClickHouse 是新手。他的任务是优化其性能，所以首先得把这款数据库以及它的工作方式搞清楚。「你没法调优一个自己不懂其机理的东西，」他说，「作为 ClickHouse 的新手，我需要理解它的物理布局，以及它如何存储和管理数据。」

他从深入理解这款列式数据库的架构与机理入手，重点关注 ClickHouse 如何组织数据、如何解析查询。他还研究了 ClickHouse 的[稀疏索引系统](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)——这套系统只为一小部分行建立索引，从而在保持查询效率的同时降低存储需求。

这些基础知识帮助 Tony 找到了可以调整以适配 SolarWinds 特殊数据需求的地方。对数据库内部机制有了清晰图景之后，他把注意力转向主键结构与索引粒度这类关键要素，启动了一系列以性能优化为目标的实验。

## 靠粒度换取速度

在研究中，Tony 发现调整主键对性能影响甚微。「我们的主键列——`tenant`、`namespace`、`hour`——本来就是高基数，」他解释道，「再往这个方向优化，并不能真正减少被选中的 marks 数量。」

于是他换了一个杠杆：**索引粒度**。索引粒度决定了一个索引条目下聚合多少行。把粒度调小，意味着每次查询读取的行数变少，也就可能带来更快的响应时间。为了验证这个想法，Tony 把 SolarWinds 的 metrics 表镜像到一张粒度更小的新表里，并用他们内部的查询路由服务（名为「Chainsaw」）做 A/B 测试。

结果相当显著。在测试环境里，对 5 分钟时间窗的查询，耗时从 **76 毫秒**降到 **28 毫秒**，提升超过 **60%**。每次查询读取的行数也大幅下降，印证了降低粒度带来的效率收益。对 SolarWinds 的客户来说，这意味着看板更快、告警更灵敏、关键时刻能更快行动。

![sparse_indices.png](https://clickhouse.com/uploads/sparse_indices_dark_eed5e57942.png)

*稀疏索引示意：ClickHouse 只为每个 granule 的首行记录一个 mark，查询时先定位 granule 再顺序扫描其内部的行*

## 收益与代价的平衡

优化虽然有效，但也带来了几项取舍。降低粒度会让主键文件和列 mark 文件变大，需要更多内存。Tony 指出，粒度调小之后，主键索引的内存占用可能从 **10 GB** 涨到多达 **320 GB**。由于产生了更多更小的 part，merge 时间也上升了近 **50%**，需要额外监控以避免瓶颈。

除了这些调整，Tony 和团队还发现了另一个优化机会：文件系统读取。ClickHouse 默认的 `pread_threadpool` 设置会把文件读取走线程池，这反而造成了低效。改用 `pread` 之后，他们绕过了线程池，充分利用 SolarWinds 的高速 SSD，进一步提升了查询性能。

> 💡 **译注**：为什么「更小的粒度」会让内存翻几十倍？因为稀疏主索引的大小取决于 **granule 数量**，而 granule 数量 = 总行数 ÷ index_granularity。把 8192 调到 512，索引条目直接多出 16 倍，每个 mark 还要存主键值、压缩块偏移和行号，于是 10 GB 变 320 GB 完全合理。而 merge 变慢也是同一个原因：同样的数据量被切成更多更小的 part，part 数量上升，后台合并要处理更多文件句柄和更碎的范围。这提示调粒度必须有明确收益场景（比如热数据上的短时间窗查询），并且要同步监控 `system.merge_tree_settings` 相关的内存与 `system.parts` 的 part 计数。

这些取舍展示了精调 ClickHouse 这类高性能数据库有多复杂。「你必须仔细跟踪内存占用和 merge 时长这类指标，才能保证稳定，」Tony 说。与此同时，这些结果也体现了 ClickHouse 的适应性——团队可以在不牺牲可靠性的前提下按需定制配置。

## 采用 ClickHouse BYOC（Bring Your Own Cloud）

为了简化 ClickHouse 部署的管理，SolarWinds 采用了 [AWS 上的 Bring Your Own Cloud（BYOC）部署模式](https://clickhouse.com/blog/announcing-general-availability-of-clickhouse-bring-your-own-cloud-on-aws)。这让他们能在自己的 AWS Virtual Private Cloud（VPC）内运行 ClickHouse 集群，从而对安全、网络配置和数据合规有更强的控制力。这套架构保证所有数据都留在 SolarWinds 的 VPC 内，便于满足严格的数据治理与数据驻留要求。

借助 ClickHouse 以 Amazon S3 为持久存储的共享存储架构，以及计算与计算分离（compute-compute separation）能力，SolarWinds 可以独立扩展计算资源，为高并发负载提供更强的资源隔离和更细粒度的计算资源分配，最终实现[基础设施成本下降](https://clickhouse.com/resources/engineering/observability-cost-optimization-playbook)。相比之前自管的 ClickHouse 部署，SolarWinds 还享受到了更简单的运维和自动升级，运营开销显著减少。

![byoc.png](https://clickhouse.com/uploads/byoc_9aff7a38e4.png)

*BYOC 模式：ClickHouse 控制面在云厂商侧，数据面集群跑在客户自己的 VPC 内，S3 承担持久存储与共享。*

> 💡 **译注**：BYOC 的关键差别不在「谁来运维」，而在「数据落在谁的账号里」。SaaS 模式下存储桶属于 ClickHouse，客户的遥测数据要跨账户传输；BYOC 下计算与对象存储都在客户自己的 AWS 账号和 VPC 里，控制面只拿到元数据与计费信息。对金融、政府这类有数据驻留硬性要求的客户，这一条往往比性能和价格更决定性——这也是 SolarWinds 从自管切到 BYOC 而不是直接切到 SaaS 的原因。

## 驱动可观测性的未来

对 SolarWinds 来说，ClickHouse 不只是一款数据库——它是实时可观测性平台的地基。它的可扩展性与灵活性，使它成为每天处理数百万次查询的理想选择，让 IT 团队和从业者能更快排障、更聪明地响应、维持系统可靠性。

Tony 的工作尤其展示了 ClickHouse 为工程团队解锁了什么。通过让工程师能轻松试验各种优化、深入挖掘性能瓶颈，ClickHouse 帮助 SolarWinds 这样的公司跑在数据需求暴涨的前面。

归根结底，SolarWinds 的实时可观测性，核心在于让 IT 团队以速度、精度和信心行动。ClickHouse 给了他们实现这一点的数据架构，即便面对新的、复杂的数据挑战也是如此。

想进一步了解 ClickHouse、看看它能如何改造你团队的数据业务？免费试用 [ClickHouse Cloud](https://clickhouse.com/cloud) 30 天。

## 总结

- **先理解机理再调参**：Tony 的做法是先吃透物理布局与稀疏索引，再动手；不理解 granule 与 mark 的关系，调主键或粒度都是盲调。
- **主键不是万能杠杆**：当主键列本身已是高基数（tenant/namespace/hour），继续加列只会撑大索引而不减少命中；此时粒度才是有效旋钮。
- **收益必须和代价一起算**：76 ms → 28 ms 的收益对应的是主键索引内存 10 GB → 320 GB、merge 时间 +50%，离开监控谈优化是不成立的。
- **系统级设置也能撬动性能**：把 `pread_threadpool` 换成 `pread` 绕过线程池，说明 ClickHouse 的瓶颈经常不在 SQL 层，而在 IO 路径。
- **BYOC 解决的是合规而非性能**：数据留在自家 VPC 是核心诉求，共享存储 + 计算计算分离则顺带带来了成本与弹性收益。
- 一句话概括：热数据的查询速度，是用内存和 merge 预算换来的；想清楚代价再调。
