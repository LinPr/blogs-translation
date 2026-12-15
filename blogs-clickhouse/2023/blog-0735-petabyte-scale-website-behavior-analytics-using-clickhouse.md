# 西雅图 Meetup 纪实：用 ClickHouse 支撑 PB 级网站行为分析（微软）

> 原文标题：Seattle Meetup Report: Petabyte-Scale Website Behavior Analytics using ClickHouse (Microsoft)
> 原文链接：https://clickhouse.com/blog/petabyte-scale-website-behavior-analytics-using-clickhouse
> 发布日期：2023-03-27
> 原文作者：ClickHouse Editor

---

## 核心要点

- 2023 年 1 月 18 日，微软在雷德蒙德办公室承办 ClickHouse 社区 meetup，WebXT 团队分享了两个基于 ClickHouse 的分析产品：Microsoft Clarity 与 Titan。
- Microsoft Clarity 要处理每天数十亿次页面浏览、PB 级数据、数百万网站、数亿用户，且**不做采样**，全部会话数据入库。
- Clarity 的接入成本极低：在网站装一个 JavaScript 包，30 分钟内仪表盘就能出数据，不需要数据科学团队或自建埋点管线。
- 团队公认最耗时的一块是 Azure 上的备份与恢复，并与 ClickHouse 作者 Alexey Milovidov 合作解决；方案基于 Azure 增量快照（Incremental Snapshots）加 Freeze / Sync 命令，再加周期性的自动化校验。
- 一次热力图这样的「简单操作」在 Clarity 里其实是一条大查询，而且查询执行的同时仍在大量写入——这正是他们押注 ClickHouse 的原因。

## 导读

这是一篇社区活动纪实，内容不多但信息密度不低：它记录的是微软 WebXT 团队在自家产品里用 ClickHouse 的真实取舍。Clarity 是一款面向网站主的免费行为分析工具，主打「装上 JS 就能看会话录像、热力图、滚动图」，背后是每天数十亿页面浏览、PB 级数据、不采样的全量写入。文中除了产品规模，还讲了两件工程上更值得看的事：为什么「画一张热力图」在 ClickHouse 里等价于一条大查询，以及在 Azure 上做不停机、可校验的备份恢复有多费劲。读完你能判断这个规模档位下 ClickHouse 的适用边界在哪里。

---

