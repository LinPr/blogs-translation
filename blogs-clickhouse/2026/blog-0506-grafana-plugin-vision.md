# 我们对 ClickHouse Grafana 插件的构想

> 原文标题：Our vision for the ClickHouse Grafana plugin
> 原文链接：https://clickhouse.com/blog/grafana-plugin-vision
> 发布日期：2026-04-15
> 原文作者：Alex Fedotyev

---

## 核心要点

- ClickHouse 把 Grafana 与 ClickStack 视作可观测性体验的两条并行路线：ClickStack 面向想要原生 ClickHouse 界面的团队，Grafana 面向已经标准化在 Grafana 上的组织。
- 当前插件最大的痛点是**要求用户写 SQL**；官方目标是让用户不需要了解 schema 就能开始用，借鉴 ClickStack 的经验回填到插件里。
- 近期方向包括：日志详情里的 `+`/`-` 即时过滤、按 OTel 语义分组属性、SQL 模式下自动生成日志量直方图、免 SQL 的仪表盘变量编辑器、基于 OTel 数据的部署与 K8s 事件 annotation。
- 中期方向是「先搜索、需要时再写 SQL」：搜索框 + 过滤条件胶囊，底层用 ClickHouse 的 `hasToken()` 在全文本索引列上搜索，可一键「Edit as SQL」回到原生编辑器。
- 规划中的开箱即用仪表盘覆盖 logs 与 traces 场景（按严重级别的日志量、RED 指标、服务依赖图、top spans），目标是「从数据摄取到可用仪表盘以分钟计，而不是小时计」。
- 文中明确声明：这些是探索与原型，**不是已承诺的路线图**。

## 导读

这是一篇产品构想文，回答的是「ClickHouse 官方会怎么改自家 Grafana 插件」。文章先给出判断依据：Grafana 生态成熟、工程师已经熟悉、组织已经在跑，所以值得把插件做成一等公民；而插件当前的门槛在于「你得会写 SQL」。

接下来它按「近期 / 更远」两层展开，每一条都配了原型截图或动图：即时过滤、属性分组、SQL 模式的直方图、变量编辑器、annotation 预设、跨数据源保留过滤条件，以及搜索优先的查询模式、开箱即用仪表盘、免 SQL 的指标浏览。最后三条更远的设想——双向 SQL 解析、逐用户查询身份、AI 辅助查询——说明了插件想从「能连上」走到「真正懂你的查询」。需要注意全文是愿景而非承诺，读的时候要区分「已验证的原型」和「还在探索的方向」。

---

## TL;DR

我们认为 ClickHouse 与 Grafana 的组合是 ClickHouse 可观测性体验的关键一环。本文探讨我们如何投入这个插件，以及让它更强、更易用的构想。

ClickHouse 已经成为越来越多可观测性与实时分析部署背后的引擎。团队选择它，是因为它能处理数十亿行日志、数百万条 trace、规模化的时间序列，而不会让预算爆掉或让查询性能崩塌。

我们给用户自由，让他们按自己的方式消费可观测性数据，Grafana 与 ClickStack 是两个强大的选项。ClickStack 聚焦丰富、探索式的体验，适合想要原生 ClickHouse 界面的团队。而 Grafana 天然融入既有生态：工程师已经会用它，组织已经在跑它，它擅长把多个来源的数据汇聚到单一视图里。无论是出于熟悉度、标准化，还是统一多种信号的需要，我们都在可观测性与分析两类场景里广泛看到这一组合。

采用情况一直很强劲，并且随着更多团队用 ClickHouse + Grafana 做可观测性与分析而持续增长。

同时我们也认识到，当前的体验可能有些棘手，尤其是插件要求用户写 SQL 的地方。在 ClickStack 里，这些复杂性大部分被抽象掉了，用户无需深入理解 schema 就能探索数据。我们从那段经历中学到很多，现在的目标是把这些经验带回 [Grafana 插件](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/)，让它比以往更容易上手，并确保每位用户第一天就能产出价值。

构想已经成型，重点就是让插件比以往更好用。下面是它在实践中可能的样子。

*这些想法反映的是我们一直在探索和做原型的方向，而非已经确定或承诺的路线图。其中很多工作已经过测试，但我们仍处在实验阶段，并积极寻求反馈。请把它看作我们对插件可能走向的前瞻视角，而不是最终计划。*

## 今天就上手

想看看 ClickHouse 在你自己的数据上跑起来是什么样？几分钟就能在 ClickHouse Cloud 上开始，并获赠 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=o11y&loc=blog-cta-379-get-started-today-sign-up&utm_blogctaid=379)

## 真正原生的 Grafana 体验 {#a_truly_native_grafana_experience}

