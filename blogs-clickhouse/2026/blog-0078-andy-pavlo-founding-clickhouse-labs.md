# ClickHouse 成立 ClickHouse Labs，Andy Pavlo 出任数据库研究副总裁

> 原文标题：ClickHouse launches ClickHouse Labs with Andy Pavlo as VP of Database Research
> 原文链接：https://clickhouse.com/blog/andy-pavlo-founding-clickhouse-labs
> 发布日期：2026-08-03
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 于 **2026 年 8 月 3 日**宣布成立 **ClickHouse Labs** 研究组，由数据库领域最有影响力的研究者之一 **Andy Pavlo** 出任 **VP of Database Research** 并组建团队。
- 研究范围同时覆盖 **ClickHouse 与 PostgreSQL**，方向为数据架构、查询处理、系统性能与基础设施，瞄准下一代实时分析、数据仓库、可观测性与 AI 应用。
- Pavlo 自 **2013 年**起在 Carnegie Mellon University 计算机系任教并领导 CMU Database Research Group，手握 VLDB Early Career Award、NSF CAREER、Sloan Research Fellowship、ACM SIGMOD Jim Gray 最佳博士论文奖等荣誉。
- ClickHouse 用两个「公司内部研究改变行业」的样板来定调：Google 的 [Spanner 论文](https://research.google/pubs/spanner-googles-globally-distributed-database-2/)与 [Attention Is All You Need](https://research.google/pubs/attention-is-all-you-need/?utm_source=chatgpt.com)。两者都先解决内部难题，最后变成整个行业的地基。
- 研究动因被明确写进公告：**AI 正在重塑所有数据密集型负载对数据库的要求**，ClickHouse 想在「硬件、数据结构、算法」这一层继续往外推。

## 导读

这是一则组织公告，不是技术长文：ClickHouse 把「做基础研究」这件事正式机构化，并请来了 Andy Pavlo。公告本身只有几百字，但它给出的三个信息值得留意——研究组不只做 ClickHouse、也做 PostgreSQL；研究成果会往学术会议公开，而不是留在内部；以及为什么要现在做（AI agent 改变了查询负载的形状）。读完你能判断这个研究组的定位与边界，也能看懂 ClickHouse 把「开源」当作研究分发机制而非仅仅是许可证选择。

---

*享誉业界的数据库研究者将带领一支新团队，致力于推进基础数据库技术，并把成果公开分享给更广泛的社区*

旧金山，2026 年 8 月 3 日：ClickHouse 今天宣布成立 **ClickHouse Labs**，这是一个新的研究组，由数据库行业最知名的研究者之一 Andy Pavlo 领导。Pavlo 博士以 **Vice President of Database Research** 的身份加入 ClickHouse，并将组建一支团队，专门推进数据库系统领域的技术前沿。

Pavlo 是一位屡获殊荣的数据库研究者，也是 Carnegie Mellon University 计算机科学系的教授。他因在自治数据库（autonomous databases）、事务处理与大规模数据分析方面的工作而为整个数据库社区所熟知。在 ClickHouse，他将把这部分专长带到现代数据系统面临的一些最雄心勃勃、也最关键的挑战上——尤其是在 AI 正在重塑所有数据密集型负载所承受的需求的当下。

「在 ClickHouse，我们感兴趣的是寻找处理数据的全新且创新的方式，探索高效的数据结构与算法，并把计算机硬件的极限再往外推，」ClickHouse CTO Alexey Milovidov 表示。「我非常高兴 Andy Pavlo 以 VP of Database Research 的身份加入 ClickHouse，并领导我们新的研究组 ClickHouse Labs。」

### 在开放中推进数据库技术

ClickHouse Labs 将围绕数据库与数据架构、查询处理、系统性能与基础设施开展基础研究，覆盖面同时包括 ClickHouse 与 PostgreSQL 两种数据库。这些底层技术的进步，将驱动下一代实时分析、数据仓库、可观测性与 AI 应用。

「最激动人心的数据库研究，不只是在一篇论文里描述一个新想法，而是通过构建并测试真实系统来证明什么是可能的，」Pavlo 表示。「ClickHouse 有卓越的工程文化、强大的开源社区，以及能把数据库技术逼到极限的负载。ClickHouse Labs 给了我们一个机会：去啃难问题、在真实场景中评估它们，并把我们的发现分享给更广泛的社区与生态。」

### 改变「什么是可能的」的研究

在联合创办这家公司之前，ClickHouse 产品与技术总裁 Yury Izrailevsky 曾担任 Google 工程副总裁；而 Google 有着把基础研究转化为定义行业的技术的长久历史。其中最清晰的几个例子，都来自那些最初为了解决 Google 自身最严苛技术挑战而起的研究。

Google 的 [Spanner 论文](https://research.google/pubs/spanner-googles-globally-distributed-database-2/)提出了全球分布式数据库的一种新模型，证明系统可以在全球规模上运行、同时仍然支持强一致的事务。数年之后，[Attention Is All You Need](https://research.google/pubs/attention-is-all-you-need/?utm_source=chatgpt.com) 提出了 Transformer 架构，为现代大语言模型、以及今天这场范式转移式的 AI 时代奠定了基础。这两个案例里，公司内部开展的研究都不只是解决了一个内部问题：它改变了技术上「什么是可能的」，并给了整个行业一块新的地基。

ClickHouse Labs 建立在同样的信念之上。通过把有雄心的研究与动手的系统开发结合起来，团队的目标是同时推进 ClickHouse 与 PostgreSQL，并向更广泛的数据库生态贡献新的想法与技术。

研究者将针对严苛的真实负载构建并测试自己的想法，与 ClickHouse 工程师紧密协作，并把结论发表在顶级研究场合，让其他人能够评估、扩展并在其上继续构建。

> 💡 **译注**：公告特意强调「发表出来让别人能评估、扩展」，这不是公关修辞，而是这类企业研究院能否成立的关键条件。数据库领域的信任来自可复现的机制描述与可验证的数字——ClickHouse 2024 年那篇 VLDB 论文之所以被当作教材、被 Pavlo 布置给学生读，正是因为它把 MergeTree 的实现细节摊开讲了。反过来说，一个只出博客不出论文、或者论文里只有跑分没有机制的研究组，在学术界是没有议价能力的；「开源 + 发论文」这两件事叠在一起，才让外部研究者愿意投入时间做同行评审式的挑战，而这也是公告里「ClickHouse 是开源的，所以这里的想法可以被全世界的团队测试、质疑和扩展」这句话真正的分量所在。

「因为 ClickHouse 是开源的，这里产生的想法可以被世界各地的团队测试、质疑和扩展，」ClickHouse 产品与技术总裁 Yury Izrailevsky 表示。「在 Andy 的领导下，ClickHouse Labs 将带头推进我们在基础研究上的投入，帮助塑造 ClickHouse 的未来，也塑造更广泛的数据库行业的未来。」

### 关于 Andy Pavlo

Andy Pavlo 是 Carnegie Mellon University 计算机科学系的 Associate Professor with Indefinite Tenure（终身教职副教授）。自 2013 年以来，他一直领导 Carnegie Mellon Database Research Group。他的工作获得了数据库社区的多项最高荣誉，包括 IEEE TCDE Ramez Elmasri Database Education Award、VLDB Early Career Award、NSF CAREER Award、Sloan Research Fellowship，以及 ACM SIGMOD Jim Gray Best Dissertation Award in Databases。Pavlo 此前曾联合创办 OtterTune 并担任 CEO，该公司把机器学习应用于数据库优化。

在 ClickHouse，Pavlo 将担任 VP of Database Research，负责 ClickHouse Labs 的建设、研究议程与团队。

### 关于 ClickHouse

ClickHouse 是一个快速的开源列式数据库，为规模化的实时数据处理与分析而生。ClickHouse Cloud 提供应用程序所需的查询速度与并发能力——那些需要从海量数据中即时获得洞察的应用正依赖于此。随着 AI agent 越来越多地嵌入软件之中，以更紧的延迟产生更高的查询量，ClickHouse 提供的正是为这类负载专门构建的高吞吐、低延迟引擎。客户包括 Sony、Tesla、Anthropic、Memorial Sloan Kettering、Lyft 与 Instacart。更多信息见 [clickhouse.com](https://clickhouse.com/?utm_medium=referral&utm_source=press&utm_campaign=andy-pavlo-clickhouse-labs)。

## 总结

- **这是一次机构化动作，不是一次招聘**：ClickHouse 把原本散落在工程博客、VLDB 论文和社区里的研究工作，收拢成一个有负责人、有议程、有发表渠道的固定组织。
- **范围比产品线更宽**：ClickHouse Labs 明确同时研究 ClickHouse 与 PostgreSQL，说明它瞄准的是「事务型 + 分析型」两类数据库问题的公共底层，而不是给某一个引擎做增量优化。
- **分发机制是开源 + 论文**：公告反复强调成果要公开、要能被外部挑战。这既是对学术社区的表态，也是把外部研究者变成免费同行评审的实际手段。
- **选人的信号**：Pavlo 的履历里既有学术奖项（VLDB Early Career、SIGMOD Jim Gray），也有创业经历（OtterTune，用 ML 做数据库调优），这与公告里「研究必须落到真实系统上」的口径一致。
- **公告没有承诺什么**：全文没有给出研究产出的时间表、人员规模或具体项目清单。把这些当作既定事实去引用会超出原文——它此刻只是一份组织成立声明。

