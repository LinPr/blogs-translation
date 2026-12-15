# 告别限制，拥抱数据：Qonto 如何用 ClickHouse Cloud 重新思考可观测性

> 原文标题：Goodbye limitations, hello data: How Qonto is rethinking observability with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/qonto
> 发布日期：2026-05-04

---

## 核心要点

- Qonto 是服务欧洲八国 60 多万家中小企业与自由职业者的数字银行，用 ClickHouse Cloud 支撑整个银行平台的可观测性，把 traces、logs、events 统一到一个后端。
- 从 Grafana Tempo 迁到 ClickHouse Cloud 后，可查询的 trace 时间窗口从 **2–3 小时**拉到 **两周**，且不需要采样、不受基数（cardinality）限制。
- 一个具体例子：ClickHouse 把 **231 TB** 的高基数数据压缩到 **376 GB**，压缩比 **99.84%**，单 S3 存储费用每年省下 **7 万美元**。
- 借助 ClickHouse MCP server，Qonto 做出一位「事故伴侣」（incident companion），任何人用自然语言就能排查事故，不需要写 SQL。
- 架构上是 OTel collector 经 **AWS PrivateLink** 直连 ClickHouse Cloud，Grafana 继续作为查询与看板入口。

## 导读

这篇是 ClickHouse 对 Qonto SRE 可观测性技术负责人 Javier Ortiz 的访谈，回答的问题很具体：当 trace 数据量增长到旧系统撑不住时，是该继续采样、还是换掉存储引擎。Qonto 的答案是后者——把 Tempo 换成 ClickHouse Cloud，直接把查询窗口从几小时拉到两周，并在过程中把「基数是有成本的」这条 Prometheus 时代的铁律废掉。更值得看的是后半段：因为 OTel 的字段语义对 LLM 天然可读，他们用 ClickHouse MCP server 加约 30 行 Python 的只读安全层，做出一位能用自然语言排查事故的 AI 助手。读完你能拿到一套「把可观测性当成数据问题」的完整落地路径，包括它带来的组织收益与尚未解决的边界。

---

## 摘要

- Qonto 用 ClickHouse Cloud 支撑整个银行平台的可观测性，摄取来自欧洲八个市场的 traces、logs 与 events。
- 从用于 tracing 的 Grafana Tempo 迁移到 ClickHouse Cloud 后，查询窗口从 2–3 小时扩展到两周，且没有采样与基数限制。
- 举一个例子，ClickHouse 把 231 TB 高基数数据压缩到 376 GB（压缩比 99.84%），每年节省 7 万美元的 S3 存储成本。
- 借助 ClickHouse MCP server，Qonto 构建了一位 AI 伴侣，让任何人都能用大白话排查事故，无需 SQL。

