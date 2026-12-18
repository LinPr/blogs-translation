# 能让你的 Grafana dashboard 更好用的热门社区插件

> 原文标题：Popular community plugins that can improve your Grafana dashboards
> 原文链接：https://grafana.com/blog/popular-community-plugins-that-can-improve-your-grafana-dashboards/
> 发布日期：2020-08-27

---

## 核心要点

- Grafana v7.0 的新插件平台（plugins platform）降低了开发门槛，社区因此产出了大批高质量的 panel 与 data source 插件。
- 社区 panel 里值得先看的有六类：Boom Table（表格 + 多级/按时间阈值）、FlowCharting（draw.io 架构图）、Diagram（mermaid.js 流程图/时序图/甘特图）、Status Panel（多机多指标一屏纵览）、D3 Gauge（自定义 gauge）、Discrete（横向展示离散状态随时间变化）。
- Data source 侧重点提了两个：Redis 插件开箱带预置 dashboard 且可完全自定义；Google BigQuery 插件支持 sharded/partitioned 表与细粒度 slot 分配。
- 这些插件覆盖的正是原生 panel 不擅长的场景：复杂表格告警着色、静态拓扑图、状态机时序。
- 插件按 v7 插件平台打包，因此可以在 Grafana 里直接搜索安装，不需要改 Grafana 本体。

## 导读

这篇是一份社区插件导览，回答的是「原生 panel 不够用时，有哪些现成的东西可以直接拿来」。结论很务实：先看 Boom Table 和 FlowCharting 这两个覆盖面最广的，其余按需取用；data source 侧则按你实际在用的数据库挑。读完你能拿到一份带用途说明的清单，知道每个插件解决的是哪类表达难题，以及 2020 年 8 月时社区插件生态大致长什么样。

---

Grafana Labs 坚信一件事：你的数据应该以**对你**有意义的方式呈现。

自从 [Grafana v7.0 发布](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=popular-community-plugins-that-can-improve-your-grafana-dashboards&plcmt=in-text)以来，我们看到越来越多的开发者用上了新的[插件平台](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=popular-community-plugins-that-can-improve-your-grafana-dashboards&plcmt=in-text#plugins-platform)，这让他们能比以往更快地构建高质量的自定义插件。

这不仅让他们可以做出自己的自定义 visualization 和 data source 集成——把 Grafana 的体验提升到另一个层次——而且通过把插件分享给社区，他们也在帮别人做到同样的事。

在解决方案工程师 Christine Wang 和我开始为 9 月 2 日的网络研讨会[《All about plugins: Building your first panel plugin》](https://grafana.com/go/webinar/building-your-first-panel-plugin/?pg=popular-community-plugins-that-can-improve-your-grafana-dashboards&plcmt=in-text)做准备时（我们会从环境搭建一路讲到插件能跑起来），我想先介绍几个 Grafana 社区成员已经做出来的优秀插件。

## Panel 插件

这些是 Grafana 的构建块，让你用不同方式可视化数据。

### [Boom Table](https://grafana.com/grafana/plugins/yesoreyeram-boomtable-panel?pg=popular-community-plugins-that-can-improve-your-grafana-dashboards&plcmt=in-text)

这个 table/multistat 插件支持为 Graphite、InfluxDB、Prometheus、Azure Monitor 提供多列。其他功能包括：基于 pattern 的单元格独立阈值、多级阈值、基于时间的阈值、以及指标中的图标。此外，单个单元格的值可以基于 pattern 转换成有用的文本，而转换后的文本里还可以包含真实的指标值。

### [FlowCharting](https://grafana.com/grafana/plugins/agenty-flowcharting-panel?pg=popular-community-plugins-that-can-improve-your-grafana-dashboards&plcmt=in-text)

想可视化复杂示意图？这个插件用在线绘图库 [draw.io](https://draw.io/) 来制作技术架构图（Legacy、Cloud、Azure、AWS、GCP、Kubernetes、Terraform）、工作流图、平面图等等。

### [Diagram](https://grafana.com/grafana/plugins/jdbranham-diagram-panel?pg=popular-community-plugins-that-can-improve-your-grafana-dashboards&plcmt=in-text)

这个插件借助 mermaid.js 库，提供制作流程图、时序图和甘特图的能力。

### [Status Panel](https://grafana.com/grafana/plugins/vonage-status-panel?pg=popular-community-plugins-that-can-improve-your-grafana-dashboards&plcmt=in-text)

如果你在监控多台服务器，想一眼看清每台服务器上的多项统计，这个插件会很好用。

### [D3 Gauge](https://grafana.com/grafana/plugins/briangann-gauge-panel?pg=popular-community-plugins-that-can-improve-your-grafana-dashboards&plcmt=in-text)

这些 gauge 要归功于高级软件工程师 Brian Gann。它的数据运算和单位格式与 SingleStat panel 相同，而且有很多方式来自定义和配置 gauge。Gann 说，他计划把它迁移到 React、加上 repeat 选项以及一些预设。「我一直想做出几种不同的『样式』供人套用。」

### [Discrete](https://grafana.com/grafana/plugins/natel-discrete-panel?pg=popular-community-plugins-that-can-improve-your-grafana-dashboards&plcmt=in-text)

Grafana Labs 负责应用业务的 VP Ryan McKinley 做了这个 panel，用横向图形展示离散值。当你想可视化某个系统状态随时间变化的过程时，它非常合适。

> 💡 **译注**：Discrete 解决的是原生 time series 表达不了的一类数据——值本身是枚举（`up`/`down`、`leader`/`follower`、`state=3`），而不是可微的连续量。用折线去画这些值，会读出「中间态」这种根本不存在的含义，而且相邻采样点的连线会误导人以为存在过渡过程。Discrete 把它画成按时间排布的色块，语义上等价于状态机的时间轴，这正是「状态时序」场景需要的那张图。

## Data source 插件

Grafana 支持非常多的数据源，包括 Prometheus、MySQL，甚至 Datadog。

### [Redis](https://grafana.com/grafana/plugins/redis-datasource?pg=popular-community-plugins-that-can-improve-your-grafana-dashboards&plcmt=in-text)

这个插件让用户能方便地监控 Redis 数据。它提供了开箱即用的预定义 dashboard，同时也完全可以自定义。

### [Google BigQuery](https://grafana.com/grafana/plugins/doitintl-bigquery-datasource?pg=popular-community-plugins-that-can-improve-your-grafana-dashboards&plcmt=in-text)

这个插件把 BigQuery 作为后端数据库接进来，特性包括 sharded 表、partitioned 表，以及细粒度的 slot 分配（用于在按 flat-rate 计费的项目里跑查询）。

---

## 总结

- **先按表达难题挑插件**：复杂表格告警着色找 Boom Table，静态架构拓扑找 FlowCharting，流程图找 Diagram，状态时序找 Discrete——它们补的都是原生 panel 的空白。
- **v7 插件平台是这批插件得以繁荣的前提**：统一打包、可分发、可安装，才让社区插件从「改源码」变成「装一下」。
- **插件质保程度不一**：社区插件由个人维护，升级 Grafana 大版本时可能滞后，生产环境要锁版本并准备回退方案。
- **data source 插件决定的是「能不能连」，panel 插件决定的是「怎么显示」**，两者经常要配套使用才能把一份数据讲清楚。
- 一句话：原生 panel 负责 80% 的常规表达，剩下 20% 的奇形怪状交给社区插件。
