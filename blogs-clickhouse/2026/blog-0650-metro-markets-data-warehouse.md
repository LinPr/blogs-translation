# 不止于数据仓库：METRO Markets 如何在 ClickHouse Cloud 上搭出「什么都能干」的数据平台

> 原文标题：Beyond the warehouse: How METRO Markets built a do-it-all data platform on ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/metro-markets-data-warehouse
> 发布日期：2026-06-18

---

## 核心要点

- METRO Markets 用 ClickHouse Cloud 同时承载数据仓库、实时卖家分析、信用风险建模、可观测性和新的 AI 用例，**一套系统覆盖五类负载**。
- 迁移前是自建的 Impala + Kudu 栈，团队在 2020 年前后明确感到「维护失控、扩不动」；换成 ClickHouse 后公司历史上**第一次**把全部数据收进同一个仓库。
- 选型不是拍脑袋：团队把 BigQuery、Snowflake、ClickHouse 放在**生产查询**上实测，某个查询从 **4 秒降到 200 毫秒以内**。
- 数据摄入以 Airbyte 的 CDC 连接器为主（从 MySQL、Postgres 抽数），去重靠 **ReplacingMergeTree** 加实验性的 cleanup 特性；团队计划等 GCP 支持后换用 ClickPipes。
- **Query API endpoints** 被用来做轻量 feature store：每笔交易从 ClickHouse 取用户特征并端到端产出预测，中间不插任何其他系统。
- 收益落在存储上：同一份数据从 MySQL 的 1 TB 变成 ClickHouse 里的约 100 MB（作者口径），单位存储成本同步下降。

## 导读

这篇是 METRO Markets（METRO 集团旗下的餐饮酒店 B2B 在线市场）数据团队的口述案例，回答一个很实际的问题：一家数据量不大但增长很快的公司，为什么不用集团统一推荐的 BigQuery，而另选 ClickHouse。答案分两层——查询实测更快，且成本可预测。真正有意思的是后半段：原本只为了替换数据仓库的项目，长成了覆盖实时分析、信用风控、日志可观测性和 LLM 工具的统一平台。读完你能看到「选对底座」如何反过来改变团队的排期方式与职责边界。

---

