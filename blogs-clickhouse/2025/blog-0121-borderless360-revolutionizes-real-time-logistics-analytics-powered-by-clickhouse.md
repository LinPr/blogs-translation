# Borderless360 用 ClickHouse 重塑实时物流分析

> 原文标题：Borderless360 Revolutionizes Real-Time Logistics Analytics: Powered by ClickHouse
> 原文链接：https://clickhouse.com/blog/borderless360-revolutionizes-real-time-logistics-analytics-powered-by-clickhouse
> 发布日期：2025-09-04
> 原文作者：Emil Balashov, Co-Founder and CTO of Borderless360

---

## 核心要点

- Borderless360 成立于 **2017 年**，做面向电商品牌的端到端物流平台，覆盖美国、加拿大、英国、欧盟、香港、日本、澳大利亚和新西兰，业务从库存编排一直到末端配送与退货。
- 原来用 Postgres + Metabase 做分析，当表里有**数亿行**时，筛选与聚合直接把看板拖死：最大客户加载一个页面要 **30 秒**，有时干脆失败。
- 迁移方式是"外科手术式"的：只把 Postgres 换成 ClickHouse 这个 OLAP 引擎并重写 SQL，不动上层应用。
- 同一类查询从 Postgres 的 **10–20 秒**（复杂数学聚合还可能崩溃）降到 ClickHouse 的**不到 1 秒**；Emil 估计差距可能到"几百倍"。
- 成本从每月 **3,000 美元以上**（其中 Postgres 占 1,500 美元以上）降到 ClickHouse 的每月约 **1,000 美元**。
- 迁移时 Postgres CDC Connector for ClickPipes 还不存在，团队自建基于 cron 的管道，每天搬运数万条记录；对金融流水这类可变数据，改为让查询排除过期行，而不是原地更新或删除。

## 导读

这是一篇客户访谈，主角是电商物流平台 Borderless360 的联合创始人兼 CTO Emil Balashov。它回答的是一个很具体的问题：一家没有融资、预算紧绷的创业公司，当 Postgres 的实时分析彻底跟不上客户量时，该往哪走。文章里最有价值的不是"ClickHouse 快"，而是几个真实取舍：迁移时刻意只换数据库引擎、不重写应用；用 cron 自建同步管道过渡；把可变数据适配成 append-only 模型；以及最后如何因为亚秒级响应才让 AI agent 变得可用。读完你能看到一次务实的 OLAP 迁移长什么样，以及"响应时间"为什么是 AI 产品的前置门槛。

---

做对了的话，物流对终端客户应该是无感的。包裹按时到达，跟踪更新准确，背后的机器基本隐形。

但对做发货的品牌来说就是另一回事了。他们需要知道库存放在哪里、订单是否延误、SLA 有没有达标，以及在运费、退货、仓储等上面花了多少钱。换句话说，可视化就是一切。

