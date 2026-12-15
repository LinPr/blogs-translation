# Chartmetric 如何用 ClickHouse 把艺人数据变成音乐情报

> 原文标题：How Chartmetric uses ClickHouse to turn artist data into music intelligence
> 原文链接：https://clickhouse.com/blog/chartmetric-uses-clickhouse-to-turn-artist-data-into-music-intelligence
> 发布日期：2025-05-20

---

## 核心要点

- Chartmetric 索引了 **1100 万+ 艺人、1.4 亿首曲目、2600 万个播放列表**，原先 Postgres + Snowflake + Elasticsearch 的组合在时序查询上撞到 90 秒超时，客户开始投诉。
- 从自建 ClickHouse（EC2）迁到 ClickHouse Cloud 花了**不到一天**；4–5 TB 数据压到 **60 GB 以下**，无需任何手工调优。
- 迁出时序表后，原本失败的查询变成 **6 秒内返回**（无缓存），Aurora RDS 存储减少 **10 TB**。
- 20 亿行的艺人-播放列表缓存表是最难的部分：用 Snowflake 生成删除标记 + `row_active` 标志 + **VersionedCollapsingMergeTree**，在不依赖 `FINAL` 与后台去重的前提下实现更新与删除，查询从 5 分钟降到约 **2 秒**。
- 关键反直觉结论：ClickHouse「看起来像关系型，但不是」——`JOIN` 昂贵甚至直接 OOM，应该尽量在进入 ClickHouse **之前**完成 join。
- projection 取代了 Snowflake 单一的 clustering key，可以针对同步和 API 两种访问模式分别优化；但它不支持删除，只适合 append-only 负载。

## 导读

这是一篇典型的客户演进故事，但信息密度比一般案例高：它记录了一家公司在三年里从「Postgres 一把梭」到「三层数据栈」的完整路径，包括自建 ClickHouse 时把 Prometheus 和 Grafana 装在同一个节点上的莽撞、8 TB 之后被迫转向托管服务的临界点，以及云上压缩率带来的冲击。文章最有价值的部分不是成绩单，而是作者 Peter Gomez 对「ClickHouse 不是银弹」的坦率说明——尤其是 join 的现实限制，以及 projection 作为 Snowflake 单聚簇键替代品的取舍。如果你正在评估「自建还是托管」「join 在哪儿做」，这篇能给出具体的判据。

---

几十年来，音乐行业一直难以跟上自己产生的数据。即便在流媒体时代，艺人和唱片公司也常常依赖电子表格、彼此割裂的工具和手工报告来理解表现、发现趋势。

