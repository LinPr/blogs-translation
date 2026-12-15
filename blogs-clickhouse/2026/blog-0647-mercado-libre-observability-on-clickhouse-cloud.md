# Mercado Libre 如何在 ClickHouse Cloud 上重建可观测性平台，trace 查询快 75 倍

> 原文标题：How Mercado Libre rebuilt its observability platform on ClickHouse Cloud with 75x faster trace queries
> 原文链接：https://clickhouse.com/blog/mercado-libre-observability-on-clickhouse-cloud
> 发布日期：2026-10-14

---

## 核心要点

- Mercado Libre 把可观测性平台 **O11y events** 建在 AWS 上的 ClickHouse Cloud 上，用来回答「某笔支付为什么失败」这类业务粒度的细问题，把排障从几天压到几分钟。
- 规模：2026 年 Q1 服务 **1.26 亿**独立买家、交付 **27 亿**件商品、处理 **870 亿美元**支付；内部开发者平台 Fury 上跑着 **35,000+** 微服务，每天 **1 万**次部署、**7000** 个 PR。
- 旧架构能到 **每分钟 7000 万 span**，但重活（转换、过滤、聚合）放在客户端，查询要跑 **5 分钟以上**、索引新属性困难、从 span 生成指标不可行。
- 迁到 ClickHouse Cloud 后查询从 5 分钟以上降到约 **4 秒**（**75 倍**），落点与算力都挪进数据库，用 materialized view 承接重活；架构复杂度从「用户数 × span 数」变成「用户数」。
- 数据量：spans 表 **9.55 万亿**行，**4.34 PiB** 压到约 **621 TiB**（**86%**）；lookup attributes **4.9 万亿**行；trace summary **8700 亿**行；raw 表 **181 TiB** 压到约 **20 TiB**（**89%**）。
- 目前只迁移了约 **30%** 的关键应用，这 30% 已经产出**每分钟 4 亿**条 span，日志与指标还没算进来。

## 导读

这是一篇讲得很具体的架构演进复盘：同一套 OpenTelemetry 采集链路原地不动，只把「数据落在哪、谁来做重活」换掉，就把 5 分钟的查询变成 4 秒。真正值得看的是高基数过滤的解法——不去堆一个万能 schema，而是单独做一张 lookup 表，用 ReplacingMergeTree 的 `ORDER BY` 加 Bloom filter 跳数索引，稳定做到约 5 秒。文末的六条迁移经验（真实负载压测、主键迭代、盯 system 表、调批大小、读写 merge 分簇）几乎可以直接抄。

---

