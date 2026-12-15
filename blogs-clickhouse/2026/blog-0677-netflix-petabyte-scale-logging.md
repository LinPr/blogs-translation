# Netflix 如何用 ClickHouse 优化其 PB 级日志系统

> 原文标题：How Netflix optimized its petabyte-scale logging system with ClickHouse
> 原文链接：https://clickhouse.com/blog/netflix-petabyte-scale-logging
> 发布日期：2026-07-14

---

## 核心要点

- Netflix 的日志系统在最大的 namespace 里**每天摄入 5 PB**，平均 **1060 万事件/秒**、峰值 **1250 万**，单个事件平均约 5 KB；同时还要承受每秒 **500–1,000** 条查询。
- 日志在生成后 **20 秒**内可查，远优于 5 分钟 SLA；部分场景以 **2 秒**延迟流式查看实时日志。
- 优化一（指纹化）：用 JFlex 生成词法器替代运行时正则，吞吐提升 **8–10 倍**，平均指纹化时间从 **216 μs 降到 23 μs**。
- 优化二（序列化）：从 JDBC 批插降到 RowBinary，再逆向 Go 客户端改用 native 协议 + LZ4 压缩块，CPU 与内存占用进一步下降。
- 优化三（查询）：把 tag Map 按 key 哈希拆成 **31 个分片**，过滤查询 **3 秒 → 1.3 秒**，过滤加投影查询 **接近 3 秒 → 700 ms 以内**，扫描数据量降到 **1/5 到 1/8**。
- 架构上 ClickHouse 是热层、Apache Iceberg 是冷层，上层查询 API 自动决定搜哪些 namespace，工程师无需关心数据落在哪。

## 导读

Netflix 有 4 万多个微服务、3 亿多订阅用户，日志系统每天要吞下 5 PB 数据——这个量级下，任何一处低效都会被放大成灾难。这篇文章是 Netflix 工程师 Daniel Muino 在 2025 年 7 月 Los Gatos 的 ClickHouse meetup 上分享的整理，讲的是三处把系统从「能用」推到「好用」的优化：日志指纹化、写入序列化、tag 查询。每一处都附了明确的替代方案和量化收益，读起来像一份「在极端规模下该往哪层下钻」的案例集。最后那句「关键是如何简化事情，以做最少的工作」大概是全文最值得记住的一句。

---

> **TL;DR**
>
> Netflix 每天用 ClickHouse 摄入 5 PB 日志，以 1060 万事件/秒提供服务，查询达到亚秒级。
>
> 三项优化撑起了这个规模：用于日志指纹化的生成式词法器（快 8–10 倍）、自研的 native 协议序列化，以及分片的 tag map——它把查询时间从 3 秒降到 700 ms。

“在 Netflix，规模驱动一切，”工程师 Daniel Muino 说。他没在夸张。

在它最大的 namespace 里，Netflix 的日志系统每天摄入的数据量达到惊人的 5 PB。平均每秒处理 1060 万个事件，峰值 1250 万（“除非有什么奇怪的事情在发生——那还可能更高，”Daniel 说），每个事件平均大小约 5 KB。根据各个微服务的需要——Netflix 有超过 40,000 个微服务——日志的保留期从两周到两年不等。

而且尽管这个系统压倒性地偏向写入，它每天仍要应对每秒 500 到 1,000 条查询。工程师用这些查询来排查问题、监控微服务，并让平台持续服务 190 个国家的 3 亿多订阅用户。

可以肯定地说，这样的规模会让大多数日志平台崩溃。要让这种交互性成为可能——日志在几秒内可搜索、查询感觉像瞬时完成——需要的不仅是一个合适的数据库（那就是 ClickHouse！），还需要一系列精心设计的优化。

