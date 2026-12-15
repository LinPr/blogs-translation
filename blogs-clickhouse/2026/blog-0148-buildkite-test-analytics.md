# Buildkite 如何用 ClickHouse Cloud 重构测试分析并大幅降本

> 原文标题：How Buildkite transformed test analytics and cut costs with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/buildkite-test-analytics
> 发布日期：2026-01-27
> 原文作者：ClickHouse

---

## 核心要点

- Buildkite 的 Test Engine 把实时测试分析从 Flink 预聚合迁到 ClickHouse Cloud 的**按需查询**，在写入量翻两番的同时，每月基础设施净支出下降**五位数美元**。
- 现在轻松扛住**每月 120 亿**次测试执行、持续峰值**超过 25,000 事件/秒**，ClickHouse 里已有约 **700 亿**条记录，且还没用上 TTL 清理。
- 关键使能项是 ClickHouse 的 **JSON 数据类型**：客户可以打任意标签（实例类型、架构、语言版本、云厂商、feature flag），ClickHouse 自动为每个 key 建列，从而支持高基数交互式分析。
- 迁走的旧家当被彻底拆掉：Flink 负载缩减**超过 60%**、**完全下线 DynamoDB**、Aurora Postgres 容量**砍半**、删掉大量 Postgres 表与 Kafka topic。
- 按 Gordon Chan 的「餐巾纸算术」，每在 ClickHouse 上花 1 美元，就在别处省下 8 美元——**1:8 的比例**。

## 导读

Buildkite 的 CI/CD 平台跑在 Slack、Reddit、Canva、Airbnb、Shopify、Uber 的流水线后面，其 Test Engine 需要把客户成千上万次构建里的测试结果聚起来、标出 flaky 测试、并把大测试套件切分到多台机器上。2024 年他们花六个月从 Rails + Postgres 迁到 Kafka + Flink + DynamoDB + Iceberg 的流式架构，结果发现「能存」不等于「能查」。这篇文章讲的是他们为什么最终选了 ClickHouse Cloud，以及迁移半年后的真实数字：查询延迟、成本、删掉的组件，还有那个 1:8 的投入产出比。适合正在为高基数、可交互分析寻找引擎的团队参考。

---

