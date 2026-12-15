# ChatFeatured 如何从 PlanetScale Postgres 迁到 Postgres Managed by ClickHouse，支撑 AI 品牌发现

> 原文标题：How ChatFeatured migrated from PlanetScale Postgres to Postgres Managed by ClickHouse to power AI brand discovery
> 原文链接：https://clickhouse.com/blog/chatfeatured
> 发布日期：2026-06-05

---

## 核心要点

- ChatFeatured 帮品牌影响自己在 ChatGPT、Perplexity、Gemini 等 AI 搜索引擎里的呈现方式，产品是「嵌入式 AEO 策略师」：既给数据，也帮客户把内容生产出来。
- 团队先后换过 **3 家托管 Postgres**：Digital Ocean 每天摄入约 1000 条 prompt（6 个 AI 模型）后变慢；第二家夜间摄入窗口 CPU 打到 **90%**；PlanetScale 性能不如预期且受 **IOPS** 上限约束，Metal 层又太贵。
- 迁移用了 Postgres-to-Postgres [ClickPipes](https://clickhouse.com/docs/cloud/managed-postgres/migrations/clickhouse-cloud) connector，初始全量 + schema 迁移 + 持续同步全自动，最后只需 **5 分钟维护窗口**，端到端总计 **30 分钟**。
- 同一个 30 天分析查询，PlanetScale 上要 **约 2.5 分钟**，反范式化后降到 90 秒，迁到 ClickHouse 后 **1 秒以内**。
- 团队此前自建 ClickHouse 跑 agent 分析时就见到 **20 倍压缩**，小到让 CTO 一度怀疑数据丢了。
- 关键决策逻辑不是「ClickHouse 更快」，而是「不想为了分析再运维第二套系统」——Postgres managed by ClickHouse 用内置同步路径把 OLTP 与 OLAP 收进一个平台。

## 导读

这是一篇客户访谈加迁移实录，但技术含量集中在一个具体问题上：当你已经确定分析要用 ClickHouse、事务还得留在 Postgres，怎样避免运维两套系统。文章按时间线复盘了 ChatFeatured 连续换掉三家托管 Postgres 的过程，每一步的瓶颈都不一样（吞吐、CPU 余量、IOPS 上限），最后落到迁移工具本身——不是手工 dump/restore，而是复用已经在 1000+ 客户上跑过的 CDC 通道。读完你能判断自己的团队是否处在「单库硬扛分析查询」的阶段，以及一次 Postgres 到 Postgres 的迁移到底需要多长的停机窗口。

---

## 摘要

- ChatFeatured 帮品牌影响自己在 ChatGPT、Perplexity、Gemini 等 AI 搜索引擎中的形象，覆盖从分析到内容执行的完整链路。
- 他们已经在用 ClickHouse 做 agent 分析，压缩比达 20 倍，但需要一个能把它与 Postgres 并行运行、又不必管理两套系统的方案。
- Postgres managed by ClickHouse 给了他们一个同时承载事务型与分析型负载的统一平台，把分析查询时间从 2.5 分钟压到 1 秒以内。

当有人让 ChatGPT 推荐一个 [OLAP 数据库](https://clickhouse.com/resources/engineering/what-is-olap)，或者问 Perplexity 哪个护肤品牌最适合自己的肤质时，他得到的答案并不是随机的。它由 AI 模型读到过、引用过、并学会与权威关联起来的内容所塑造。对品牌而言，这意味着一种全新的可见性挑战，也需要一种全新的平台来应对。

[ChatFeatured](https://chatfeatured.com/) 是这个领域增长最快的解决方案之一。这家位于多伦多的创业公司帮品牌追踪、优化并影响 AI 模型如何发现和推荐自己的品牌。别的工具止步于「告诉品牌你现在长什么样」，ChatFeatured 则把闭环补上：告诉营销人员需要什么样的内容，并且真的帮他们生产出来。

「我们跟客户聊，他们告诉我们：『数据很好，每个人都在给我数据……但我拿它干什么？』」联合创始人兼 CTO Nithiiyan Skhanthan 说。「他们说：『我对搜索引擎优化一无所知。你们才是专家……你们来搞定。』」

（原文此处嵌有一段产品演示视频：[点击观看](https://clickhouse.com/uploads/Chat_Featured_Demo_Recording_compressed_a06ce6fd65.mp4)）

Nithiiyan 和他的联合创始人 Farris Nasr 打造了他们所称的「嵌入式 AEO 策略师」——实际上是一个 AI agent，它分析 AI 模型正在引用哪些来源，判断什么内容能提升品牌的可见性，并引导营销人员把它生产出来。短短几个月，这个平台已经吸引了来自世界各地的客户，包括 Cooper Consumer Health 这样的十亿美元级公司。「这说明这个问题有多普遍，也说明执行才是最要紧的部分，」Nithiiyan 说。

对 ChatFeatured 这样以分析为第一性的快速增长产品来说，要兑现承诺就得同时处理事务型负载并支撑复杂的分析查询，最好还不用承担维护两套独立系统的开销。我们和 Nithiiyan 聊了聊 [Postgres managed by ClickHouse](https://clickhouse.com/cloud/postgres) 如何让他们两者兼得。

## 三家供应商，同一个问题

Cursor、Claude Code 这类工具的出现，改变了创始人对技术的思考方式：先把产品做出来验证，再谈长期可扩展性。用 Nithiiyan 的话说：「大多数人，尤其是 AI 编码兴起之后，问的不是『我要什么栈才能撑到 1000 个用户』，而是『我要什么栈才能尽快把它发出去、在往架构里砸时间之前先验证想法』。」

ChatFeatured 的故事也一样。像大多数创业公司，他们从 Postgres 开始。它上手快、足够灵活，既能应付应用也能应付基础分析需求，而且大家都很熟。「外面有很多说法，说你用 Postgres 就能搞定第一版需要的一切，」Nithiiyan 说。「我作为那个必须把它搭起来的人，一开始就用了这套方法论，我觉得是有道理的。」

在构建产品第一版的过程中，团队轮换了三家托管 Postgres 供应商，第一家是 Digital Ocean。「又便宜又简单……20 美元左右就能拿到一台配置还不错的实例，」Nithiiyan 说。一开始运行良好，但当平台每天要在 6 个 AI 模型上摄入约 1000 条 prompt 时，对真实用户来说就太慢了。

他们试的第二家供应商性能有所改善。但随着客户群增长，夜间 prompt 摄入窗口的 CPU 占用爬到 90%，几乎没有留出增长余量。正如 Nithiiyan 所说：「如果我明天想再加 100 个客户，我就得把数据库大幅升配，仅仅为了维持同样的性能。」

听说 PlanetScale 口碑不错，他们决定换过去试试。「可真换过去之后，我对性能并不太满意，」Nithiiyan 说。更麻烦的是，他们受限于 IOPS，也就是说存储层在读写操作数上撞到了硬顶。升级到 PlanetScale 的 Metal 层可以去掉这个上限，但以团队往 Postgres 里灌的数据量来看，成本让它直接出局。

即便 Metal 层负担得起，Nithiiyan 也越来越清楚有更根本的问题在起作用。Postgres 也许很适合事务型负载，但分析是 ChatFeatured 一切业务的核心，而他们试过的任何托管 Postgres 服务都改变不了这一点。「当你开始扩展到更多用户，就会发现某些限制，那里本该换一种技术，」他说。「那时我开始研究 ClickHouse 这类专门做分析的数据库。」他们需要一种架构，让 Postgres 与 ClickHouse 无缝协作，各自动自己最擅长的那类负载，从而让平台更快、成本更划算。

## 两全其美：OLTP 交给 Postgres，OLAP 交给 ClickHouse

在 ChatFeatured 的早期，Nithiiyan 说团队「更关心做对，而不是做快」。但即便如此，他们也知道速度会是客户体验的核心，尤其对一个定位成「可以随时对话的懂行同事」的产品而言。

「如果分析查询慢到我们没法及时取到数据，体验就被毁掉、被打折扣了，」Nithiiyan 说。「用 ChatGPT 的人习惯了秒级回复。如果我们得为一次分析查询等 30 秒，那在 agent 交付任何价值之前，用户就已经流失了。」

Nithiiyan 早就知道 ClickHouse 是这件事的正确工具。事实上，他已经在跑一个自建版本来支撑 ChatFeatured 的 agent 分析。平台在 CDN/服务器层捕获 AI 爬虫流量，追踪 agent 何时访问客户网站，并用这些数据来生成内容建议。把成千上万条这样的请求批量灌进 ClickHouse 后，他回忆起自己被[压缩比](https://clickhouse.com/resources/engineering/database-compression)震住的那一刻：「我记得我在想，『不可能，这一定是数据丢了。』它太小、太高效了。即便我需要查询那些数据，也是瞬间加载。」

仅这段经历就足以让他成为信徒。「我非常想用 ClickHouse，」他说。「如果让我为分析查询挑一个数据库，那就是 ClickHouse。」

但知道 ClickHouse 是正确答案，和能把它当成平台的骨干，是两回事。

> 💡 **译注**：为什么「再买一个 ClickHouse」对一个小团队来说不是可选项？因为 OLTP 与 OLAP 的运维形态几乎相反：Postgres 需要关注连接数、vacuum、主从延迟和事务隔离，ClickHouse 需要关注 part 合并、写入批次大小和物化视图负担。两套系统并存时，真正的成本不是多一份账单，而是多一条需要人盯的同步链路——同步延迟、schema 变更顺序、失败重放，每一样都会在出问题时变成「到底哪边的数据是对的」的排查。所以这里的关键卖点不是「Postgres 快了 10 倍」，而是这条同步链路由厂商内置并提供，团队不必自己维护。

ChatFeatured 仍然需要 Postgres 来支撑[业务的事务侧](https://clickhouse.com/resources/engineering/oltp-vs-olap)（应用层、用户数据、账号管理）。采用 ClickHouse 就意味着[运行两个独立的数据库](https://clickhouse.com/resources/engineering/unifying-oltp-and-olap)、维护它们之间的管线，并承担两边的运维开销。对一家自己掏钱、还在同时做产品和签客户的创业公司来说，这个取舍他还没准备好接受。

后来 [ClickHouse 发布了它的托管 Postgres 服务](https://clickhouse.com/blog/postgres-managed-by-clickhouse)。与其他托管 Postgres 供应商不同，它使用与计算物理同置的 NVMe 存储，性能最高提升 10 倍。对 Nithiiyan 和团队同样关键的是，它自带一条把数据直接同步到 ClickHouse 做分析的原生内置路径，把两类负载收进同一个统一平台。

「看到 Postgres managed by ClickHouse 时我特别兴奋，」他说。「我想，『这太完美了。我不需要管理两个完全独立的数据库。这就是那个开箱即用的方案，让我既能拿到 ClickHouse 的速度，又能拿到 Postgres 的事务可靠性。』」

## 从 PlanetScale Postgres 迁到 Postgres managed by ClickHouse，只花 30 分钟

Nithiiyan 没有手工 dump 再 restore，而是用了 Postgres-to-Postgres 的 [ClickPipes](https://clickhouse.com/docs/cloud/managed-postgres/migrations/clickhouse-cloud) connector——一个基于在 1000 多个客户上久经验证的技术打造、专门做迁移的工具。他只需把它指向 PlanetScale 源库，初始加载、schema 迁移和持续同步都由它接管。接下来，只需一个 5 分钟的维护窗口就能完成迁移。「我以前在三家不同的 Postgres 平台之间迁移过，」他说，「这一次是迄今为止最简单的。」

他补充说，真正的差别在于 ClickHouse 团队和他并肩工作：「我很喜欢跟真正懂行的工程师开会。Sai 和其他人就是干这个的专家。这让人非常有信心，我们的数据不会突然就丢了。」

产品化的迁移方案，加上 ClickHouse 团队深入、亲手的专业支持，两者结合，造就了 Nithiiyan 所说的「难以置信的迁移体验」——从头到尾总共花了 30 分钟。

## 真实客户影响：从数分钟到毫秒级

ChatFeatured 最早的全服务客户之一是 [LifestyleRx](https://lifestylerx.com/us)。在 PlanetScale 上，为 LifestyleRx 跑一次 30 天的分析查询要花大约两分半钟。把数据反范式化后降到 90 秒，但对一个从设计之初就面向用户的产品来说，这仍然太慢。Nithiiyan 清楚，如果 ChatFeatured 自己的团队都没法高效使用这个产品，他们就永远不能宣称自己提供了比被替代工具更好的体验。

他说，用 ClickHouse 之后，同一个查询现在不到一秒就能加载出来。「我真心被它的好惊到了，我记得我冲进聊天里说：『各位，这太不可思议了，我都不知道还有这种性能。』我们居然生活在一个这种性能随手可得、还集成得这么好的世界里，简直疯狂。」

这种感觉他之前在 ClickHouse 上体验过。当他第一次把 ChatFeatured 的 CDN 日志数据灌进自建 ClickHouse 实例时，同样被 20 倍压缩率吓了一跳。「按百分比算，太惊人了，」他说。「随着我们扩展到更多客户，这会成为我们的一大解锁。」

对 ChatFeatured 和它的用户来说，真正的影响超出数字本身。ClickHouse 的性能解锁了团队此前刻意回避的功能，比如向客户展示他们自加入平台以来的完整表现历史——这类查询在老基础设施上要花好几分钟。「在 ClickHouse 上，它是毫秒级，」Nithiiyan 说。「这扩展了我们的路线图，因为我在分析这块不再担心性能了。」

还有一个虽小却很说明问题的细节：「我花了那么多时间把加载页做得好看。现在我不用再操这个心了。」

## 一个为扩展而生的统一技术栈

从第一天起，Nithiiyan 和联合创始人 Farris 就明确要打造无摩擦的体验，帮营销人员更快做更多事。「这是当初我们研究 ClickHouse 的头号原因，」他说。「我们怎么靠更快、比竞争对手更好的体验来打动客户？」

现在，[Postgres managed by ClickHouse](https://clickhouse.com/cloud/postgres) 承担事务层，并随着平台扩展提供一条把分析查询卸载到 ClickHouse 的路径，Nithiiyan 很期待接下来的事。「现在用了 ClickHouse，我很期待 agent 性能会变成顺滑得多的体验，」他说。「我觉得这会极大解锁我们平台的使用体验。而体验就是我们最大的差异化。」

作为一家公司还不到一年，ChatFeatured 已经见识过不少托管服务供应商。「我不会从这一家换走，因为我喜欢这个团队，而且这个产品是我用过最好的，」Nithiiyan 笑着说。这份安心很值钱。「用 ClickHouse，我不需要操心换栈、也不需要找别家供应商来获得我需要的性能。我已经在最好的位置上了。对一个创始人来说，这只是少了一件要操心的事。」

---

## 试用 Postgres managed by ClickHouse

需要事务可靠性与极快的分析查询同处一个统一技术栈？试试 Postgres managed by ClickHouse。

[获取访问权限](https://clickhouse.com/cloud/postgres?loc=blog-cta-818-try-postgres-managed-by-clickhouse-get-access&utm_blogctaid=818)

## 总结

- **换供应商治不了架构错配**：三次迁移的瓶颈各不相同（吞吐、CPU 余量、IOPS 上限），但根因是同一个——把分析负载压在为事务设计的行式存储上。换到第四家托管 Postgres 只会重复第三家的问题。
- **真正卡住决策的是运维成本，而不是查询速度**：CTO 早在自建 ClickHouse 时就认可了性能和 20 倍压缩，迟迟不落地的原因是「不想同时运维两套系统」。内置的 Postgres→ClickHouse 同步路径消除了这个障碍，这才是促成的关键。
- **迁移窗口可以很短**：基于 CDC 的 Postgres-to-Postgres connector 把全量加载、schema 转换和持续同步都产品化了，人工只需安排 5 分钟维护窗口。
- **反范式化不是万能加速**：PlanetScale 上把 2.5 分钟压到 90 秒已经接近行式存储的上限，剩下的量级差距只能靠列存补。
- **适用边界**：这套组合适合「事务量中等、分析查询重、团队小」的产品；如果事务侧本身就有极高并发写入或强隔离要求，仍然要独立评估 Postgres 的规格，不能指望 ClickHouse 分担。
