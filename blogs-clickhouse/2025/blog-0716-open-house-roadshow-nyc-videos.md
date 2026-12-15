# ClickHouse Open House Roadshow 纽约站视频上线

> 原文标题：ClickHouse Open House Roadshow NYC videos are here
> 原文链接：https://clickhouse.com/blog/open-house-roadshow-nyc-videos
> 发布日期：2025-10-21
> 原文作者：Tanya Bragin

---

## 核心要点

- 继 5 月旧金山 Open House 大会之后，Roadshow 巡回首站 10 月 7 日在纽约举办，Capital One、Ramp、Modal 三家客户与 ClickHouse 产品及领导团队同台，全部录像现已公开。
- 演讲按四个核心用例组织：实时分析、可观测性、数据仓库、AI/ML 基础设施。
- Capital One 用 ClickHouse 支撑 Slingshot 数据管理与成本优化平台，仪表盘加载从 **5–6 秒**降到**半秒以内**，响应时间改善 **80%**、基础设施成本下降 **50%**。
- Ramp 四名工程师在**四周**内把基于 ClickHouse 的新系统推进 QA，把原本缓慢的分析查询跑到**快几百倍**。
- Modal 把日志基础设施切换到 ClickHouse 后，可处理**五千亿**条日志并提供即时搜索结果。
- Roadshow 仍将继续：下一批是悉尼与班加罗尔，最后一站阿姆斯特丹定在 **10 月 28 日**。

## 导读

这是纽约站活动的录像汇总，价值在于三段带数字的客户案例，而不是产品发布。文章先解释为什么把演讲按四个用例切分，再逐场给出客户故事的结论与录像链接。想快速判断"ClickHouse 在我这类负载上能带来什么量级变化"的读者，可以直接看 Capital One 的延迟与成本数字、Ramp 的上线周期、以及 Modal 的数据规模。

---