Grafana 为插件暴露了一整套丰富的内建能力——点击过滤（click-to-filter）、属性集合、日志量直方图、带智能变量与 annotation 的仪表盘。

但这些特性只有在插件声明支持之后，才会被激活并对最终用户可用。

当前 ClickStack 插件并未暴露全部可用能力。因此我们的优先事项是：开始逐一梳理并实现每一个相关接口，让 ClickHouse 插件能交付真正一等公民、深度集成的 Grafana 体验。

> 💡 **译注**：原文此处写的是「ClickStack 插件」，从上下文看应当指 ClickHouse 插件——ClickStack 本身就是注册在 Grafana 里的 ClickHouse 数据源插件。这个措辞上的混用也恰好说明了两者共用一个代码基座：Grafana 插件的接口能力补齐后，ClickStack 那边同样受益。

那么这在实践中意味着什么？

### 从日志详情即时过滤

事故排查时，你正在看某条日志。你看到 `ServiceName: payment-gateway`。你不需要跳到查询构建器手动加过滤条件——只要点一下该字段旁的「+」图标。搞定，查询立即更新，数据被过滤到该服务。同样地，点「-」可以排除该服务的数据集。选中日志正文里的文本，点「line contains filter」，就会追加一个全文搜索。

结果是一种不用跟 UI 较劲的体验：用户可以顺滑地切片与过滤数据，加速事故调查。

