# 谢谢你们，和我们一起把 ClickHouse 建起来

> 原文标题：Thank you for building with us
> 原文链接：https://clickhouse.com/blog/thank-you-for-building-with-us
> 发布日期：2026-05-27
> 原文作者：Aaron Katz

---

## 核心要点

- 客户数突破 **4,000 家**、年度经常性收入（ARR）达 **2.5 亿美元**：自 2026 年 1 月以来单季新增 **1,000+** 客户，ARR 同比增长三倍多。
- 2016 年 6 月 Alexey Milovidov 把 ClickHouse 开源，**2026 年 6 月**正好是十周年。
- 今年 Open House 上发布三件「台面上」的东西：基于 Anthropic Claude 的全托管 **ClickHouse Agents**、开放可复现的 **CostBench** 基准、首届合作伙伴计划 **House Mates**（首期 50+ 家、覆盖六大洲）。
- 「台面下」的更新包括 **Managed Postgres 公测**、**Managed ClickStack + Langfuse** 面向 AI 时代的可观测性、**全文搜索 GA**，以及**自动 JOIN 优化**。
- 客户横跨 LLM 实验室与全球银行两个极端：Anthropic、Cursor、Lovable、Weights & Biases、Sierra、Modal，与 Visa、Capital One、Polymarket、Airwallex 在用同一个引擎。

## 导读

这是一篇 CEO 视角的里程碑致谢：不是技术详解，而是交代「ClickHouse 现在长什么样、这周发布什么、接下来往哪走」。数字很直接——4,000 家客户、2.5 亿美元 ARR、单季新增 1,000 家；但文章真正想讲的是因果关系：这些数字来自开源十年攒下的社区，而不是某个季度的销售动作。读完能拿到的是一份产品发布清单（Agents / CostBench / House Mates / 底层几项）以及这家公司在「成本性能」成为新约束之后的定位判断。

---

今天我们欢迎 500 多位数据工程师来到旧金山参加一年一度的用户大会，并公布一批产品发布与公司里程碑。ClickHouse 的客户数已超过 **4,000 家**，年度经常性收入（ARR）达到 **2.5 亿美元**——自 1 月以来的这一个季度里新增了 **1,000 多家**客户，ARR 同比增长三倍多。

> 💡 **译注**：为什么这里报的是 ARR（annual run-rate revenue，年化经常性收入）而不是「去年收入」？ARR 取的是最近一段时间的经常性收入再年化，既能避开订阅制收入确认（revenue recognition）造成的滞后，又让「同比三倍多」这种增长说法有可比基期。对一家刚跨过 1,000 家新增客户的订阅型公司，ARR 是投资人真正盯的那个数；但它的代价是：一次性服务费、按量突发用量怎么算进去，各家公司口径并不一致，跨公司比较前要先对齐定义。

这份势头和成绩要归功于社区：在还没有一家公司能给这个名字挂上 logo 之前，就是他们在构建 ClickHouse、弄坏 ClickHouse、争论 ClickHouse、贡献 ClickHouse、推着它往前走。谢谢你们。

## 关于这一切从哪里开始

没有 Alexey Milovidov，就没有今天这些。Alexey 为了解一个真实的问题创造了 ClickHouse，然后做了一个改变一切的决定：他在 2016 年 6 月把它开源了。下个月就是 ClickHouse 作为开源项目的第十年。十年里，贡献者、维护者、提 issue 的人、跑 benchmark 的人、生产环境运维的人，把一个数据库做成了实时分析的标准。Alexey，谢谢你。也谢谢过去十年里提交过代码、报过 bug、在生产环境跑过 ClickHouse 的每一个人：这个里程碑属于你们，和属于我们一样多。

## 你们在构建什么

一年前，「AI 工作负载」还是人们在会议上才会说的一个词。现在它已经是一个品类，而在 ClickHouse 之上发生的事情就是证明。