[Mercado Libre](https://www.mercadolibre.com/) 是拉美领先的电商与金融科技平台，在 18 个国家运营，区域市场份额约 35%（亚马逊为 4%）。这是一个高度复杂的环境，横跨多种语言、技术栈、监管要求和物流体系。维持系统运转的同一份遥测数据，也正是团队用来发布变更、监控并改善客户在平台内体验的依据。

在 [Open House SF 2026](https://clickhouse.com/openhouse/san-francisco) 上，技术负责人 Daniel Da Rosa 与软件专家 Francislei Reis 分享了 Mercado Libre 如何在 AWS 上的 [ClickHouse Cloud](https://clickhouse.com/cloud) 重建可观测性平台：把排障从几天缩到几分钟、查询快 50 倍、数据压缩最高达 89%。

## 对新的追踪平台的需求

2026 年第一季度，Mercado Libre 服务了 1.26 亿独立买家，交付 27 亿件商品，处理了 870 亿美元支付。公司的五个核心业务单元（电商、广告、物流、收单、金融科技服务）跑在同一套平台上，这套平台同时支撑其支付与银行部门 Mercado Pago。

所有这些都运行在公司的内部开发者平台 Fury 之上，该平台支撑着超过 35,000 个微服务，用 Go、Java、Python、JavaScript、原生代码编写，并越来越多地承载 AI 负载。

> 每一次点击、每一美元、每一个包裹都会产生遥测数据。在 Mercado Libre 的规模下，我们每天支持 1 万次部署和 7000 个 pull request，每秒处理超过 150 亿次请求。
>
> —— Daniel Da Rosa，Mercado Libre 可观测性技术负责人

在 Mercado Libre 的规模下，一个听起来简单的问题会变得难以回答。某个支付 ID 为什么失败？某个用户在结账时为什么遇到错误？"也许在一个只有 30 个服务的小业务流里，我们可以花几分钟或几小时去看日志、指标和追踪，"Daniel 说，"但随着架构增长，解决这类问题要花更久……我们需要的是对自己请求的完整视图。"

他们认定追踪是可观测性拼图里缺的那一块。追踪能让团队获得一条业务流的端到端可见性，度量的是流程健康度与瓶颈，而不是单个服务的健康度，并且可以把业务上下文直接嵌进数据。有了这些上下文，追踪能把事故响应从「服务 X 的 P99 升高了」变成「这笔具体的支付失败了，因为这个具体的服务超时了」，并为后续的流程挖掘与优化打下基础。

团队为新平台定了四条要求。第一，把排障从几天降到几分钟。第二，完整的业务流可见性，能在生产环境看到跨服务的整条流程。第三，高基数过滤能力，也就是能按支付 ID、用户 ID 以及团队需要检索的许多其他标识符来过滤。第四，可持续的规模，即可观测性的成本不随业务增长而同步上涨。

> 慢的可观测性付出的代价不只是基础设施，还有客户体验。
>
> —— Daniel Da Rosa，Mercado Libre 可观测性技术负责人

成果是一个被可观测性团队称作 O11y events 的平台。它对关键应用做 100% 流量采样，因此关键路径上的东西不会被漏掉，同时在这个体量下把保留成本控制在合理范围。它构建在 OpenTelemetry 之上，业务流属性被直接写进埋点。正如 Daniel 所描述的，它从设计之初就面向分析、数据治理和 AI，同时也提供在 Mercado Libre 这个规模下你对可观测性平台会期待的趋势分析、异常检测和性能监控。

## 旧可观测性平台已不够用

O11y events 的第一版遵循标准的 OpenTelemetry 生产部署模式。应用通过内部 SDK 把遥测发给一个 OTel collector，进入一个 stream，经由一个 consumer 写入它们的云存储层，仪表盘和外部集成则从该存储层读取。这个设计帮团队做到了每分钟 7000 万条 span。

![](https://clickhouse.com/uploads/mercado_libre_0_0534379e52.jpg)

*Mercado Libre 之前的架构*

"但当我们扩展应用时，"Francislei 说，"我们遇到了一堆阻塞。"他解释说，问题在于转换、过滤、聚合这类重操作是在查询时于客户端侧、针对存储层执行的。

![](https://clickhouse.com/uploads/mercado_libre_1_1918cc3620.jpg)

*Mercado Libre 之前的架构存储层，重操作由客户端执行*

查询要跑五分钟以上，成本迅速增长。为新属性建索引很困难，数据聚合很贵，而从 span 生成指标在高成本下根本不可行。工程师虽然能按任意事务 ID 取回 span、拉取聚合视图、从 span 派生指标，但做不到足够快、足够便宜，平台因此无法满足 Mercado Libre 的四条要求。于是团队开始寻找新的存储层。

## 把重活搬进 ClickHouse Cloud

在下一代架构中，团队选择 AWS 上的 [ClickHouse Cloud](https://clickhouse.com/cloud) 作为存储层，并保持摄入管道的其余部分不变。应用、SDK、OpenTelemetry collector、stream 和 consumer 全部留在原地。在读路径上，团队在 ClickHouse 前面加了一个代理来处理限流和访问控制，因为他们同时在构建一个 O11y MCP server，把数据暴露给 AI 工具。"基本上，变的是数据落在哪，以及谁来干活，"Francislei 说。

![](https://clickhouse.com/uploads/mercado_libre_2_02f27e3875.jpg)

*Mercado Libre 当前的架构，ClickHouse 前面有一个读代理和 O11y MCP server*

{{< figure src="/images/posts/clickhouse/blog-0647-mercado-libre-observability-on-clickhouse-cloud/01-flow.svg" caption="写入链路整体未动：应用与 SDK、OTel collector、stream、consumer 都保持原样，只有最后的落点换成 ClickHouse Cloud，重活也随之从客户端挪到库内。" >}}

在新架构里，重操作从客户端移到数据库中。转换、过滤和聚合现在通过 [materialized views](https://clickhouse.com/docs/materialized-views) 在 ClickHouse 内部执行。旧架构的复杂度随「用户总数 × span 总数」增长，而当前架构只随用户数增长。

存储本身按不同保留期分层组织。原始数据先落地，仅保留一天。materialized view 从这张原表读取并填充 span 表（trace summary、spans、lookup attributes），全部保留 30 天。另一组 materialized view 供给 metric 表，保留 90 天，因为分位数在更长的历史窗口内做对比才更有用。Francislei 说，一旦原始事件到达，"ClickHouse 通过 schema 和 materialized views 完成其余部分"。

![](https://clickhouse.com/uploads/mercado_libre_3_92e818e5a9.jpg)

*Mercado Libre 当前的架构存储层，重操作由 ClickHouse 执行*

![](https://clickhouse.com/uploads/mercado_libre_4_8231147f2d.jpg)

*Mercado Libre 的分层表结构：原始数据以一天 TTL 落地，随后由 materialized view 填充 span 表（保留 30 天）与 metric 表（保留 90 天）*

{{< figure src="/images/posts/clickhouse/blog-0647-mercado-libre-observability-on-clickhouse-cloud/02-layers.svg" caption="分层存储与 TTL：原始事件只留 1 天作为中转，span 表留 30 天供 trace 查询，metric 表留 90 天让分位数有足够长的历史窗口可比。" >}}

## 高基数下的 trace 查询

Francislei 说，团队最难的问题是高基数过滤。他们的解法是单独做一张 lookup 表，而不是让一个 schema 承担所有职责。

这张 lookup 表 `span_events_attributes` 使用 ClickHouse 的 [ReplacingMergeTree 引擎](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree)。设计的关键在它的 [ORDER BY 子句](https://clickhouse.com/docs/sql-reference/statements/select/order-by)：先按属性 key，再按小时和分钟粒度的时间戳分桶，然后按属性 value，最后按 trace ID。属性 value 上还挂了一个 [Bloom filter](https://clickhouse.com/docs/optimize/skipping-indexes#bloom-filter-types) 作为[跳数索引](https://clickhouse.com/docs/optimize/skipping-indexes)。两者结合，无论过滤的时间范围和参数是什么，这张表都能在约五秒内返回结果。

于是查询一条 trace 变成两步操作。查询先在 lookup 表上按某个高基数属性（例如 session ID 或 product ID）过滤，再拿匹配到的 trace ID 与时间戳去 trace summary 表解析出对应的 trace——后者构建在 [AggregatingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/aggregatingmergetree) 上。

让这套方案奏效的 schema 选择可以归纳为几个要点。[主键](https://clickhouse.com/docs/best-practices/choosing-a-primary-key)应当面向查询、并偏向低基数列。压缩使用 [ZSTD](https://clickhouse.com/docs/data-compression/compression-in-clickhouse)，团队实测有效。Bloom filter 跳数索引以很低的成本处理高基数属性。AggregatingMergeTree、[materialized views](https://clickhouse.com/docs/materialized-views) 和[聚合函数](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference)构成分析引擎。集群则按读、写、merge 拆成独立服务，而不是把所有事压在一个集群上。

## 在 PB 级规模上快 75 倍

把 Mercado Libre 之前的部署与现在运行在 [ClickHouse Cloud](https://clickhouse.com/cloud) 上的部署相比，差别很清楚。过去要跑五分钟以上的查询，现在约四秒返回，提速 75 倍。高基数属性现在有了高效索引，materialized view 预先聚合好，工程师可以直接按这些属性过滤。

Francislei 分享的数据量能让人感受到 ClickHouse 承接的规模。spans 表有 9.55 万亿行，把 4.34 PiB 压缩到约 621 TiB，减少 86%。lookup attributes 表有 4.9 万亿行，trace summary 有 8700 亿行。raw 表把 181 TiB 压缩到约 20 TiB，减少 89%。

而这些数字只反映了全貌的一部分。截至目前，团队已把约 30% 的关键应用迁到 ClickHouse Cloud，这 30% 已经产出每分钟 4 亿条 span。日志和指标还在后面。

## 迁移的六条经验

Daniel 分享了迁移到 ClickHouse Cloud 的六条经验。第一条是先在生产条件下做 profile 与 benchmark，而不是在开发环境里。"我们需要在相同条件下压测同样的负载，才能得到真实的结果，"他说。

第二条是索引设计是迭代的。"主键是 schema 中最重要的选择之一，"Daniel 说。他提到团队预期会重新审视主键，并且每一个跳数索引都要先验证再信任。

第三条经验是持续不断地监控集群，用 ClickHouse system 表里的 metrics 和 logs、以及 HTTP API 暴露的 metrics 来驱动告警。第四条是照自己的体量来调参。"batch size 不是一个简单的设置项，"Daniel 说，"但它至关重要。"团队把批处理与 [async insert](https://clickhouse.com/docs/optimize/asynchronous-inserts) 的行为放在一起调，以避免产生过多 part。

第五条经验是存储与计算分离。团队最初用一个集群同时承担读、写和 merge，遇到了 part 过多的问题，后来转向专用集群，其中包括一个约 50 线程的 merge 集群，以更好地利用 CPU。他们按「把生产流量镜像到测试环境」的方式确定集群规模，然后遵循 ClickHouse 的建议先纵向扩展、再横向扩展。

第六条经验是 schema 和查询与硬件同样重要。"我会一直说这句话，直到有人递给我麦克风去讲另一场演讲，"Daniel 笑着说。

## Mercado Libre 可观测性的下一步

展望未来，团队正在探索为他们的 AI 遥测建立一个可观测性后端，使用 [Langfuse](https://langfuse.com/)——这个开源 LLM 可观测性与评测平台[已在 2026 年被 ClickHouse 收购](https://clickhouse.com/blog/clickhouse-acquires-langfuse-open-source-llm-observability)。"我们的 agent 越来越多，需要理解这些通信内部发生了什么，"Daniel 说。

他们还在增加一层智能，用于主动洞察，把部署之类的事件与追踪数据关联起来；同时实现[文本索引](https://clickhouse.com/docs/engines/table-engines/mergetree-family/textindexes)（也叫倒排索引），并努力支持按 span attributes map 中的任意属性做过滤与聚合。

最后，他们在探索用[向量搜索](https://clickhouse.com/docs/knowledgebase/vector-search)做语义查询，这样工程师就可以说「给我看和这次事故相似的 trace」。"可观测性的未来不是一场仪表盘对话，"Daniel 说，"数据库必须为此准备好。"

> 💡 **译注**：为什么高基数过滤值得单独建一张表？在单一大宽表上按 `session_id` 这类几乎唯一的值过滤时，主键的有序性帮不上忙，只能靠跳数索引做粗筛，再逐 granule 扫——数据量一大就退化。把「属性 key、时间桶、属性 value、trace ID」做成 lookup 表的排序键，等于把倒排索引物化成一张 MergeTree：按 key 和 value 前缀能直接定位到数据块，Bloom filter 只在这一步做补充筛除。两步查询（先查 ID 再查详情）换来的是每次过滤都走主键定位，而不随 span 总量线性变慢。

---

## 总结

- **换落点，不换管道**：应用、SDK、collector、stream、consumer 全部不动，只把存储层换成 ClickHouse Cloud，同时把转换、过滤、聚合从事务侧挪进库内。这是迁移风险最低的切法。
- **复杂度曲线的形状变了**：旧架构随「用户数 × span 数」增长，新架构只随用户数增长——因为每用户的重活由 materialized view 在写入侧一次性摊销，而不是在查询侧重复计算。
- **高基数过滤靠独立 lookup 表**：`span_events_attributes` 用 ReplacingMergeTree，`ORDER BY` 依次是属性 key、小时/分钟时间桶、属性 value、trace ID，再在 value 上加 Bloom filter 跳数索引，稳定在约 5 秒。
- **分层 TTL 是按用途定价**：raw 留 1 天、span 表留 30 天、metric 表留 90 天。分位数需要长窗口才有意义，所以指标比原始 span 留得更久，这是有意的不对称。
- **六条经验里最容易被跳过的是前两条**：在真实条件下压测、以及把主键当成会迭代的设计决策；剩下四条（盯 system 表、调 batch 与 async insert、读写 merge 分簇、schema 与查询优先于硬件）都建立在这两条之上。
- **一句话**：把「查询时算什么」改成「写入时算好什么」，是这套方案从 5 分钟到 4 秒的全部秘密。
