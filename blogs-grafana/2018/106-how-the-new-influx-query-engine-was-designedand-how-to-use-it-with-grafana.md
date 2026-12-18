# 新的 Influx 查询引擎是怎么设计的——以及如何在 Grafana 里用它

> 原文标题：How the New Influx Query Engine Was Designed—And How to Use It With Grafana
> 原文链接：https://grafana.com/blog/how-the-new-influx-query-engine-was-designedand-how-to-use-it-with-grafana/
> 发布日期：2018-07-27

---

## 核心要点

- Flux（原名 IFQL，Influx Functional Query Language）用**一门函数式语言**取代了 InfluxQL 与 Kapacitor 的 TICKscript 两套语言，目标是把「查询」与「后台处理」统一成同一套 API。
- 原设计卡了两年的功能，换成 Flux 后几个月就落地了——Dix 的判断是：问题不在功能，而在旧查询语言「极难改进和修改」。
- 核心架构决策是**存储与计算解耦**：查询处理器变成无状态系统，因此可以容器化、可以多租户隔离、升级查询语言时不必担心数据安全。
- Grafana 侧从 **v5.1+** 起扩展了数据源插件模型，新插件提供语法高亮、tag 补全、原始表格预览与内联函数文档。
- 语言设计的有意取舍：只用命名参数（无位置参数）、匿名函数 + 管道前向操作符、`_` 前缀保留给系统属性（`_measurement`、`_field`）、函数天然隔离（只有输入输出）。

## 导读

这篇文章回答的是「InfluxData 为什么要推翻自己已经成功的查询语言」。它的价值不在 Flux 的语法细节，而在 CTO Paul Dix 对一次语言级重构的完整复盘：2014 年用户投票选了 tag 而非层级命名、SQL 与函数式之间选了 SQL 是为了不疏远已有人群，结果两年后被自己的语言卡住。文章给出的解法是「一门语言统一一切」——用 Flux 同时承担用户查询与 Kapacitor 的后台处理，并把执行层做成无状态服务。读完你能理解 2018 年 InfluxDB 2.0 的设计动机、Flux 的七条设计原则，以及为什么 Grafana 需要为此改动数据源插件模型。

---

左起：Paul Dix（InfluxData）、David Kaltschmidt（Grafana Labs）

*Flux，InfluxDB 期待已久的新函数式查询处理引擎，终于落地了。如果你好奇它设计上的来龙去脉，可以看 InfluxData 联合创始人兼 CTO Paul Dix 在 GrafanaCon EU 的这场演讲。此外我们也想分享 Grafana Labs UX 总监 David Kaltschmidt 最近关于 Grafana 中新 Flux 支持的演讲！*

#### 视频：GrafanaCon 上完整的 Flux 演讲

#### 下载[演讲幻灯片](https://grafana.com/files/grafanacon_eu_2018/Paul_Dix_GrafanaCon_EU_2018.pdf?pg=how-the-new-influx-query-engine-was-designedand-how-to-use-it-with-grafana&plcmt=in-text)。

#### Flux + Grafana = ❤