Anthropic、Cursor、Lovable、Decagon、Weights & Biases、Sierra 和 Modal 正在构建改变软件生产方式的产品。Polymarket 和 Airwallex 在 ClickHouse 上跑市场和资金流。Capital One、Visa、Cisco、Intuit、Shopify、DoorDash、Mercado Libre、Vercel、Zoox 和 Jump Trading 每天在做的事，坦白说，我们自己根本设计不出来。而那些定义上一个软件时代的公司——Sony、Tesla、Meta、Memorial Sloan Kettering、Lyft、Instacart——正把越来越多的分析、可观测性和 AI 基础设施搬到 ClickHouse Cloud 上。

让我最自豪的正是这种广度。一家 LLM 实验室和一家全球银行出于同一个理由跑着同一个引擎：当一样东西真的快、也真的便宜时，两样都需要的人自然会来。

## 我们在这周发布什么

AI 的采用速度让一件事变得[显而易见](https://clickhouse.com/blog/ai-redrawing-database-market)：成本性能成了新的约束条件。高并发、低延迟、常在线的工作负载让「快」变成入场券，而没有效率支撑的速度只会产生一张昂贵的账单。

这个判断塑造了我们本周宣布的大部分内容：

- **ClickHouse Agents** 是一个完全托管的 agentic 分析服务，由 Anthropic 的 Claude 驱动。它是无代码的方式：把 agent 落在你自己的 ClickHouse 数据之上，具备聊天界面、沙箱化代码解释器、可分享的 artifacts、skills、memory 和多 agent 工作流，并原生连接 ClickHouse 与任何兼容 MCP 的系统。和 Anthropic 团队一起把它做出来，是我作为 CEO 做过最有成就感的事情之一。
- **CostBench** 是一个开放、可复现的基准，把每个云数据仓库**真实的计费模型**套用到同一份工作负载上。我们做它，是因为我们认为客户理应得到苹果对苹果的比较。结果在 [clickhouse.com/benchmarks](https://clickhouse.com/benchmarks)，请自己去看、自己去判。
- **House Mates** 是我们第一个正式的合作伙伴计划，启动时已有遍布六大洲的 50 多家伙伴。我们之所以能把事情做得更好，是因为他们站在我们之上构建；现在我们有了一种方式，把这种协作正式化。详见 [clickhouse.com/partners](https://clickhouse.com/partners)。
- **台面之下：** Managed Postgres 进入公测；通过 Managed ClickStack 和 Langfuse 提供面向 AI 时代的可观测性；全文搜索正式 GA；以及自动 JOIN 优化，补上了与传统数仓之间的最后几处差距。

## 接下来

我们此刻就在旧金山的用户大会 [Open House 2026](https://clickhouse.com/openhouse/san-francisco) 现场。如果你也在，来找我们聊聊。我想听哪些做得好、哪些不好。如果你来不了，演讲视频很快会上线，我们的团队在未来一年里也会尽量出现在每一个 meetup 上。

里程碑是一个抬头看路的好时机，但它不是终点线。最重要的工作，是我们为接下来的 4,000 家客户、以及再之后的 40,000 家客户要建的东西。

谢谢你们把这件事托付给我们。

_—— Aaron、Alexey、Yury_

![founders.png](https://clickhouse.com/uploads/founders_b7ca2b2d0f.png)

---

## 总结

- **数字是结果，不是原因。** 4,000 家客户、2.5 亿美元 ARR、单季新增 1,000 家，直接来源是 2016 年 6 月那次开源决定和之后十年的社区积累；把这篇文章当销售通稿读会漏掉重点。
- **产品线在往「agent 直接消费数据」的方向收拢。** ClickHouse Agents（Claude 驱动、无代码、MCP 原生）是这一层的门面，底下靠 Managed ClickStack、全文搜索 GA、自动 JOIN 优化把「agent 能问出正确答案」这件事的底座补齐。
- **CostBench 值得单独看一眼。** 它把各家云数仓的真实计费模型套到同一工作负载上——这类基准的价值全在「计费模型是否被如实建模」，读结果前先读它的方法论。
- **客户结构说明了一件事：** LLM 实验室和全球银行跑同一个引擎，原因不是功能表更长，而是「快且便宜」同时成立；这也是文章反复强调「成本性能是新约束」的实际含义。
- **别把致谢文当技术文引用。** 文中没有性能数据、没有架构细节、没有版本号，需要技术结论时应回到对应的工程博客（如文中的 AI 数据库市场分析、Langfuse 收购公告）。
