# GrafanaCon 回顾：TSDB 的现状

> 原文标题：GrafanaCon Recap: The State of TSDB
> 原文链接：https://grafana.com/blog/grafanacon-recap-the-state-of-tsdb/
> 发布日期：2018-07-04

---

## 核心要点

- 四位 TSDB 项目代表（Graphite、Prometheus、InfluxDB、Timescale）在 GrafanaCon EU 同台，核心共识是**不存在统一查询语言**，不同语言各有强弱，要按任务选。
- InfluxDB 作者 Paul Dix 承认：2014 年秋他就认为**函数式**比 SQL 更适合时间序列（「更像操作矩阵而不是操作集合」），但当时没敢改，如今只能长期背这个包袱。
- Prometheus 之所以被各家争相兼容 PromQL，是因为它在**简洁与表达力之间取得了好的平衡**；而它没有商业公司背书反而是优势——刻意限制 scope、防止 feature creep，才留出生态空间。
- Timescale 是从自建 IT 分析云的后端数据库长出来的：自己用 Postgres 实现定制功能，发现客户也要同样的东西，才做成产品。
- **连续查询/增量更新**被三方认同是下一步：难点不在实现，而在规模化时不把数据库压垮；Grafana 侧的 websocket 通道是让它成立的前提。
- 关于「把 step 对齐到 step 的整数倍、从而只发增量查询」的做法，Wilkie 在会上明确提出。

## 导读

这是 GrafanaCon EU 上「TSDB 现状」圆桌的回顾，主持人是 Grafana Labs 联合创始人兼 CEO Raj Dutt，嘉宾是 Timescale 的 Erik Nordstrom、Graphite 的 Dan Cech、InfluxDB 的 Paul Dix 和 Prometheus 的 Tom Wilkie。它回答的问题很具体：时间序列数据库该用什么查询语言，以及为什么最后大家都要支持 PromQL。四个人的回答拼出了一段少见的坦诚历史——InfluxDB 为什么从 SQL 转向函数式又不得不两头兼顾、Prometheus 为什么刻意不开源公司、Timescale 为什么选 Postgres 而不是从零写存储。末尾关于「连续查询」的讨论最有前瞻性：它指向了今天 Prometheus remote-write 与 Grafana 实时流式面板的雏形。读完你能得到一张 2018 年 TSDB 格局的清晰地图，也能理解查询语言之争背后的产品约束。

---

原文配图，左起：Erik Nordstrom（Timescale）、Dan Cech（Graphite）、Paul Dix（InfluxDB）、Tom Wilkie（Prometheus）

在 GrafanaCon EU，我们把 Graphite、Prometheus、InfluxDB、Timescale 四个项目的代表聚到一起，希望就时间序列数据库的现状展开一场有火花的对话。他们没让人失望！以下是这场 TSDB 圆桌的若干亮点，参与者包括 Timescale 的 Erik Nordstrom、Graphite 的 Dan Cech、InfluxDB 的 Paul Dix、Prometheus 的 Tom Wilkie，主持人是 Grafana Labs 联合创始人兼 CEO Raj Dutt。

#### 函数式 vs. SQL 查询语言：请讨论

**Dutt：**「Influx 刚发布时，你们主打的是有一个易用的 SQL 查询语言。但现在看起来你们似乎在离开那条路，转而为一个非 SQL 的查询语言感到兴奋。」

**Dix：**「到 2014 年秋天，我其实已经认为函数式是处理时间序列数据更优雅的方式，因为我想处理时间序列数据时，那更像是操作矩阵，而不是操作集合。我只是当时太怂，没敢做那个改动，而现在已经没得选了，只能在这个项目余下的生命周期里一直支持它。（笑）但到了现在这个阶段，我觉得对入门用例来说，SQL 语言让它变得非常非常简单，但对于更高级的东西，用 SQL 就像在做体操。」

**Nordstrom：**「很多情况下我认为 SQL 是一门设计得非常好的语言，它存在了很久，让人已经会这门语言本身就是一种收益。而且它确实很强大。但我也完全理解那个观点：无可否认，对某些人、某些任务来说它复杂得多。」

**Dix：**「我确实觉得函数式才是做这件事的正确方式，而我认为 Grafana 作为一个用户界面实际上证明了这一点。Graphite 是函数式语言，而 Grafana 里针对 Graphite 的查询构建器，是我见过的一等、最好的体验；我认为拥有函数式语言实际上很适合在它之上构建用户界面。」

> 💡 **译注**：这段话解释了为什么「查询语言长什么样」会直接影响 UI。SQL 的语法是声明式、结构自由的，UI 只能给你一个文本框；而函数式语言（如 Graphite 的 `sumSeries(a.b.*)`、PromQL 的 `rate(x[5m])`）是「函数 + 参数」的有限组合，UI 可以把每个函数变成一个下拉框、每个参数变成一个输入框，从而做出可视化的查询构建器。这也是 PromQL 能在 Grafana 里做出成熟的指标/函数/聚合三段式编辑器的原因。