鉴于大家对 Flux 的热情，我们刚刚发布了一个为 Grafana 增加 Flux 支持的插件。「Flux 是很有威力的东西，而且你今天就能在 Grafana 里用上它，」Grafana Labs UX 总监 David Kaltschmidt 说，他最近对这个插件做了现场演示。你只需从 [grafana.com](https://grafana.com/?pg=how-the-new-influx-query-engine-was-designedand-how-to-use-it-with-grafana&plcmt=in-text) [下载这个新插件](https://grafana.com/plugins/grafana-influxdb-flux-datasource?utm_source=blog&utm_campaign=grafanacon-recap&pg=how-the-new-influx-query-engine-was-designedand-how-to-use-it-with-grafana&plcmt=in-text)即可安装。唯一的硬性要求是，「你需要一个非常新的 Grafana 版本（v5.1+），因为我们扩展了数据源插件模型，」他说。「插件有语法高亮、tag 补全、原始表格预览和内联函数文档，我觉得这真的很有帮助，尤其是当你刚开始学一门新语言的时候。」

#### 视频：Grafana 中的 Flux 支持

立即下载 Flux Grafana 插件

#### WTF(lux)

Dix 解释了他对「如何最好地处理时间序列数据」这一问题的思考演变。Flux 的第一个版本（当时叫 IFQL——Influx Functional Query Language）基于他为 errplane（一个 SaaS 服务器监控产品，包含 Rest API）用过的同一套技术。「我从 Rest API 上学到的是，人们理解的、用来处理自己数据的查询语言是 SQL，」Dix 说。「当我[在 2013 年 11 月]启动 InfluxDB 时，我们引入的创新基本上就是一门看起来有点像 SQL 的语言。」

#### 要 SQL，还是不要 SQL

一年后，Dix 开始在不同用户组做演讲，并在现场做了投票：「把你的指标组织成层级结构（像 Graphite 那样）更合理，还是把指标组织成 tag 更合理？」tag 胜出，这成了下一个版本中引入的新 API。但在第二个问题上——处理这类数据，SQL 更好还是函数式语言更好——现场的票数正好对半。「虽然我认为函数式才是正确做法，但我不想做这个改变，因为 Influx 正在变得越来越流行，很多人告诉我，他们喜欢这个项目的原因就是我们用的 SQL 查询语言。所以基本上，我当时太害怕了，不敢切。」

快进到今天，「人们提了一大堆功能需求，」Dix 说。「我们想交付这些功能，但我们被自己造出来的这套奇怪的 SQL 查询语言困住了。」而在新的 Flux 里，这些功能全都有了。「我们能在几个月里实现这些功能，而这些功能我们两年都没能推进到，」Dix 说。「问题在于，我们当时那门查询语言真的、真的很难改进和改动。」

对 TICKscript——InfluxDB 监控组件 Kapacitor 的语言——也可以这么说。它被设计得更偏函数式，但「它极难调试，而且学习曲线特别陡，因为这看起来不像任何人熟悉的东西，」Dix 说。「我们实际上为自己的平台造出了第二门处理时间序列数据的语言。」

2017 年年初，Dix 决定重新思考：「如果我必须从头做一切，如果我今天才启动 Influx，我会怎么做？」

#### 一门语言统一一切

答案其实相当简单：「Kapacitor 只是后台处理，但事实上，它就是查询引擎，」他说。「如果你在做批处理任务，那看起来和用户提交给数据库的查询一模一样。InfluxDB 是批处理交互式的，是用户查询数据库。所以当我思考 2.0 以及我想用它达成什么时，我想把 API 和语言统一起来，这样你只需要学一样东西：一门语言统一一切。」

Dix 的方案还应该能提升功能交付速度，这一点得益于**存储与计算解耦**。「我们可以频繁地部署这些功能，而发布查询语言代码更新的风险也没那么高了，因为你知道数据是安全的，」他说。「我们经常收到的一个需求是多租户。让这些查询处理器成为无状态系统的一个好处是，你可以把它们容器化，放进一个隔离盒子里，说这个人不能动那个人的东西。」

下图示意这次重构想要达成的分层结构：

![Flux 的重构把原先「存储 + InfluxQL 引擎」与「Kapacitor + TICKscript」两套栈压成三层：语言层统一表达，查询处理器层变成无状态可容器化的服务，存储层不动——所以换语言不等于迁移数据。](/images/posts/grafana/106-how-the-new-influx-query-engine-was-designedand-how-to-use-it-with-grafana/01-layers.svg)

#### ~~IFQL~~ Flux

把 IFQL 改名为 Flux，很大程度是「因为叫它查询语言是低估了它」，Dix 说。「我更愿意把它看作一门处理数据的语言。」

至于设计哲学，Dix 说是这样的：「你想要的是一个面向大众的用户界面。我知道硬核玩家想自己写查询，但我的理论是大多数人不想写查询。他们想要一个点选式的 UI，他们想看到自己的数据。」

##### Flux 的其他指导原则

- 它针对可读性做了优化。
- 它很灵活。
- 人们很容易为它贡献代码。
- 将支持代码共享与复用。

##### 视频演示中的特性

- 支持比以往更复杂的窗口（windowing）行为。
- 匿名函数，以及管道前向操作符，用来清楚地表达数据正从一个函数被管道传入另一个函数。
- 只用命名参数，没有位置参数，以增加灵活性与可读性。
- 一条 record 看起来像一个扁平对象或表里的一行。以 `_` 开头的一切都是系统属性保留的；InfluxDB 里所有数据都会有 `_measurement` 和 `_field`。
- 从用户视角看，函数是孤立运行的：它们有一个输入和一个输出。
- 顺序对优化不重要，但对语义重要：「planner 应该优化查询，让它以最高效的方式运行。」
- 语言里有闭包。
- 在语言里添加函数很容易：「你可以用三页代码就定义一个完整的函数。」
- 会有 imports 与 namespaces。
- 你可以基于特定时间范围内的元数据做查询。

正如 Dix 所说：「理想情况下，我希望人们围绕自己的用例来构建这门语言。所以如果你有常见的样板逻辑，你可以定义这样一个函数，然后说：『好，我知道样板是：我总要指定一个 database，我总要指定一个 measurement 和一个 field，那我直接这么做就行了，我可以把这个函数的结果管道给其他东西。』」

> 💡 **译注**：为什么「存储与计算解耦」是这次重构里最关键的一句？因为查询引擎一旦有状态，它就必须和数据落在同一处、共享同一份内存与生命周期——想升级引擎，就得把数据一起搬走或者停机；想支持多租户，就得在进程内做隔离。把引擎做成无状态服务之后，它只接收「查什么」、返回「结果」，于是可以滚动升级、按租户独立部署，甚至可以横向扩副本。这也是后来大部分时序数据库（包括 Prometheus 的 remote read 模式、Grafana Mimir 的 query-frontend/querier 拆分）都在走的同一条路。

#### ~~IFQL~~ Flux 语言已正式化

既然这门语言已经正式化，它正随 InfluxDB 企业版一起发布，商业支持也即将到来。「这对 API 2.0 这项工作是大量的投入，」Dix 说。「Flux 是其中的第一块。」

##### 看看 Paul 在 InfluxDays London 上关于 [#Fluxlang](https://www.youtube.com/watch?v=f5gVpHHKfUM) 的更新。

## 总结

- 这次重构真正的教训不是「函数式优于 SQL」，而是「语言的可修改性优于语言的熟悉度」：Dix 明确说旧语言两年推进不动、新语言几个月就补齐了功能，说明选择查询语言时要把「以后能不能改」当成一等待评估项。
- 「一门语言统一一切」的收益在于消除双栈：InfluxQL 面向交互查询、TICKscript 面向后台处理，同一份逻辑要在两处各写一遍；Flux 让批处理与交互查询共享同一套函数与管道语义。
- 无状态查询处理器是换取发布自由度的关键代价：它要求引擎不能依赖本地状态，所有上下文都随请求传入——这也是「多租户」从难题变成配置项的原因。
- 落地有硬性版本门槛：Grafana 需要 v5.1+，因为数据源插件模型被扩展过；在更老的版本上装 Flux 插件只会失败，而不是降级可用。
- 设计上的取舍值得记住：只用命名参数牺牲了简洁换取可读性与向后兼容；`_measurement` / `_field` 这类下划线前缀把系统属性与用户数据分开，避免了命名冲突，但也意味着所有查询里都会出现下划线标识符。
