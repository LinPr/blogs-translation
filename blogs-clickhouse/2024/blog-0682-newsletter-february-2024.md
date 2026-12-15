# ClickHouse 2024 年 2 月通讯

> 原文标题：February 2024 Newsletter
> 原文链接：https://clickhouse.com/blog/newsletter-february-2024
> 发布日期：2024-02-28
> 原文作者：ClickHouse

---

## 核心要点

- **Grafana 插件 4.0** 发布，对 logs 与 traces 提供一等公民支持，让存在 ClickHouse 里的日志数据更容易被读懂。
- **24.1 版本**引入实验性的 **Variant** 类型，是 ClickHouse 走向半结构化列支持的第一步；同一版本还增加了字符串相似度函数，并改进了 `ReplacingMergeTree` 配合 `FINAL` 使用时的性能。
- **ClickHouse Cloud** 2 月更新电话会议覆盖统一控制台、新的认证方式与后续路线图。
- Confluent 的 Staff Technologist **Jack Vanlightly** 发布 ClickHouse 架构深度解析：从数据写入、part 的生成与合并，到数据组织、索引、表引擎、压缩与分区。
- 本月精选社区成员 **Benjamin Wooton**（Ensemble 创始人兼 CTO）把 Google 的 **OR-Tools** 与 ClickHouse 查询结合，解决顾问排班与旅行商类规划问题。
- 本月活动包括 **v24.2 社区电话会议**（2 月 29 日）、免费 ClickHouse 培训（3 月多场）与旧金山、西雅图、纽约、墨尔本、巴黎、班加罗尔等地 meetup。

## 导读

这是 ClickHouse 2024 年 2 月的月度通讯，把过去一个月实时数据仓库周边发生的事收在一处。本月的主线有两条：24.1 版本用实验性的 Variant 类型迈出半结构化列的第一步，以及 Grafana 插件 4.0 把日志与链路数据接进了 SQL 可观测性。其余内容是社区侧的：一位把 OR-Tools 与 ClickHouse 拼在一起解决运筹问题的社区成员、一篇来自 Confluent 的架构长文、ClickHouse Cloud 的更新，以及一长串线下活动。读完你能快速判断这几件事里哪些值得回原站深读。

---

欢迎阅读 2 月的 ClickHouse 通讯，这里汇总过去一个月实时数据仓库领域发生的事。

本月内容包括：一次对 ClickHouse 内部机制的深度剖析、Grafana 4.0 插件，以及带来实验性 Variant 类型的 24.1 版本。

## 本期内容 {#inside-this-issue}

