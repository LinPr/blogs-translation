# 如何用 Azure Data Explorer 和 Grafana Cloud 搭建 F1 实时分析栈

> 原文标题：How to build a Formula 1 real-time analytics stack with Azure Data Explorer and Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-build-a-formula-1-real-time-analytics-stack-with-azure-data-explorer-and-grafana-cloud/
> 发布日期：2022-12-10

---

## 核心要点

- 一台 F1 赛车有 300 个传感器，每秒产生 110 万个遥测数据点；赛道上同时有 20 台车，一场比赛累计生成 160 TB 数据。
- 微软高级产品经理 Anshul Sharma 在 GrafanaCONline 演示的分析栈是四段式：Xbox 里的 F1 游戏 → 边缘计算节点（Python 读取）→ Azure Data Explorer（ADX）→ Grafana Cloud 实时看板。
- 选 ADX 的理由是它支持高吞吐、高速度、高多样性（结构化、半结构化、自由文本），并针对 PB 级交互式即席查询做了优化。
- 选 Grafana 的理由有四条：官方 ADX 插件、内置速度表/条状表等汽车工程常用可视化、毫秒级刷新，以及同 Azure region 部署降低延迟且由市场托管的 Grafana Cloud 保证高可用。
- 取数不必会写 KQL：Grafana 查询编辑器的 query builder 模式提供参数、条件、过滤器等图形化选项，Sharma 称其为「引导式向导」。
- 这套架构可平移到零售、金融等场景——近实时分析与「ADX + Grafana」组合的适用范围远超赛车。

## 导读

这是一篇会议演讲的复盘，讲的是「数据密度到什么程度才需要专门的分析栈」。F1 是个极端的样本：每秒百万级数据点、一场比赛上百 TB，而决策窗口只有几秒——轮胎磨损、引擎温度、RPM 这些东西一旦晚三十秒看到就没有意义了。所以它的架构并不复杂（四个环节而已），真正的信息量在第 3、4 环为什么选 ADX 和 Grafana：一个负责把 PB 级数据查得动，一个负责把结果毫秒级画出来。即使你不做赛车，这套判断标准对任何高基数、低延迟要求的遥测场景都成立。

---

对 Formula 1 来说，「速度」不只意味着你在赛道上跑多快，还意味着你要能在比赛前、比赛中和比赛后随时拿到实时数据，做出关键改进。

「F1 是最迷人的数据驱动运动之一，」微软高级产品经理 Anshul Sharma 说。「它竞争太激烈了，哪怕十分之一秒的优势都能改变比赛结果。」