#### 为什么人人都提供 PromQL 支持？

**Dix：**「[Prometheus](/oss/prometheus/?pg=grafanacon-recap-the-state-of-tsdb&plcmt=in-text) 的特点在于，按设计它背后没有商业公司，所以现在所有人当然都在抢地盘。」

**Wilkie：**「我认为 Prometheus 之所以流行、Prometheus 查询语言之所以流行，是有原因的，尤其是在监控与可观测性领域。因为它在简洁与表达力之间代表了一组非常好的取舍。」

**Cech：**「我认为 Graphite 和 Influx 身上发生的很多事情，都是[关于]给人选择……我不认为你可以说将来会有一种查询语言统治一切。这也正是我们在这场圆桌上一直在说的：不同的语言有不同的强项、不同的弱项，你得为任务挑最好的那个。」

#### 对 Prometheus 来说，「没有商业背书」是负担还是优势？

**Wilkie：**「在 SoundCloud，Prometheus 不是他们的核心业务，他们有点放手了。那太棒了。它确实让围绕 Prometheus 的公司生态得以发展……如果你是 VC 投资的，商业上成功的压力是巨大的。在 Prometheus 项目里，我们主动不鼓励讨论这类事情。我们希望确保限制——几乎是人为地限制——Prometheus 项目的范围，比如阻止 feature creep，从而给其他方案留出空间。」

#### Timescale 为什么选择建在 Postgres 之上？

**Nordstrom：**「我们公司起步时做的是更偏 IT 数据分析云的东西，后端有一个数据库。对我们的数据来说，我们发现需要一个更强大的东西，于是自己开始用 Postgres，并试着实现定制功能，让它能扩展到我们所需的工作负载。最终我们发现，这其实也正是客户想要的，于是我们把它拿过来做成了产品。我们从客户视角理解使用需求是什么。」

#### 连续更新查询能在各类 TSDB 上通用吗？

**Wilkie：**「这是我们应该支持的，或者能大幅降低后端的带宽与查询负载。但说实话，我认为这需要我们去和 Grafana 的人一起做，希望现在应该会容易一些，把这件事做出来。我们在谈的东西包括把这个 step 对齐到 step 的整数倍，这样我们总能只发一个部分查询。」

**Dix：**「我们有一个开放的特性请求，在我创建那个 issue 的时候叫 Intelligent Rollups。做那种连续查询、那些增量更新，实现起来是个微不足道的特性，但要让它规模化地工作、不把你的数据库搞垮，就一点也不微不足道了——任何跟 Graphite 打过交道的人都能告诉你这一点。」

**Cech：**「重新戴上我 Grafana 贡献者的帽子：在 Grafana 侧我们做了很多工作来支持从浏览器到服务端的 websocket 连接，那里确实有一条路，可以把它反过来——让 Grafana 告诉时间序列数据库：我想订阅这个特定的查询，请持续给我最新结果；然后让它从另一条路推回来。我认为有很多真正有意思的事情可以做，让整套东西更聪明。」

下图示意这段讨论想拆掉的往返：

{{< figure src="/images/posts/grafana/102-grafanacon-recap-the-state-of-tsdb/01-loop.svg" caption="今天的模型是「每次刷新都全量问一遍」：浏览器 → Grafana → TSDB 计算 → 渲染，形成一条闭环。圆桌上提出的替代方案是把闭环的一段换成订阅：Grafana 通过 websocket 告诉 TSDB 它想订阅哪个查询，由 TSDB 增量推送结果。" >}}

#### 关键结论

不同的 TSDB 有不同的查询语言，各有强项与弱项。你不必只固守一个——为任务挑最好的工具。尽管我们可能在做不同的项目，Grafana Labs 深深相信的一点是：互操作与协作的空间永远存在。

#### 在下方视频中观看完整圆桌讨论：

## 总结

- 查询语言之争没有赢家，只有取舍：SQL 胜在普及与入门门槛，函数式胜在组合性与可构建 UI，而 PromQL 胜在监控场景下的「简洁/表达力」平衡点。
- InfluxDB 的教训值得记住：语言层面的早期决策会被用户量和兼容性锁定，越晚改代价越大，所以 Dix 才会说「只能在这个项目余下的生命周期里一直支持它」。
- Prometheus 把「没有商业公司」变成设计约束（人为限制范围、拒绝 feature creep），这在开源项目治理上是一个正面样本——但也意味着持续投入要靠生态里的公司而非项目本身。
- 连续查询的难点被 Dix 一句话点破：实现容易，规模化不难压垮数据库才难；这也是 rollup/recording rule 类方案至今仍需要在「实时性」和「存储放大」之间做权衡的原因。
- 圆桌上提出的 websocket 订阅 + step 对齐只发增量，正是后来 Grafana 实时面板与 remote-write 思路的雏形——方向是对的，但落地要靠双向协议改造，所以直到 2018 年底仍未成型。
