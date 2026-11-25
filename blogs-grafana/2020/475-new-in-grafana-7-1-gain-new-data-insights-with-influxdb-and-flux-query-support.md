# Grafana 7.1 新特性：用 InfluxDB 与 Flux 查询支持获得新的数据洞察

> 原文标题：New in Grafana 7.1: Gain new data insights with InfluxDB and Flux query support
> 原文链接：https://grafana.com/blog/new-in-grafana-7-1-gain-new-data-insights-with-influxdb-and-flux-query-support/
> 发布日期：2020-08-12
> 原文作者：Emily Kurze

---

## 核心要点

- Grafana 7.1 起原生支持 InfluxDB 的 Flux 查询语言，用户不用再安装或维护任何额外插件。
- InfluxQL 并未被取代：两种查询可以并排跑在同一个数据源上，允许按需逐条迁移，而不是一刀切。
- Flux 把「join 多个 bucket」「跨 measurement 做数学运算」「在查询里合并多种数据源」放进同一条查询，例如用错误数除以请求数直接算出错误率百分比。
- Flux 还能把时序数据与 MySQL、Postgres、SQL Server、Snowflake、AWS Athena、Google BigTable 乃至 CSV 文件里的元数据在查询内合并，例如给只有客户编号的序列补上客户名。
- IBM 已在用 InfluxDB + Grafana 的可视化组合监控其 benchmark 中心与客户的大型生产服务器，单机可达 192 个 CPU 核心、64 TB 内存、数十 PB 的 SAN 存储。

## 导读

这篇文章回答的是一个很具体的问题：Grafana 7.1 里那个「InfluxDB + Flux」到底带来了什么，值得为此改写查询吗？结论是 Flux 把过去要在面板外做的活搬进了查询里——join、跨 measurement 运算、跨数据源补元数据，而且不用装插件、不强制迁移 InfluxQL。读完你会知道 Flux 相对 InfluxQL 多出哪几类能力、迁移路径可以多平滑，以及 IBM 那类超大规模硬件基准场景为什么会需要它。

---

*Emily Kurze 负责 InfluxData 的合作伙伴营销。她自 2014 年起就在开源社区工作，包括 Hyperledger 和 Cloud Native Computing Foundation。*