在 [2025 年 7 月 Los Gatos 的 ClickHouse meetup](https://www.youtube.com/watch?v=LgGNxPl6c9k)上，Daniel 分享了他的团队是如何做到的，其中包括三个让 Netflix 的 PB 级日志既快又省钱的突破。

## 走进 Netflix 的日志架构

Netflix 的日志配置“相当直白，没什么疯狂的，”Daniel 说。“但为了让它能跑起来，我们做了很多选择。”

日志从成千上万个微服务经由轻量 sidecar 转发到接收集群。经过短暂缓冲后，数据被写入 Amazon S3，同时一条消息被投递到 Amazon Kinesis，触发下游处理。从那里开始，一个中心 Hub 应用消费数据、把它路由到不同的 namespace，并写入对应的存储层。

ClickHouse 作为热层居于系统核心。它存储对速度至关重要的近期日志，支撑快速查询与交互式排障。“多亏了 ClickHouse，我们能够以非常新鲜的状态提供这些数据，”Daniel 说。“一路上做的那些缓冲对我们影响其实不大。”

对于历史数据，Netflix 使用 Apache Iceberg，它在更长的时间尺度上提供了成本高效的长期存储与查询能力。在这两层之上，一个查询 API 自动判断该搜索哪些 namespace，于是工程师拿到统一视图，不必去想底下是什么。

![Netflix ClickHouse architecture](https://clickhouse.com/uploads/Image_503743030_3300x1808_ce7d291bde.jpg)

*Netflix 的日志架构，用 ClickHouse 承载热数据、Iceberg 承载长期存储。*

{{< figure src="/images/posts/clickhouse/blog-0677-netflix-petabyte-scale-logging/01-flow.svg" caption="日志链路：40,000+ 微服务经 sidecar 进接收集群，落 S3 并发 Kinesis 消息，由 Hub 按 namespace 分流——热数据进 ClickHouse，历史数据进 Iceberg，上层查询 API 对两层做统一封装。" >}}

结果是一个几乎感觉不到延迟的系统。日志通常在生成后 20 秒内就可被搜索，远快于 Netflix 5 分钟的 SLA。在某些情况下，工程师甚至能以两秒延迟流式查看实时日志。他们可以点进事件、展开 JSON payload、按指纹哈希把数百万条消息归组，或者下钻到周边日志，全都不用等查询转圈。

但正如 Daniel 所解释的，这种交互性不是一夜之间实现的。它需要三项大优化——在摄入、序列化和查询上——才把系统变成今天的样子。

## 优化 #1：摄入——指纹化

要让日志有用，Netflix 首先需要把相似的消息归组。这个过程称为指纹化（fingerprinting），它把数百万条近乎相同的条目压缩成单一模式，帮助工程师穿透噪声。没有它，在 Netflix 这样的规模上搜索日志，至少可以说是令人绝望的。

早期，团队尝试过用机器学习模型把日志消息分类。理论上可行，但实践上太耗资源。“它极其昂贵、非常慢，还让整个产品没法用，”Daniel 回忆道。

接着他们转向正则表达式，匹配日志文本中的模式并把具体值替换成通用 token。这有帮助，但正则撑不住每秒一千万个事件。“从原始文本中识别实体，是编译器早就在做的事情，”Daniel 解释道。“这基本上是同一个问题、同一个解法——你需要一个词法器（lexer）。”

于是团队用 JFlex 把指纹化重写成生成式词法器，JFlex 是一个生成优化分词器的 Java 工具。新系统不再在运行时求值复杂的正则，而是把模式编译成高效代码。回报巨大：吞吐提升了 8–10 倍，平均指纹化时间从 216 微秒降到 23 微秒。即便在 99 分位，延迟也低得多。

“这是一次巨大的胜利，”Daniel 说。“而且它基本上只是一次重写。”这次重写清掉了系统最大的摄入瓶颈之一，也让 Netflix 有了继续扩展的空间。

> 💡 **译注**：为什么「编译」比「运行时正则」快这么多？正则引擎在每一行日志上都要重新解析模式、回溯、分配中间状态，而日志指纹化恰恰是「模式固定、输入海量」的场景——这正是词法器生成的理想形态。把模式预先编译成状态机代码后，每条日志只需线性扫一遍字节流，没有回溯也没有重复解析，于是收益不是百分比而是数量级。反过来看，这也是为什么「用 ML 做分类」在早期失败了：模型推理的固定开销按事件数放大，在每秒千万级时直接压垮系统。

## 优化 #2：Hub——序列化

日志指纹化之后，还需要以每秒数百万条的速度写进 ClickHouse。这里 Netflix 撞上了另一个瓶颈：序列化。

团队的第一版实现依赖 [JDBC](https://clickhouse.com/docs/integrations/language-clients/java/jdbc) 批量插入。它简单、熟悉，但效率低。每个 prepared statement 都迫使客户端与数据库协商 schema 和序列化细节，这些额外开销随规模增长而恶化。“我觉得我们能做得更好，”Daniel 说。

于是团队在抽象栈下降了一层，使用 ClickHouse 低层 Java 客户端暴露的 [RowBinary](https://clickhouse.com/docs/interfaces/formats/RowBinary) 格式。这意味着要逐列手工序列化——写 map 长度、把 [DateTime64](https://clickhouse.com/docs/sql-reference/data-types/datetime64) 编码成 epoch 起的纳秒数，还要处理其他各种怪癖。这带来了“巨大的性能提升”，Daniel 说，但还不够。

“当我看到 CPU 和内存分配的性能分析时，我实在受不了，”他说。“为什么它做的工作比我想要的多？为什么它用的内存比我想要的多？”

突破出现在 Daniel 读到 [ClickHouse 一篇对输入格式做基准测试的博客](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient)时。native 协议持续优于 RowBinary，但 Java 客户端不支持它，只有 [Go 客户端](https://clickhouse.com/docs/integrations/go)支持。“所以我就把 Go 客户端逆向了一遍，”Daniel 说。

Netflix 自研了一个编码器，用 native 协议生成 LZ4 压缩块并直接投递给 ClickHouse。结果是更低的 CPU 使用率、更好的内存效率，以及与 RowBinary 持平（某些情况下甚至更好）的吞吐。

“它还不完美，因为我刚做完，”Daniel 说。“但我们和之前持平，而且还有很多优化空间。”

## 优化 #3：查询——自定义 tag

如果说摄入和序列化主要是写侧的挑战，第三个瓶颈则在读侧。Netflix 的工程师大量依赖 tag——附加在每条日志事件上的动态键值对，可以按微服务、请求 ID 或其他自定义属性过滤。它们好用，但也成了系统最大的痛点之一。

“自定义 tag 对我们来说是个巨大的问题，”Daniel 说。“它们是我们用户最常用的查询里，开销遥遥领先的那一类。”

最初，tag 被存成简单的 [Map(String, String)](https://clickhouse.com/docs/sql-reference/data-types/map)。在底层，ClickHouse 把 map 表示成键与值两个平行数组，每次查找都要线性扫描这些数组。在 Netflix 的规模下，每小时最多有 25,000 个不同的 tag key、数千万个不同的值，查询性能很快劣化。

Daniel 和 ClickHouse 的创造者 Alexei Milovidov 讨论过，后者建议使用 [LowCardinality 类型](https://clickhouse.com/docs/sql-reference/data-types/lowcardinality)。这对 key 有效，但 value 太多了，所以只解决了一半问题。“LowCardinality 用在 value 上不是选项，”Daniel 指出。

解法出乎意料地简单：把 map 分片。把 tag key 哈希到 31 个更小的 map 里，查询就能直接跳到正确的分片，而不用扫描每一个 key。

差别巨大。一条原本要 3 秒的过滤查询降到 1.3 秒。过滤加投影的查询从接近 3 秒降到 700 毫秒以内。两种情况下扫描的数据量都缩小了五到八倍。

“现在，一条以前给我们带来很多麻烦的查询，算是能接受了，”Daniel 说。而在 Netflix 的规模上，他补充道，“这是非常非常大的胜利。”

## 简单的美

把这三项优化放在一起——重新思考指纹化、重写序列化、重塑查询——它们清掉了瓶颈，并把 Netflix 的日志系统钉成了世界上最大、最快的 ClickHouse 部署之一。

系统不再拖慢工程师，即便在 Netflix 这种超凡的规模下，它如今也显得轻巧而可交互。这种响应能力，可能就是「在故障里手忙脚乱地追赶」与「为全球数亿观众保持服务平稳运行」之间的差别。

最后，Daniel 把团队的成功更多归功于有纪律的工程实践，而不是聪明的技巧。“关键更多在于你如何去简化事情，以便做最少的工作，”他说。

想把你们团队的数据运营也改造一下？[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

## 总结

- **规模瓶颈总是出现在「按事件数放大」的那一层。** 三条优化对应三个被放大的环节：每条日志都要做一次的模式匹配、每行都要做一次的序列化、每次查询都要做一次的线性查找。找到那个「乘以事件数」的动作，优化收益才可能是数量级而非百分比。
- **能预先编译的，就不要在运行时解析。** 指纹化改用 JFlex 生成词法器后吞吐 8–10 倍、平均耗时 216 μs → 23 μs；这与序列化环节「从 JDBC 的每次协商降到预先编码的二进制块」是同一个思路。
- **抽象层的默认选择通常不是规模下的最优解。** JDBC → RowBinary → native 协议，每一层下降都换来实打实的收益；而 native 协议当时只有 Go 客户端支持，Netflix 直接逆向 Go 客户端自研编码器——这是全文最「硬核」的一步。
- **LowCardinality 只解决一半问题。** 它能把 key 的存储与匹配变快，但对每事件都有大量不同取值的内容无能为力；真正的解法是把 map 按 key 哈希拆成 31 个分片，让查询直接定位，扫描量降到 1/5 到 1/8。
- **冷热分层是规模化的前提，不是可选项。** ClickHouse 负责 20 秒内可查的热数据，Iceberg 负责长周期历史，上层查询 API 屏蔽差异——这样「新鲜度」和「保留期」两个需求才不用在同一份存储上互相妥协。
