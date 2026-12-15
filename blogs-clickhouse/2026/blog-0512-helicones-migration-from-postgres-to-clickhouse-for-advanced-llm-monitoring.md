# SF Meetup 实录：Helicone 从 Postgres 迁移到 ClickHouse，实现进阶的 LLM 监控

> 原文标题：SF Meetup Report: Helicone's Migration from Postgres to ClickHouse for Advanced LLM Monitoring
> 原文链接：https://clickhouse.com/blog/helicones-migration-from-postgres-to-clickhouse-for-advanced-llm-monitoring
> 发布日期：2026-04-17
> 原文作者：Elissa Weve

---

## 核心要点

- Helicone 每天处理约 **300 万**次请求，用 ClickHouse 支撑面板的实时更新，用户登录后立即看到错误数、活跃用户数等关键指标。
- 迁移前用 Postgres，聚合查询要跑 **30 秒以上**并频繁超时，面板功能根本没法扩张。
- 迁移后同一类面板查询从 **超过 100 秒**降到 **0.5 秒**；Justin Torre 的原话是「疯了（It was crazy）」。
- 迁移难点不在查询而在数据同步：Postgres 视图与 ClickHouse 表之间最终落在**双写**方案上，新表和新视图用他们自研的开源工具 `pgv2cht`。
- 接入成本是他们增长的关键：开发者只加**两行代码**就能看到实时统计、请求日志与错误详情。
- 选型时除了快，开源属性同样是决定性因素——这与 Helicone 自身的开源定位一致。

## 导读

这是一篇 meetup 实录，记录 Helicone 联合创始人兼 CEO Justin Torre 在 ClickHouse 旧金山「ClickHouse and AI – A Summer Meetup」上的分享。故事线很朴素：一个做 LLM 可观测性的开源产品，最初用 Postgres 存请求数据，面板越做越花，Postgres 先撑不住；换成 ClickHouse 后面板查询快了 200 倍。文章真正的价值不在「快了多少」这个数字，而在于它交代了迁移中最脏的那部分——如何在 Postgres 与 ClickHouse 之间保持数据一致——以及双写 + `pgv2cht` 这个具体答案。

---

