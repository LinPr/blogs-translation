# ClickHouse Cloud 如何帮助 LaunchDarkly 更快构建和交付功能

> 原文标题：How ClickHouse Cloud enabled LaunchDarkly to build and ship features faster
> 原文链接：https://clickhouse.com/blog/launch-darkly
> 发布日期：2026-05-14
> 原文作者：ClickHouse

---

## 核心要点

- LaunchDarkly 用 ClickHouse Cloud 直接从原始特性开关求值事件（feature evaluation events）驱动分析、实验和可观测性，把数据延迟从分钟级压到**约 30 秒**。
- 每月摄取约 **6 PB 未压缩 JSON 事件**，落盘压缩后为**数百 TB**，保留期约 **100 天**；旧方案只有几分钟级延迟、且保留能力受限。
- 原架构分成两代：先是 Kinesis + Lambda/Flink 流式管道（快但贵、数据过流即丢），后是 S3 + Airflow + Athena 的批处理数仓（便宜但延迟高、几乎每个 UI 功能都要定制 ETL）。
- 迁移从一个小实验开始，**4 个月内扩展到 6 个团队**；目前有 **7 个功能**在生产上跑 ClickHouse，包括整个 Observability 产品和 Product Analytics 的主要部分。
- 高基数不再需要被裁剪：任意维度过滤、属性自动补全、按用户粒度的受众分析等此前做不出来的功能得以落地。
- 代价是工程习惯要重学：`ORDER BY` 键不必刻意粗化、避免整行排序取 TopN、按区域（US / EU / FedRAMP）共享同一套服务并靠行级权限做多租户。

## 导读

这是一篇客户案例，回答的是「当产品从特性开关扩展到实验、产品分析和可观测性时，数据底座该怎么换」这个问题。LaunchDarkly 的两代旧架构分别代表了流式和批处理的两个极端：流式管道延迟低但成本高、数据过流即丢、每个新功能都要新写一条管道；批处理数仓便宜好扩展，但延迟以分钟计，且几乎每个界面功能都得配一份定制 ETL 和派生表。文章讲清了他们为什么最终选择 ClickHouse Cloud、摄取链路具体怎么搭（S3 + Parquet + `INSERT INTO SELECT`）、存算分离带来了什么运维上的差别，以及迁移中踩到的 schema 与 OLTP 思维惯性两个坑。读者能从中拿到一套可复用的架构判断，以及「什么时候该把 join 提前到摄取阶段」这种反直觉做法的理由。

---

## 摘要

LaunchDarkly 用 ClickHouse Cloud 实时地从原始特性求值事件驱动分析、实验和可观测性。通过用 ClickHouse Cloud 取代流式管道和批处理数仓，LaunchDarkly 把数据延迟降到秒级，并加快了功能交付。ClickHouse 在规模化下处理高基数数据，从而支持按用户的分析、统一信号、更快的功能开发，以及旧系统无法支撑的新产品能力。