![Grafana 插件——从日志详情即时过滤](https://clickhouse.com/uploads/grafana_plugin_apr2026_image8_1306f956d5.png)

### 结构化属性展示

OpenTelemetry 的日志和 trace 都可以在 resource、log、span 和 scope 属性上携带 40 多个字段，但今天它们只是显示成一个扁平列表。我们正在探索引入更清晰的视觉分隔，按类别对属性分组，以更好反映 OTel 数据的结构。目标是让字段更容易定位——不必无尽地扫视，而是快速找到你需要的。

![Grafana 插件——属性按 OTel 语义分组](https://clickhouse.com/uploads/grafana_plugin_apr2026_image6_39fe9afb73.png)

### SQL 模式下的自动日志量直方图

日志量直方图目前在查询构建器模式下已经可用，它也应该对原生 SQL 查询生效。只要配置了 OTel 列，即使插件无法解析你的自定义 SQL，它也能按严重级别自动生成日志量分布。你不需要为日志搜索额外再写一条聚合查询。

![Grafana 插件——SQL 模式的日志量直方图](https://clickhouse.com/uploads/grafana_plugin_apr2026_image2_15f31221a3.png)

### 更聪明的仪表盘变量

今天，[变量编辑器](https://grafana.com/docs/grafana/latest/visualizations/dashboards/variables/)要求写原生 SQL 来填充仪表盘下拉框——你必须事先知道确切的数据库、表和列名。我们打算用一个引导式编辑器改进它，由编辑器帮你生成 SQL。

选择一种变量类型即可动态生成查询。你可以从列出数据库、表、列，或取某列的去重值中选择。也可以使用预置的 OTel 预设，比如服务名或日志级别。级联下拉让你能从数据库一路导航到具体列，而不必记住 schema。选中某一列会取其去重值作为变量选项，于是「数据库 → 表 → 列 → 值」这条流程无需接触任何 SQL 即可完成。

![Grafana 插件——引导式变量编辑器](https://clickhouse.com/uploads/grafana_plugin_apr2026_image10_d5110f5f7a.png)

### Annotations——从 OTel 数据中取部署与 K8s 事件

Grafana annotation 在时间序列面板上显示为垂直标记——在把变更与展示趋势 KPI 的图表做关联时很有用。今天，多数团队通过 CI/CD webhook 或手动调用 API 来设置它们，并从一张辅助数据库里填充单个事件。

有了 OTel 数据，这一切就不必要了。你的 trace 和日志已经携带 `ResourceAttributes['service.version']` 和 `ResourceAttributes['container.image.tag']`。一条 SQL annotation 查询就能检测这些值何时变化——把部署与回滚作为标记呈现在仪表盘上，且完全来自服务本来就在发出的数据。不需要任何外部集成。

类似地，由 OTel collector 摄取的 Kubernetes 事件（Pod 重启、OOM kill、扩缩容事件）天然就是带时间戳的离散事件。它们用一个简单的 `WHERE` 过滤就能直接映射成 annotation。

![Grafana 插件——从 OTel 数据派生的 annotation](https://clickhouse.com/uploads/grafana_plugin_apr2026_image3_870815399b.png)

我们正在研究把 annotation 预设带进编辑器的方案——只要选「变更检测」或「K8s 生命周期事件」，就能得到一条可用的查询，无需写 SQL。对于属性变更检测，插件可以自动完成 diff：你只写一条按时间取服务版本的简单 SELECT，只有真正的状态跃迁才会变成 annotation 标记。自定义 SQL annotation 则照旧可用。

![Grafana 插件——annotation 预设](https://clickhouse.com/uploads/grafana_plugin_apr2026_image5_f9636d56b0.png)

### 跨数据源保留过滤条件

今天在 Explore 里切换数据源，往往意味着丢掉你正在用的上下文。花时间搭起来的过滤条件、筛选条件和细化条件都得从头重建，拖慢调查节奏、打断你的思路。

理想情况下，我们希望切换时保留这些上下文，让过滤条件自动带过去——这样你就不必重建查询就能继续分析，跨数据源探索会更快、干扰更小。

这些单独拿出来都不算突破性——它们只是用户期待的标准行为。而这正是重点。体验应当让人感到熟悉，而不是需要一段学习曲线。

## 先搜索，需要时再写 SQL {#search_first_sql_when_you_need_it}

当前的查询构建器是为最大灵活性设计的——任意数据库、任意表、任意列、任意查询类型。对一个通用 SQL 数据源来说这是正确的默认值，但它有代价：它迫使用户每次打开 Explore 都必须知道、或反复重新发现 schema，哪怕只是做搜索日志这样简单的任务。

为了让它更简单，我们正在试验一种从搜索栏起步的紧凑查询模式。类似 ClickStack，它让用户能自然地搜索日志而不必写 SQL，使初次体验更直观，也免去了事先理解底层 schema 的必要。

![Grafana 插件——新的搜索优先查询模式原型](https://clickhouse.com/uploads/grafana_plugin_apr2026_image1_a8dc37d276.gif)

*我们目前针对新搜索行为的原型。*

选中数据源后，会呈现一个收缩到核心要素的新编辑器，带一个搜索栏和若干过滤条件胶囊。只要输入搜索词、回车。底层它会用 ClickHouse 的 `hasToken()` 函数，该函数针对索引列上的全文搜索做了优化，能在数秒内搜索数十亿行日志。分面会以紧凑列表的形式出现，并对列名、运算符和值提供自动补全搜索。

需要自定义排序或条数限制？点一下齿轮图标。

想看生成的 SQL？展开预览。

想要完全控制？「Edit as SQL」会把当前查询预填进原生编辑器，直接放你进去。

主题很简单：常见路径简单直观，更进阶的工作流也近在手边。什么都没有被藏起来，只是在你需要之前先让开。

沿着这个主题，今天在 Explore 里选择和使用数据源也带来了不必要的摩擦。用户必须指定自己查的是日志还是 trace，尽管一个数据源本可以同时支持两者。而在多数情况下，用户查的是同一类数据。这多出一个重复步骤，拖慢探索。

为简化这一点，我们计划推出单表数据源模式。把一个数据源配置到一张存日志的表上，打开 Explore 就直接进入日志搜索体验，不再需要模式选择器或表选择器。只要打开 Explore、选中数据源，就能开始搜索与分析。

> 💡 **译注**：`hasToken()` 之所以快，是因为它不是 `LIKE '%token%'` 那种逐字节扫描，而是依赖 token bloom filter（`tokenbf_v1` / `ngrambf_v1` 跳数索引）在 granule 级别直接跳过「一定不含这个词」的数据块。这也是为什么这种「搜索优先」模式必须由数据源来决定表结构——没有对应的索引列，搜索栏再漂亮也只能退化成全表扫描。文中「先配置 OTel 列」的措辞，实际就是在要求这条索引链路成立。

## 开箱即用的仪表盘 {#out_of_the_box_dashboards}

今天，如果你部署了[带 ClickHouse exporter 的 OpenTelemetry Collector](https://clickhouse.com/docs/use-cases/observability/clickstack/ingesting-data/opentelemetry)，数据会落到 ClickHouse，但你还得在 Grafana 里从零搭仪表盘。为了让上手体验更简单，我们计划为 OpenTelemetry 与 Kubernetes 可观测性场景发布开箱即用的仪表盘，它们应当能在标准 schema 上直接工作。

![Grafana 插件——开箱即用的日志仪表盘](https://clickhouse.com/uploads/grafana_plugin_apr2026_image7_d1806d97b0.png)

首批应当覆盖核心可观测性工作流：一张日志仪表盘，展示按严重级别的日志量以及按服务的拆分；一张 trace 仪表盘，含耗时分布、服务依赖图、按服务的 RED 指标（请求速率、错误率、耗时）以及对 top spans 的可见性。仪表盘还会示范变量与 annotation 的用法。

![Grafana 插件——开箱即用的 trace 仪表盘](https://clickhouse.com/uploads/grafana_plugin_apr2026_image4_67b76c885a.png)

目标是：一个为可观测性部署 ClickHouse 的团队，应当能在几分钟——而不是几小时——内从数据摄取走到可用的仪表盘，用户只需在配置数据源时导入自己关心的仪表盘。

## 无需原生 SQL 的指标探索 {#metrics_exploration_without_raw_sql}

ClickHouse 的 OpenTelemetry exporter 已经支持从 OTel agent 和 Kubernetes 摄取 CPU 使用率、内存、网络 I/O 以及其他基础设施信号等指标。

挑战在于，在 Grafana 里可视化探索这些数据往往需要手写 SQL 聚合查询，这不是用户从指标原生（metrics-native）数据源那里期待得到的体验。

类似 ClickStack 提供原生查询构建器、让用户不必写复杂 SQL，我们希望把同样的体验带进 Grafana。这个紧凑的指标构建器让用户选择表类型、挑选指标、选择聚合方式，并添加分组维度。对于 `ResourceAttributes` 这类 OTel Map 列，选中它可能会打开一个 key 选择器，让你下钻到 `k8s.namespace.name` 或 `host.name` 之类的字段，而无需写方括号语法。

最终意图是：你的基础设施与运行时指标可以像在任何 metrics-first 工具里那样被探索，而不必另外维护一套系统来查询它们。

## 更远的展望 {#looking_further_ahead}

以上是我们力争在近期交付的改动。再往前看一些，我们在探索几个方向：

### 双向 SQL 解析

今天，查询构建器会为你生成 SQL，但这条流是单向的。如果你编辑了那段 SQL，就没法带着这些改动切回构建器。这指向一个更深层的限制：系统并没有真正理解查询本身。

通过引入真正的 SQL 解析器并构建完整的 AST，我们能突破这个限制。你可以从 runbook 里粘贴一条查询，让它自动翻译成过滤条件胶囊与日志量直方图，并在构建器与编辑器之间自由切换而不丢失工作，因为查询在双向都被完整理解了。

### 逐用户查询身份

今天，每条 Grafana 查询都以数据源配置的 ClickHouse 用户身份运行。这让细粒度访问控制难以强制执行，团队往往被迫按团队建多个数据源，在那个层面管理访问权限，很快就会变得难以扩展与治理。

有了 JWT 转发，每条查询都会携带 Grafana 用户的身份。这让审计追踪、按用户的查询成本核算，以及基于「谁真正在跑这条查询」的行级访问控制成为可能——让访问与可见性对齐真实用户上下文，而不是共享凭据。

### AI 辅助的查询构建

LLM 已经越来越会写 ClickHouse SQL，而 ClickHouse 也有帮助它们理解你 schema 的工具。我们正在探索一种对话式模式：你描述想看到什么，就得到一条可用的查询——并具备你表、列与数据模型的完整上下文。

## **我们想听到你的反馈** {#we_want_to_hear_from_you}

无论你是用 ClickHouse + Grafana 做可观测性、实时分析，还是两者兼有，我们都希望听到你对这个方向的反馈。哪些打动了你？缺了什么？在你的场景里哪里还不够？什么能让你的团队体验更好？

[分享你的 ClickHouse + Grafana 反馈](https://clickhouse.com/clickhouse/graphana-plugin-interest)

---

## 总结

- **两条路线并行，不互相替代。** ClickStack 卖的是原生 ClickHouse 探索体验，Grafana 插件卖的是「融入你已有的生态」。插件要赢，靠的不是重造界面，而是把 Grafana 已有的能力（click-to-filter、annotation、变量）全部接上。
- **门槛就是 SQL。** 全文几乎所有近期改动都在做同一件事：把「你得知 schema、你得写 SQL」这个前提去掉，同时保留一条随时可退回原生 SQL 的通道（「Edit as SQL」、SQL 预览）。
- **搜索优先模式的性能前提是索引。** `hasToken()` 依赖 token/ngram 跳数索引；没有索引列，这个界面就只是个更好看的全表扫描。
- **开箱即用仪表盘是降低上手成本的最短路径。** 相比改编辑器，先让标准 OTel schema 上「导入即可看」，对「几分钟到可用仪表盘」这个目标更直接。
- **更远的三条（双向 SQL 解析 / JWT 逐用户身份 / AI 辅助）指向同一个方向**：让插件真正理解查询语义与用户身份，而不只是把 SQL 转发给 ClickHouse。前者解决 builder 与 editor 割裂，后者解决共享凭据带来的治理难题。
- **务必记住这是愿景。** 文中明确写了「不是已承诺的路线图」，大部分还在实验阶段；读这些能力时不要当成已有功能。