- [本月精选社区成员](https://clickhouse.com/blog/newsletter-february-2024#featured-community-member)
- [ClickHouse Grafana 插件 4.0 —— 让 SQL 可观测性更进一步](https://clickhouse.com/blog/newsletter-february-2024#clickhouse-grafana-plugin-40)
- [ClickHouse Cloud Live：2024 年 2 月](https://clickhouse.com/blog/newsletter-february-2024#clickhouse-cloud-live-february-2024)
- [24.1 版本](https://clickhouse.com/blog/newsletter-february-2024#241-release)
- [理解 ClickHouse 的架构](https://clickhouse.com/blog/newsletter-february-2024#understanding-the-clickhouse-architecture)
- [本月最佳帖子](https://clickhouse.com/blog/newsletter-february-2024#post-of-the-month)
- [近期活动](https://clickhouse.com/blog/newsletter-february-2024#upcoming-events)

## 本月精选社区成员 {#featured-community-member}

本月的精选社区成员是 [Benjamin Wooton](https://www.linkedin.com/in/benjaminwootton)，他是 Ensemble 的创始人兼 CTO。Ensemble 是一家帮助企业[在 ClickHouse 之上](https://ensembleanalytics.io/why-clickhouse-cloud)部署实时数据、分析与 AI 平台的公司。

![ben.png](https://clickhouse.com/uploads/ben_12da3f4537.png)

Benjamin 是 ClickHouse 的热情倡导者，你经常能在 LinkedIn 和 Twitter 上看到他参与实时数据仓库及同类话题的讨论。

过去几周他还写了几篇博客，覆盖了多种用例。在最近的一篇里，他把 Google 的 OR-Tools 库和若干 ClickHouse 查询结合起来，给出了按技能把顾问分配到项目的最优方式。他还用类似的工具箱，为[一类旅行商问题](https://ensembleanalytics.io/blog/clickhouse-vehicle-route-planning)给出了解决方案。

如果这还不够，Benjamin 本周还在 [ClickHouse 伦敦 meetup](https://www.meetup.com/clickhouse-london-user-group/events/298891993/) 上做了题为 "Building Real-Time Analytics Systems with ClickHouse" 的演讲。

[在 LinkedIn 上关注 Benjamin](https://www.linkedin.com/in/benjaminwootton/)

## ClickHouse Grafana 插件 4.0 —— 让 SQL 可观测性更进一步 {#clickhouse-grafana-plugin-40}

![grafana2x.png](https://clickhouse.com/uploads/grafana2x_03066c6102.png)

我们发布了 Grafana 4.0 插件。它对 logs 与 traces 提供一等公民支持，现在理解存放在 ClickHouse 里的日志数据比以往任何时候都容易。

[阅读发布帖](https://clickhouse.com/blog/clickhouse-grafana-plugin-4-0)

## ClickHouse Cloud Live：2024 年 2 月 {#clickhouse-cloud-live-february-2024}

![Cloudupdate.png](https://clickhouse.com/uploads/Cloudupdate_357d49888f.png)

ClickHouse Cloud 更新电话会议把一群人聚在一起，聊近期的发布和接下来的路线图。内容包括统一控制台、新的认证方式，以及更多话题。

[观看视频](https://clickhouse.com/videos/clickhouse-cloud-update-call-feb2024)

## 24.1 版本 {#241-release}

24.1 版本引入了 Variant 类型，这是 ClickHouse 支持半结构化列道路上的第一步。我们还增加了更多字符串相似度函数，并改进了在 `ReplacingMergeTree` 下使用 `FINAL` 关键字时的性能。

[阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-24-01)

> 💡 **译注**：在 Variant 出现之前，一份字段随行变化的数据（比如埋点事件、第三方 API 返回的 JSON）只能塞进一个 `String` 列，查询时再用 JSON 函数逐行解析。问题在于列式存储的全部优势都建立在「同一列的类型固定、编码统一」之上：类型混装成字符串，就没法用紧凑的数值编码，也没法只扫需要的那一列。Variant 的意义是把「一行一个类型」这件事下沉到存储层——同一列里不同行可以分别是不同的类型，读的时候按类型只取需要的那部分。之所以先以实验性形态发布，是因为它还牵涉到类型推断、与 `ORDER BY` 键的配合、以及上千个函数对它的支持，生态补齐需要时间。

## 理解 ClickHouse 的架构 {#understanding-the-clickhouse-architecture}

![Understanding the ClickHouse architecture](https://discover.clickhouse.com/rs/238-FPC-317/images/CH%20architecture.png)

Confluent 的 Staff Technologist Jack Vanlightly 对 ClickHouse 的架构做了一次深度剖析，从数据如何写入讲起。他解释了 part 的写入方式、part 如何被合并，以及数据组织与索引。他还覆盖了各种表引擎、压缩技术、数据分区等内容。

[阅读这篇博客](https://jack-vanlightly.com/analyses/2024/1/23/serverless-clickhouse-cloud-asds-chapter-5-part-1)

## 本月最佳帖子 {#post-of-the-month}

![Tweet.png](https://clickhouse.com/uploads/Tweet_14d584c769.png)

[查看这条推文串](https://twitter.com/baptistejamin/status/1755599333452550224)

## 近期活动 {#upcoming-events}

- [v24.2 社区电话会议](https://clickhouse.com/company/events/v24-2-community-release-call) —— 2 月 29 日
- [免费 ClickHouse 培训](https://clickhouse.com/company/events/clickhouse-fundamentals) —— 3 月多个日期
- [旧金山 meetup](https://www.meetup.com/clickhouse-silicon-valley-meetup-group/events/299058486/) —— 3 月 4 日
- [西雅图 meetup](https://www.meetup.com/clickhouse-seattle-user-group/events/298650371/) —— 3 月 11 日
- [纽约 meetup](https://www.meetup.com/clickhouse-new-york-user-group/events/298640542/) —— 3 月 19 日
- [墨尔本 meetup](https://www.meetup.com/clickhouse-australia-user-group/events/299479750/) —— 3 月 20 日
- [巴黎 meetup](https://www.meetup.com/clickhouse-france-user-group/events/298997115/) —— 3 月 21 日
- [班加罗尔 meetup](https://www.meetup.com/clickhouse-bangalore-user-group/events/299479850/) —— 3 月 23 日

## 总结

- **24.1 的方向比单项功能更重要**：Variant 是半结构化列支持的第一个落脚点，说明 ClickHouse 想把「JSON 塞字符串再解析」这条兜底路径换成存储层原生支持。实验性意味着接口与行为都可能变，生产上别急着依赖。
- **Grafana 插件 4.0 的看点是对 logs / traces 的一等公民支持**：它把「用 SQL 查日志」从写原始查询变成插件层的结构化体验，这决定了可观测性用户是否愿意把 Grafana + ClickHouse 当作 Loki / Tempo 之外的选项。
- **架构类长文值得回原文读**：Jack Vanlightly 那篇讲的是 part 的写入、合并与索引，这是理解 ClickHouse 为什么快、以及为什么会有「写入放大」与「part 过多」这类问题的地基。
- **社区成员这条线索挺有意思**：Benjamin Wooton 用 OR-Tools 配 ClickHouse 解运筹问题，是把 OLAP 数据库当作「取数层」而非「报表层」的典型用法。
- **本月没有产品级新能力落地到 Cloud**：Cloud 侧讲的是控制台统一与认证方式，属于运维体验的打磨，不影响查询能力。

