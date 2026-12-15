# Trunk 用 ClickHouse Observability 把可观测性成本最高降 95%，每周省回 20 小时工程时间

> 原文标题：Trunk cuts observability costs by up to 95% and reclaims 20 engineering hours a week with ClickHouse Observability
> 原文链接：https://clickhouse.com/blog/trunk-clickstack-observability
> 发布日期：2026-11-18
> 原文作者：ClickHouse

---

## 核心要点

- CI 加速平台 Trunk 用 ClickHouse Observability 分析每天约 **20 亿条**客户测试结果，日志保留 30 天。
- 用它替换 Datadog 后成本下降 **15–20 倍**，而且采集的是 **100%** 流量而不是此前的 15%，日志不再采样。
- 迁移后每分钟稳定写入约 **37.5 万行日志**和 **220 万条链路**，info 及以上级别全部保留。
- 分析存储从自管 TimescaleDB 换到 AWS 上的 ClickHouse Cloud，flaky test 检测耗时从最长 **1 小时**降到 **5 分钟以内**，服务故障明显减少。
- 应用数据与可观测性数据同在 ClickHouse，agent 只需对接一套 MCP；Matt 估计 AI 辅助分诊每周省回约**半个工程师**的时间（约 20 小时）。
- 团队评估过专门的 AI SRE 产品，结论是「ClickHouse Observability + MCP + Claude Code/Codex」已经够用，不必再引入一家供应商。

## 导读

这是一篇客户案例，讲的是 Trunk 如何在两年里做了两次迁移：先把可观测性从 Datadog 搬到 ClickHouse Observability，再把分析存储从自管 TimescaleDB 搬到 ClickHouse Cloud。真正值得读的不是「便宜了多少倍」，而是两个判断：一是当 agent 让日志量暴涨时，「按流量百分比采样」这条老路会直接失效，必须换掉存储引擎才能全量保留；二是把应用数据和遥测数据放进同一个数据库，能让 AI 分诊少跨一套技术栈。读完你能拿到一条从 Datadog/TimescaleDB 迁移出来的具体路径，以及迁移过程中的取舍。

---