Sharma 所在的团队负责 [Azure Data Explorer](https://azure.microsoft.com/en-us/products/data-explorer/)（ADX），一个大数据遥测分析服务。他最近在 GrafanaCONline 上讲了分析在 F1 中的角色。在那场题为「[用 Microsoft Azure Data Explorer (ADX) 和 Grafana 做 F1 遥测分析](https://grafana.com/go/grafanaconline/2022/formula-1-telemetry-with-adx-use-case/?pg=blog&plcmt=body-txt)」的分享中，Sharma 展示了车队如何把 ADX 强大的分析引擎与 Grafana 先进的 observability dashboard 结合起来，让遥测数据变得可理解。

## 用数据驱动的决策去追那面格子旗

一台 F1 赛车有 300 个传感器，每秒产生 110 万个遥测数据点。这些数据从赛车传到维修区；考虑到赛道上同时有 20 台车，折算下来一场比赛会生成 160 TB 数据。车队随后用这些数据来设计、测试和优化改动，以求更好的结果。

举例来说，某个传感器可能检测到刹车有问题，或者车手反馈转向有些异常，这会启动一些赛中分析，进而带来对赛车的修正。他们还会用分析工具和机器学习平台去找数据点之间的关系、比较各车表现，从而在下一场比赛前做出必要调整。

「数据对这项运动极其重要，[它] 是这些车队工作的核心，」Sharma 说。

## 如何用 ADX 和 Grafana Cloud 解决 F1 遥测分析

在那场分享里，Sharma 通过一场 F1 电子游戏里的模拟比赛，让听众站到了 F1 车队经理的位置上。在这段简短的 demo 中，这位自称「电子游戏瘾君子」的人放了一段自己跑数字赛道的录像，以及用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 可视化的遥测分析。

他在数字赛道上跑圈时，dashboard 实时提供了轮胎磨损、总体损伤、引擎温度、RPM 和速度等数据。他演示的这套分析架构可用于可视化反馈、比较表现，并做可靠性检查以确保一切运行平稳。

接着 Sharma 完整讲解了他实现这一切所用的近实时分析栈。如下图所示，他本地 Xbox 产生的连续遥测数据流先被送到一个边缘计算节点，在那里由 Python 代码读取。

下图是该链路的完整四段：

![F1 遥测从赛车经边缘节点进入 Azure Data Explorer，再由 Grafana Cloud 通过官方 ADX 插件查询并实时渲染。](/images/posts/grafana/1073-how-to-build-a-formula-1-real-time-analytics-stack-with-azure-data-explorer-and-grafana-cloud/01-telemetry-pipeline.svg)

数据随后被上传到 ADX，由它充当分析平台。最后数据送到 Grafana，由 Grafana 展示赛车的实时数据和比赛统计。

ADX 支持高体量、高速度和高多样性——结构化、半结构化和自由文本数据都能处理。它针对 PB 级规模下的交互式即席查询做了优化，因此非常适合这个用例。他们把 ADX 和 Grafana 搭配使用有几个原因：

- **一等公民级的 ADX 插件。** 你可以用 [ADX 插件](https://grafana.com/grafana/plugins/grafana-azure-data-explorer-datasource/?pg=how-to-build-a-formula-1-real-time-analytics-stack-with-azure-data-explorer-and-grafana-cloud&plcmt=in-text) 无缝连接并可视化数据，不需要写代码或搭桥接层；只要用连接器按凭据完成配置即可。
- **内置的 dashboard 组件。** 速度表（speed gauge）、条状表（bar gauge）等等，与车辆工程师看统计数据的习惯高度吻合，所以他们能很快上手。
- **毫秒级刷新。** 这支撑了这些车队离不开的近实时体验分析。此外，Grafana Cloud 与 ADX 部署在同一个 Azure region，以降低延迟风险。
- **高可用。** 因为 Grafana Cloud 通过 Azure marketplace 以托管 Grafana 服务的形式提供，团队可以相信系统会一直可用，而不必操心扩缩容和其他运维工作。

为了把数据从 ADX 里取出来，Sharma 用了 Grafana 查询编辑器的 [query builder 模式](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/?pg=how-to-build-a-formula-1-real-time-analytics-stack-with-azure-data-explorer-and-grafana-cloud&plcmt=in-text)——它帮助用户以图形化方式定义查询。他指出查询编辑器提供了很多可组合的选项，比如参数、条件、过滤器等等。

「它基本上就是个引导式向导，让你在不懂底层 [KQL](https://learn.microsoft.com/en-us/azure/data-explorer/kusto/query/)（Kusto Query Language）的情况下也能构造查询，」他说。「如果你刚接触 ADX，这非常重要也非常有用。」

Sharma 表示，同一套架构还能支撑其他用例，包括零售、金融等等。

「近实时分析这个理念，以及[把 Azure Data Explorer 与 Grafana 结合作为可视化层所支撑的潜在用例]，远不止我们今天聊到的这些。」

> 💡 **译注**：这里最值得抄走的不是具体产品，而是选型逻辑的**分层**：ADX 负责「查得动」——它面向的是 PB 级即席查询，靠的是列式存储加索引；Grafana 负责「看得清」——它不碰数据存储，只做查询下发与渲染。两者用官方插件对接，中间没有自研 ETL，所以整套栈能在演示里由一个人几分钟搭出来。反过来说，如果你的数据量根本没到 PB 级、查询也不需要即席，那么引入 ADX 这一层只会增加成本。

*现在就点播* *[Sharma 的完整 GrafanaCONline 分享](https://grafana.com/go/grafanaconline/2022/formula-1-telemetry-with-adx-use-case/?pg=how-to-build-a-formula-1-real-time-analytics-stack-with-azure-data-explorer-and-grafana-cloud&plcmt=in-text)**。你会了解这套栈能怎样帮到你的业务，也能看到他做的那些可以帮助 F1 车队提升比赛表现的 Grafana dashboard。*

---

## 总结

- **数据密度决定架构层级**：每秒 110 万个点、单场比赛 160 TB、决策窗口以秒计——这三个数字同时成立时，「先入库再慢慢查」的传统 BI 路线就不成立了，必须有一条从边缘到看板的低延迟通路。
- **分工比选型重要**：ADX 管存储与查询（PB 级、即席、多模态数据），Grafana 管可视化与告警，两者用官方插件直连。中间层越少，延迟和运维成本越低。
- **延迟是物理问题，也是部署问题**：除了 ADX 的查询性能，Sharma 还特意把 Grafana Cloud 部署在与 ADX 相同的 Azure region——跨区往返的几十毫秒，在近实时场景里就是可感知的差距。
- **降低门槛的抓手是 query builder**：让不懂 KQL 的工程师也能取数，比让所有人学会 KQL 现实得多。这是把分析能力从「专家专属」变成「团队共用」的关键一步。
- **这套架构不专属于赛车**：作者明确说可平移到零售、金融等场景。判断标准应当是数据的速度与多样性，而不是行业。