[Chartmetric](https://chartmetric.com/) 正在改变这一点。这家成立于 2015 年的公司提供一个音乐分析平台，把数百万个数据点——流媒体计数、社交信号、播放列表收录、榜单排名——汇总起来转化成洞察。今天，它已经是大型唱片公司、经纪人、艺人、A&R 团队、现场演出公司和品牌合作方的事实来源，他们用它来发掘人才、追踪势头、实时衡量影响力。

但提供这种可见性并不容易。随着 Chartmetric 扩大规模，在 Spotify、YouTube、Instagram、TikTok 等平台上索引了超过 1100 万位艺人、1.4 亿首曲目和 2600 万个播放列表，数据体量一路飙升。Spotify 的「New Music Friday」这类事件更是抬高了门槛——用户期望每次点击都能拿到新鲜、准确的情报。

在[2025 年 3 月的旧金山 meetup](https://www.youtube.com/watch?v=gd1yWbnaalk) 上，首席工程师 Peter Gomez 分享了 ClickHouse Cloud 如何帮 Chartmetric 跟上节奏——从时序性能开始，一路演进到支撑他们最复杂的关系型负载。

## 快速长大

Chartmetric 的起步和许多创业公司一样：以 Postgres 为核心。它很好地处理了关系型负载，把艺人、曲目、专辑、播放列表以及它们之间错综复杂的关联建模出来。随着产品成熟，他们又叠加了 Snowflake 做分析、Elasticsearch 在不断扩张的艺人索引上做全文搜索。

有几年，这个三人组都撑得住。「一开始我们数据不多，」Peter 解释说。但随着 Chartmetric 成长，基础设施承受的压力也在增长。流媒体计数、粉丝数这类时序负载变得越发沉重，查询延迟也一点点往上爬。

「客户会点一下按钮然后等一分钟甚至更久，而且他们还乐意，因为比他们习惯的一周要快多了，」Peter 说。「但最终我们开始收到抱怨。一旦请求开始撞上 90 秒超时，那简直是噩梦。」

2024 年，团队开始试用 ClickHouse。他们在 EC2 上起了开源版，用来卸载一些最重的时序查询。性能因此改善，也让他们窥见了更快的分析引擎能做到什么。

但自建也有自己的麻烦。「我们习惯了托管服务，监控是别人替我们做的，」Peter 说。「刚开始自建时，我只知道 Prometheus 和 Grafana 很重要，于是就把它们装上了——装在同一个节点上。」那是一堂关于指标、可观测性和如何让 ClickHouse 在高负载下保持稳定的速成课。「挺有意思的，」他笑着说。

当部署超过 8 TB 时，事情撞上了墙。「我得学着做在线存储扩容，还得应付 EBS 给你带来的一堆麻烦，」Peter 说。「那时我们意识到，好吧，我们想要一个托管服务。」

## 迁移到 ClickHouse Cloud

Chartmetric 迁到 [ClickHouse Cloud](https://clickhouse.com/cloud) 用了不到一天。Peter 称这个过程「极其顺滑」，并补充说：「那是一年前的事了，现在应该更好了。」

这次迁移释放出一连串好处。其一是团队被 ClickHouse 的压缩率「震住了」。「我们说的是从四五 TB 降到 60 GB 以下，而且没有任何手工调优，」Peter 说。「这简直疯狂，而且真的省下了成本。」

支持同样超出他们的预期。「有技术支持，但也有用例层面的支持，」他说。「你可以去找他们说：这是我们的数据，这是我们的用例——我们该怎么办？*你*会怎么做？他们会帮你设计方案、推荐合适的引擎，如果你在查询上遇到问题还会帮你做优化。这是一种非常贴身的服务。当你团队里没人懂 ClickHouse 时，这真的很好。」

ClickHouse Cloud 也给了他们扩展用例的信心。受之前一次 ClickHouse meetup 上某场演讲的启发，他们上了 OpenTelemetry，开始把日志和指标直接灌进 ClickHouse。今天，他们存储了超过 20 TB 的可观测性数据（未压缩），并在线查询，没有任何性能顾虑。「能在线查这些数据、从中获取有用信息，感觉太好了，」Peter 说。

最重要的是，ClickHouse Cloud 让他们的日子更轻松了。「最大的优势是免运维的体验，」Peter 说。「你不亲自去做，根本意识不到有多少琐碎的事，尤其是当你要手工做的时候。」

## 让时序起飞

Chartmetric 用 ClickHouse Cloud 取得的第一个重大胜利，是把时序表从 Postgres RDS 里迁出来。这些表跟踪流媒体计数、粉丝增长、播放列表表现等指标，每天更新、被频繁查询。

随着时间推移，这些查询在 Snowflake 和 Postgres 里变得慢得难以忍受。有些超过一分钟，有些干脆超时。为了提速，团队写了一个自定义迁移脚本，把 Snowflake 和 RDS 的 schema 定义转换成 ClickHouse DDL。「天啊，那个脚本让一切变快了，」Peter 说。它把原本复杂繁琐的流程自动化了，尤其在要同步那么多数据库的情况下。

为了让每日同步更高效，他们加了 [projection](https://clickhouse.com/docs/sql-reference/statements/alter/projection)，把每张表里最新的数据暴露出来——不管 API 查询是按什么顺序排的。这降低了幂等、可重试逻辑的开销，也把全表扫描的必要性降到最低。

回报立刻到来。曾经失败的查询现在 6 秒内返回，不需要任何缓存。而把这些表从 Aurora 迁出后，RDS 存储减少了 10 TB。「不仅便宜，而且快，」Peter 说。

## 关系型逻辑，ClickHouse 速度

更具野心的挑战是 Chartmetric 的艺人-播放列表缓存：一张巨大、高度关系型的表，追踪艺人何时出现在播放列表上、停留多久，以及这些播放列表是编辑精选、算法生成还是个性化推荐。

这个数据集跨越多达 20 亿行，历史活动可回溯到 2016 年，每天新增超过一百万行。它支持复杂的查询模式，让用户按艺人、曲目或专辑 ID 过滤，并按播放列表类型切分。它还需要一套复杂的摄入模型，包含插入、更新、删除，以及每小时刷新以支撑接近实时的用例。

「这不是 ClickHouse 通常喜欢的用例类型，」Peter 说。「但 Snowflake 更不喜欢。至于 Postgres 会有多喜欢……二十亿行放 Postgres？你自己算算。对我们来说绝不喜欢。」

最大的障碍是处理删除。团队在 Snowflake 里建了一张表来生成删除标记，然后同步进 ClickHouse。他们没有依赖 [FINAL](https://clickhouse.com/docs/sql-reference/statements/select/from#final-modifier) 查询修饰符或后台去重，而是采用严格的「不允许重复」策略：每条记录用一个自定义的 `row_active` 标志标记为有效或无效。这让 ClickHouse 能用 [VersionedCollapsingMergeTree 引擎](https://clickhouse.com/docs/engines/table-engines/mergetree-family/versionedcollapsingmergetree)安全地折叠过期记录，不需要昂贵的查询。

Peter 称这个方案是「巨大的成功」。以前在 Postgres 里要花五分钟以上的查询，现在在 ClickHouse 里约两秒完成。「花了几周才想明白，但一旦跑通，效果惊人，」他说。「这说明高度关系型的数据*确实*能在 ClickHouse 上跑——你只需要有创意。」

> 💡 **译注**：这里的「有创意」核心在于绕开 `FINAL`。`FINAL` 会在查询时强制合并所有尚未合并的版本，代价随未合并 part 的数量线性上升；而 `VersionedCollapsingMergeTree` 把「这条记录被删了」这件事编码成一条 `sign = -1` 的新行，后台合并时成对的 `+1/-1` 直接相互抵消，读路径上就只剩有效数据。代价是写入方必须严格保证「每条逻辑记录的状态变更都同时写入新旧两行」，一旦写入顺序或版本号出错，折叠就会错乱——所以删除标记必须在 Snowflake 侧统一生成，而不能在多个写入端各自为政。

## 不是银弹（这也没关系）

ClickHouse 已成为 Chartmetric 基础设施中不可或缺的一部分，但它并不替代一切。「它看起来像银弹，」Peter 说。「但不是。没什么是。」

在复杂 join 上尤其如此。从 Snowflake 过来——那里庞大的计算仓库把痛苦都抽象掉了——团队不得不重置预期。在 ClickHouse 里，join 可能很昂贵，有时还会彻底崩掉。「ClickHouse 是非关系型的，」Peter 解释说。「它看起来是关系型的，允许你敲 `JOIN`，但你必须换一种思路。一旦忘了这一点，你就会拿到内存溢出错误——很多很多。」

他的建议是：在数据进入 ClickHouse *之前*就 join 好。在 Snowflake 里做，在 Postgres 里做，或者在管线允许的任何地方做。实在做不到时，每次查询只碰一张大表，再用 projection 把其余部分变得可控。

事实上，projection 成了 ClickHouse 最大的优势之一。Snowflake 每张表只允许一个 clustering key，而 ClickHouse 允许针对不同访问模式调优多个 projection。「感觉就像魔法，」Peter 说。「我们可以为同步优化，也为 API 性能优化。再也不用妥协了。」

当然也有取舍。projection 不支持删除，所以最适合 append-only 负载。但对 Chartmetric 的用例——实时分析、可观测性数据、快速增长的时序——这是一个他们乐意做的交换。

## 让音乐数据在规模上变得有用

要理解 Chartmetric 交付的价值，想想 Taylor Swift 这样的艺人就够了。她的作品横跨数十年、多种流派和不同受众。一首曲目可能出现在全世界数百万个播放列表上，每个播放列表都有不同的策展人、更新周期和排序逻辑。跨平台、跨格式、跨地区长期追踪这类活动，正是 Chartmetric 被打造出来解决的数据挑战。

有了 ClickHouse，起初只是为了加速时序查询的手段，很快变成了远不止于此的东西。它给了 Chartmetric 所需的性能：处理海量数据集、更快地跑复杂查询、在不增加运维复杂度的前提下扩展。从流媒体计数到可观测性管线，再到艺人-播放列表表这样的数十亿行缓存，ClickHouse Cloud 帮团队用更少的代价做更多的事。

「ClickHouse 一直很出色、很讨人喜欢、很美妙——我想不出足够多的词来形容它对时序数据有多友好，尤其是在降低存储成本、提升 API 性能方面，而这正是我们当初期待它做的，」Peter 说。

想看看 ClickHouse 如何加速你的数据操作并随你一起扩展？[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

## 总结

- **先受苦，再迁移**：Chartmetric 的自建阶段并非浪费——把 Prometheus/Grafana 装在同一节点、在 8 TB 处被迫学在线扩容，这些经历让他们清楚托管服务到底省掉了什么。反过来，如果你一开始就能判断自己不会有专职运维，直接上托管更快。
- **压缩率是第一笔现金流**：4–5 TB 压到 60 GB 以下不需要手工调优，直接改变了存储账单的量级，也让「多留点历史数据」从奢侈变成默认。
- **join 的位置决定成败**：能在 Snowflake 或 Postgres 里 join 就不要拖到 ClickHouse；必须在大表上 join 时，一次只碰一张大表，靠 projection 补足其余访问路径。
- **删除是 ClickHouse 的逆风区**：`VersionedCollapsingMergeTree` + 外部生成的删除标记能工作，但写入端必须严守「成对写入」纪律，且 projection 在这种负载下不可用。
- **一句话概括**：ClickHouse 换来的不是「更快的 Postgres」，而是「一个必须按列存和 append 思维重新设计写入路径的分析引擎」——接受这一点，收益才拿得到。
