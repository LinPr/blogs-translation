# 用 ClickStack Event Deltas 更快定位慢链路根因

> 原文标题：Faster root cause for slow traces with ClickStack Event Deltas
> 原文链接：https://clickhouse.com/blog/faster-root-cause-for-slow-traces-with-clickstack-event-deltas
> 发布日期：2026-06-05
> 原文作者：Dale McDiarmid

---

## 核心要点

- **Event Deltas** 是 ClickStack（HyperDX 界面）里较少人知道的能力：把「快 span」与「慢 span」两组的属性取值分布做对比，自动挑出在慢组里显著更常见的列与值。
- 它不做模型训练、不做静态告警，而是即时发**两条查询**——一条针对框选的离群区域、一条针对正常区域——再对两份结果抽样比对，因此可以跟着 SRE 的调查节奏走。
- 典型输出量级很直观：某个示例中 **99% 的离群 span 用 Visa**，而正常组里只有 **70%**；反过来 **24% 的正常 span 用 MasterCard**，离群组里只有 **1%**。
- 近期放开了 y 轴与颜色强度两个维度：y 轴不再限定为 `Duration`，颜色强度可以是任意聚合表达式（`avg`、`sum`、`max`、`quantile`、`countDistinct` 等）。
- 用 ClickPy（**超过 2 万亿行**）的实例说明这种定制的价值：把 y 轴设成 `db.response_time_ms` 的类型转换后，能直接看出周期性慢查询来自可视化 `getPackageRanking`。
- 三条使用前提：**限定单一服务**、**让快慢两组有清晰分界**、**保证两边样本量足够**，否则相关性会被随机噪声放大成「假根因」。

## 导读

这篇文章回答的是可观测性里一个反复出现的操作问题：已经看到一批 span 变慢了，接下来该往哪查？手工做法是不断加过滤、分组、比分布，一轮轮筛，既慢又容易漏。ClickStack 的 Event Deltas 把这个循环压缩成一次框选：在时长密度热力图上圈出偏慢的那一片，工具就会把这片区域与其余区域的属性分布对撞，按偏置强度排序给出候选维度。作者不仅讲清了机制（两条查询 + 抽样比对，而非机器学习），还给出了具体到百分比的读图示例，以及什么时候「不要用」。读者读完应当能在自己的 trace 数据上完成一次从「发现异常带」到「拿到候选根因」的闭环。

---