原文此处嵌入了一段 YouTube 演讲视频：[Helicone's Migration from Postgres to ClickHouse](https://www.youtube.com/watch?v=qflVFy6Fqm8)。

2023 年 8 月 8 日，ClickHouse 在旧金山举办了「ClickHouse and AI – A Summer Meetup」。我们很荣幸听到了 Helicone 的 CEO 兼联合创始人 Justin Torre 的分享。[Helicone.ai](https://www.helicone.ai/) 是一个面向 AI 可观测性的开源平台，开箱即用地为大语言模型（LLM）应用提供监控、日志与 tracing。

他们把 ClickHouse 作为后端的基石组件，每天处理高达 300 万次请求，成绩相当可观。ClickHouse 让他们的面板能实时更新，用户可以立即看到错误率、活跃用户数这类关键指标。

## Helicone 在 LLM 世界的崛起

Justin 谈到了 LLM 使用量的突然走红与激增，创业公司纷纷把这类模型集成进自己的服务。他回顾了 Helicone 的起点——最初聚焦的产品叫 TableTalk，让用户通过 OpenAI 与数据库交互。他们很快意识到，市场需要对这些 LLM 做更全面的监控，于是有了 Helicone。它的成功来自极简的接入策略：只需加上两行代码，开发者就能在 Helicone 里可视化一切活动，包括实时统计、请求日志，甚至错误详情。

![Helicone2.png](https://clickhouse.com/uploads/Helicone2_0ff1e3cc7f.png)

## Postgres 的扩容困境与迁往 ClickHouse Cloud

Helicone 最初用 Postgres 上线，但很快就遇到一系列挑战，尤其是在试图扩展面板功能时。Justin 解释：「我们当时用 Postgres，而 Postgres 就是没法为这些漂亮面板扩容。要做这些漂亮面板，你得跑一堆聚合调用。聚合要花 30 秒以上，然后各种超时。」AI 应用要求灵活的数据操作，用户需要能动态地过滤、切分和剖析数据。

在别人的推荐下，他们决定试试 ClickHouse，立刻得到令人印象深刻的结果。Justin 说：「我做了个基准，复制了一大堆数据然后跑一个聚合查询，我当时就想……这也太快了！」吸引力不只是速度，还有 ClickHouse 的开源属性——这与 Helicone 的核心价值观一致。

迁移到 ClickHouse 也有它的复杂之处，尤其是 Postgres 视图与 ClickHouse 表之间的同步。他们最终落在双写方案上：同时写入 ClickHouse 和 Postgres。对于较新的表和视图，他们使用自己开发的开源工具 `pgv2cht`。

![Helicone4.png](https://clickhouse.com/uploads/Helicone4_891ec33a4a.png)

迁移到 ClickHouse 之后，Helicone 的面板查询性能得到了剧烈优化。原本要花 100 秒以上的查询，现在只需 0.5 秒就能执行。客户的反馈来得很快，很多人说：「嘿，我们注意到面板变快了！」

![Helicone3.png](https://clickhouse.com/uploads/Helicone3_1de45e355d.png)

> 💡 **译注**：为什么 Postgres 在这里无论如何调优都救不回来，而不是「加个索引就好了」？面板要的是一张表里任意维度组合的聚合，也就是 `GROUP BY` 几乎不重复的列组合；Postgres 的行存储必须把整行读进来才能拿到某一列，而且没有为「一次扫描算出多种聚合」设计执行路径，所以每次换维度就相当于一次全表扫描。ClickHouse 的列存让扫描量只与参与聚合的列有关，再加上向量化执行与 `AggregatingMergeTree` 这类预聚合引擎，才把「聚合」从分钟级压到秒级以内——这不是调优差距，是存储模型差距。

## 结论

Justin Torre 分享了 Helicone 从最初的产品 TableTalk 转型到当前 LLM 可观测性方向的历程。他们的高速增长带来了 [Postgres 的扩容挑战](https://clickhouse.com/resources/engineering/managed-postgres-for-ai-and-real-time-apps)。而切换到 ClickHouse 彻底改变了性能，大幅压缩了面板查询耗时。正如 Justin 所说：「太疯狂了。我们从超过 100 秒的查询时间降到只要 0.5 秒。我们试过好多种索引和测试。简直是疯了。」

这次迁移不仅展示了 ClickHouse 的效率，也与 Helicone 对开源的承诺一致。Justin 感谢 ClickHouse 团队的支持，特别是通过 ClickHouse Cloud 里的聊天窗口，帮助他们高效地解决了问题。

## 更多信息

- 本次演讲在 2023 年 8 月 8 日旧金山的 [ClickHouse Community Meetup](https://www.meetup.com/clickhouse-silicon-valley-meetup-group/events/294472987/) 上进行
- 演示材料可在 [GitHub 上获取](https://github.com/ClickHouse/clickhouse-presentations/tree/master/meetup81)

## 总结

- **数字对比**：面板查询从 100 秒以上降到 0.5 秒；迁移前 Postgres 上的聚合已经要 30 秒以上并频繁超时。日均请求量 300 万。
- **真正的迁移成本在数据同步，不在查询改写**：Postgres 视图与 ClickHouse 表的一致性靠双写解决，较新的表/视图则交给自研开源工具 `pgv2cht`。
- **接入门槛决定增长**：两行代码接入是他们能在创业公司群体里快速铺开的关键，这一点对做可观测性产品的人比性能数字更值得借鉴。
- **开源是选型标准之一**：作者把 ClickHouse 的开源属性与 Helicone 的定位并列，说明在同类产品性能接近时，开源会成为决策的最后一票。
- **这是 meetup 实录而非技术深潜**：文中没有 schema、没有迁移脚本细节，只给了结论与一个工具名。真要复刻这套迁移，得去看 GitHub 上的演示材料。