[LaunchDarkly](https://launchdarkly.com/) 相信软件发布应该是件无聊的事。在经历过太多混乱的上线和紧张的夜晚之后，几位联合创始人认定一定有更好的办法。今天，LaunchDarkly 帮助团队掌控发布过程、理解用户如何体验产品，让交付软件这件事变得更安全、可预测、不折腾。

但当平台从特性开关管理扩展到实验、产品分析和可观测性时，团队遇到了一个熟悉的难题：他们想给客户提供的关于软件行为的信息越多，自家数据系统承受的压力就越大。「延迟从几秒到几分钟不等，而且直接查原始数据从来都跑不好，」Matt Wagner 说，「我们想要一种既能便宜地存原始事件、又能做快速低延迟查询的方案。这就是我们找到 ClickHouse 的原因。」

Matt 和 Joe Karayusuf 是 LaunchDarkly 数据平台团队的软件工程师，也是这次转型的核心参与者。Matt 在公司待了六年，大部分时间做数据基础设施；Joe 晚几年加入，专注高效摄取海量数据，并帮助其他团队从原始事件里提取意义。两人一起把 LaunchDarkly 的数据架构从一堆脆弱的流式与 ETL 管道，重塑为由 [ClickHouse Cloud](https://clickhouse.com/cloud) 驱动的可扩展底座。

「我们已经能在公司内部看到影响了，」Matt 说，「主题很一致：迭代更快、架构更简单，以及能够构建出在旧系统下根本不可行的全新产品能力。」

## 流与数仓的局限

多年来，LaunchDarkly 的数据功能建在流式系统之上。事件流入 Kinesis，再经 Lambda 或 Flink 管道做内存内聚合，结果直接写进 Postgres 或 Redis。「这确实带来了低延迟，」Matt 说，「但很贵，而且每上一个新功能都要不断投入精力去建新管道、维护新管道。」

成本只是问题的一部分。数据一旦流过流式管道，实际上就等于消失了。出问题时工程师没法方便地回看历史事件，排障因此更难。更重要的是，流式模型迫使团队事先决定哪些聚合才重要，留给「以后想换个问题问」的空间很小。

这个局限在实验场景里尤其明显。LaunchDarkly 的 [CUPED 相关功能](https://launchdarkly.com/docs/guides/statistical-methodology/cuped)依赖分析实验**开始之前**的用户行为来提升准确度。在以流式为主的架构里，这类回溯性分析很难支撑。

为了降成本、简化开发，LaunchDarkly 后来建了一个批处理 ETL 数仓：把 Parquet 文件放在 S3，用 Airflow 编排管道，靠 Athena 做查询和生命周期管理。这更便宜、也更容易扩展，但引入了新的摩擦——延迟被拉长到分钟级，而为了产品体验直接查原始数据几乎从来跑不好。实践中，几乎每个界面功能仍然需要一个定制的 ETL 作业和一张派生表（往往落在 Postgres 里）才能保持响应。

## 从实验到拐点

受够了在速度、成本效率和灵活性之间反复权衡，数据平台团队开始寻找替代方案。ClickHouse 在内部和同行交流中出现的频率越来越高，于是团队决定认真看一看。

他们先从一小批相对简单的用例入手，其中包括一张展示特性求值次数的时序图。「我们需要低延迟和稳定的管道，而这些用 Airflow 很难做到，」Joe 说，「ClickHouse 给到了我们要的新鲜度和可靠性。」

ClickHouse 的影响很快就溢出了数据平台团队。过去，做一个数据功能意味着先定义聚合、排管道、跑迁移、维护专用派生表；有了 ClickHouse，团队可以直接查原始数据，迭代速度快得多。性能调优仍然需要 Matt、Joe 等人参与，但基线体验简单了太多。

「最大的变化是，ClickHouse 降低了交付新数据功能所需的运维和工程开销，」Joe 说。最初只是一个「小实验」，四个月内就有半打团队采纳了它。「这种摩擦的剧烈下降，让我们能够交付那些以前要花几个月才能开发出来的功能。」

## ClickHouse 在 LaunchDarkly 怎么跑

今天，LaunchDarkly 以完全托管服务的形式运行 ClickHouse，用的是 [ClickHouse Cloud](https://clickhouse.com/cloud)。选择托管服务的决定「更多是出于运维简单，而不是某个具体产品特性」，Matt 说，「拉起集群很容易，ClickHouse 在云上的扩展方式对我们来说非常理想。」

原始事件在产生时就直接写入 ClickHouse，应用层的查询也直接从 ClickHouse 集群获得服务。不存在一条为了支撑产品功能而必须保持同步的外部预聚合管道。[物化视图](https://clickhouse.com/docs/materialized-views)在合适的地方会用，但它们活在 ClickHouse 内部，而不是一个独立的 ETL 系统里。基本思路很简单：存原始事件、直接查它们，只在需要时引入派生表。

摄取遵循同样的哲学。事件通过 HTTP API 到达，API 在本地攒批，并用内部的、基于 [protobuf](https://clickhouse.com/docs/interfaces/formats/Protobuf) 的格式写入 S3。一个 [Lambda 函数](https://clickhouse.com/docs/use-cases/observability/clickstack/sdks/aws_lambda)把每批数据转成标准化的 Parquet 文件，然后 ClickHouse 被显式指示用 [INSERT INTO SELECT](https://clickhouse.com/docs/sql-reference/statements/insert-into) 把数据加载进自己的存储。ClickHouse 不是在运行时去查 S3，而是把数据拉进来、自己拥有它。能够[把常见文件格式直接导入 ClickHouse](https://clickhouse.com/docs/integrations/data-formats)，让摄取链路可以随时间演进而不必重做上游所有环节。

平台每月摄取约 6 PB 未压缩的 JSON 事件，覆盖特性求值、上下文元数据，以及来自全球生产系统的可观测性信号。数据落进 ClickHouse 后会压缩到数百 TB，同时保持完全可查询。新数据通常约 30 秒内就能供产品功能使用（此前数仓是几分钟），保留期也提升到约 100 天，比过去能做到的高出一大截。

ClickHouse Cloud 的[存算分离](https://clickhouse.com/docs/guides/separation-storage-compute)也影响了团队运行系统的方式。用 Matt 的话说：「我们可以在几分钟内把集群规模翻倍或加节点，不需要重新分布数据，这和 Elasticsearch 这类必须先 rebalance 分片才能生效的系统形成鲜明对比。」把摄取与查询负载分开，给团队带来了「更干净的扩展和更可预测的性能」，因为摄取更吃 CPU，而查询更吃内存和缓存。

LaunchDarkly 每个区域跑一套 ClickHouse 架构——US、EU 和 FedRAMP——同一区域的所有客户共享同一批服务。多租户通过访问控制在行级别实现，而不是物理隔离。在公司当前的规模下，这个模式运转良好，并且保留了随需求演进再重新考虑它的灵活性。

## 解锁新功能与新能力

ClickHouse 改变了 LaunchDarkly 的构建方式：既体现在团队能交付的具体功能上，也体现在他们如何把数据当作产品的底座。

Joe 说，早期的突破之一是看到「ClickHouse 处理高基数数据的能力有多好」。以前的系统迫使团队限制维度——把海量不同取值灌进关系型数据库并不现实，所以功能要么被简化、要么干脆不做。有了 ClickHouse，这个限制消失了。「我们突然就能支持多得多的维度和细得多的粒度，而且没有性能问题。」

这一变化解锁了「我们以前根本不可能做的功能」，包括更丰富的过滤、求值的任意维度、由不同属性发现驱动的自动补全，以及 LaunchDarkly 新的受众（audience）功能——它能在单个用户粒度上指出谁在什么时候看到了哪个开关。「那种精细度在其他数据库里是达不到的，」Joe 补充道。

今天，LaunchDarkly 有 7 个功能在生产上跑 ClickHouse，包括整个 Observability 产品和 Product Analytics 能力的主要部分。还有若干功能在积极开发或原型阶段，ClickHouse 现在支撑着 LaunchDarkly 相当一部分分析与数据驱动的产品功能。「到这一步，界面上几乎任何涉及时序或随时间评估行为的分析组件，背后都是 ClickHouse，」Joe 说。

重要的是，这些数据集现在都住在同一个系统里。把特性开关求值、产品分析和可观测性信号存在一起，LaunchDarkly 就能直接关联它们，为回归检测和自动回滚这类工作流铺路。「这和更大的愿景高度一致：把产品分析、可观测性和数仓风格的数据放在一处，让团队能跨它们推理，」Joe 说。

## 一路上的经验（与「反学习」）

团队最大的教训之一，是尽早把 schema 设计做对有多重要。在用 ClickHouse 的头几个月里，他们基于一些后来被证明错误的假设做了决定。「比如我们试着把 `ORDER BY` 键粗化，因为我们以为高粒度会拖慢性能，」Matt 说，「后来我们发现 ClickHouse 完全可以按完整时间戳排序。」等到这一点变清楚时，采纳范围已经扩得太快，改 schema 不再是小事了。

另一个教训是重学旧的心智模型。「我们团队几乎每个人都来自关系型 OLTP 数据库背景，」Matt 说，「ClickHouse 不是 OLTP 系统，很多根深蒂固的习惯会导致糟糕的性能。」在 Postgres 里跑得好好的查询，到 ClickHouse 里可能就崩了，因为访问模式、join 和排序的行为完全不同。

一个常见例子是「取最新 N 条事件」时直接对整行排序。LaunchDarkly 用两段式查询解决了它：先只选出轻量标识符并排序，再用第二次查询取回完整行。较新版本的 ClickHouse 通过[延迟物化（late materialization）](https://clickhouse.com/videos/late-materialization-secondary-indices)支持了这种模式，但这个教训依然成立。

除了技术调整，数据平台团队在组织层面也不得不适应，因为 ClickHouse 的采纳速度超过了团队自身的扩张速度。「现在用它的团队比支持它的工程师还多，」Matt 说。这导致不同团队有时用不同方式解决相似问题，也带来「某个团队的查询或 schema 选择可能影响其他团队」的风险。「我们预计会踩坏一些东西，也需要临时隔离负载或超配资源，」他补充道，「这些是成长中的烦恼，但在预期之内。」

> 💡 **译注**：为什么 ClickHouse 里「先排序整行再取前 N 条」会慢？ClickHouse 是列式存储，`SELECT * ... ORDER BY ts DESC LIMIT 10` 会把所有列都读出来排序，而排序的开销与行宽成正比。两段式写法先只按主键列（时间戳 + 少量轻量列）排序拿到目标行的主键，再按主键回表取其余列——扫描的字节数可能差一个数量级。这也是后来引入延迟物化（late materialization）的动机：把「先定位、后取宽列」做成优化器能力，而不是让每个用户自己写两段查询。

## LaunchDarkly 与 ClickHouse 的下一步

LaunchDarkly 最有野心的新项目之一是 [Release Guardian](https://launchdarkly.com/blog/meet-release-guardian/)，它把 ClickHouse 推到一个更不寻常的角色上。目标不只是观察发布之后发生了什么，而是自动对它做出反应。

为此，Release Guardian 需要把特性开关求值与错误、延迟等其他性能指标这类下游信号连起来，然后检测回归并在近实时内触发响应。「历史上我们把这套逻辑跑在一个大型 Flink 应用里，」Joe 说，「但在 Flink 里维护状态、处理序列化、演进管道都很痛苦。」

现在，LaunchDarkly 正把这条流程直接搬进 ClickHouse。事件到达时，系统把特性求值与可观测性指标做 join，并把增强后的结果存回 ClickHouse。在摄取阶段做 join 并不是 ClickHouse 的典型用法，但这个取舍是有意的：换来一份完整、带注解的事件历史，团队可以在事后很久去检视、质疑并重新计算分析。「它不只产出结果，还产出『为什么』，这对客户越来越重要，」Joe 说。

这项工作也延续了 LaunchDarkly 更广泛的整合努力。仍由 Elasticsearch 承载的负载——尤其是上下文元数据和搜索密集的体验——正被迁移到 ClickHouse，用的是新的 [JSON 数据类型](https://clickhouse.com/docs/sql-reference/data-types/newjson)、[布隆过滤器](https://clickhouse.com/docs/optimize/skipping-indexes#bloom-filter-types)以及其他[索引技术](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes)。「我们的预期是，经过一些调优，我们能把整个负载都从 Elasticsearch 迁走，」Joe 说。

把这些努力合起来看，ClickHouse 正从一个分析引擎，变成更接近「发布控制面」的东西——把交付代码、度量影响、自动响应这三件事闭成一个环。

## 平衡成本、新鲜度与速度

正如 Matt 和 Joe 指出的，很难给 ClickHouse 的影响画一个清晰的前后对比，因为「最大的收益不是改进了某个现有负载，而是让我们能构建之前一整类做不出来的功能」。这种扩张也让成本节省难以单独归因。「我们一采纳 ClickHouse，」Matt 说，「团队开始提的数据功能就远比我们以前交付的先进。」

不过他们还是分享了一张图，展示 ClickHouse 相比 LaunchDarkly 的流式管道和批处理数仓，如何平衡成本、数据新鲜度和开发时间：

![image1.png](https://clickhouse.com/uploads/image1_ab0f3b53c9.png)

「我们原来的流式架构很贵、迭代很慢，批处理数仓便宜但延迟高、每上一个新功能都要大量 ETL 工作，」Matt 解释，「有了 ClickHouse，我们可以提供新鲜数据、直接查原始事件、在需要时借助物化视图，并把新能力的开发周期从几个月甚至几个季度缩短到几周。」

同样重要的是，ClickHouse 统一了 LaunchDarkly 整个组织对数据的思考方式。把分析、实验和可观测性收进一个系统，团队既降低了架构复杂度，又提高了速度。工程师可以跨信号推理、更快迭代、更有信心地交付功能——而不必每次产品演进都重建一遍管道。

Matt 总结得很简单：「用 ClickHouse，我从没见过一项技术这么快就被拿去支撑这么多重要的事情。我也很期待一年之后我们会走到哪一步。」

---

## 立即开始

想看看 ClickHouse 在你自己的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-593-get-started-today-sign-up&utm_blogctaid=593)

---

## 总结

- **两代旧架构各卡在一端**：流式管道延迟低但成本高、数据过流即丢、每个功能都要新管道；批处理数仓便宜好扩展，但分钟级延迟且几乎每个界面功能都要定制 ETL。ClickHouse 的价值是把「便宜存原始事件」和「低延迟直查」合到一处。
- **摄取链路的关键决定是「把数据拉进来、自己拥有它」**：S3 只作为落地缓冲（内部 protobuf → Parquet），ClickHouse 用 `INSERT INTO SELECT` 主动加载，运行时不再回查对象存储——这既稳住了延迟，也让链路上游可以独立演进。
- **存算分离直接改变运维动作**：加节点、翻倍集群不需要重分布数据，摄取（吃 CPU）与查询（吃内存/缓存）可以分开扩；这是相对 Elasticsearch 那种必须先 rebalance 才能生效的系统的实质差别。
- **高基数是产品能力的分水岭**：以前为了性能被迫砍维度，现在任意维度过滤、属性自动补全、按用户粒度受众分析都做得出来；「做不出来的功能」比「跑得更快的查询」更值钱。
- **迁移要先想清楚 schema 和访问模式**：`ORDER BY` 不必刻意粗化（完整时间戳完全可接受），取 TopN 别整行排序（两段式或依赖延迟物化）。schema 改得越晚越贵，这是本文最实在的教训。
- **适用边界**：这是客户案例，6 PB/月、30 秒新鲜度、7 个生产功能都来自 LaunchDarkly 自述；「摄取时做 join」这种反常规用法是它们为了「事后可重算」而主动付出的代价，不适合当作通用推荐。
