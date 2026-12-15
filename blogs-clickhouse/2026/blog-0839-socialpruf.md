# Socialpruf 用 ClickHouse 托管的 Postgres 替换 Neon，重建更快更可靠的数据栈

> 原文标题：How Socialpruf built a faster, more reliable data stack by replacing Neon with Postgres managed by ClickHouse
> 原文链接：https://clickhouse.com/blog/socialpruf
> 发布日期：2026-03-17

---

## 核心要点

- Socialpruf 通过 CDC 把数据从 Postgres 复制到 ClickHouse，所有前端分析查询改走 ClickHouse，聚合**数百万行**的仪表盘从原来的 1–3 秒变成**毫秒级**返回。
- 离开 Neon 的两个原因：一是偶发的**连接中断与实例重启**会卡住数据处理管线，需要人工定位并重启服务；二是即使处在同一个 AWS 区域，CDC 持续复制仍被收**网络传输费**，一度超过其 compute 支出的**一半**。
- 迁到 Postgres managed by ClickHouse 后**零连接中断、零重启**；Postgres 查询整体快约 **30%**，部分查询最高 **5 倍**，Datadog 上某条查询从 **42 ms** 降到 **22 ms**。
- 两套系统**物理同机房**部署，分析层与事务层之间不再产生网络传输费；Postgres 跑在 **NVMe** 本地盘上，兼顾可靠性与性能。
- **0.5 TB** 数据迁移：原生逻辑复制跑一天后失败，改用 **PeerDB** 在数小时内完成拷贝并持续同步，镜像环境跑约**一周**验证后才正式切换。
- 切换时连接数一度超过 Postgres 的 `max_connections`，靠内置的 **PgBouncer**（支持多个并行、peered 实例）扛住**数千**并发连接。

## 导读

这是一篇客户案例，讲的是多伦多的社交数据分析平台 Socialpruf 为什么把实时分析搬到 ClickHouse Cloud、又为什么把系统记录库从 Neon 迁到 ClickHouse 托管的 Postgres。文章把问题拆得很清楚：读路径的瓶颈是"在事务库上现场算分析"，写路径的瓶颈是"CDC 复制跨服务计费"，两个问题一个靠换引擎解决，一个靠换部署位置解决。文中给出了查询延迟从 42 ms 到 22 ms、整体提速 30%、峰值 5 倍的具体数字，也交代了 0.5 TB 数据迁移的失败尝试与最终用 PeerDB 的路径。读完你能判断"OLTP 与 OLAP 是否该放在同一个平台"这类架构问题的实际代价在哪一环。

---

## 摘要

Socialpruf 使用 Postgres 与 ClickHouse，两者都由 ClickHouse Cloud 全托管，为品牌、经纪公司和体育媒体公司提供实时社交分析。从 Databricks 旗下的 Neon 迁出后，他们降低了网络传输成本，Postgres 查询性能最高提升 5 倍，且不再出现任何连接问题。ClickHouse Cloud 支撑着 Socialpruf 面向客户的分析功能，在毫秒内聚合数百万行数据，让仪表盘在大规模下依然接近瞬时打开。