[Qonto](https://qonto.com/en) 是一家数字银行，服务欧洲八国 60 多万家中小企业与自由职业者。一旦出问题——支付失败、发票走不通、有人登录不上账户——影响是立刻发生的。

对 Qonto 的 SRE 可观测性技术负责人 Javier Ortiz 来说，正是这样的风险决定了工具选型怎么定。「每一秒都算数。」他在[2026 年 2 月巴黎的 ClickHouse meetup](https://www.youtube.com/watch?v=TNitDSq4upc) 上说，「我们投入了大量精力去更快地找到事故根因，去搞清楚到底发生了什么，这样才能学到东西、防止它再次发生。」

我们和 Javier 聊了聊 Qonto 与 ClickHouse 的故事：为什么老系统不够用、是什么让他们选了 [ClickHouse Cloud](https://clickhouse.com/cloud)，以及它如何推动了整个团队对可观测性认知的转变。

## 需要一个更好的数据库

在采用 ClickHouse 之前，Qonto 的可观测性团队在 logs 与 metrics 上的基础已经不错。Javier 说，问题出在 traces 上。「我们看到了 traces 的巨大价值，想让它成为一等公民。」他回忆道，「但当我们想给它加压、往更宽的事件（wide events）方向走时，就撞上了旧系统的上限。」

那套以 Grafana Tempo 为中心的架构里，聚合和查询慢到无法从系统中得到有效洞察。从 traces 实时生成 metrics 痛苦到团队基本放弃了尝试。「我们一直在玩这个游戏。」Javier 回忆说，「只能查两三个小时的数据，超过就会崩。我们总是在保护系统。唯一的办法是激进采样，而那会把大量信息丢掉。」

团队想要服务概览看板。他们想在有意义的时间范围内查 P95 延迟。他们想停止在数据被采集之前就丢弃它。这些在旧架构下一条都做不到。用 Javier 的话说：「我们所有的设想、所有想在 traces 之上叠加的用例……一个都做不成。」

于是他们开始找更好的方案。Honeycomb 理论上很吸引人，实践上太贵。SigNoz（本身就跑在 ClickHouse 上）比较接近需求，但团队想自己掌控 schema，并继续用 Grafana 作为查询界面。

后来 Javier 注意到 Honeycomb 联合创始人兼 CTO Charity Majors 的一篇文章，她写到自己称作 [Observability 2.0](https://charity.wtf/tag/observability-2-0/) 的转变：用基于宽结构化事件（wide structured events）的单一事实来源，替代传统的三支柱模型，而这些事件存储在像 ClickHouse 这样的[列式存储](https://clickhouse.com/resources/engineering/what-is-columnar-database)引擎里。「这引起了我们的注意。」Javier 说。

他们注册了 ClickHouse Cloud，跑了一个 Javier 说其实后来从未真正停下来的 PoC。「我们把云上的环境建起来，不用管 Kubernetes operator，也不用做容量规划。」他说，「一切就这么跑起来了。」

> 💡 **译注**：Observability 2.0 的关键在于「先存全、后提问」。三支柱模型要求你在采集阶段就决定某个字段属于 log 还是 metric 还是 trace tag，而未卜先知的代价就是采样与丢维度；宽事件把一次请求的全部上下文压成一行、整体落进列式存储，问题只有在事后才被查询组合出来——这也解释了为什么 Qonto 换引擎之后，需求列表反而越写越长。

## 用 ClickHouse 从 metrics 走向宽事件

接下来的过程不太像一次战略转向，更像一次逐渐清晰的觉悟。团队先问自己：用 ClickHouse 能不能查一整天的 trace 数据？能。然后他们把窗口扩到两周。再然后，他们开始搭那些以前根本搭不出来的服务概览看板。

每解锁一个新能力，就激活一个原本不在需求列表里的用例；而每个新用例，都让旧的心智模型（logs、metrics、traces）更像一层可以拆掉的脚手架。Javier 把它描述成一个「良性循环：我们越探索 ClickHouse，就越发现原本没考虑过的用例，而那些用例又逐渐变成了需求」。

最好的例子是基数。在 Prometheus 的世界里，基数是一个必须小心、防御性地管理的约束。标签很贵。团队被要求丢掉那些「以后可能需要」的维度，因为存下来不值那个成本。

Javier 当团队负责人时，确实花了不少时间在这件事上执法，告诉工程师不要加某些标签，尽管他心里清楚：如果某次事故冒出一个意料之外的问题，用来回答它的数据可能根本不存在。「你出了事故，需要向系统问一个你事前根本不知道要问的问题。」他说，「而数据不在那儿。」

ClickHouse 让基数变便宜了。举例来说，Qonto 的 `ResourceAttributes` 与 `SpanAttributes` 两列（每条 trace 背后每个服务、pod、集群、库版本与部署的全部元数据）把 231 TB 未压缩数据存成了 376 GB。对这几乎天然是高基数的数据来说，这是 99.84% 的压缩比。光 S3 存储费用一年就省下约 7 万美元。

「而且这不只是省钱。」Javier 补充道，「作为一个可观测性从业者，基数曾是个让我害怕的词。现在它是我主动去争取的东西。」如今当工程师问要不要给 span 多加属性，他毫不犹豫：「加，全都加上。」他告诉他们，「这不会让你多花钱，系统扛得住，然后我们才真的能问出聪明的问题、拿到真实的答案。」

## Qonto 基于 ClickHouse 的架构

在新架构里，数据从 Qonto 技术栈的各个部分（应用、前端、Kubernetes 基础设施、GitHub）流入 OpenTelemetry collector，再由 collector 经 AWS PrivateLink 送到 ClickHouse Cloud。从 collector 的视角看，ClickHouse 就像在本地，这就消除了把海量遥测数据跨网络边界搬运所带来的延迟与传输成本。Grafana 仍然是看板与传统可观测性工作流的主要入口。

![Qonto Customer Story.jpg](https://clickhouse.com/uploads/Qonto_Customer_Story_196df585c3.jpg)

*来自应用、前端、Kubernetes 与 GitHub 的数据，经 OpenTelemetry collector 通过 AWS PrivateLink 流入 ClickHouse Cloud，由 Grafana 负责看板与可视化。*

如果说 ClickHouse 是 Qonto 新可观测性配方里的第一味原料（Javier 称它为「引擎」），那 OpenTelemetry 就是第二味，提供语义。因为 OTel 是被广泛采用的标准，它的字段名与结构对 LLM 来说很熟悉。这意味着工程师不需要花 token 去解释 schema，也不用为 AI 维护一份数据字典。数据本身就是可读的。

> 💡 **译注**：PrivateLink 在这里不只是省带宽。遥测数据量大、又常含用户标识，走公网要么加 TLS + 鉴权网关、要么接受出口流量费用；用 VPC endpoint 把 ClickHouse Cloud 拉进私有网络后，collector 的配置里只改一个 endpoint，网络策略与计费口径都跟着简化——这才是「看起来像本地」的实际含义。

## 用 ClickHouse MCP 做 AI 驱动的可观测性

有了一个什么都能扛的数据库、加上 AI 看得懂的语义层，第三步就是做 Javier 所说的「事故伴侣」：让 Qonto 的任何人，都能排查一起事故，或者用大白话提个问题，然后拿到有数据支撑的真实答案。

它的核心是 [ClickHouse MCP server](https://clickhouse.com/blog/integrating-clickhouse-mcp)，Qonto 在它之上加了一层很薄的安全层，用来强制对特定实例的只读访问，大约 30 行 Python。MCP 通过不同客户端访问，例如 Claude 客户端与对话式 UI。一个用 Dust.tt 做的例子展示了分屏视图：左边是自然语言对话，右边完全透明地展示 agent 在做什么——包括它的推理、正在跑的 SQL 查询，以及它拿到的结果。工程师可以检查任何一条查询，想接手就接手。agent 总会把 trace ID 摆出来，方便直接到 Grafana 里核实结论。

![qonto_apr2026_image2.png](https://clickhouse.com/uploads/qonto_apr2026_image2_5768ca8de0.png)

*Qonto 的 AI 事故伴侣正在工作：左边是自然语言输入，右边是 agent 的推理过程与 ClickHouse MCP 查询。*

在巴黎的 meetup 上，Javier 现场演示了一个真实例子。不到一分半钟，agent 就理解了一段简短的自然语言输入和一个时间戳，规划了排查路径，通过 ClickHouse MCP server 跑了查询，最后返回一份结构化的排查摘要，把请求超时定位为根因。

不只是事故响应更快了，划定影响范围（scoping）的过程也简单得多。以前需要工程投入和专业知识才能搞定的事（比如判断哪些客户受影响、涉及哪些国家、哪些账户类型），现在任何人都能打一行字问出来。Javier 回忆起一个案例：团队准确识别出受某个问题影响的客户，只给这些人发了定向通知，而不是给所有人发一封群发公告。「你能看出这套系统让你能做的事，已经不只是 SRE 了。」他说。

![Qonto Customer Story (1).jpg](https://clickhouse.com/uploads/Qonto_Customer_Story_1_e8557bb676.jpg)

*由 Qonto 的 AI 事故伴侣支撑的被动响应、业务与主动预防三类用例。*

这种「民主化」的目标从一开始就很明确：不应该只有当初写那个组件的工程师才能排查涉及它的事故。「任何人都应该能解决任何一起事故。」Javier 说。而对 Qonto 来说，现实甚至超出了最初的目标。产品团队在查同一批数据，用来理解功能采纳情况与用户行为。过去门槛是查询语法和 schema 知识，现在只在于你手上有没有一个值得问的问题。

## Qonto 与 ClickHouse 的下一步

Qonto 的可观测性故事还没结束，而在 Javier 看来，这恰恰是重点。「现在一切都还有点模糊。」他说，「而这正是我们想去的地方。」把可观测性当成数据问题，打开了很多扇门，团队还在往里走。

一个正在推进的方向是与 Qonto 数据工程团队的合作。以前可观测性团队与数据团队之间的隔阂足够深，后者在 Apache Flink 上的专长从未互通。但可观测性数据既然住在 ClickHouse 里，对话就变得可能了。两个团队正在探索实时预聚合管道：在 Flink 里按滚动窗口算 P95 指标，再把结果写回 ClickHouse。「因为你的系统不再是『traces、metrics、logs』，而只是数据，所以现在我们能用上数据同事的专长。」Javier 说。

Qonto 也在考虑把日志存储（目前拆成一个低成本存储和 Elasticsearch 两套）合并到 ClickHouse，并在试验 [ClickStack](https://clickhouse.com/clickstack)——ClickHouse 的一体化可观测性栈。「ClickHouse 是个很好的游乐场，因为我们可以直接对所有人大开门让他们试，而用之前的系统，我们得保护它，要求大家不要跑长查询或复杂查询。」Javier 说，「这完全改变了学习的体验。」

贯穿始终的主线很简单：别再保护基础设施，开始在它上面构建。一旦数据库不再是约束，团队就不再是它的看守人，而成了它的使用者，于是能发现那些原本永远不会写进路线图的用例。

「我最自豪的，是决定不再去想三支柱、而开始想宽事件。」Javier 说，「要做到这一点，你需要一个技术底座来支撑你，并打破可观测性周围的孤岛。我们非常幸运遇到了 ClickHouse，而 AI 又恰好在同一时间成熟了。」

---

## 立即开始使用

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-527-get-started-today-sign-up&utm_blogctaid=527)

---

## 总结

- **瓶颈常常是「不敢查」而不是「查得慢」。** Tempo 时代 Qonto 只能查 2–3 小时、还要激进采样，本质是团队在替系统省资源；换成 ClickHouse 后窗口直接扩到两周，采样与基数限制一起消失，需求列表才长得出来。
- **高基数从「纪律问题」变成「存储成本问题」。** `ResourceAttributes` / `SpanAttributes` 两列 231 TB 压到 376 GB、99.84% 压缩比、年省 7 万美元 S3，这是「全都加上」这种策略能成立的前提；换成按标签计费的后端，同样的建议会立刻破产。
- **架构上没有魔法：OTel collector → PrivateLink → ClickHouse Cloud → Grafana。** 关键取舍是保留 Grafana 作为查询界面、自己掌控 schema，而不是接受一个垂直整合的可观测性 SaaS。
- **MCP 是「语义标准 + SQL 引擎」的杠杆点。** OTel 字段对 LLM 天然可读，省掉了写数据字典的成本；约 30 行 Python 的只读安全层就够用，但 agent 必须暴露推理过程、SQL 与 trace ID，否则结论无法核实。
- **组织收益往往大于性能收益。** 产品团队开始查同一批数据、数据团队带着 Flink 专长进场、任何人都能排查事故——这些边际效应来自「可观测性数据 = 普通数据」这个认知转变，而不是某个具体功能。
- **容易忽略的坑：** 开门让人随便查，前提是资源隔离与只读权限先到位；文中没有给出查询并发上限、成本护栏或 MCP 层鉴权的细节，落地时需要自己补。
