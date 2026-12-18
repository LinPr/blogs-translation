# ESnet 用来监控网络数据的五个亮眼 Grafana 可视化

> 原文标题：Five eye-catching Grafana visualizations used by Energy Sciences Network to monitor network data
> 原文链接：https://grafana.com/blog/five-eye-catching-grafana-visualizations-used-by-energy-sciences-network-to-monitor-network-data/
> 发布日期：2023-01-25

---

## 核心要点

- ESnet 是美国能源部资助的高性能科研网络骨干，其 Stardust 环境用 Grafana 作为可视化层，把 Kafka、Logstash、Elasticsearch 组成的采集链路变成网络工程师能读懂的 dashboard。
- 团队把五个自研 panel 插件发布到了 Grafana 社区插件页：Sankey Panel、Slope Graph、Bump Chart、Chord Diagram、Matrix Panel。
- 五个插件分别解决「流向分布」「真正的前 N 名配对」「按排名而非数值看时序」「站点间连通性」「双类别矩阵」五类不同问题。
- Matrix Panel 的差异点在于：Grafana 现成热力图都要求至少一个轴是时间序列，而它支持两个分类轴。
- Grafana 转向 React 插件体系后，团队重写了其中三个插件——成本实打实，但换来了「找不到合适的插件就自己写」的自主性。

## 导读

这是一篇来自 ESnet（Energy Sciences Network）工程师 Katrina 的实践分享：她所在团队要把海量网络流量数据变成科研人员与网络工程师都看得懂的图，而现成的 panel 插件总有对不上的地方。文章顺着采集链路讲起，逐个介绍他们自研并开源的五个可视化插件，每个都交代了「为什么现成的图表不够用」。读完之后，你会知道在 Grafana 里遇到「现有插件差一点」的情况时该怎么评估——以及该选哪种图表来表达流、排名与配对关系。

---

*Katrina 来自夏威夷 Kane'ohe，远程担任 [ESnet](https://www.es.net/) 的软件工程师，主要关注网络测量数据的可视化。*

ESnet（Energy Sciences Network）是一条为支撑科学研究而建设的高性能网络骨干。它由美国能源部资助，隶属 Lawrence Berkeley National Laboratory，为全球范围内的国家实验室、超算设施和科学仪器之间提供快速、可靠的连接。我们的使命是让科学家不必担心距离与位置，就能协作并开展研究。

