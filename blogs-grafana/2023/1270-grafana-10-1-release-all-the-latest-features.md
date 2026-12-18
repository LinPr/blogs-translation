# Grafana 10.1 发布：增强的火焰图、新的 geomap 网络层等

> 原文标题：Grafana 10.1 release: Enhanced flame graphs, new geomap network layer, and more
> 原文链接：https://grafana.com/blog/grafana-10-1-release-all-the-latest-features/
> 发布日期：2023-08-25

---


## 核心要点

- Grafana 10.1 来了！
- [Grafana 10.1：立即下载！
- 想了解 Grafana 10.1 所有更新的细节，请阅读我们的 changelog
- 让我们深入看看 Grafana 10.1 有哪些新东西！
- 立即下载 Grafana 10.1，或在 Grafana Cloud 上体验所有新特性——Grafana Cloud 提供慷慨的永久免费额度，以及适配各种需求的定制套餐

## 导读

Grafana 10.1 来了！这次 Grafana 最新发布带来了新特性与改进，帮助你在 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 中更深入洞察可观测性，包括改进的火焰图、新的 geomap 网络层、简化的告警工作流等。（全文分 9 个小节展开。）

---

[Grafana 10.1：立即下载！](https://grafana.com/grafana/download/?pg=blog&plcmt=body-txt)

想了解本版本所有特性的概览，请查看我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-1/?pg=blog&plcmt=body-txt#whats-new-in-grafana-v101)。想了解 Grafana 10.1 所有更新的细节，请阅读我们的 [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)。

让我们深入看看 Grafana 10.1 有哪些新东西！

## 用火焰图改进找出吃资源的函数

*在所有版本的 Grafana 中一般可用（Generally available）*

在代码中识别资源占用，用于调试或优化基础设施开支，可能很棘手。借助 Grafana 中为持续性能分析（continuous profiling）重构的火焰图可视化，你现在能更细致地观察应用性能。

新的 **sandwich view（三明治视图）**提供了对符号的全面俯瞰，同时展示调用方（callers）与被调方（callees）。你还可以用可调的颜色方案与符号名对齐方式来定制视图。增强的导航功能——包括状态栏与基于表格的符号高亮——确保你能精准定位并分析关键数据点。

## 用 Geomap 网络层可视化网络的空间分布

*在所有版本的 Grafana 中处于公开预览（public preview）*

当处理包含地理空间数据的节点图时，在地图上直观呈现网络能提供极其宝贵的洞察。这种空间语境增强了你监控节点状态及其相互关系的能力。

在 Grafana 当前的 [geomap 配置](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/geomap/?pg=blog&plcmt=body-txt)中，在点之间画线的唯一可用方式是使用 route 图层，而这要求这些点按顺序排列。节点之间的每条连线还需要各自拥有图层、查询和/或转换。此外，要表示节点还需要单独的 markers 图层。

于是有了新的 **geomap 网络层（network layer）**。

这项增强让你能用具体的地理空间数据定义节点、建立连接，而无需顺序排序、多重图层或转换。通过把节点与连线整合到单一框架内，geomap 网络层简化了数据输入、减少了对多个查询的需求，并呈现出网络的统一视觉表示。

结果是，构建网络地图不仅变得更实用，还能对你网络的结构与性能提供更精确的洞察。

## 断开数据点以提高仪表盘的数据准确性

*在所有版本的 Grafana 中一般可用*

当你在[时间序列](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/time-series/?pg=blog&plcmt=body-txt)、[趋势](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/trend/?pg=blog&plcmt=body-txt)与[状态时间线](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/state-timeline/?pg=blog&plcmt=body-txt)面板中可视化数据时，你或许遇到过这样的问题：数据中任意的空隙最终在可视化里被自动连了起来。例如，按固定间隔上报的传感器或其他 IoT 设备不再响应了，但你的折线图并没有表现出一个故障点。这会扭曲数据的真实图景，导致可能的误读。

现在你可以在 Grafana 仪表盘的 x 轴上设定一个特定阈值。任何超过该阈值的数据点都会被断开。这确保了比如某个传感器没有在预期间隔内响应时，可视化不会误导性地把数据连起来。

## 用 span 过滤做追踪分析

*在所有版本的 Grafana 中一般可用*

处理追踪时，尤其是那些由海量 span 构成的追踪，精确找出你关心的 span 可能是个艰巨任务。这正是 span 过滤的用武之地。span 过滤器位于追踪视图上方，让你能按特定条件筛选所展示的 span。无论你是想找出某个服务的 span、超出特定时长的 span，还是打了特定属性标签的 span，span 过滤都能简化这个过程。

你可以设置多个过滤器，例如：

- 服务名
- span 名
- 时长
- 标签（包括 process 标签与 log 字段）

为了更聚焦的视图，`Show matches only` 开关确保只展示符合你条件的 span。在成千上万个 span 中翻找时，这尤其有用，能让你锁定真正重要的那些。举例来说，如果你很想弄清楚某个请求为什么慢，或者你在找**没有**某个特定标签的 span，span 过滤就是你的首选工具。它甚至允许你按特定标签键（比如 `cluster`）来搜索 span。

## 用 TraceQL 响应流式传输提升查询效率

*在所有版本的 Grafana 中处于实验性（experimental）*

处理大数据集往往意味着要等查询处理很久。Grafana 为追踪可视化引入了一项实验性特性：TraceQL 响应流式传输。这项增强让你能实时查看 TraceQL 查询的部分结果。也就是说，不用再等庞大的查询跑完才能看到结果（即使在 **Search** 中也是如此）。

要启用该特性，只需打开 `traceQLStreaming` 选项。如果你在使用 Grafana Cloud 并希望使用该功能，请联系我们的[客户支持团队](https://grafana.com/contact/?pg=blog&plcmt=body-txt)。

## 区分 widget 与可视化，构建更好的仪表盘

*在所有版本的 Grafana 中处于实验性*

我们在 Grafana 中拆分了两类主要的 panel 插件类型：与数据源关联的可视化面板（visualization panel），以及可自主运作的 widget。

这项更新会改善你创建仪表盘的流程，因为如果你想加入文本、新闻或注解列表这类元素，不再需要先选一个数据源。此外，为优化编辑体验，插件列表与 library panel 现在是上下文感知的，会根据你当前处理的是 widget 还是可视化而实时调整。

## Grafana Alerting 中新的告警规则创建流程

*在所有版本的 Grafana 中一般可用*

你可能构造过一条 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt) 告警规则，然后在路由、重新配置与管理团队设置的各种告警上挣扎。为应对这个挑战，我们对告警规则做了一系列改进。

- **澄清告警规则类型：** 我们明确定义了两大类告警规则：由 Grafana 管理的，以及由数据源管理的。这一区分旨在简化用户体验，推动更合乎逻辑、更体系化的告警规则创建与管理方式。
- **告警实例路由预览：** 对于使用 Grafana 管理告警规则的用户，你现在可以实时预览告警路由。这确保告警被导向你预期的去处，让你对配置有更高的信心。
- **UI 优化：** 界面经过修改，以进一步简化告警规则创建流程。值得注意的变化包括：查询与表达式的展示更有结构、可直接链接到仪表盘与面板名称、告警配置内嵌 YAML 视图。此外还加入了应用内引导，在告警规则创建阶段提供交互式帮助与有价值的上下文。

> 💡 **译注**：这篇发布公告里看似最不起眼的一条——「断开数据点（Disconnect values）」——其实戳中了时序可视化里一个长期被低估的陷阱。它不值得被当作一个 UI 小功能，而值得当作一个**数据语义**问题来看。
>
> 时序图在两点之间画线，本质上是在做一次**插值断言**：「这两个时刻之间，值大概是这样变化的」。当中间存在空隙时，这个断言可能完全错误，而图上看不出来。同一个空隙至少有三种截然不同的真实含义：
>
> ```
>   同一个"空隙"，三种真相
>
>   ① 真的没事（值就是连续的）
>      ────╮              ╭────
>          ╰──────────────╯         ← 连线是对的
>
>   ② 采集断了（数据缺失，未知）
>      ────╮              ╭────
>          ╰ ─ ─ ─ ─ ─ ─ ─╯         ← 连线 = 撒谎：
>                                      中间那段可能是 0，也可能是尖峰
>
>   ③ 实例死了 / 计数器归零
>      ────╮                        ╭────
>          ╰────────────────────────╯  ← 连线 = 撒谎：
>                                        看起来"一直很低"，其实"没有进程"
> ```
>
> 第二种和第三种情况在图上长得一模一样，都只表现为「点上没有值」。而折线图默认会把它们全部用②的方式画出来——**把「未知」画成了「已知」**。这在仪表盘上尤其危险，因为人眼读折线图的第一反应是看形状，而不是去数点。
>
> 所以「x 轴阈值（阈值型断开）」这个开关，本质是在告诉渲染层一条规则：
>
> | 相邻两点的时间间隔 | Grafana 的行为 | 表达的含义 |
> |------------------|---------------|-----------|
> | ≤ 阈值（如 2 × scrape_interval） | 连线 | 「数据是连续的」 |
> | > 阈值 | 断开 | 「这中间我不知道」 |
>
> 阈值取多少，取决于数据的**上报周期**：Prometheus 默认 15s 抓取，阈值设成 30s～45s 是合理的；传感器每 5 分钟上报一次，阈值就得设成 10 分钟以上。设得太小，正常抖动也会被切成碎片；设得太大，一次短故障就被藏起来了。
>
> 顺带一提，这个坑在 PromQL 层面还有另一面：`rate()` / `increase()` 会自动跳过空隙、按实际时间跨度外推，所以**空隙对图表和对手算指标的影响是不同步的**——图上看起来是断线，算出来的 rate 却可能是连续的。更稳妥的做法通常是把「数据缺失」本身也变成一个显式指标（比如用 `up == 0`、或 `absent()` 系列告警），让「没有数据」这件事自己在图上可见，而不是靠渲染层的视觉线索去暗示。

## 进一步了解 Grafana 10.1

想全面了解所有最新更新，请参阅我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、[changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的 [What's new 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-1/?pg=blog&plcmt=body-txt#whats-new-in-grafana-v101)。

你也可以加入我们的 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=grafana-10-1-release-all-the-latest-features&plcmt=in-text)参与讨论。分享你对新特性的看法、讨论最佳实践，并探索把这些更新整合进你的仪表盘与可视化的创新方式。

### 现在就升级 Grafana

立即下载 [Grafana 10.1](https://grafana.com/grafana/download?pg=grafana-10-1-release-all-the-latest-features&plcmt=in-text)，或在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 上体验所有新特性——Grafana Cloud 提供慷慨的永久免费额度，以及适配各种需求的定制套餐。今天就[免费开始用 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 可视化你的数据！

关于升级现有 Grafana 部署的指引，请参阅我们的[升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)。

## 衷心感谢！

衷心感谢我们专注的 Grafana 社区。你们的贡献——从 PR 到反馈——在让 Grafana 每次发布都变得更好这件事上起着关键作用。你们的热情与投入，也驱动着 Grafana Labs 的团队始终创新与改进。

---

## 总结

**关键结论**

- Grafana 10.1 来了！
- [Grafana 10.1：立即下载！
- 想了解 Grafana 10.1 所有更新的细节，请阅读我们的 changelog

**行文脉络**

- 用火焰图改进找出吃资源的函数
- 用 Geomap 网络层可视化网络的空间分布
- 断开数据点以提高仪表盘的数据准确性
- 用 span 过滤做追踪分析
- 用 TraceQL 响应流式传输提升查询效率
- 区分 widget 与可视化，构建更好的仪表盘
- Grafana Alerting 中新的告警规则创建流程
- 进一步了解 Grafana 10.1

*（本段由正文结构与核心要点自动整理。）*