对 [Borderless360](https://www.borderless360.com/) 这个 2017 年成立、面向电商品牌的端到端物流平台来说，这种思维已经融入业务的每个环节。公司在全球运营一张电商履约网络，覆盖美国、加拿大、英国、欧盟、香港、日本、澳大利亚和新西兰，处理从库存编排到末端配送与退货的整个运输流程。他们还承接跨境服务，比如货运代理和 direct injection。

"我们把全世界的快递公司和仓库连到一个系统里，"Borderless360 联合创始人兼 CTO Emil Balashov 说。"大多数平台是按国家割裂的，我们为所有业务提供一个全球后端。"

这个后端不只驱动履约与运输，它还提供实时分析——Borderless360 的客户靠这些分析监控表现、追踪成本，并在运营问题扩大之前发现它们。

我们和 Emil 聊了聊 Borderless360 的历程、他们在原有 Postgres 分析架构不够用之后遇到的问题，以及切换到 ClickHouse 如何帮助他们更快扩展，并为 AI 驱动的未来打下基础。

## Postgres 不是为这种负载造的

最初，Borderless360 依靠 Postgres 和 Metabase 支撑分析。头几年这套栈还撑得住。但随着订单量和客户群增长，尤其是新冠疫情之后，性能开始下滑。

Postgres 非常适合 OLTP 查询，但它并不是为 Borderless360 需要的那种实时、大规模分析而造的。在上亿行的表上做筛选和聚合，会让看板慢到爬行。即使查询经过优化，数据库也会在高峰期超时甚至失败，客户只能干等。

"Postgres 无法足够快地聚合数据来服务我们的客户，这一点变得相当明显，"Emil 说。"对我们最大的客户来说，光是渲染页面、把所有明细都取出来就要 30 秒。有时候甚至完全跑不出来。"

性能不是唯一的问题。作为一家自筹资金的公司，Emil 和团队很难说服自己每月在一个没有交付价值的东西上花 3,000 美元以上。"我们没有拿 VC 的钱，所以财务对我们很重要，"他说。"我们必须找到一个方案，既以可负担的方式给客户提供分析，又做到最高水平。"

## 从一顿晚饭到一次部署

ClickHouse 这个名字对 Emil 不算陌生。多年前，他曾在深圳与 ClickHouse 的创造者兼 CTO Alexey Milovidov 一起吃过晚饭。所以 2023 年，当需要用一个更快、更高效的 OLAP 数据库升级 Borderless360 的技术栈时，他知道该找谁。

![borderless_team.jpg](https://clickhouse.com/uploads/borderless_team_29c8338041.jpg)

虽然预期会有学习曲线，但 Emil 觉得性能提升值得。"速度是最重要的，"他回忆当时的想法，"其他都不重要。痛点我们就一个个趟过去，把和 ClickHouse 配合的方式摸清楚。"

团队并没有推倒重来，而是采取了外科手术式的做法：把 Postgres 换成 ClickHouse 作为 OLAP 引擎，重写已有的查询。"我们只是换了数据库提供方，把 SQL 重写成 ClickHouse 支持的语法。这件事做起来极其容易。"

不过，把数据从 Postgres 同步到 ClickHouse 是个坎。当时 Borderless360 跑在 Heroku 上，而 [Postgres CDC Connector for ClickPipes](https://clickhouse.com/blog/postgres-cdc-connector-clickpipes-ga) 还不存在。于是团队自建了一条基于 cron 的管道，每天把数万条记录搬进 ClickHouse。"这其实不难，"Emil 说，"只是花了一些时间去学。"

他们还必须重新思考如何处理像金融流水这样的可变数据——这类数据无法干净地映射到 ClickHouse 的 [append-only 模型](https://clickhouse.com/docs/guides/inserting-data)。在某些情况下，这意味着改造查询来排除过期的行，而不是直接更新或删除它们。

在 ClickHouse 支持团队的帮助下，团队微调了配置并把成本控制住。"客户支持非常棒，"Emil 说。"他们帮我们理解并优化了需要优化的地方，确保费用对我们来说是一个合理的数额。"

## 用 ClickHouse 换来的速度与节省

Emil 没有 ClickHouse 究竟比 Postgres 快多少的硬数据，但他知道两者完全不在一个量级。"说实话，可能是几百倍，"他说。

"用 Postgres，一个查询可能要 10 到 20 秒，"他解释道，"而且只要我执行任何复杂的数学聚合，它大概率会崩。ClickHouse 不到一秒就返回，这非常惊人。"

这种速度对 Borderless360 的客户来说是决定性的。团队收到了铺天盖地的正面反馈。过去会卡顿甚至失败的看板，现在瞬间加载，用户可以轻松实时查看运费、仓库吞吐、SLA 表现等。

收益也体现在成本表上。曾有一段时间，公司每月为 Heroku 环境支付 3,000 美元以上，其中仅 Postgres 就超过 1,500 美元。用 ClickHouse 之后，后者降到了每月 1,000 美元左右。

对 Emil 来说，这次迁移不只是省钱。"这是对更好分析能力的投资，"他说。"不管 Postgres 多便宜，它都解决不了我们的问题。ClickHouse 显然才是我们想做的事的正确工具。"

<iframe width="968" height="544" src="https://www.youtube.com/embed/lY-VFhtZ4PI?si=vz4TIha8n35MULD7" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

## 为 AI 驱动的物流洞察打底

Borderless360 分析演进的最新一步，是构建在 ClickHouse 之上的一个 [AI agent](https://www.borderless360.com/platform/ai-agent/)。这个 AI 物流专家可以用自然语言回答问题，比如"我在每个国家的平均订单量是多少？"或"上周有多少订单没达标 SLA？"

正如 Emil 所解释的，这在 Postgres 上是不可能做到的。"如果请求响应时间超过一秒，那就不可能实现，因为没人会用一个要想 10 秒、20 秒才给答案的 AI agent。"

这种速度打开了传统看板之外的新可能。"它给了我们很多开发新功能的机会，"Emil 说。"不只是分析，还包括检索信息、通过 AI 工具做摘要，并给客户清晰的问题答案。没有 ClickHouse，这些都做不到。"

在内部，转向 ClickHouse 让团队可以在数据科学与实验上投入更多。有了更快、更灵活的引擎，他们能更细致地探究运营问题、更快响应支持工单、做出更聪明的产品决策，而不会把系统压垮。

## 塑造履约的未来

随着 Emil 和团队继续推进 ClickHouse，他们的势能也在带动其他现代化工作。

用 ClickHouse，最初只是为了修好慢看板，如今已长成一个支撑 AI 驱动洞察、更高运营敏捷性和大幅改善客户体验的平台。当 Emil 回顾迁移到 ClickHouse 之后获得的一切时，他总会回到一个简单的事实："它就是能用。"

在物流这个速度与可视化就是一切的行业里，他补充道，"这正是客户期待的。"

想进一步了解 ClickHouse、看看它如何提升你团队数据操作的速度与可扩展性，[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

> 💡 **译注**：这篇里"不到一秒"的意义不只是体验好，而是**它决定了一个产品形态能不能成立**。AI agent 的交互是"问一句、等一个答案"，用户对首个答案的容忍阈值大约就是一两秒——超过这个阈值，用户就会怀疑它卡死了并重新提问。而 LLM 生成答案本身就要花时间，如果 SQL 查询再吃掉 10–20 秒，整个链路就崩了。所以对 Borderless360 来说，OLAP 引擎的延迟是 AI 功能的**前置条件**，而不是"锦上添花的优化"；这也是为什么 Emil 说"速度是最重要的，其他都不重要"。

## 总结

- **只换引擎、不动应用，是低风险迁移的常见做法。** Borderless360 没有重写应用层，只替换数据库提供方并把 SQL 改写成 ClickHouse 语法，把迁移风险限制在最小范围。
- **同步管道要按当时可用的工具设计。** Postgres CDC Connector for ClickPipes 当时还不存在，cron + 全量/增量搬运虽然原始，但对每天数万条的量级完全够用；不要为了架构漂亮而等一个还没发布的工具。
- **append-only 模型与"可变数据"需要显式适配。** 金融流水这类需要改状态的数据，不要硬做原地更新，而是把修正表达成新的行、让查询排除过期版本。
- **成本对比要算总账。** Heroku 环境每月 3,000 美元以上、Postgres 单项 1,500 美元以上，换成 ClickHouse 后约 1,000 美元；但真正的收益是原本跑不出来的查询现在能跑。
- **适用边界：** 这是一篇客户访谈，没有公开表结构、数据量级细节和具体查询形态；"几百倍"是受访者的估计而非基准测试结果，做选型时应以自己负载的压测数据为准。