在 5 月旧金山那场 [ClickHouse Open House](https://clickhouse.com/openhouse) 大会成功之后，我们就知道得把这台戏搬到路上。

10 月 7 日，ClickHouse 社区在纽约聚起来，听 ClickHouse 客户 Capital One、Ramp 与 Modal，以及 ClickHouse 产品与领导团队分享。

对于没能到场的人，以及想重温各场次的参会者，我们现在已经把活动录像放出来了！

![ClickHouse Open House 2025](https://cms.clickhouse-dev.com:1337/uploads/open_house_new_york_2025_36052dc03c.png)

我们围绕四个核心用例组织演讲，展示 ClickHouse 在哪些地方最出彩。

第一是**实时分析**，或者叫「沉浸式数据驱动应用」——它需要同时拿到近期与历史数据，并支持即时的交互式过滤。用一位客户的话说，他们构建的应用里，用户期待立刻得到响应，而不是等 5–10 秒。

第二个用例是**可观测性**。随着可观测性数据不断变得更海量、更结构化，SRE 与 DevOps 团队越来越多地采用 ClickHouse。像 eBay 这样的公司很早就从 Elastic 迁到了 ClickHouse，我们也在看着这一趋势加速——团队希望对数据有更多控制权，以便构建 AI 加持的监控能力。

第三是**数据仓库**，包括把 ClickHouse 当作数据湖之上的交互式查询层。关键词是「交互式」：传统查询引擎为批处理优化，但当你把 AI 应用到数据仓库或数据湖上时，你需要那种人类级的响应速度——问一个问题、快速得到答案、然后迭代。

最后是 **AI 与 ML 基础设施**本身：ClickHouse 被用于数据准备与转换、作为模型训练与推理的离线与在线特征库、用于向量检索，当然也用于 AI 系统的可观测性。它已经成为数据科学团队的基础设施。

## Capital One：实时分析

银行与信用卡公司 Capital One 用 ClickHouse 支撑其 Slingshot 数据管理与成本优化平台。

Salim Sayed 与 Syd Mehmood 选择 ClickHouse 是看中它的速度、可扩展性与成本效率。他们把仪表盘加载时间从 5–6 秒降到半秒以内，实现了**响应时间 80% 的改善，同时把基础设施成本削减 50%**。

<iframe width="768" height="432" src="https://www.youtube.com/embed/8Avld0BlDlg?si=dkcRkjQX-kd5w8hL" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

➡️ [Capital One Slingshot 如何把基础设施成本削减 50%](https://clickhouse.com/videos/open-house-nyc-capital-one)

## Ramp：可观测性

财务运营平台 Ramp 在 Postgres 上扩展分析查询时遇到了困难。四名工程师被派去解决这个问题，**四周**之内，他们基于 ClickHouse 的新系统就进了 QA。

Ramp 平台团队负责人 Ryan Delgado 讲述了这段故事，并解释了为什么把这些慢查询变成**快几百倍**的报表影响如此之大——大到他的整个 OLAP 团队都获得了晋升。

<iframe width="768" height="432" src="https://www.youtube.com/embed/mPZ7Bck_cMI?si=PfSIbO4sGNT4_nHU" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

➡️ [Ramp 上的 ClickHouse：Just OLAP it](https://clickhouse.com/videos/open-house-nyc-ramp)

## Modal Labs：数据仓库

Modal 是一个在云上运行大规模 GPU 负载的基础设施平台。他们把 ClickHouse 用作实时可观测性平台的骨架。

在这场演讲中，Ro Arepally 解释了团队如何通过切换到 ClickHouse 解决扩展瓶颈，把日志基础设施变成一个**能处理五千亿条日志、并给出即时搜索结果**的系统。

<iframe width="768" height="432" src="https://www.youtube.com/embed/1LXK-mgdKCg?si=C3XlDag4pt5T5zF8" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

➡️ [Modal 如何在 5000 亿+ 日志上做到即时搜索](https://clickhouse.com/videos/open-house-nyc-modal)

> 💡 **译注**：三场演讲虽然被分到三个不同「用例」标签下，实际共性比标签更强——它们都是从「原本够用但已经撑不住」的系统迁过来（Capital One 的仪表盘延迟、Ramp 的 Postgres 分析查询、Modal 的日志检索），而且都是**先有一个明确的 SLO 或成本指标要改善**，再选引擎。这比「按用例选数据库」更接近真实决策路径：驱动迁移的通常不是架构美学，而是某个具体的数字（半秒、四周、五千亿）已经守不住了。

## 接下来

这些故事每一个都值得更深的展开。接下来几周，我们会在[博客](https://clickhouse.com/blog?category=user-stories)上逐篇拆解它们的技术架构与经验教训。

[Open House Roadshow](https://clickhouse.com/openhouse) 还在继续！我们会把这些对话带到更多城市，与那些正在把实时分析的边界往外推的数据团队交流。

看看[纽约站的完整视频播放列表](https://clickhouse.com/videos?category=open-house)，留意悉尼与班加罗尔的视频，并在 **10 月 28 日**阿姆斯特丹最后一站加入我们。

➡️ [阿姆斯特丹见](https://clickhouse.com/openhouse/amsterdam)

---

## 总结

- **三个案例的量级可以作为选型参照**：延迟从秒级到亚秒（Capital One）、迁移到上线四周（Ramp）、单系统五千亿条日志（Modal），覆盖了实时分析、BI 报表与日志检索三类主流负载。
- **迁移的触发点是具体指标，不是架构偏好**：延迟守不住、成本要砍半、Postgres 分析查询撑不住——这类硬约束才是驱动换引擎的原因，切忌倒过来先选技术再找理由。
- **「四周上线」的前提是问题被切得足够小**：Ramp 只派了四名工程师，说明迁移范围被限定在特定的慢查询报表上，而不是把整个平台重写；这是可控迁移的典型做法。
- **注意用例分类与实际负载的偏差**：Modal 被归到「数据仓库」，实际讲的是日志/可观测性；读这类按用例组织的活动回顾时，以客户自述的负载为准。
- 一句话概括：这是三段带数字的迁移故事加视频索引，价值在数字而不在活动本身。