![用 ClickStack Event Deltas 加速定位慢链路根因](https://clickhouse.com/uploads/Using_Click_Stack_Event_Deltas_for_outlier_attribution_in_observability_data_1138_fe2cd9a5f6.jpg)

Event Deltas 是 ClickStack 里**较少人知道**的功能之一。用户第一次打开 ClickStack 的界面 HyperDX、开始探索数据时，我们常听到同样几个问题：*Event Deltas 是怎么工作的？什么时候该用它？它能看出什么？*

本文会拆解 Event Deltas 究竟是什么、它如何帮助加速根因分析以查明一部分 trace 为何变慢，以及如何有效地解读它的可视化。我们还会给出一些用好它的通用建议，并介绍近期的改进——这些改进让这个功能比以往更强大、更灵活。

> [ClickStack](https://clickhouse.com/docs/use-cases/observability/clickstack/overview) 是一套高性能可观测性技术栈，把 ClickHouse 的能力、速度与灵活性带给日志、指标和链路追踪——全部装在一个任何人都能用的开源包里。Event Deltas 延续了这一使命，让定位问题根因变得更简单。

## Event Deltas 解决什么问题？

在深入讲 Event Deltas 是什么之前，先理解它要解决的问题。可观测性数据，尤其是 trace 数据，往往体量大、噪声多，想要有效地可视化出模式或隔离出异常，并不容易。

分析 trace 时，**用户想知道的是：为什么某些 trace 的延迟更高**。这一点可以用传统的可视化手段去探索，**但要一路走到根因既难又慢**。它通常是一个手工过程：先筛出延迟较高的 span，按各种属性分组，再比较分布，看哪些属性在高延迟 span 里出现得比在快 span 里更频繁。

这个反复迭代的过程很耗时也很重复，需要不断地过滤、可视化、比较。

> **开始使用 ClickStack**
>
> 几秒钟内就能体验世界上最快的、可扩展性最好的开源可观测性技术栈。[立即试用](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)

## Event Deltas 是怎么工作的？

ClickStack 的 Event Deltas 功能就是为了彻底免掉这套手工、重复的分析。

**Event Deltas 会自动把「快 trace」与「慢 trace」之间的关键属性差异呈现出来**。作为探索工具，它的设计目标是帮用户快速理解 trace 内部性能变化是怎样发生的、为什么发生。它不依赖预训练模型，也不依赖静态告警，而是**动态地分析 trace 数据**——对比*正常* trace 与*慢* trace 的属性，把性能退化时发生变化的东西凸显出来。

通过对比这两组 trace 的延迟分布，**ClickStack 自动识别出哪些属性与变慢的行为相关性最强**，不管那是新的部署版本、某个特定端点，还是某个特定用户群。

不必再手工过滤、逐条查看 trace，Event Deltas 会直接给出驱动延迟差异的关键因素。这让诊断性能回退、定位可能的根因、并把二者在视觉上与受影响的 trace 关联起来都更容易。最终得到的是一种快速、交互式的可观测性数据探索方式，也契合 ClickStack 的核心精神——让用户以最小的力气从「看到现象」走到「获得洞察」。

{{< figure src="/images/posts/clickhouse/blog-0477-faster-root-cause-for-slow-traces-with-clickstack-event-deltas/01-flow.svg" caption="Event Deltas 的归因流程：在密度热力图上框选偏慢的 span 作为离群组，对离群组与正常组各取一份样本，再按属性值在两组间的偏置程度排序输出候选根因。" >}}

## Event Deltas 的独特之处在哪？

许多可观测性平台用机器学习来检测和解释延迟异常，通常是对延迟或其他 KPI 建立随时间变化的模型，并以服务端点、部署版本、客户区域等作为分区键。模型学到正常行为，标出偏离，甚至可能通过找出异常数据中最常见的属性来提示可能的原因。

这些方法对持续监控可以很强大，但存在权衡。它们要求用户预先定义关注范围，需要可观的算力来训练和维护模型，若调参不谨慎还会产生误报。而且它们往往以定时任务而非交互方式运行，因此与 SRE 的实时调查工作流是脱节的。它们对自动告警有效，但不太适合探索式的根因分析——而这恰恰是 Event Deltas 的强项。

> 💡 **译注**：这个区别的实质是「谁来定义问题」。机器学习方案把问题定义成「哪个分区键上的 KPI 偏离了基线」，这需要你在事情发生前就写对分区键和阈值；而一次真实的排障往往是「我知道最近一小时变慢了，但我还不知道该按哪个维度切」。Event Deltas 把这一步交给人的视觉判断（框选异常带），只把「这个区域和其余区域有什么不同」这件机械活自动化，所以在「问题还没被定义清楚」的阶段更好用；反过来，需要无人值守持续盯盘时，仍然是阈值或模型告警更合适。

## 我该怎么用 Event Deltas？

假设一位 SRE 正在排查某个服务的延迟升高。这个例子里我们用基于 OpenTelemetry 的 demo 环境，可在 [play-clickstack.clickhouse.com](https://play-clickstack.clickhouse.com) 访问。假设我们收到告警说支付服务延迟高——可能来自用户反馈，也可能来自传统的阈值告警。

此时我们打开 ClickStack 的界面 **HyperDX**，进入支付服务的 **Traces** 视图。用搜索过滤器把数据集收窄到只包含支付服务最近一天的 trace。

![hyperdx_traces.png](https://clickhouse.com/uploads/hyperdx_traces_e1f401c4cf.png)

默认视图里，trace 以表格呈现，每一行是一个 span。此时与其手工搭可视化去挖出延迟尖峰的原因，我们可以直接切到左侧导航里的 **Event Deltas** 标签页。

![hyperdx_event_deltas.png](https://clickhouse.com/uploads/hyperdx_event_deltas_5621f88387.png)

我们看到的是一张**密度热力图**，展示 span 时长随时间的变化。横轴是时间，纵轴是时长。颜色的深浅默认基于每个桶内 span 的数量（简单计数）：**黄色**区域表示 span 更密集，**蓝色**表示更少。

这个可视化立刻提供了系统行为的三维视图——时长如何随时间变化、落在哪些时长区间、以及这些区间内的密度如何。

![event_deltas_stable_system.png](https://clickhouse.com/uploads/event_deltas_stable_system_bc5a0d0d3c.png)

> 对一个稳定的系统，如上图所示，span 应当集中在一条窄带里。这个系统是否健康，取决于这些延迟是否落在预期范围内。

![event_deltas_problem_system.png](https://clickhouse.com/uploads/event_deltas_problem_system_47bdfd8ad1.png)

反观上面这个例子：虽然系统整体看起来还算稳定——大多数响应时间紧贴着横轴聚成一条带，说明性能总体一致——但能看到有一簇 span 浮在这条带之上。它们代表值得调查的较慢响应。

我们的目标很直接：**这些高延迟事件之间有没有共同的属性？** 如果有，它们就可能指向底层原因。

这正是 **Event Deltas** 的用武之地。我们只需在热力图上围绕那些较慢的 span 画一个包围框来选定关注区域。我们把这些称作**离群组（outliers）**。Event Deltas 随后会找出与这批离群 span 最相关的列和关键值——对比的对象是数据集的其余部分。

![event_deltas_selection.png](https://clickhouse.com/uploads/event_deltas_selection_f3cb128ea3.png)

对每个属性，ClickStack 找出在被选中的离群子集里占比异常高的值。换句话说，如果某个值在较慢的 span 里出现的频率远高于在整个数据集里，它就会被标为显著。在密度图下方，ClickStack 会渲染一组条形图——每个属性一张——展示各值在所选子集上的分布。偏置最强的属性排在最前面，把与异常 span 关系最密切的因素提上台面，并与正常行为区分开。

![event_deltas_example.png](https://clickhouse.com/uploads/event_deltas_example_480d8cdfc4.png)

> Event Deltas 的工作方式是发出两条查询：一条针对选中的离群区域，一条针对正常区域。每条查询都限定在各自的时长范围与时间窗内。随后从两份结果集里各抽样检查一批事件，找出那些取值高度集中在离群组里出现的列。如果你对查询本身感兴趣，可以打开浏览器的开发者工具看到实际发出的查询。

上面这个例子里，`SpanAttributes.app.payment.card_type` 字段浮了出来。Event Deltas 的分析显示：正常组里 **24%** 用 **MasterCard**，而离群组里只有 **1%**；反过来，离群组里 **99%** 用 **Visa**，正常组里则是 **70%**。这说明 Visa 卡类型与高延迟 trace 强相关，而 MasterCard 只出现在正常子集里。

反过来，那些只在正常组里出现的值同样能提供有用线索。这个例子里，错误值「Visa. Cache full」只出现在正常组的 span 里，在离群组里完全不存在。只要这个错误发生，延迟就保持在约 **50 毫秒**以下，说明这种状况其实对应更快的响应，而非延迟升高。

我们可以用这些信息继续深挖：在 Traces 视图里过滤到这些事件子集，检查具体的 trace 来验证假设。

重要的是，Event Deltas 自然地融入了现有的探索式工作流。它不取代常规的调查过程，而是作为一件额外的工具，帮 SRE 和开发者加速分析、更高效地定位问题。

## 如何最好地利用 Event Deltas

对探索可观测性数据的 SRE 来说，Event Deltas 是一件强大的工具，但和任何分析方法一样，效果取决于怎么用。要榨出最大价值，几条简单的实践会有帮助。

### 聚焦单一服务

把分析限制在一个服务之内时，Event Deltas 的效果最好。延迟在不同服务之间可能差异巨大，这会让人更难判断哪些属性真正与离群相关。比如下面这种情况对 Event Deltas 来说就很难分析：

![multiple_services.png](https://clickhouse.com/uploads/multiple_services_a1125f8419.png)

在启用 Event Deltas 之前，先把 span 过滤到延迟分布预期相近的一组上——通常就是单个服务。把目标选在「大范围波动属于异常、而非常态」的区域，你会得到更清晰、更有意义的结果。

### 选一个干净的对照子集

划定关注区域时，尽量让快 span 与慢 span 之间有清晰的分界。这能让 Event Deltas 更准确地判断哪些属性在驱动性能差异。

![single_service.png](https://clickhouse.com/uploads/single_service_1259d4a193.png)

### 确保样本量足够

要让比较有意义，请确保正常组和离群组都含有足够的 span，以反映真实的模式而不是随机噪声。样本太小会放大相关性、产生误导性结果；而更大、更均衡的子集有助于 Event Deltas 揭示真正显著的属性与趋势。

## 近期改进——更灵活

直到最近，Event Deltas 还仅限于用 `Duration` 列作为 y 轴来分析 trace，颜色强度则基于计数，也就是桶内的数量。多数情况下这仍然是最有效的性能数据可视化方式。不过根据用户反馈，我们新增了**自定义 y 轴与颜色强度指标**的能力，为高级分析提供了更多灵活性。

虽然这是高级功能，但已经浮现出若干使用场景。一个常见情形是 trace 里除了标准的 span 时长，还带有与延迟相关的其他列。比如我们的 **[公开 ClickPy demo](https://clickpy.clickhouse.com)**，它为 Python 包提供分析，包含**超过 2 万亿行**数据，并用 OpenTelemetry 链路追踪来捕获和调试用户问题。

应用里的每张图表都会向 ClickHouse 发出多条查询。虽然整体请求时长记录在 duration 列里，我们往往更关心 ClickHouse 自身的响应时间。响应时间高可能说明系统存在临时负载，但也可能指向某些始终较慢的查询。

`SpanAttributes` map 里的 `db.response_time_ms` 字段存放了查询响应时间。现在我们可以直接修改密度热力图上方的表达式来调整 Event Deltas 的 `value` 列。为了分析这个字符串值，我们把它转换成 `UInt64`，从而让 Event Deltas 分析响应时间而不是 span 时长。

![custom_event_deltas.png](https://clickhouse.com/uploads/custom_event_deltas_3bef4a03e6.png)

在得到的可视化里，我们能清楚看到周期性的高延迟簇。和之前一样，我们可以选中这些区域做 Event Deltas 分析，找出是哪些属性造成了这种模式。

![custom_event_deltas_columns.png](https://clickhouse.com/uploads/custom_event_deltas_columns_472c53124f.png)

从分析结果可以清楚看出，造成这些高延迟的是某一类特定的查询，与可视化 `getPackageRanking` 相关——它计算某个包在 Python 生态里按总下载量的排名。

基于计数的颜色强度是默认也最直观的 span 可视化方式，但如果用其他聚合指标来确定密度，可以揭示性能的其它维度。用 `status_code`、`request_size_bytes`、`cpu_time_ms` 或 `query_cost` 这类字段作为颜色强度，可以在延迟之外凸显错误频率、负载大小、资源使用或查询复杂度。选对指标能让 Event Deltas 不再局限于原始计数，从而在 trace 数据里挖掘更深的关联。

> 重要：颜色强度列必须是一个聚合函数。例如 `avg`、`sum`、`max`、`quantile`，甚至像 `countDistinct(field)` 这样的自定义表达式。

![custom_density_event_deltas.png](https://clickhouse.com/uploads/custom_density_event_deltas_3f03425028.png)

这个例子里，我们分析 ClickPy 的 span，看整体 span 时长（可视化加载所需的时间）是否与数据库响应时间相关。用 `Duration` 作 y 轴、`db.response_time_ms` 作颜色强度，很快就能看出较慢的可视化对应更高的数据库延迟——表现为上侧桶里更强的颜色。这就把矛头指向数据库是变慢的可疑来源，让我们能把分析聚焦到特定查询上，而不是去查无关的原因。

## 结论

本文梳理了 Event Deltas 背后的动机、它解决的问题，以及它如何为可观测性数据中的性能回退提供一条更快、更直观的根因定位路径。我们讲了如何有效使用它、分析时的最佳实践，并介绍了让它比以往更灵活的近期改进。Event Deltas 是 SRE 调查工作流里一件有用的工具——帮团队快速从识别离群走到理解成因，并采取措施解决。

## 总结

1. **Event Deltas 是「对比」而不是「预测」**：它不训练模型，只把你圈出的离群组与其余数据做属性分布比对，靠偏置强度排序给出候选根因，因此无需预热、无需调参、也不会产生告警噪声。
2. **读图先看反例**：只在正常组出现的值同样重要——像「Visa. Cache full」这种错误反而对应更快的响应，误读它会让你去优化一个不存在的问题。
3. **三条前提缺一不可**：单一服务（否则延迟分布本身就混杂）、清晰的快慢分界（否则离群组定义不准）、足够的样本量（否则相关性被噪声放大）。
4. **y 轴与颜色强度可自定义后，工具的用途从「查延迟」扩展到「查任意 KPI 的归因」**：把 y 轴换成 `db.response_time_ms` 就能区分「系统临时负载」和「某类查询一直慢」。
5. **容易踩的坑**：颜色强度必须是聚合函数；把不同服务混在一起分析、或把离群框画得太宽，都会让结果看起来「有结论」但其实是伪相关。
6. **定位不等于修复**：Event Deltas 给的是线索（哪些属性与慢相关），最终仍要回到具体 trace 上验证假设——它加速的是调查，不是替代判断。