放眼欧洲，那家蓝黄色招牌的 [METRO](https://www.metroag.de/en) 批发卖场是再熟悉不过的景象。六十年来，这种现购自运（cash-and-carry）仓储店为欧洲大陆的餐厅、酒店和餐饮承办商供货，覆盖 20 多个国家的 600 多个门店，也把 METRO 牢牢钉在世界最大零售商之一的位置上。

但 2018 年，公司内部一支团队审视 B2B 电商格局时看到了一个缺口：即便是 METRO 这样体量的公司，能提供给客户的也只是他们经营所需的一小部分。一个专为餐饮酒店行业打造的在线市场，能提供远超任何实体门店库存的选品范围。

[METRO Markets](https://metro-markets.de/) 于 2019 年 9 月在德国上线，如今在六个欧洲国家运营，向酒店、餐厅和餐饮承办企业提供超过 100 万件商品，这些企业构成了它的客户群。在幕后，一支精简的数据团队支撑着平台运转所需的全部智能——从卖家分析、信用风险评分，到行为数据和运维日志——所有这些都跑在 [ClickHouse Cloud](https://clickhouse.com/cloud) 上。

我们和 METRO Markets 团队聊了聊：他们寻找一个更好的数据仓库的过程，如何最终带来了一件更有价值、也更有野心的东西——一个让公司每个团队都能实时看到同一份现实的统一平台。

## 数据层的成长烦恼

2020 年 Luis Jurado 以数据工程团队负责人身份加入时，迎接他的是一个跑得比它的基础设施更快的公司。他们自建的数据栈基于 Impala 和 Kudu——Hadoop 生态里的工具，在某个规模区间内是合理选择，但已经开始显出极限。「公司一长大，它就控制不住了，」他说，「内部维护问题很多，扩容也不容易。」

随着业务扩张，数据可靠性成了越来越大的隐忧。工程团队为了跟上需求另建了并行的数据存储，但业务报表依然依赖 Impala，而 Impala 越来越难满足不断长大的 METRO Markets 对可靠性和一致性的期待。「不同团队在看不同的数字，」工程运维与安全负责人 Hakan Dilaver 说。对一家要对定价、物流和信用做实时决策的公司来说，这种错位是有真实代价的。

还有人的代价。尽管公司规模在长，数据团队的扩张却没跟上其他部门。数据工程与科学负责人 Markus Nutz 描述说，有才华的人把太多时间花在「检查昨晚是不是又崩了」上，而不是做真正推动进展的工作。他们需要一个让大家日子都好过一点的东西……用 Markus 的话说，「一个能自己好好跑起来的东西」。

## 少有人走的那条路

开始找替代方案时，最显眼的选择是 Google BigQuery。那是整个 METRO 集团在用的东西，而且正如 Luis 所说，「选一套跟集团其他地方不一样的工具，总是需要额外的解释和共识。」

即便如此，团队还是做了一次正经的评估，把 BigQuery、Snowflake 和 ClickHouse 放在他们生产环境真实运行的查询上对比。无论查询大小，Luis 说，「ClickHouse 都跑得更快。」在一条格外吃力的查询上，我们观察到各平台的完成时间差距明显；另一条查询的响应时间则从 4 秒掉到 200 毫秒以内。

但光靠性能赢不下这场辩论。「从业务角度看，我们还需要能预测成本，」Luis 说，「用替代方案时，成本可预测性是个挑战。虽然有能封顶花费的控制手段，但我们发现它们都带着性能上的折衷，不适合我们的场景。」相比之下，ClickHouse 的[定价模型](https://clickhouse.com/pricing?plan=scale&provider=aws&region=us-east-1&hours=8&storageCompressed=false)让他们能在不牺牲查询速度的前提下预估支出。

「我们需要数据旅程的下一步，」Luis 说，「我们分析了几款工具，测了其中一些，最后落在 ClickHouse 上。」

## 打地基

在当前架构里，数据搬运主要由 Airbyte 承担：通过 CDC 连接器从 MySQL 和 Postgres 源抽取，写入 ClickHouse。不过团队计划等 GCP 支持可用后，试用 ClickHouse 原生的摄入引擎 [ClickPipes](https://clickhouse.com/cloud/clickpipes)。后台合并期间的去重，他们用 ClickHouse 的 [ReplacingMergeTree 引擎](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree)，外加一个实验性的 cleanup 特性。「我们期待 ClickPipes 在 GCP 上可用之后用它进一步简化这套基础设施，」Markus 说。

一个特别的麻烦是 Google Analytics 数据：它放在 BigQuery 里，没法走标准连接器搬。团队的解法是把数据导出到云存储桶，再通过外部表加载进 ClickHouse。Markus 称之为「一大步前进」，并补充说：「我们现在终于把公司的全部数据放进了同一个数据仓库。」

在消费侧，Luis 说 ClickHouse 的广泛兼容性和它的摄入能力一样重要。「我们用 Impala 的时候，能用的驱动只有 ODBC 或 JDBC，」他解释说，「我们的服务大多用 PHP 写，我们没法用 Grafana 或 Looker Studio。」ClickHouse 的 MySQL 协议端点改变了这一点，开发者和业务分析师都能用自己喜欢的工具查同一份数据。

## 一个数据平台，很多个故事

METRO Markets 采用 ClickHouse 时，没人预料到它会这么快超出最初的任务范围。一个起初定位为数据仓库的项目，长成了一个横跨存储、分析、机器学习和可观测性的可扩展平台。

今天，ClickHouse 是公司的中心[数据仓库](https://clickhouse.com/resources/engineering/choosing-cloud-data-warehouse)，把事务数据、行为数据和 MongoDB 集合收在一处。「这是 METRO Markets 成立以来我们一直没做到的事，」Markus 说。

在这层地基上长出来的是一层不断扩张的[实时分析](https://clickhouse.com/resources/engineering/what-is-real-time-analytics)能力。在平台上售货的商家能近乎实时地看到自己是否按时履约、价格竞争力如何、商品表现怎样。因为这直接影响卖家如何经营生意，数据必须又快又可用——ClickHouse 两样都扛得住。

ClickHouse 的 [Query API endpoints 功能](https://clickhouse.com/docs/cloud/get-started/query-endpoints)（Markus 称之为「一个不错的惊喜……文档把它讲得有点太保守了」）已经成为其中若干用例的中枢。团队用它把 VIP 等级、账户标记这类用户特征即时暴露给下游系统；它也为公司信用风险模型支撑着一个轻量级[特征库](https://clickhouse.com/blog/powering-featurestores-with-clickhouse)。每笔交易都从 ClickHouse 拉取用户特征，端到端产出预测，中间不需要任何中间系统。「想想你通常会怎么搭一个特征库——那一堆基础设施、摄入管道——这本来像是一场赌博，」Markus 说，「但我们赌了，而且效果非常好。」

各团队也在开始把 ClickHouse 用于[可观测性](https://clickhouse.com/resources/engineering/observability)。全公司的工程师用它存储和查询运维日志，尤其是面向卖家平台的 API 日志——能在不另建一套指标层的情况下随手跑计数和限流查询，省下大量时间。「用 ClickHouse，你直接去查就行，」Luis 说，「换成标准日志方案，那会非常困难。」Hakan 补充说，团队正在探索把他们最大的日志分区之一从 Datadog 搬到 ClickHouse。

然后还有没人规划过的 AI 用例。若干内部团队在探索 LLM 驱动的工具，帮面向客户的员工查订单信息、更快解决问题。通往相关数据阻力最小的那条路，几乎总是指向 ClickHouse。这也印证了 [ClickHouse 在全行业看到的加速趋势](https://clickhouse.com/blog/ai-redrawing-database-market)：当 AI agent 成为数据的主要接口，它们底下的数据库必须快、能并发、且永远在线。

## 更便宜、更快、更可靠

ClickHouse 的影响首先体现在存储上，而按 Luis 的解释，存储直接决定成本。「我跟 Hakan 聊天时总说，『MySQL 里这 1 TB 数据存着要花 X 美元，搬到 ClickHouse 之后它变成 100 MB，而每 GB 的存储还更便宜』，」他说，「所以这是明确的胜利。」

选择托管方案也被证明很重要。亲身经历过自己运维 Impala 和 Kudu 的负担之后，团队刻意决定让 [ClickHouse Cloud](https://clickhouse.com/cloud) 去管基础设施。用 Luis 的话说：「我们在上一套方案里尝到了自托管的痛苦，不想再冒一次这个险。」

「对我来说最大的好处，」Markus 说，「是全部数据都可用，而且能快速查询。」针对生产查询做的基准测试表明，ClickHouse 更适合他们这个特定场景和查询模式。

Hakan 同意：「最重要的部分，是能把数据运维集中到一个既快又可靠的方案里。」这份可靠性解决了曾经困扰公司的错位问题。业务和工程不再各自盯着不同的数据源、拿到不同版本的事实，而是通过自选的工具从同一个仓库取数，而平台始终在线。

## 旅程还在继续

在 METRO Markets 内部，连数据平台当初根本没瞄准的团队也找到了在 ClickHouse 上做东西的理由。「因为这套功能集，我们最终用它做的事、从中得到的收益，都超出了预期，」Luis 说。

他补充说，这段旅程远未结束。「未来我们还想把更多东西并进来。」路线图的下一步是把他们的 Kafka 和 Flink 流式基础设施接到 ClickHouse，打开实时流处理用例的大门，把平台再往前推一步。

借助 ClickHouse，一个最初被划定为数据仓库的项目，就这样安静而自然地长成了整家公司的全能数据基础设施。

> 💡 **译注**：这个案例真正值得注意的不是「ClickHouse 比 BigQuery 快」，而是**同一套引擎能同时接住仓库、实时分析、特征库和日志**。传统做法里这四件事分别对应 Impala、ClickHouse/ Druid、Redis 或在线 KV、Elasticsearch 或 Datadog，每一套都自带运维与一致性成本——这正是 METRO Markets 说的「不同团队看到不同数字」。合到一个仓库后，团队省下的不是机时，而是「对账」这项隐形工作。

---

## Get started today

想知道 ClickHouse 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[Sign up](https://console.clickhouse.cloud/signUp?loc=blog-cta-963-get-started-today-sign-up&utm_blogctaid=963)

---

## 总结

- **替代 Hadoop 栈的动机是运维而非跑分**：Impala + Kudu 在某个规模内够用，但自托管意味着扩不动、故障要自己修，数据团队的时间被「看有没有崩」吃掉。
- **选型要把成本可预测性纳入评估**：BigQuery、Snowflake 都能封顶花费，但团队认为那些控制手段带来性能折衷；ClickHouse 的定价模型让他们能同时要速度和可预测的账单。
- **一份数据一个仓库**是全文的核心主张：事务、行为、MongoDB 集合、GA 数据（经云存储桶 + 外部表）最终汇到一处，坏处是摄入路径要自己拼，好处是不再有多版本的事实。
- **Query API endpoints 撑起了轻量特征库**：把 SQL 变成带参数的 HTTP 端点后，特征查询不需要中间件，每笔交易端到端出预测——这是「平台越简单越快」的具体形态。
- **ClickHouse 的 MySQL 协议端点被低估了**：它让 PHP 服务和 Grafana/Looker Studio 这类 BI 工具不必各写一套驱动，直接决定了采用速度。
- 一句话概括：把四类负载并到一个仓库，省下的是对账成本，代价是摄入与去重（ReplacingMergeTree、Airbyte）得自己设计。