（原文此处嵌入一段 meetup 演讲录像：[Petabyte-Scale Website Behavior Analytics using ClickHouse](https://www.youtube.com/watch?v=rUVZlquVGw0)）

2023 年 1 月 18 日，微软在雷德蒙德的办公室承办了一场 ClickHouse 社区 meetup。WebXT 团队介绍了他们用 ClickHouse 支撑的两个分析产品：Microsoft Clarity 和 Titan。Microsoft Clarity 是一款免费工具，为网站主提供洞察，帮助他们做出更好的业务决策，而不需要组建数据科学团队、也不需要自建埋点管线。

微软 Clarity Insights 团队的首席数据科学家 Narendra Rana 讲解了 Clarity 的架构、团队在接入 ClickHouse 时遇到的挑战，以及他们如何克服这些挑战，搭建出一个高效、健壮且符合 GDPR 的分析平台。

## 以 PB 级规模支撑网站分析

Microsoft Clarity 的设计目标是每天处理数十亿次页面浏览、PB 级数据、数百万个网站、数亿用户。Clarity 的部署非常简单：用户访问 clarity.microsoft.com，下载一个 JavaScript 包，装到自己网站上即可。30 分钟内，数据就开始流进该用户站点专属的仪表盘。仪表盘提供的洞察帮助网站主改进自己的站点：他们能看到会话录像、热力图、滚动图，并更深入地了解网站表现。会话**不做采样**，所有数据都进来——这对站长来说是一个明显的优势。

演讲包含一段现场演示，观众可以看到站长如何选中一个会话、查看终端用户的交互过程。Microsoft Clarity 提供热力图来聚合和展示终端用户的交互。Rana 解释说，生成一张热力图是一个复杂操作，涉及一条大查询，而这恰恰很适合 ClickHouse。「像看热力图这样一个简单操作，本质上就是一条大查询。而与此同时，大量数据正在被写入。我们考察过市面上很多方案……最后我们意识到，ClickHouse 就是我们愿意押注的东西。」Rana 说。

![clarity image 1.png](https://clickhouse.com/uploads/clarity_image_1_636983ff04.png)
_Clarity 中的热力图——在 ClickHouse 里它是一条大查询。_

## Azure 上的 ClickHouse 备份与恢复

团队与 ClickHouse 的创造者 Alexey Milovidov 合作攻克这些挑战，其中最花时间的是 Azure 上的备份与恢复。Rana 表示，团队在构建这套系统上的经验可以被其他团队复用——无论在微软内部还是外部——让他们都能获得高效、健壮、一致的备份，且不需要任何停机。

![clarity image 2.png](https://clickhouse.com/uploads/clarity_image_2_53402438bb.png)
_数百万行数据正在被写入，同时成千上万条查询正在被执行。_

Incremental Snapshots 是 Azure 的一项能力，允许在数据仍在写入的同时做增量备份。相比 Azure 早期提供的原始快照，这是一个更具成本效益的方案。系统用 Freeze 和 Sync 命令来同步缓存与磁盘，并用自动化校验来周期性地检验备份与恢复流程。

微软数据与分析高级总监 Satish Manivannan 表达了他对 ClickHouse 的热情：「关键在于，我们真的很喜欢 ClickHouse，我们希望未来几年能有更多持续的合作。」总的来说，这场 meetup 是一次绝佳的机会，可以了解微软如何使用 ClickHouse，以及它给网站分析带来的价值。

> 💡 **译注**：为什么「同时写入 + 同时查询」被反复强调？因为 Clarity 的负载形态是典型的读写同频：前端埋点持续灌入会话事件，而热力图又需要对刚进来的数据立刻做聚合。很多分析型存储在这种「写不暂停、查还要快」的场景下只能靠延迟可见性来换性能（先落缓冲、几十分钟后才可查）。ClickHouse 的 `MergeTree` 允许插入的 part 立即对查询可见，才让「30 分钟内出数据、且看的是全量」成为可承诺的产品行为。

## 更多细节

- 本次演讲于 2023 年 1 月 18 日在雷德蒙德微软办公室的 [ClickHouse 社区 Meetup](https://www.meetup.com/clickhouse-seattle-user-group/events/290310025/) 上进行
- 想进一步了解 ClickHouse 在 Titan（微软内部的自助式数据分析工具）中的作用，请看我们的[另一篇 meetup 纪实](https://clickhouse.com/blog/self-service-data-analytics-for-microsofts-biggest-web-properties)

---

## 总结

- **产品承诺决定了架构下限**。「不做采样、30 分钟出数据」这两条产品承诺，直接推导出「全量写入 + 插入即可查」，没有留缓冲层或采样层的余地。
- **热力图是一条大查询，不是一次读缓存**。把交互事件聚合成空间热力图需要对大范围时间窗做分组聚合，这类查询在 OLTP 上基本不可行，是选型时的关键判据。
- **PB 级下备份恢复才是长尾**。文中团队投入最多时间的是 Azure 备份恢复，而非查询性能；增量快照 + `Freeze`/`Sync` + 周期性自动化校验，是一套值得照抄的组合。
- **合规不是事后补的**。文章明确点出平台要满足 GDPR，说明数据留存与删除策略在架构阶段就要参与设计，而不是上线后再加。
- **这类纪实的价值在规模数字**：数十亿页面浏览 / 天、PB 级、数百万站点、数亿用户，可以把它们当作判断自己负载是否处在同一量级的参照点。
