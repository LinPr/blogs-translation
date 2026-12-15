# Blacksmith 如何用 Postgres + ClickHouse 既加速 CI 又做实时可观测

> 原文标题：How Blacksmith paired Postgres and ClickHouse for fast CI and real-time observability
> 原文链接：https://clickhouse.com/blog/blacksmith-real-time-observability
> 发布日期：2025-07-29
> 原文作者：ClickHouse

---

## 核心要点

- [Blacksmith](http://blacksmith.sh) 成立于 **2024 年**，是 GitHub Actions 的 drop-in 替代品，目前为 **600+** 家组织跑 CI，每月处理 **900 万+** 个 job。
- 它每天要查**数 TB** 级别的可观测性数据，提供逐步可见性、缓存洞察、全局日志搜索等 GitHub 原生不提供的能力。
- 数据栈是 **Postgres 当 system of record + ClickHouse Cloud 当分析引擎**：前者存事务数据，后者承载实时分析。
- 关键管件是 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 的 [Postgres CDC connector](https://clickhouse.com/cloud/clickpipes/postgres-cdc-connector)：把 Postgres 的变更实时流进 ClickHouse，**不需要自建 ETL**。
- 早先试过开源 ClickHouse 的托管封装，但因为**本地测试和本地开发**不顺，最终换成 ClickHouse Cloud。
- 团队最喜欢的新功能是 [Ask AI](https://clickhouse.com/ai)（自然语言转 SQL）和 [ClickHouse MCP server](https://clickhouse.com/blog/integrating-clickhouse-mcp)（给 LLM 与外部 agent 的安全只读接口）。

## 导读

这是一篇客户访谈，主角是 CI 平台 Blacksmith 的增长负责人 Gabe Guerra，场景是 ClickHouse 2025 Open House 用户大会。文章回答的问题很具体：一家 2024 年成立、每月跑 900 万个 CI job 的创业公司，为什么最终把「Postgres 存事务 + ClickHouse 做分析」当成默认数据栈，以及 CDC 这条路到底解决了什么麻烦。文中有价值的不是「ClickHouse 很快」这种结论，而是几个真实判断：Postgres 做分析查询慢在哪、为什么托管封装版的开发体验会成为弃用理由、CDC 相比 ETL 省掉了哪一层维护成本。读完你能判断自己的团队该不该把分析负载从 Postgres 拆出去，以及「推数据进去再玩」这种轻量接入方式适合什么阶段的产品。

---

缓慢的 CI 流水线会打乱整个团队的节奏。构建拖沓，或者失败得莫名其妙，开发者就会失去节奏，延误层层累积。GitHub Actions 已成为许多团队的默认选择，但它当初并不是按「快」和「可观测」来设计的。于是出问题时，开发者只能摸着脑袋猜。

[Blacksmith](http://blacksmith.sh) 就是想改变这一点。这家公司成立于 2024 年，目前为 **600 多家**组织跑 CI，每月处理 **900 万个以上**的 job。它作为 GitHub Actions 的 drop-in 替代品，大幅改善构建时间，并给团队提供了看清流水线内部的工具。凭借逐步可见性、缓存洞察、全局日志搜索等功能，Blacksmith 帮开发者弄清一个 job 为什么失败、哪一步在拖慢速度，以及如何在问题影响生产前修掉它。

「我们提供的很多可观测性能力超出了 GitHub 自带的范围，」Blacksmith 增长负责人 Gabe Guerra 说。「这就要求我们存下大量数据，并且给用户一种能很快查询、能对自己的 CI 日志或 VM 指标提问的方式。」

如今，Blacksmith 通过 [ClickHouse Cloud](https://clickhouse.com/cloud) 查询数 TB 的可观测性数据。在我们的 [2025 Open House 用户大会](https://clickhouse.com/openhouse)上，ClickHouse 产品管理总监 Sai Srirampur [与 Gabe 坐下来聊了聊](https://clickhouse.com/openhouse#video-blacksmith)：Blacksmith 是怎么走到采用 ClickHouse 这一步的、为什么 Postgres CDC connector 对他们的工作流如此有价值，以及近期哪些功能（比如 Ask AI、MCP）最让他们眼前一亮。

[视频：Blacksmith 与 ClickHouse 对谈](https://www.youtube.com/embed/dSwT5sP1Ryw)

## 现代公司的新数据标准

和许多创业公司一样，Blacksmith 一开始把运营元数据存在 Postgres 里。对事务型数据来说这是自然选择——可靠、认知成本低、容易和其余技术栈集成。但当团队开始构建更高级的可观测性与分析功能时，他们撞上了限制。

「我们收集了大量元数据，不只是为了可观测性，也用于 go-to-market 和理解用户行为，」Gabe 说。「Postgres 并不是为我们想跑的那种分析查询而造的。它相当慢。」

一开始，他们试了开源版 ClickHouse 的托管封装来提速。但按 Gabe 的说法，体验并不理想。「我们在本地测试和本地开发上遇到了困难，」他说。最终，为了更好的性能、更顺的开发者体验和更强的可扩展性，他们转向了 [ClickHouse Cloud](https://clickhouse.com/cloud)。

这套架构的关键一环是 [ClickPipes](https://clickhouse.com/cloud/clickpipes)——ClickHouse 原生的摄取服务。Blacksmith 用 ClickPipes 通过 [Postgres CDC connector](https://clickhouse.com/cloud/clickpipes/postgres-cdc-connector) 把 Postgres 实例直连到 ClickHouse Cloud。这样他们能实时流式接收变更，不需要复杂的 ETL 工具。任何相关元数据——用户操作、构建历史、性能统计——都能几乎立刻被分析，而且完全不碰应用层。

「CDC connector 很好用，因为我们只要把数据推进 ClickHouse，然后就能开始折腾了，」Gabe 说。

这是一套干净有效的架构，也正在成为现代公司给运营加上实时可见性时的默认数据栈。Postgres 依然是 Blacksmith 事务数据的 system of record，而 ClickHouse 为工程团队和 go-to-market 团队提供快速、灵活的分析能力。

{{< figure src="/images/posts/clickhouse/blog-0118-blacksmith-real-time-observability/01-flow.svg" caption="Blacksmith 的双库分工：应用写 Postgres 作事务记录，ClickPipes 的 Postgres CDC connector 把变更实时搬到 ClickHouse Cloud，分析查询只压到后者身上。" >}}

> 💡 **译注**：为什么这里要用 CDC 而不是定时 ETL？关键在于「不用碰应用层」。ETL 意味着应用要么多写一份到分析库，要么提供导出接口——两种做法都要改代码、改发布流程，还会引入双写不一致的风险。CDC 则站在数据库的复制日志上取变更，对应用完全透明：Blacksmith 的业务代码仍然只写 Postgres，ClickHouse 那边却已经能看到最新的构建记录。这也是为什么 Gabe 强调「把数据推进去然后开始玩」——接入成本低到不需要立项。

## 更好的开发者体验

Gabe 还点出了 ClickHouse Cloud 里他最喜欢的几个新功能。第一个是 [Ask AI](https://clickhouse.com/ai)：一个内嵌助手，用户用自然语言描述想要什么，它基于你的 schema、已保存的查询和当前工作区上下文生成 SQL。它的目标是让 Gabe 这样的人更快从问题走到洞察，不必翻看板，也不用记住查询语法。

「SQL 就是那种你永远记不住语法的东西——有些 SQL 查询能写得相当离谱，」他说。「能用英文提问、让它理解你的表结构、拿回一个有用的结果，然后在此基础上调整，这体验很好。」

Ask AI 属于一个更大的方向：让 ClickHouse 不只对工程师友好，也对 AI 驱动的 agent 和工具友好。最近发布的 [ClickHouse MCP（Model Context Protocol）server](https://clickhouse.com/blog/integrating-clickhouse-mcp) 提供了一个安全、结构化的接口，让 LLM 和外部 agent 能检查 schema 并执行有范围限制的只读查询。对 ClickHouse Cloud 用户来说，它为将来更智能、由 agent 驱动的工作流打了底。

ClickHouse 内嵌的仪表板是 Gabe 反复回来的另一个原因。「我真的很喜欢生成数据之后用来画图的那套界面，」他说。虽然他的团队也用 Retool 做看板，但他常常觉得 ClickHouse 更好用。「我倾向于先在 ClickHouse 里搭好，再把查询导出到 Retool，」他说。「从提问到把数据可视化，整个过程很顺。」

## CI 的未来跑在 ClickHouse Cloud 上

随着 Blacksmith 成长，ClickHouse 已经成为其工作流的重要部分，在这套「Postgres + ClickHouse」的现代数据栈上提供快速灵活的分析。通过 Postgres CDC connector 做实时摄取，加上 Ask AI 这类新功能，ClickHouse Cloud 给了团队快速前进、专注服务客户所需要的东西。

对于想加速 CI 又不想重做工作流的团队，Gabe 的话很简单：「如果你的 CI 很慢、又在用 GitHub Actions，试试 [Blacksmith](http://Blacksmith)。不用只听我说，它实际上只改一行。30 秒你就能自己试出来并对比基准。」

---

## 总结

- **双库分工是这篇的主线**：Postgres 负责事务与 system of record，ClickHouse Cloud 负责分析查询。判断标准不是「哪个数据库更强」，而是「这类查询是不是扫描聚合型」——如果是，就不该压在 OLTP 库上。
- **CDC 的价值在于「不改应用」**。相比 ETL，ClickPipes 的 Postgres CDC connector 从复制日志取变更，应用侧零改动、无需双写，也省掉了自建同步管道的运维负担。这是创业公司能快速接上分析能力的关键。
- **托管封装 ≠ 托管服务**。Blacksmith 早期用开源 ClickHouse 的托管封装，卡在本地开发和本地测试上；换成 ClickHouse Cloud 后问题才解决。选型时「开发体验」和「线上性能」是两件事，都要评估。
- **数据分析不只服务工程**。文中提到同一份元数据同时用于可观测性和 go-to-market、用户行为分析——这也是为什么底层需要一个能承接任意 SQL 的引擎，而不是只针对日志或指标优化的专用存储。
- **注意信息的性质**：这是一篇厂商侧的客户访谈，文中「数 TB」「600+ 组织」「每月 900 万 job」等数字来自受访者口述，没有独立基准测试支撑。要评估实际收益，应先在自己的负载上跑对比。
- 一句话：把事务留在 Postgres、把分析交给 ClickHouse、用 CDC 把两者接起来——这套组合的吸引力不在峰值性能，而在接入成本足够低。