[Trunk](https://trunk.io/) 是一个 CI 加速平台，帮工程团队以「工程师和 agent 写代码的速度」交付代码。联合创始人兼 CTO Matt Matheson 解释说，这家公司成立的前提是：做开发者工具的那帮团队，人手普遍不足。

「你看 Facebook、Google 这种大厂，他们在开发者体验和开发者生产力上砸了很多钱，」他说。「我们想把这些服务和工具做出来、民主化，带给那些养不起 10 人、15 人或 100 人团队的公司，但仍让他们享受到同等质量的开发者体验。」

随着编码 agent 让团队每天开的 pull request 数量成倍增长，这个缺口只会更大。Trunk 的应对方式是做一个建立**共享数据层**之上的统一平台：[Dynamic CI](https://trunk.io/dynamic-ci) 用它跳过某次改动不需要的 CI 任务；[Flaky Tests](https://trunk.io/flaky-tests) 用它自动发现并隔离不可靠的测试；[Merge Queue](https://trunk.io/merge-queue) 用它并行测试互不相关的改动，让 main 分支保持绿色。Brex、Ramp、Zillow 等团队都在用。

那个共享数据层是平台的心脏，而 Matt 说，把它做对试了好几轮。「等我们上了 ClickHouse Cloud，学会怎么真正把它和我们正在解决的问题结合起来，」他说，「用户体验好多了，成本显著下降，运维自己产品的投入也大幅减少。」

我们和 Matt 以及平台工程师 Patrice Boisclair-Laberge 聊了聊：他们如何用自管的 ClickHouse Observability 替换 Datadog，把可观测性成本降了 15–20 倍；以及如何从 TimescaleDB 迁到 AWS 上的 [ClickHouse Cloud](https://clickhouse.com/cloud)，让 flaky test 检测变得更快、更可靠。

## 从 Datadog 里只看 15% 的日志，到 ClickHouse Observability 里的 100% {#from_15_of_logs_in_datadog_to_100_in_clickhouse_observability}

Matt 说，可观测性对 Trunk 的重要性超过多数同规模创业公司，因为它产品的一部分处在客户的关键路径上。merge queue 把守着客户仓库的每一次改动；flaky test 隔离则避免不可靠的测试卡住这些工作。

「这些东西一挂，客户就没法干活了，」他说。「能在客户察觉之前就知道有问题、提前阻止或修好，对我们维护客户关系至关重要。我们绝不想拿声誉去冒险。」

Trunk 此前的可观测性体系是围绕 Datadog 搭的。但到了 2025 年，成本已经无法承受。「转向 agent 意味着我们需要更多数据、更多日志才能把事做成。我们需要一个成本上可承受的新方案来搭可观测性平台。」

团队此前已经把分析负载迁到 ClickHouse，所以当 Patrice 得知 ClickHouse [收购了 HyperDX](https://clickhouse.com/blog/clickhouse-acquires-hyperdx-the-future-of-open-source-observability) 时，他决定试一下。HyperDX 后来成了 ClickStack——ClickHouse 的开源可观测性栈——的 UI。

Trunk 本来就用 OpenTelemetry 采集指标，所以搭建过程很直接：装上 ClickStack 的 [OpenTelemetry collector](https://clickhouse.com/docs/clickstack/ingesting-data/collector)，然后开始上传，看板和排查都用 ClickStack UI。

在用 Datadog 的末期，为了控成本，Trunk 只把 15% 的流量送给它。今天，100% 的流量进入 ClickHouse Observability，团队也不再对日志采样：info 及以上级别的日志全部保留，约每分钟 37.5 万行日志、220 万条链路，保留 30 天。Patrice 估算，ClickHouse Observability 的运行成本比 Datadog 便宜 15–20 倍。

> 「在 ClickHouse Observability 里做 on-call 排查，速度已经和当年在 Datadog 上一样快，但现在是基于 100% 的日志。那是我们想要达到的黄金标准，很高兴我们做到了。」—— Patrice Boisclair-Laberge，Trunk 平台工程师

## 一个平台，同时服务人和 agent 的可观测性 {#a_unified_platform_for_people_and_agent_observability}

对 Matt 来说，一个关键好处是把链路、日志和指标放在同一个屋檐下。「ClickHouse Observability 里数据更全，人和 agent 的 on-call 响应就更快，」他说。「我可以抓出打到这个 endpoint 的链路，把相关的日志全部拉出来，看看指标上有没有时间上的相关性，然后在一个地方把整个故事拼起来。」

Patrice 说，Trunk 的 agent 很擅长在 ClickHouse Observability 里查问题，它们连看板也接管了。「最近六个月我们大概没有一个是人手做的看板。我们都用 [ClickStack MCP](https://clickhouse.com/docs/clickstack/mcp) 或者 notebook 来生成。你只要告诉 agent 你想要什么，它就把看板做出来。太棒了。」

agent 在应用侧承担的工作也越来越多。Trunk 有一个内部事故机器人，通过 MCP server 查询自己的应用表，既可以由事故自动触发，也可以人工调用来查某个客户的使用情况。「销售能更容易地自己排查问题，不必那么频繁地升级给工程师，」Patrice 说。Matt 表示同意，并补充：「完全不碰产品线的团队，也能直接派 Claude Code 去查任何客户问题。」

因为 Trunk 的应用数据和可观测性数据都在 ClickHouse 里，agent 需要跨的技术栈就更少。

> 「我希望大家学尽量少的技术，这对 AI 同样成立——这意味着我们需要的 MCP 更少。AI 模型用 ClickHouse 做可观测性真的很强，尤其配合 ClickStack MCP，而排查一次故障往往两边都要查。」—— Matt Matheson，Trunk 联合创始人兼 CTO

Trunk 评估过其他领先的 AI SRE 工具，但觉得没必要。「说到底，ClickHouse Observability + MCP + Claude Code 或 Codex 效果一样好，」Matt 说。「没必要为了响应事故、把问题修好再引入一整个供应商。」他估计，用 ClickStack 做 AI 辅助分诊，能省回大约半个工程师的时间，也就是每周约 20 小时。

Matt 说，对 Trunk 而言，靠 agent 做分诊已经是必需。「这绝对是 mission-critical：我们要以很小的团队既交付大量功能，又维持高质量的服务。没有那种常在线、AI 辅助的分诊，这根本不可能——而有了一个现成的 agent 加上对 ClickHouse Observability 的访问，效果惊人。」

> 💡 **译注**：这里的因果方向值得留意——Trunk 不是因为「想用 AI」才把两类数据塞进同一个库，而是因为 agent 分诊的成本与「要跨几个数据源」直接成正比：每多一个 MCP、多一套查询语言，agent 就要多一次工具调用、多一次上下文切换，出错概率和 token 开销一起上升。所以「统一存储」在 AI 时代不只是运维简化，而是把 agent 的工具面收窄到一套 ClickHouse SQL，这才是「每周省 20 小时」背后的机制。

## 把分析存储从 TimescaleDB 迁到 ClickHouse Cloud {#migrating_analytics_from_timescaledb_to_clickhouse_cloud}

在用 ClickHouse 之前，Trunk 把客户的测试与 CI 数据存在 TimescaleDB 里——那是 Postgres 的一个时序扩展。一开始团队用的是 Timescale 的托管服务，但按 Patrice 的说法，「我们碰到了一大堆性能问题」。

他们改成自管裸金属服务器，本地 SSD 上跑 Postgres 和 TimescaleDB。性能上去了，运维却成了负担。「我们做了很多定制工作，」Matt 说。「我们深深陷在改 Timescale 内部东西的泥潭里，而那些本来不该我们去碰。」

Patrice 回忆说，团队钻研过 Postgres 的函数，还重写了一些以更好贴合 Trunk 的负载。他估计，Timescale 每年要吃掉公司大约半个工程师的时间。围绕 Timescale 的所有处理也拖慢了产品，检测一个 flaky test 最长要一个小时。「对我们来说已经不可维护了，我经常半夜被叫起来，」他说。

发现 ClickHouse 后，团队先试了自托管，随后在 Trunk 所在区域可以私网连接之后，很快转向全托管的 [ClickHouse Cloud](https://clickhouse.com/cloud)——他们数据量大的负载需要私网连接来避免出网费用。

Patrice 曾在裸金属上跑了一年半的 Postgres，他承认自己当时怀疑 SaaS 数据库能有多好的性能。「但一测 ClickHouse Cloud，性能非常好，」他说。「实践出真知。」

## 检测更快、能上新功能、成本更低 {#faster_detection_new_features_and_lower_costs}

Trunk 分阶段迁离 TimescaleDB：先用 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 把数据从 Postgres 同步进 ClickHouse，再改成双写，最后只写 ClickHouse 并删掉 Timescale 的表。少数 Postgres 表还在通过 ClickPipes 复制。团队大量依赖 ClickHouse 的[文档](https://clickhouse.com/docs/concepts/best-practices)。「我们从中学到了很多，」Patrice 说。

客户看不到迁移本身，但他们注意到了 flaky test 检测从最长一小时降到最多五分钟。Matt 解释说，因为 ClickHouse 扛住了数据量，分析任务跑得更快、更频繁。「这对客户是巨大的改善，可靠性也上了一个台阶，」他说。「如果回看我们自己的事故，采用 ClickHouse 会是一个巨大的分水岭——服务问题像是断崖式下降。」

「确实收到了关于检测变快的正面反馈，」他补充道。「但这个领域的好消息就是没有消息。真正发生的是，客户找我们的次数变少了。」

更快的查询还解锁了 rollup 和 CI 用量的实时视图之类的新功能。「有很多我们想做的功能，在 TimescaleDB 上根本不可能，」Patrice 说。「它们会是两三分钟的页面加载，不可接受。而用 ClickHouse，就是几秒钟的事。」在幕后，团队下线了大量遗留 ETL 管道，改由[物化视图](https://clickhouse.com/docs/concepts/features/materialized-views)处理或实时计算。

对 Matt 来说，回报体现在速度上。「我们能交付更多功能，」他说。「最初我们的命题是『把 flaky test 找出来』，那只是矛尖。但一上 ClickHouse，做任何其他类型的数据分析都变得很容易，比如找慢测试、新测试、集群分析。那些一直在 roadmap 上的东西，突然之间就能很快交付了。」

Trunk 现在每天处理近 20 亿条测试结果，客户负载比它在 Postgres 上时大 10–15 倍。「扩展性惊人，」Patrice 说。

Matt 补充说，单看数据库本身，Timescale 的运营成本可能更低，但 Trunk 为了做数据处理跑了「大量在 ClickHouse 里几乎免费、或便宜得多的算力」。再算上 Timescale 消耗的工程时间，他说，「如果全加在一起，ClickHouse 反而便宜得多」。

## 在 ClickHouse Cloud 上快步前进 {#moving_fast_on_clickhouse_cloud}

做完两次迁移，Trunk 打算继续在 ClickHouse 上加码。「ClickHouse 扩展性这么好，我们想把所有东西都放进去，」Matt 说。下一步是把每一次 PagerDuty 告警直接发给一个先读 ClickHouse Observability 的 agent。「人类第一次看问题时拿到的上下文和起点非常宝贵，而这件事发生得那么快，就应该一直发生。」Patrice 提到，ClickHouse 的持续创新让 Trunk 对这项技术和合作关系有信心——比如他们被邀请参加 ClickHouse 的 [PromQL 私有预览](https://clickhouse.com/blog/introducing-promql)，并且打算试用。

Patrice 特意提了一下 ClickHouse 给他们的支持。「团队响应极快，」他说。「而且我们几乎不需要找他们，这很棒。」

对 Matt 而言，能接触 ClickHouse 的产品团队同样有价值。「能对我们在用的东西给反馈、能听到接下来要做什么，非常有用，」他说。「这是了解 roadmap、让我们的声音被听到的好途径。」

被要求总结团队到目前为止用 ClickHouse 做可观测性和实时分析的体验时，Patrice 说得简短：「它让我们能快步前进，我们很喜欢这一点。」

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内用 ClickHouse Cloud 起步，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-3070-get-started-today-sign-up&utm_blogctaid=3070)

---

## 总结

- **成本下降来自「换引擎 + 涨配额」两件事同时发生**：单价便宜 15–20 倍，同时把采集比例从 15% 提到 100%、取消日志采样——如果只是同一套架构里砍量，降本会以可见性为代价。
- **agent 让「按百分比采样」失效**：日志量随 agent 增长后，采样等于在排查时丢掉关键那一条；先换掉存储引擎，才有资格谈全量保留。
- **flaky test 检测从 1 小时到 5 分钟，靠的是「分析库不再和产品库互相拖累」**：TimescaleDB 时代的瓶颈不只是查询慢，更是围绕它的一整套处理拖住了产品。
- **统一存储的价值在 AI 时代被放大**：应用数据与遥测数据同库，agent 只需一套 MCP、一门 SQL，「每周省 20 小时」是工具面收窄的直接收益。
- **迁移用「ClickPipes → 双写 → 只写新库」三段走**：每一步都可回退，最后才删旧表；这是运营库迁移里最稳的顺序。
- **容易踩的坑**：只算数据库单价会得出相反结论——Timescale 的月账单可能更低，但把工程时间与额外算力算进去，结论就反过来了。

一句话概括：Trunk 的故事不是「ClickHouse 比 Datadog 便宜」，而是「把存储引擎换成按写入吞吐设计的列式库之后，才付得起全量采集的账单」。