创作者经济产生了海量的表现数据，但其中大部分仍被困在截图、过期的 PDF 和拍脑袋的直觉里。[Socialpruf](https://socialpruf.com/) 就是为了改变这一点而建的。

这个位于多伦多的平台自称是面向品牌、经纪公司和体育媒体公司的"社交操作系统"，它把 Instagram、TikTok、YouTube 和 X 上的表现数据聚合起来，变成实时仪表盘、活动追踪和可分享的报告。

在大规模下支撑这样一款产品是一项重大的基础设施挑战。今天 Socialpruf 每秒摄入数百条帖子。把数据快速且可靠地送到客户面前，是这款产品赖以成立的核心。

我们与创始人兼 CTO Semyon Khlavich、首席工程师 Evgenii Baldin 聊了聊 Socialpruf 如何构建数据栈以最大化速度与可靠性——他们把分析负载搬到 [ClickHouse Cloud](https://clickhouse.com/cloud) 以获得近乎瞬时的查询性能，并成为最早在生产环境使用 [Postgres managed by ClickHouse](https://clickhouse.com/cloud/postgres) 的团队之一。

## 解决分析问题

Socialpruf 跑在一套现代的、事件驱动的架构上。Tanstack Start 构建的 Web 应用是面向客户的产品，背后是一条 Node.js 管线，持续采集和处理社交媒体数据——摄入帖子、分析视频钩子（hook）、提取人群数据、处理提及（mention），并跨平台聚合共同作者数据。Python worker 负责从外部数据源和基于浏览器的采集器取数，所有数据最终流入 Postgres，作为系统记录。

"Postgres 是个很棒的数据库，功能非常丰富，我们一开始选它是因为它容易搭起来、容易跑起来，"Evgenii 说。

然而随着 Socialpruf 成长，分析层开始跟不上。面向客户的仪表盘是在 Postgres 上现场算出来的，加载时间一路涨到一秒、两秒，有时三秒。"那时候我们的数据其实也没那么多，"Semyon 补充道，"但我们预判，随着规模增长和客户变多，它只会更慢。"

2025 年夏天，他们开始研究数据领域更大的玩家是怎么处理分析负载的。这把他们带到了 ClickHouse，效果立竿见影。通过 CDC 把数据从 Postgres 复制到 ClickHouse，并把所有前端分析查询都路由过去，Socialpruf 能在毫秒内聚合数百万行——相比 Postgres 在大规模下的表现是巨大的提升。

对产品的影响是实打实的。"这给客户带来一种真正的'哇'的效果，"Semyon 说，"我们的 UX 很好，再叠上 ClickHouse 的速度，就是一个很棒的用户体验。"

演示视频：[观看录屏](https://clickhouse.com/uploads/Screen_Recording_2026_03_17_at_6_36_35_PM_optimised_ee01dfc7f9.mp4)

## Neon Postgres 的可靠性与网络成本问题

从一开始，Socialpruf 就把 Postgres 跑在 Databricks 旗下的 Neon 上。早期这是个容易的选择：搭建快、开发者体验好，而且完全够用。"我们用了一段时间，跑得挺好，"Evgenii 说，"但一旦开始上规模，我们就碰到两个问题。"

第一个是稳定性。他们开始遇到偶发的连接中断和重启，会打断数据处理管线。后台任务会卡住，需要人工介入去定位并重启受影响的服务。"这并不算特别费时间，但它是个你必须盯着、定期检查的瓶颈，"Semyon 说。

第二个问题是成本。CDC 复制此时已经在把源源不断的数据从 Neon 流向 ClickHouse，网络传输费用就积少成多。"虽然它们都在同一个 AWS 区域，Neon 还是向我们收网络传输费，"Semyon 解释道，"这笔钱超过我们 compute 支出的一半，账单就这么一路涨上去。"

团队讨论过试试别的方案。"我们一度考虑过 PlanetScale，但一直往后拖，一部分原因是我们觉得它可能有和 Neon 类似的问题，"Evgenii 说。

当 [Postgres managed by ClickHouse](https://clickhouse.com/cloud/postgres) 发布时，作为 ClickHouse 的既有客户，价值主张立刻就很清楚：这是一项企业级服务，设计上就与 ClickHouse 原生并排，两套系统物理上共处同一套基础设施，从而消除网络传输成本，并以 NVMe 存储为可靠性和性能兜底。

"这符合我们的设想——让分析引擎和事务引擎跑在同一个平台上，"Semyon 说，"这种架构能带来我们想让客户拥有的那种无缝的分析体验。"

> 💡 **译注**：为什么"同一个 AWS 区域"还会被收网络传输费？因为云厂商的计费边界不是区域，而是可用区和网络路径。只要 CDC 的字节流跨了 AZ，或者跨了服务边界（比如经由服务商的网关/代理），就按 GB 计费。平时批量同步感知不强，但 CDC 是一条 7×24 不断流的复制链路，每秒都在产生字节，费用会线性累积到"超过 compute 一半"的量级。真正的解法不是压缩流量，而是让两端物理上贴着——同机房、同一套网络里，流量不出本地回环，这笔钱就从账上彻底消失了。

## Postgres 性能最高提升 5 倍，零连接中断与重启

现在说结论还早，但迁到 ClickHouse 的托管 Postgres 服务之后，最大的影响是稳定性。"切换之后我们没再遇到任何连接问题，也没有重启过，"Semyon 说。对一个以"交付快"自豪的团队来说，消掉这些中断（以及它带来的人工介入）意义重大。

"我们看重稳定性和速度，"Evgenii 补充道，"保持这个平衡对我们很重要。"

性能方面的数字讲了一个清楚的故事。Postgres 上的查询性能整体提升了约 30%，部分查询最高有 5 倍的提升。看 Datadog 的指标，特定查询从 42 毫秒降到 22 毫秒，大约快了一半。这些收益还可能为他们在数据量增长时降配实例留出空间。有了这些性能提升，NVMe 支撑的 Postgres 有望改善性价比，让 Socialpruf 能更高效地管理资源。

下图是一块实时仪表盘，展示迁移前后 Socialpruf 热门查询的 P50 与 P99 延迟。可以看到，所有查询都比以前快，部分查询有最高 5 倍的性能提升。

![迁移前后 Socialpruf 热门查询的 P50 与 P99 延迟对比，所有查询均变快，部分查询最高提升 5 倍](https://clickhouse.com/uploads/Image_565019671_2022x420_457bae3940.jpg)

同时，ClickHouse 分析层——Semyon 称之为"ClickHouse 的魔法部分"——继续支撑核心产品体验。它在毫秒内聚合数百万行，让仪表盘无论数据量多大都能近乎瞬时打开。

"归根结底，我们想为客户做出最好的产品，"Semyon 说，"托管 Postgres 这块更多是技术侧带来的运维简单性和可靠性——让分析层与事务层待在一起，降低了技术开销、压低了成本，也让我们只需要面对一个平台。而 ClickHouse 是我们交付给客户的价值里的关键差异化因素。"

## 从 Neon 无缝迁移到 Postgres managed by ClickHouse

Socialpruf 决定迁到 Postgres managed by ClickHouse 的其中一个决定性因素，就是迁移本身——具体来说，是 ClickHouse 团队在把这件事做成上扮演的角色。

"我们最初想用 Postgres 逻辑复制迁移大约 0.5 TB 数据，但过程跑了一天就失败了，"Semyon 回忆道，"ClickHouse 团队随后建议用 PeerDB，并且和我们紧密配合，让迁移变得直接且可靠。"

迁移从在目标库上创建所需 schema 开始，然后针对必要的表启动一条 Neon 到 Postgres managed by ClickHouse 的镜像链路。0.5 TB 数据集在几个小时内就完成拷贝，此后目标库与源库保持持续同步。

Socialpruf 让这套镜像环境跑了大约一周，通过从同步中的数据库拉出 fork 来测试应用。彻底验证之后，才安排生产切换窗口。在这个阶段，ClickHouse 团队与 Socialpruf 并肩完成了最后的迁移步骤。

## 用 PgBouncer 在规模下管理连接

切换过程中一个没预料到的挑战是连接量。连接数超过了 Postgres 的 `max_connections` 限制。这时他们转向了 [PgBouncer](https://clickhouse.com/docs/cloud/managed-postgres/connection#pgbouncer)——它随 Postgres managed by ClickHouse 一同提供。

应用加上摄取 worker，Socialpruf 同一时刻能产生数千个数据库连接。迁移之后 PgBouncer 一直稳定地承接这份负载，没有出现任何问题。

ClickHouse 这套方案的一个关键差异点，是支持多个并行、peered 的 PgBouncer 实例，让连接处理能力可以横向扩展，同时把运维复杂度对客户隐藏起来。这让 Socialpruf 能在生产环境高效地处理大量连接。（后续的技术博客里我们会更详细地讲 PgBouncer 架构。）

> 💡 **译注**：为什么"几千个连接"会直接撞上 `max_connections`，而不是先撞上 CPU？因为 Postgres 是"一连接一进程"的模型，每个连接都有自己的后端进程和一段固定内存开销，`max_connections` 本质上是内存与调度能力的硬上限，调大它只会让上下文切换和内存压力一起变差，而不是提升吞吐。真正的做法是在前面加一层连接池：应用侧几千个逻辑连接复用后端几十个物理连接，因为绝大多数连接在任意时刻都是空闲的。这里"多个并行 peered 的 PgBouncer"是关键——单实例 PgBouncer 本身会变成新的瓶颈，横向多开才谈得上随连接量扩展。

## 把 OLTP 与 OLAP 放在一起，打下面向未来的基础

对 Semyon 和 Evgenii 来说，迁到 ClickHouse 的托管 Postgres 服务并不是一场漫长的权衡。时机正好、方案说得通，而且基于 ClickHouse 此前已经改变了他们的分析体验，他们信任 ClickHouse 能交付。

这种务实也反映了团队更宏观的哲学。Socialpruf 首先是一家产品公司——基础设施存在是为了服务产品，而不是反过来。今天，ClickHouse 支撑着让客户直呼"哇"的[实时分析](https://clickhouse.com/resources/engineering/what-is-real-time-analytics)体验，而托管 Postgres 服务则在底下提供稳定、高性能的事务基础。

Semyon 说团队对 Socialpruf 有"很大的计划"——现在有了与之匹配的数据基础设施，他们可以专注于把这些计划执行下去。"我们对 Postgres 加 ClickHouse 这个组合非常满意。它就是能跑，能满足我们的需求。随着我们成长，它会扮演更重要的角色。"

被要求总结一下使用 Postgres managed by ClickHouse 的体验时，Semyon 和 Evgenii 对视了一下，然后回答："可靠。快。高质量。"

---

## 今天就开始用

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能开始用 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-106-get-started-today-sign-up&utm_blogctaid=106)

---

## 总结

- **读写路径要分开做决策，而不是用一个数据库硬扛**：Socialpruf 的读路径问题是"在事务库上现场算分析"，解法是 CDC 到 ClickHouse；写路径问题是"复制链路跨服务计费"，解法是把事务库搬到同一套基础设施里。同一个迁移里，两个问题用的是两套逻辑。
- **CDC 的网络成本常被低估**：同区域不等于免费，AZ 与服务边界的字节流按量计费；一条 7×24 的复制链路会把这项成本放大到与 compute 同级的量级。物理同机房是唯一能把这项成本归零的做法。
- **迁移工具的失败率比预想高**：0.5 TB 规模用原生逻辑复制跑一天就断了，最终靠 PeerDB 在数小时内完成。对生产库做大规模迁移，把"复制工具"当作选型项而不是实施细节，是有必要的。
- **"镜像跑一周"是低成本的保险**：先建镜像、持续同步、从同步库拉 fork 做验证，再安排切换窗口，把不可逆风险压到了最小。
- **连接池是上规模时的第一道坎**：一连接一进程的模型下，`max_connections` 是内存与调度的硬上限，靠调大参数解决不了；前面加一层可横向扩展的 PgBouncer 才是正解。
- **性能收益要按分位数看**：整体 30%、峰值 5 倍、单条 42 ms → 22 ms，这几个数字分别对应"平均改善""最坏情况改善""具体查询改善"，只看其中一个都会误判迁移价值。

一句话概括：Socialpruf 用 ClickHouse 解决"算得快"、用同机房托管的 Postgres 解决"复制不花钱也不掉线"，两件事叠加之后才拿到既快又稳的数据栈。