6 月底的 InfluxDays 线上大会上，Grafana Labs 创新副总裁 Ryan McKinley 在[他的演讲](https://www.youtube.com/watch?v=ohtUVe_B7o8)里演示了 InfluxDB Flux 查询的新原生支持，现场反应相当热烈。无论目标是构建 IoT 应用，还是监控 DevOps 基础设施或其他应用与系统，「只做可视化」都已经不够了。InfluxData 与 Grafana 的这次新集成[已在 Grafana 7.1 中提供](https://grafana.com/blog/2020/07/17/grafana-v7.1-released-new-features-for-influxdb-and-elasticsearch-data-sources-table-panel-transformations-and-more/?pg=new-in-grafana-7-1-gain-new-data-insights-with-influxdb-and-flux-query-support&plcmt=in-text)，它能让你更容易地组合多个数据源来丰富时序数据集，从而获得有力的洞察。

## 可观测性很重要

可见性（visibility）是能看进一个数据源，而可观测性（observability）是能横跨多个数据源与系统去看。跨技术栈、跨数据源的可观测性，让你更容易发现模式，并为来自其他来源（比如关系型数据库或日志数据库）的时序数据补充上下文。这份上下文是正确解读数据模式、进而获得洞察的关键，而这些洞察可以用来改进流程、提升效率、识别异常，并帮助定位服务中断的根因。

[Flux](https://www.influxdata.com/products/flux/?utm_campaign=grafana&utm_medium=website&utm_source=grafana) 是 InfluxData 创造的查询语言，可以用它写出更复杂的查询，在一个地方聚焦于最重要的那部分数据。Grafana 里每个面板都由一条查询驱动。通过组合数据源，就可以把多个指标实时叠加在一起，让不同来源之间的关联变得更容易。举个很简单的例子：网站流量的时序数据可以与订单量的增长做关联。

> 💡 **译注**：这里区分 visibility 与 observability 的说法，落点在「数据源边界」。InfluxQL 时代的查询基本被锁在一个 database/measurement 里，跨源的关联只能靠 Grafana 侧的 transform 拼表，或者干脆做两张图让人用眼睛对时间轴。Flux 把关联下沉到查询引擎，好处是聚合与下采样能在存储侧完成（只把结果传回浏览器），代价是查询语法从类 SQL 变成了管道式的函数链，学习曲线与「谁负责优化查询」的归属都变了。

随着世界越来越数字化、越来越被埋点覆盖，当数据彼此分离、各自成孤岛时，模式很容易被漏掉。把来自多个数据源的高级指标拉进同一批看板，可以消除数据孤岛带来的低效。

## Flux 在 Grafana 中的威力

InfluxData 更新了 Grafana 的 InfluxDB 数据源，让用户可以用 Flux 查询语言查询 InfluxDB。这项能力在 Grafana 7.1 中已经是原生的：用户无需安装或管理任何额外插件。Flux 学习曲线平缓，能让用户用上 join、跨 measurement 数学运算、多数据源等强大特性，并写出比以往更精细的查询。

对熟悉 InfluxQL（InfluxDB 最初的查询语言）的人来说，原有查询依然支持，并且可以与新的 Flux 查询并排运行。这样就可以随时间推移把 InfluxQL 查询逐步迁移到 Flux，让迁移过程更平缓。在 Grafana 7.1 里，内置的 Flux 查询构建器让你能轻松构造更强的查询，用 Flux 去填充面板图表、做到 InfluxQL 做不到的事。

### Flux 的特性

**Joins** 让用户能画出跨多个数据 bucket 的图表。举个例子：一张 Grafana 图表同时展示传输字节数与每秒请求数；Flux 允许把这两个 measurement 查出来并 join 成一张表。

**跨 measurement 数学运算（Math across measurements）** 比简单的 join 更进一步，允许对 join 后表中的列做数学函数运算。例如，你可以用错误数除以请求数，得到错误率百分比。

Grafana 让来自多个数据源的数据可视化变得容易。现在有了 Flux 查询支持，就可以在单条查询里把不同类型的数据合并起来，把数据丰富化提升到新的层次。Flux 查询能让时序数据用关系型数据库（如 MySQL、Postgres、Microsoft SQL Server、Snowflake、AWS Athena、Google BigTable）里的元数据来充实——甚至可以用 CSV 文件。举例来说，如果时序数据里只有客户编号字段而没有客户名，Flux 可以从另一种数据库里把客户名拉进来，从而在 Grafana 看板中展示。

Flux 的功能远超本文覆盖的范围。另外几个常见特性包括：按 tag 排序的查询支持、按列分组、按日历月开窗，以及类似 datepart 的查询。它还支持 pivot、histogram 和 covariance 查询。完整的 [Flux 特性见详细文档](https://docs.influxdata.com/flux/v0.65/introduction/flux-vs-influxql/#possible-with-flux?utm_campaign=grafana&utm_medium=website&utm_source=grafana)。

下图示意 Flux 把「多个 measurement + 外部元数据」在查询内合成一张表的过程：

{{< figure src="/images/posts/grafana/475-new-in-grafana-7-1-gain-new-data-insights-with-influxdb-and-flux-query-support/01-flux-query.svg" caption="Flux 查询在 InfluxDB 侧完成 join、跨 measurement 运算与外部元数据合并，只把结果表返回给 Grafana 面板；这正是它相对 InfluxQL 多出来的能力边界。" >}}

## 改善生产工作负载

像 IBM 这样的企业已经在用 Grafana + InfluxDB 的联合方案来可视化其时序数据。在销售流程中，IBM 会为客户做新硬件与软件的基准测试，以便客户监控自己的系统。向 IBM 寻求混合多云基础设施方案的客户常常跑 POWER9 服务器，这类机器可以有 192 个 CPU 核心、64 TB 内存、数十 PB 的 SAN 存储，通常混跑 AIX（UNIX）与 Enterprise Linux（RHEL 或 SLES）工作负载。这些工作负载会产生大量指标。IBM 及其客户用 InfluxDB 与 Grafana 来采集、存储并可视化性能数据，再用这些数据在不断变化的工作负载环境中监控并调优到峰值性能。

8 月 13 日太平洋时间上午 8:00，欢迎参加 [Discovering How IBM Uses InfluxDB and Grafana to Help Clients Monitor Large Production Servers and IBM Benchmark Centers](https://www.influxdata.com/resources/discover-how-ibm-uses-influxdb-and-grafana/?utm_campaign=grafana&utm_medium=website&utm_source=grafana)。这场直播将邀请 IBM 的 [Nigel Griffiths](https://grafana.com/orgs/nagger/dashboards?pg=new-in-grafana-7-1-gain-new-data-insights-with-influxdb-and-flux-query-support&plcmt=in-text)、Grafana Labs 的 [Ronald McCollam](https://grafana.com/blog/2019/10/18/meet-the-grafana-labs-team-ronald-mccollam/?pg=new-in-grafana-7-1-gain-new-data-insights-with-influxdb-and-flux-query-support&plcmt=in-text) 以及 InfluxData 的 Russ Savage，分享如何把 InfluxDB 与 Grafana 搭配起来改善大规模生产工作负载。他们还会介绍 InfluxData 与 Grafana Labs 的最新产品更新。[点此占位参加](https://www.influxdata.com/resources/discover-how-ibm-uses-influxdb-and-grafana/?utm_campaign=grafana&utm_medium=website&utm_source=grafana)。

## 开始使用 InfluxDB、Flux 与 Grafana

想开始在 Grafana 中使用 Flux，[今天就下载 Grafana 7.1 或在云端试用](https://grafana.com/get/?pg=blog&plcmt=body-txt&cta=influxdb-support)，阅读 [InfluxDB 与 Grafana 文档](https://v2.docs.influxdata.com/v2.0/visualize-data/other-tools/grafana/?utm_campaign=grafana&utm_medium=website&utm_source=grafana)，并了解 [InfluxDB 如何与 Grafana 集成](https://www.influxdata.com/partners/grafana/?utm_campaign=grafana&utm_medium=website&utm_source=grafana)。

---

## 总结

- **7.1 的实质变化是「Flux 变成原生」**：不需要装插件、不需要额外组件，Grafana 内置的 InfluxDB 数据源直接支持 Flux 与 Flux 查询构建器。
- **迁移可以只做一半**：InfluxQL 与 Flux 在同一数据源上并存，适合先在新面板用 Flux、老面板保持不动，而不是一次性重写全部查询。
- **Flux 的差异化在「查询内的组合能力」**：join bucket、跨 measurement 运算、跨数据源补元数据，这三件事在 InfluxQL 下基本要在面板层或应用层绕。
- **代价是语法与心智模型切换**：管道式函数链比类 SQL 更灵活也更啰嗦，复杂查询的可维护性依赖团队约定；这篇是厂商客座稿，性能对比与边界条件并未给出，落地前要自己压测。
- 一句话：Grafana 7.1 让「InfluxDB 的两种查询语言」可以长期共存，把迁移从一次手术变成一次渐进式改造。
