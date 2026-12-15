# 首个官方 ClickHouse 认证

> 原文标题：The First Official ClickHouse Certification
> 原文链接：https://clickhouse.com/blog/first-official-clickhouse-certification
> 发布日期：2024-05-15

---

## 核心要点

- ClickHouse 推出首个官方认证 **ClickHouse Certified Developer**，这是一门**动手实操、以绩效评分**的考试，验证考生对 ClickHouse 的专家级掌握。
- 考试里没有选择题、填空题和判断题，而是在 **2 小时**内完成大约 **10 个任务**，全部在运行 `clickhouse-client` 的终端里敲 SQL。
- 考点按类别公布在认证主页的 exam objectives 里，例如「Optimizing Query Performance」下就有「在表上定义 projection」这类任务。
- 考试期间可以查 [ClickHouse 文档](https://clickhouse.com/docs)，但没时间现学——每场 **200 美元**，建议先在一个 ClickHouse 实例上练过。
- 备考的最佳路径是 ClickHouse Academy 上免费的 12 模块 ClickHouse Developer 培训课，视频加动手实验。
- 通过后获得 Credly 签发的数字徽章，以及官方 T 恤和贴纸；2024 年 6 月 11、13、18、20 日还有一场限名额、不录像的 4 天线上直播课。

## 导读

这篇公告回答的是「ClickHouse 有没有官方能力认证、怎么考、值不值得考」。与常见的厂商认证不同，它明确把考试设计成纯实操：给你有数据的表和一个带条件的题目，让你自己写 SQL 去满足它，因此几乎无法靠背题通过。文章给出了具体的考试形式（2 小时约 10 个任务）、考点结构、定价（200 美元/次）、备考资源（12 模块免费课程）以及考试期间可查文档这一细节。读完你能判断自己现在的水准离通过有多远，以及该按什么顺序准备。

---

今天，我们很高兴地宣布首个官方 ClickHouse 认证现已开放：[ClickHouse Certified Developer](https://clickhouse.com/learn/certification)。这门认证是一门动手实操、以绩效评分的考试，用于验证领域专家对 ClickHouse 的知识水平。ClickHouse Certified Developer 已经证明了具备恰当且有效地建模表、插入与分析数据、以及优化查询的能力。

**「动手实操」的考试意味着什么？** 它意味着你不会看到选择题、填空题或判断题。相反，你会在 2 小时的时间窗口内拿到大约 10 个任务去完成。

**考试里有哪些类型的任务？** 所有可能的考试任务都列在我们 [ClickHouse 认证](https://clickhouse.com/learn/certification)主页的 exam objectives（考试目标）里。注意这些目标是按类别拆分的。例如，有一组任务叫「Optimizing Query Performance」：

![考试目标中的「Optimizing Query Performance」类别](https://cms.clickhouse-dev.com:1337/uploads/unnamed_1_1f5c98222d.png)

可以看到上面其中一个目标是「Define a projection on a table」（在表上定义 projection）。举个例子，如果这个任务出现在考试里，你可以预期会拿到一张有数据的表，以及一个要求：在这张表上定义一个满足给定条件的 projection。你将在一个运行 `clickhouse-client` 的终端里输入 SQL 命令，所以请确保你对使用 `clickhouse-client` 是熟悉的。

不用担心去背细节或具体的 SQL 命令——考试期间你可以访问 [ClickHouse 文档](https://clickhouse.com/docs)。但你需要的不仅仅是对「定义一个 projection」这类任务「有所了解」——请确保你以前真的做过！你很可能没有时间在考试期间「学」东西，所以启动一个 [ClickHouse 实例](https://clickhouse.cloud/)开始练习吧。

准备考试最好的方式是过一遍 ClickHouse Developer 培训课程的 12 个模块，这些课程在 [ClickHouse Academy](https://learn.clickhouse.com/visitor_catalog_class/show/1328973/) 上免费提供、可点播观看。这套培训包含每个主题的有用视频，随后是动手实验，能给你足够的练习让你充分准备。考试可以[在我们的网站上购买](https://clickhouse.com/learn/certification)，每次尝试 200 美元，更多细节请务必看看[认证常见问题](https://clickhouse.com/learn/certification#faqs)。

另外作为特别加码，我们提供一次线上直播版的 ClickHouse Developer 课程，分 4 天进行：2024 年 6 月 11 日、13 日、18 日和 20 日。名额有限，且培训不会录像，所以请只在你能全程参加四天的情况下报名。详情与报名页面在[这里](https://clickhouse.com/company/events/202406-clickhouse-developer)。

ClickHouse Certified Developer 会收到一枚由 Credly（第三方数字凭证平台）签发的数字徽章，用于验证你的认证，并让你能方便地把它分享给潜在雇主以及所有主流社交媒体平台：

![Credly 签发的 ClickHouse Certified Developer 数字徽章](https://cms.clickhouse-dev.com:1337/uploads/unnamed_2_48f885fba5.png)

还有更多！通过考试后，你会拿到属于你自己的官方 ClickHouse Certified Developer T 恤，以及可以在笔记本上炫的贴纸。你将成为最早一批官方 ClickHouse 认证专业人士之一，我们希望你能借这个机会，把你的知识与专长传播给工作中的同事，以及我们公开论坛和活动里的社区。

ClickHouse 正处在激动人心的时刻。我们处在一个数据库框架的极早期阶段，而它能解决惊人而出色的挑战，你可以成为这个充满挑战又令人兴奋的项目上最早的一批真正的领域专家。

> 💡 **译注**：为什么这类认证要用「动手实操 + 可查文档」而不是笔试？因为 ClickHouse 的难点不在于记住 `MergeTree` 有哪些参数，而在于「给定这张表和数据分布，我该怎么建 `ORDER BY`、怎么用 projection 或跳过索引让这条查询走最少的数据」。这类判断只能通过在真实终端里反复试出来，考场上查文档并不会削弱考核强度——恰恰相反，能查文档还能在 2 小时内完成 10 个任务，说明考生熟练的是工程动作而不是记忆。反过来说，也意味着「背考点」这条路基本无效：exam objectives 公布的是任务清单而不是答案。

---

## 总结

- **考试形态**：2 小时、约 10 个实操任务、全部通过 `clickhouse-client` 完成，没有选择题；考点清单公开在认证主页的 exam objectives 里，可以据此逐项自查。
- **允许查文档，但不能现学**。这条规则的真实含义是考「熟练度」而非「记忆量」：如果某个任务（比如定义 projection）你没有在真实数据上做过，考场上是来不及学会的。
- **备考路径**：先过 ClickHouse Academy 上免费的 12 模块 ClickHouse Developer 课程（视频 + 动手实验），再拿一个实例把 exam objectives 里的任务逐条跑一遍。
- **成本与产出**：每场 200 美元，通过后获得 Credly 数字徽章（可挂 LinkedIn 等）、官方 T 恤与贴纸；徽章是可验证的第三方凭证，对求职展示有实际用途。
- 文章发布于 2024 年 5 月，提到的 6 月四天直播课属于当期活动，报名前请以官网当前信息为准。
