# 介绍 ClickHouse, Inc.

> 原文标题：Introducing ClickHouse, Inc.
> 原文链接：https://clickhouse.com/blog/introducing-click-house-inc
> 发布日期：2022-07-12
> 原文作者：Alexey Milovidov

---

## 核心要点

- ClickHouse 迎来新家 **ClickHouse Inc.**：开发团队从 Yandex 迁出并整体加入，公司同时完成了近 **5000 万美元**的 A 轮融资，由 Index Ventures 与 Benchmark 领投，Yandex N.V. 等参与。
- 三位创始人分工是：Alexey Milovidov 继续以 **CTO** 身份主导 ClickHouse 开发，[Yury Izrailevsky](https://www.linkedin.com/in/yuryizrailevsky/) 负责产品与工程，[Aaron Katz](https://www.linkedin.com/in/aaron-katz-5762094/) 任 CEO。
- ClickHouse 2009 年作为实验项目起步，用**三年**验证「不预聚合、直接从持续写入的原始数据实时出报表」是否可行，2012 年首次上线生产，2016 年[开源](https://github.com/ClickHouse/ClickHouse)。
- 当时支撑这一切的核心团队只有 **15 名工程师**；ClickHouse 每天处理 **100+ PB** 数据、日插入超 **1000 亿**条记录，早期采用者 Cloudflare 用它每秒处理 **1000 万+** 条记录。
- 作者认为单一「银弹」不存在，性能优势来自对最极端生产负载细节的关注——ClickHouse 是照着 Metrica 的实际需求长出来的。
- 下一步的重点是**降低门槛**：让 ClickHouse 符合企业标准、以 serverless 方式在云上即时可用、自动扩缩更容易，而不只是服务技术能力强的互联网公司。

## 导读

这是 ClickHouse 从 Yandex 分拆、成立独立公司的官方公告，作者是第一作者 Alexey Milovidov。文章按时间线讲清三件事：ClickHouse 的十年是怎么从一个「能不能不预聚合就实时出报表」的假设走到每天千亿条写入的；为什么一个 15 人的团队撑不住这个技术的潜力；以及独立之后要解决的真正问题不是性能，而是易用性和企业级能力。它也是理解 ClickHouse 后续产品路线（ClickHouse Cloud、托管 Postgres 等）的起点——文中列出的「降低学习曲线、符合企业标准、serverless、弹性扩缩」几乎就是之后几年产品动作的清单。文中还顺带给出了作者对基准测试的态度，值得一读。

---

今天我高兴地宣布 **ClickHouse Inc.**，ClickHouse 的新家。开发团队已从 Yandex 迁出、加入 ClickHouse Inc.，继续打造最快（也最伟大）的分析型数据库管理系统。公司已完成近 5000 万美元的 A 轮融资，由 Index Ventures 和 Benchmark 领投，Yandex N.V. 等参与。我与两位联合创始人 [Yury Izrailevsky](https://www.linkedin.com/in/yuryizrailevsky/) 和 [Aaron Katz](https://www.linkedin.com/in/aaron-katz-5762094/) 一起创建了 ClickHouse, Inc.。我将以首席技术官（CTO）的身份继续主导 ClickHouse 的开发，Yury 负责产品与工程，Aaron 担任 CEO。

## ClickHouse 的历史

我十多年前开始开发 ClickHouse，这条路从来不轻松。ClickHouse 的想法产生于我还在 Yandex 做实时 Web 分析系统开发者的时候。我和我的团队面对过大量数据处理难题，它们往往需要自定义数据结构和精巧的算法、有创造力的方案和权衡、对领域知识、硬件和数学的深刻理解。这些年来，我常常带着「我们怎样才能再解决一个数据处理难题」的无尽思绪上床。我热爱数据，热爱在极端约束下做处理——在那里你必须思考每一个字节和每一纳秒，才能省下 PB 和秒。ClickHouse 团队共享这份热情：在我看来，这就是 ClickHouse 成功的主要原因。

2009 年我们把 ClickHouse 作为一个实验项目启动，用来验证一个假设：能否从非聚合的、同时还在实时持续写入的数据中实时生成分析报表。证明这个假设花了三年，2012 年 ClickHouse 首次在生产环境上线。与之前使用的自定义数据结构不同，ClickHouse 更通用，能当数据库管理系统来用。几年之后我发现公司里大多数部门都在用 ClickHouse，这让我开始想：也许 ClickHouse 太好了，不该只在 Yandex 内部跑？于是我们在 2016 年把它[开源](https://github.com/ClickHouse/ClickHouse)了。

## ClickHouse 与开源

把 ClickHouse 开源同样不是一个轻松的决定，但现在我看清了：做开源很难，但它是一场大胜。维护一个流行的开源产品需要巨大的努力和责任心，但对我们来说，收益远超所有成本。自从发布 ClickHouse 以来，它已经在全球数千家公司的生产环境中部署，用例从农业到自动驾驶汽车都有。2019 年，我们花了超过三分之一的时间在国外组织各种 ClickHouse 活动、在外部会议上演讲；等旅行限制放宽，我们非常期待与大家再次见面。来自社区的反馈和贡献是无价的，我们借助社区来提升实现质量、功能完备度，并做出产品决策。我们的主要关注点之一是让 ClickHouse 对贡献者友好——让源码易读易懂，让流程易于遵循。对我来说，ClickHouse 是一个展示品，让每个人都能学到数据处理中的那些想法。

我喜欢把 ClickHouse 呈现为软件工程中许多问题的答案。向量化还是 JIT 编译更好？看看 ClickHouse，它两个都用。怎样用现代 C++ 安全地写代码？好，看看 ClickHouse 的测试基础设施。怎样优化 `memcpy` 函数？把一个 Unix 时间戳转换成自定义时区下的日期，最快的方法是什么？这些话题我能讲好几个小时，而多亏了开源，每个人都能读代码、运行 ClickHouse、验证我们的说法。

## 技术优势

ClickHouse 最显著的优势是极高的查询处理速度和数据存储效率。ClickHouse 的性能到底独特在哪里？这个问题不好回答，因为不存在单一的「[银弹](https://www.youtube.com/watch?v=ZOZQCQEtrz8)」。主要优势是对最极端生产负载的细节关注。我们是从实际需求出发开发 ClickHouse 的。它诞生于解决 Metrica 的需求——全球[使用最广泛](https://w3techs.com/technologies/overview/traffic_analysis)的 Web 分析服务之一。因此 ClickHouse 有能力处理 100+ PB 的数据，每天插入超过 1000 亿条记录。早期采用者之一 Cloudflare 用 ClickHouse 处理互联网上很大一部分 HTTP 流量，每秒 1000 万+ 条记录。作为 ClickHouse 的开发者，只要还有性能提升的空间，我们就不认为任务已经解决。

查询处理性能不只是快慢问题，它打开了新的可能。在上一代数据仓库里，不做预聚合就跑不了交互式查询；或者在服务交互式查询的同时没法实时插入新数据；或者你根本没法把全部数据都存下来。用 ClickHouse，你可以按需保留全部记录，并在数据上做交互式实时报表。在用 ClickHouse 之前，很难想象分析型数据处理能这么简单高效：不需要一打预聚合和分层服务（例如 Druid），不需要把海量数据放进内存（例如 Elastic），也不需要维护按天/小时/分钟的表（例如 Hadoop、Spark）。

大多数其他数据库管理系统甚至不允许做基准测试（通过那个臭名昭著的「DeWitt 条款」）。但我们不怕基准测试；我们[收集它们](https://github.com/ClickHouse/ClickHouse/issues/22398)。ClickHouse 文档里有指向公开数据集的[链接](https://clickhouse.com/docs/en/getting-started/example-datasets/)，最大可达数 TB，覆盖各个领域。我们鼓励你试试 ClickHouse，在你的负载上做些实验，发现 ClickHouse 比别人快。如果并非如此，我们鼓励你把基准测试公开出来，我们会把 ClickHouse 做得更好！

最后，ClickHouse 从最初就是专门为了这些目标而设计的：

* 易于安装和使用。从你的笔记本电脑到云端，哪里都能跑
* 高度可靠，并且能纵向和横向扩展
* 提供 SQL，并带有许多实用方便的扩展
* 能与外部数据源和数据流集成

## ClickHouse 从 Yandex 分拆

Yandex N.V. 是欧洲最大的互联网公司，员工超过 14,000 人。他们开发搜索、广告和电商服务，出行科技和食品科技方案，自动驾驶汽车……以及由一支 15 名工程师组成的团队开发的 ClickHouse。很难相信我们靠这么小的团队、借助全球社区，就做出了世界领先的分析型 DBMS。虽然这勉强够跟上开源产品的开发，但每个人都明白：ClickHouse 技术的潜力远超这样一支小团队。

我们决定把资源联合起来：带上 ClickHouse 核心开发者团队，引入由 [Aaron Katz](https://www.linkedin.com/in/aaron-katz-5762094/) 领导的世界级商业团队和由 [Yury Izrailevsky](https://www.linkedin.com/in/yuryizrailevsky/) 领导的云工程团队，保住开源的力量，加上领先风投机构的投资，做一家 100% 专注于 ClickHouse 的国际公司。我非常激动地宣布 ClickHouse, Inc. 成立。

## 接下来做什么？

公司喜欢 ClickHouse，因为它带来了数据处理效率的巨大提升。但这主要关乎核心技术，也就是数据库服务器本身。我们想让 ClickHouse 适合所有类型的公司和企业，而不只是那些不介意自己管理集群、技术能力很强的互联网公司。我们想降低学习曲线，让 ClickHouse 符合企业标准，让 ClickHouse 服务能以 serverless 的方式在云上即时可用，让自动扩缩变得容易，还有更多事情要做。

我们的使命是让 ClickHouse 成为分析型数据库管理系统的首选。每当你想到数据分析，ClickHouse 都应该是那个显而易见的最优解。我看到已经有很多公司从 ClickHouse 中受益，我非常渴望让它更加普及、被全世界普遍接受。现在我们有了最好的工程师和最好的创业者，我们准备好迎接这个使命了。

> 💡 **译注**：为什么这次分拆值得注意？因为 ClickHouse 在此之前是「Yandex 的一个内部项目」，代码开源、社区活跃，但没有一家公司对它的商业命运负责。分拆之后，核心团队、商业团队和云工程团队合并到同一家公司，最直接的变化是**云服务**成为产品的一部分——这也是文中「serverless、自动扩缩、企业标准」这几句的真实含义。换句话说，这篇文章不是融资新闻稿，而是一份产品方向的宣告：从「一个极快的开源数据库」转向「一个开箱可用的分析平台」。后面几年 ClickHouse Cloud、托管 Postgres、Agent 等动作，都能在这段话里找到出处。

_2021-09-20, [Alexey Milovidov](https://github.com/alexey-milovidov)_

---

## 总结

- **这次分拆解决的是「团队规模与技术潜力不匹配」的问题。** 15 个人维护一个每天 1000 亿条写入、100+ PB 量级的 DBMS，勉强够跟上开源开发，但撑不住商业化和云服务。
- **融资数字背后是分工的补齐**：近 5000 万美元 A 轮、Index Ventures 与 Benchmark 领投，换来的是商业团队与云工程团队——技术侧原本就不缺。
- **开源被明确定位成收益而非成本。** 作者说「做开源很难，但它是一场大胜」，理由是社区反馈直接参与功能完备度与产品决策，而 ClickHouse 本身被当作「让所有人学习数据处理想法」的展示品。
- **性能优势没有单一银弹。** 文章把它归因于对极端生产负载细节的关注，以及「还有提升空间就不算解决」的标准；这也是它敢公开收集基准、鼓励别人来挑战的原因。
- **独立之后的主线是易用性，不是更快的查询。** 文中列出的四件事——降低学习曲线、符合企业标准、serverless 即时可用、自动扩缩——几乎预告了之后几年的产品路线。
- **注意文末日期与文中口径的差异**：正文是宣布公司成立，末尾署的却是 2021-09-20，而博客本身发布于 2022 年，说明这是把当时的公告重新发布到了新博客上。