为了实现这一使命，我们需要确保网络尽可能顺畅地运行。其中一个关键环节，是采集关于网络的广泛遥测数据。由于科学是一个端到端的过程、会跨越许多网络，我们也参与了多个外部协作，例如 [NetSage](https://netsage.global) 与 [perfSONAR](https://www.perfsonar.net)，以确保其他网络也具备完成这类采集所需的工具。

[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 在可视化与理解我们采集的数据方面扮演着重要角色——无论是在内部工作中，还是作为协作的一部分。具体来说，我们把 Grafana 用作 Stardust 环境中的可视化组件。Stardust 测量网络活动与使用情况，让我们得以窥见网络流量、科学数据传输活动等。这使我们能够预测容量需求，并轻松查看基础设施上的流量高峰。Grafana 自带大量[预构建的 panel 插件](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)，非常适合做可视化；但它同时也是一个可扩展的架构，允许我们为自己的网络分析场景创建定制可视化。

## ESnet 的网络数据采集

先简要看一下我们的技术栈。我们从网络中的各类设备采集多种类型的原始数据，然后使用一组运行在 Google Cloud Platform（GCP）上的服务来摄取这些数据：Kafka 消息总线负责传输，Logstash 负责处理，Elasticsearch 负责存储。我们通过 [Grafana 的 Elasticsearch 数据源插件](https://grafana.com/grafana/plugins/elasticsearch/?pg=blog&plcmt=body-txt)查询这些数据，并在专门为网络工程师设计的一系列 dashboard 上展示。

下图是这条从设备到 dashboard 的数据链路：

```
   网络设备                               GCP         Grafana
┌────────────┐      ┌────────────┐      ┌────────────┐      ┌────────────┐      ┌────────────┐
│  routers   │      │  Kafka     │      │  Logstash  │      │  Elastic   │      │  Grafana   │
│  switches  │  ──▶ │  消息总线  │  ──▶ │  处理      │  ──▶ │  search    │  ──▶ │  ES 数据源 │
│  各类探针  │      │            │      │            │      │            │      │  → panel   │
└────────────┘      └────────────┘      └────────────┘      └────────────┘      └────────────┘
```

左侧是网络侧的原始测量，中间三段是 GCP 上无状态的处理链，右侧才是 Grafana：它不参与采集，只负责把已经落进 Elasticsearch 的数据翻译成图形。

在创建 dashboard 的过程中，我们发现 Grafana 已有的 panel 插件套件不仅为可视化提供了大量可能性，还启发了更多想法（这就是我的工作切入点！）。

### 通过插件扩展 Grafana

在 NetSage 项目的外部协作与内部 Stardust 工作的双重驱动下，我们陆续向 [Grafana 社区插件页](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)发布了多个插件，供其他用户使用。这些插件包括：[Sankey Panel](https://grafana.com/grafana/plugins/netsage-sankey-panel/?pg=blog&plcmt=body-txt)、[Slope Graph](https://grafana.com/grafana/plugins/netsage-slopegraph-panel/?pg=blog&plcmt=body-txt)、[Bump Chart](https://grafana.com/grafana/plugins/netsage-bumpchart-panel/?pg=blog&plcmt=body-txt)、[Chord Diagram](https://grafana.com/grafana/plugins/esnet-chord-panel/?pg=blog&plcmt=body-txt)，以及最近的 [Matrix Panel](https://grafana.com/grafana/plugins/esnet-matrix-panel/?pg=blog&plcmt=body-txt)。

### Sankey Panel

Sankey 图是我们的第一批自定义 panel 插件之一，最初作为 NetSage 的一部分编写，后来为 Grafana 7 重写（现在它使用了体验良好的 d3 sankey 库）。就我们当时的判断，Grafana 里确实没有类似 Sankey 图的东西。Sankey 图的主要用途是展示流量如何在多组数据之间流动。由于我们可视化的正是流数据，用这种方式表达数据显然是顺理成章的选择。

### Slope Graph

Slope graph 是为 NetSage 项目创建的，用来回答这个问题：「给定数据集中真正的前 N 名配对是什么，它们彼此如何关联？」Sankey Panel 很容易展示两个变量之间的关系，但它无法展示「真正的前 N 名配对」，原因在于查询聚合与排序后返回数据的方式（给我前 Y 名中的每一项各自的前 X 名）。table 插件可以轻松执行一个大查询并按指定指标排序，从而给出「真正的」前 N 名配对，但它只是文本，无法像图那样一眼看出关系。slope graph 的用途之一正是展示两个类别之间的关系，所以我们认为它在这里很合适。

### Bump Chart

这张图同样为 NetSage 项目创建，让我们能够回答诸如「谁长期是我们网络的最大用户？」这样的问题。bump chart 本质上是一张时间序列图，但它的 y 轴严格按排名排列。普通折线图会使用流量、速率、计数之类的指标，而你可以想象，这些指标之间的差异会让线条尴尬地挤在一起或散得很开。把线条严格按排名排列之后，得到的可视化一眼看去就好懂得多。

### Chord Diagram

chord diagram 为我们提供了一种有趣的方式来可视化站点之类的连通关系。它生成的图形很适合放进幻灯片；虽然乍看之下有时显得混乱，但用得当时，它是一个很强的叙事辅助可视化。d3 社区已经有现成的好库，所以这个插件构建起来相对简单，这也是一大加分项。

### Matrix Panel

这个插件是为了复刻 perfSONAR 项目中一个流行的可视化——展示两点之间的一组网络测量结果。现在 Stardust 也摄取了 perfSONAR 的数据，我们希望能把这些关键可视化放到 Grafana dashboard 上。Matrix Panel 插件相当直接——它可视化任意两个类别之间的关系。Grafana 有许多不同的[热力图插件](https://grafana.com/grafana/plugins/?search=heatmap%2F%3Fpg&plcmt=body-txt&pg=five-eye-catching-grafana-visualizations-used-by-energy-sciences-network-to-monitor-network-data)，但它们都要求其中一个轴是时间序列数据，而 Matrix 插件有两个分类轴。

## 下一步

插件开发确实是一段旅程，尤其是大约一年之后，Grafana 转向了基于 React 的插件体系。我们最终重写了其中三个插件，但这绝对值得。知道「如果找不到符合需求的插件，我们就自己写一个」之后，Grafana 作为我们的可视化工具变得强大得多。我还想说的是，Grafana 的开发者（以及许多社区成员）在社区 Slack 频道上非常乐于助人。

下一步？嗯，我们可能、也可能没有正在做另一个插件……敬请期待！

*想把你的 Grafana 故事分享给社区？发邮件到 **[stories@grafana.com](mailto:stories@grafana.com)** 告诉我们。*

## 总结

- **先有数据链路，再谈图表。** ESnet 的采集链是设备 → Kafka → Logstash → Elasticsearch → Grafana，Grafana 只负责最后一跳；理解这一点才能判断某个图表受限于查询能力还是渲染能力。
- **每个插件都对应一种「现成图表差一点」的场景。** Sankey 补流向、Slope Graph 补真正的前 N 配对、Bump Chart 补按排名看时序、Chord 补连通性叙事、Matrix 补双分类轴——选型时先想清要表达的是关系、排名还是矩阵。
- **排名轴是 bump chart 的关键。** 同样的数据用普通折线画会因数值差距而挤成一团，改成严格按 rank 排 y 轴后，趋势才读得出来。
- **Grafana 的热力图不等于矩阵。** 热力图要求时间序列轴，两个分类轴之间的关系必须靠自研 Matrix Panel。
- **插件 API 会变，成本要算进去。** Grafana 转向 React 插件体系后，ESnet 重写了三个插件；自研换来的是表达自由，代价是跟随上游框架迁移。

> 💡 **译注**：为什么网络团队要自己写 panel 插件，而不是把数据导到别的 BI 工具里画？因为 Grafana 的 panel 插件是在**数据源查询结果之上**工作的：插件拿到的是已经由 Elasticsearch 数据源（或 Prometheus、Loki）返回的 DataFrame，它只负责把这个 DataFrame 渲染成图形，同时还能复用 dashboard 的时间范围、变量、告警与分享机制。把数据导出到外部工具会切断这条链路——你得自己再实现一遍时间范围联动和变量过滤。这也是 Grafana 插件生态的价值所在：复用查询与 dashboard 基础设施，只补渲染这一层。