如果你在大规模地做软件，很可能已经知道 [Buildkite](http://Buildkite)。这家公司的 CI/CD 平台跑在 Slack、Reddit、Canva、Airbnb、Shopify、Uber 等工程组织的流水线后面。团队用它来放心地交付代码、协调复杂的 CI 流程，甚至编排 AI 模型训练负载。

在这个平台内部，Buildkite Test Engine 帮团队更懂自己的测试套件，从而加快构建。它把成千上万次构建的结果聚合起来，标出 flaky 测试，并把庞大的测试套件切分到成队的机器上并行跑。正如资深软件工程师 Gordon Chan 所说：「这是一大堆我们必须存下来、并在 UI 和看板里回吐给客户的数据。」

今年，在[惠灵顿](https://clickhouse.com/videos/wellington-meetup-buildkite-clickhouse-test-analytics)和[墨尔本](https://clickhouse.com/videos/melbourne-meetup-buildkite-20sep25)的 ClickHouse meetup 上，Gordon 讲了 Test Engine 如何从一个简单的 Rails 应用走到流式架构，以及团队最终为什么选择 [ClickHouse Cloud](https://clickhouse.com/cloud) 来支撑面向客户的分析。

## 从 Rails 应用走到流式架构的过载

Test Engine 最早是传统架构：Ruby on Rails 加 Postgres 后端。「当时这样很好，能起步就行」，Gordon 说。「但随着越来越多客户想用这个产品，我们意识到这套架构无法以客户要求的速度和规模提供信息。我们需要扩展平台。」

于是在 2024 年，团队花了六个月重新设计接入层：引入 Kafka 传递测试事件，引入 Flink 做一部分有状态处理和预聚合。数据流进多个存储：一部分聚合放 Postgres，DynamoDB 用于快速键值查询，S3 里的 Iceberg 表通过 Athena（后来是 Trino）查询以支持灵活分析。有一阵子，这看起来是成功的。「我们为大型企业客户解锁了这个平台」，Gordon 说。「他们能接上 Test Engine，大家都满意。」

但客户看到可能性之后，就想要更多。「客户有非常强烈的需求，要用对他们来说直观的方式去利用这些数据」，Gordon 说。他们想给每一次测试执行打上任意元数据标签——实例类型、架构、语言版本、云厂商、feature flag——然后即时切片、切块、分组。

现有工具并不是为这种级别的交互式高基数分析而建的。Flink 很适合「基于规则的动作」，比如检测 flaky 测试，但「不太擅长跨大量用户自定义标签做聚合」。DynamoDB「适合快速取单条记录，但实在不太能做实时分析」。Iceberg 加 Athena 或 Trino 提供了灵活的查询能力，但速度远远不够。至于 Kafka，Gordon 说它「从来就不是为我想做的那种查询或聚合设计的」。

简言之，Test Engine 有数据，但没有客户要的那种交互式分析体验。团队知道他们需要另一种引擎。

## 为什么 ClickHouse Cloud 正好合适

到 2024 年底，Buildkite 在寻找一个「为打标签而生的魔法数据库」——一个能支撑跨数十亿次测试执行的实时分析、又不依赖重型预聚合的系统。他们评估了几个 OLAP 选项，包括 Apache Druid 和 Pinot，但 ClickHouse 很快就脱颖而出。

第一个理由很直白：「ClickHouse 快得惊人」，Gordon 说。除此之外，他们想要高可用、久经战场、能扩展又不需要太多运维的东西。ClickHouse 满足了这些条件。Gordon 看过 ClickHouse 创造者 Alexey Milovidov 的演讲，对他那种自底向上、贴着硬件设计的思路「印象非常深」。这也印证了他从「朋友和业界其他公司」那里听到的评价——大家都在说 ClickHouse 的好话。

另一个重要吸引力是上手有多容易。团队花几分钟就下载了二进制、在本地跑起来，并把一份生产数据样本灌了进去。「我们在本地测试、并且很快证明它确实很快，这件事对我们来说非常容易」，Gordon 回忆道。ClickHouse 的 [SQL 兼容性](https://clickhouse.com/docs/sql-reference)也助长了这种对开发者友好的感受。「对我们那些不是数据工程师的工程师来说，它非常熟悉、非常容易上手。」

ClickHouse 新的 [JSON 数据类型](https://clickhouse.com/docs/sql-reference/data-types/newjson)最终促成了决定。Test Engine 的愿景依赖任意标签：客户应当能挂上任何他们在意的元数据，并高效地查询它。「能把元数据直接送进这个 JSON 数据类型、然后让 ClickHouse 为每个 key 建出独立的列，这太棒了」，Gordon 说。

在本地验证 ClickHouse 之后，团队在 AWS 上起了一个自托管实例，甚至为 AWS re:Invent 做了一个基于 ClickHouse 的原型。「客户相当兴奋，所以我们必须考虑把这个方案产品化」，Gordon 说。这促使他们思考愿意承担多少运维开销。「我们不想做大量数据库运维工作」，他解释道。「我们不想操心升级、打补丁、扩缩容。所以 [ClickHouse Cloud](https://clickhouse.com/cloud) 是个好方案。」

他们在 12 月与 ClickHouse 团队接触，一个月后，在法务、风险和财务都放行之后，他们成为付费客户。此后团队迅速从原型走到第一批由 ClickHouse 驱动的功能上线——这标志着 Test Engine 处理分析方式的转变。

## 六个月后：从试点到生产

第一个生产用例范围很窄但很有力：在不依赖预先算好的报表的前提下，对打上标签的测试事件做实时分析。有了 ClickHouse Cloud，客户可以按实例类型、架构或云厂商对 P50 测试耗时分组，并发现类似「这个更新的 VM 系列在同样价格下快 25%」这样的规律。

「我们对查询性能感到惊讶」，Gordon 说。「那次成功给了我们信心，把更多负载迁到 ClickHouse，为客户解锁更多分析能力，也让后端更一致。」

到 [Gordon 2025 年 9 月在墨尔本演讲](https://clickhouse.com/videos/melbourne-meetup-buildkite-20sep25)时，ClickHouse 已经成为 Test Engine 运行的分析骨干，用一个单一的实时分析层取代了由预聚合和各种存储系统拼成的一堆东西。

![Buildkite User Story Issue 1214.jpg](https://clickhouse.com/uploads/Buildkite_User_Story_Issue_1214_a6c8e7b420.jpg)

*测试结果从客户的 CI/CD 流水线流入 ClickHouse Cloud 做实时分析。*

在当前的架构里，客户从自己的 CI/CD 流水线发出测试结果，Kafka 缓冲并传递这些事件，Flink 处理有状态逻辑，其中大部分数据落到 ClickHouse Cloud。Test Engine 的 UI 仍跑在 Buildkite 那个由 Postgres 支撑的 Rails 单体应用里，但几乎每一条分析查询现在都打到 ClickHouse。

数字能说明问题。Gordon 二月份第一次分享时，Test Engine 每月接入约 **30 亿**次测试执行。六个月后，这个数字翻了两番，达到 **120 亿**，并持续出现每秒 25,000 事件以上的峰值。「目前 ClickHouse 里大约有 700 亿条记录，而这只是从今年年初算起」，他说，并提到他们甚至还不需要用[基于 TTL 的过期清理](https://clickhouse.com/docs/guides/developer/ttl)。

重要的是，ClickHouse 同时撑住了写入与读取两侧。写入路径上，把每秒 25,000 个事件写进 Postgres「基本不可能，除非做大量调优」，Gordon 说。「用 ClickHouse，就很轻松。」

读取路径上，ClickHouse Cloud 会把查询分发到多个节点——「所以需要时就能扩」，他说。「而如果我们发现客户想要更复杂的分析，我们还有更多优化读取性能的手段——比如[选对主键](https://clickhouse.com/docs/best-practices/choosing-a-primary-key)、用[物化视图](https://clickhouse.com/docs/materialized-views)、用[跳数索引](https://clickhouse.com/docs/optimize/skipping-indexes)之类的东西。」

## 更健康的成本账单，更开心的客户

对 Buildkite 来说，ClickHouse 的影响是巨大的。正如 Gordon 所说：「把负载迁到 ClickHouse Cloud，简化了我们的后端系统、降低了成本、解锁了更多分析可能性，也让团队能快速交付新功能。」

他分享了团队一个叫 `#social-salmon` 的 Slack 频道的截图——工程师们在那里庆祝那些红色（删除）行多于绿色的 GitHub PR。随着负载迁到 ClickHouse，这个频道热闹起来。「代码库因此更健康了」，Gordon 说。

以前，Flink 作业 24 小时不停跑，为现存的每一个测试预聚合指标（比如每日测试耗时），再同步进 DynamoDB、Postgres 和 Iceberg 表，中间还有 Kafka topic 和 ETL 胶水。「这相当贵，而且不管客户是否需要这些数据，它都一直在跑」，Gordon 说。

今天，这套机器大部分已经不存在了。测试分片数据、flaky 测试分析、构建级洞察，以及通用的搜索与筛选，现在都以按需查询的形式打到 ClickHouse 上。「把旧实现拆掉真的很有满足感」，Gordon 说。「我们删了很多代码，删掉了很多 Postgres 表，删了很多 Kafka topic，下线了很多作业，还彻底停用了 DynamoDB。」

![image2.png](https://clickhouse.com/uploads/image2_917cd801ae.png)

*随着负载迁到 ClickHouse Cloud，Buildkite 的工程师们在庆祝代码被删除。*

财务上，影响同样巨大。在同一段时间里事件量翻了两番，而 Test Engine 的基础设施净支出每月下降五位数。按 Gordon 的餐巾纸算术，每在 ClickHouse 上花 1 美元，团队就在别处省下 8 美元——「1:8 的比例」，他说。其中大部分来自把 Flink 负载缩减超过 60%、下线 DynamoDB，以及把 Aurora Postgres 容量砍掉一半。

「多亏 ClickHouse Cloud，我们用更少的资源做了更多的事，并给客户交付了比以往更强的工具能力」，Gordon 说。

最后这一点——关于客户——才是最重要的。依赖 Test Engine 的团队现在得到的是更快的速度、更大的灵活性，以及多得多的掌控力。「ClickHouse 让我们能为客户提供按需、实时的分析，客户现在可以用对他们直观的方式利用数据，而不必依赖预先打印好的报表」，Gordon 说。「它给了客户按需切片切块数据的自由。」

## 为速度而生，也要有「机械同理心」

Gordon 用赛车传奇 Jackie Stewart 的一句话结束了他的墨尔本演讲：「你不必成为工程师才能当赛车手，但你必须对机械有同理心。」

对 Buildkite 和 Test Engine 团队来说，ClickHouse 会回报这种同理心。它快到能跟上世界级的工程团队，灵活到能表达他们真正想问的问题，又简单到一个小产品团队就能运维它，而不必转职成全职 DBA。

「迁到 ClickHouse 简化了我们的技术栈、降低了成本，并解锁了多得多的能力和可能性」，Gordon 说。「客户对我们最近交付的新功能以及这些功能的交付速度非常满意。」

归根结底，用 Gordon 的话说：「一切都是为了帮团队尽可能快地构建和部署。」

> 💡 **译注**：为什么 JSON 数据类型会成为这个场景的决定性因素？因为「任意标签」本质是**高基数、动态 schema**。传统做法要么把标签塞进 Map 列（查询时每个 key 都要查一遍，无法建索引、无法确定类型），要么为每个可能的标签建列（客户新增一个标签就要改表结构，产品无法自助）。ClickHouse 的 JSON 类型走的是第三条路：写入时把 JSON 的每个路径「类型化」，对高频路径在后端物化成真正的独立子列，查询时 `json.tags.instance_type` 就等同于查一个普通列，能享受主键与跳数索引。这就是为什么 Gordon 说「为每个 key 建出独立的列」太棒了——它让产品团队不必预知客户会打什么标签，也不必为每个新标签做工程排期。

---

## 想让你的团队的数据运营也能扩展？

想看看 ClickHouse 在你的数据上表现如何？几分钟就能开始用 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-45-looking-to-scale-your-team-s-data-operations-sign-up&utm_blogctaid=45)

---

## 总结

- **「能存」和「能查」是两个问题。** Kafka + Flink + DynamoDB + Iceberg 组合把数据接住了，但高基数、任意标签的交互式分析仍需另找引擎——这是很多团队在流式架构落地后遇到的第二阶段瓶颈。
- **去掉预聚合比优化预聚合更省钱。** 旧 Flink 作业不管有没有人看都在 24 小时预聚合；改成按需查询后，计算只在实际查询发生时付钱，这是成本下降的主因，而不是单价便宜。
- **JSON 类型解决动态 schema 的排期问题。** 客户自定义标签如果靠加列实现，每个新标签都需要工程介入；路径物化成子列之后，产品能自助扩展，索引也还在。
- **迁移的经济性要用「净额」衡量。** 1:8 的比例来自 Flink 缩减 60%、下线 DynamoDB、Aurora 砍半这些具体动作，而不是单纯把账单从一个供应商挪到另一个供应商。
- **小团队运维是选型的隐性条件。** 「不想操心升级、打补丁、扩缩容」直接把选项从自托管收窄到托管服务，这一条对产品团队往往比性能更决定性。
