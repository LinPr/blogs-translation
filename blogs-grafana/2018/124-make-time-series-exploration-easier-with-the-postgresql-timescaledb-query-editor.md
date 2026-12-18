# 用 PostgreSQL/TimescaleDB 查询编辑器让时序探索更轻松

> 原文标题：Make time-series exploration easier with the PostgreSQL/TimescaleDB query editor
> 原文链接：https://grafana.com/blog/make-time-series-exploration-easier-with-the-postgresql-timescaledb-query-editor/
> 发布日期：2018-10-16
> 原文作者：Timescale 的 Sven Klemm 与 Diana Hsieh

---

## 核心要点

- Grafana **v5.3** 为 PostgreSQL 数据源带来了可视化查询编辑器，此前用户必须**手写 SQL** 才能查数据。
- 编辑器的核心价值是**可发现性**：下拉菜单 + 表名列名的上下文感知建议，让不熟悉 schema 的人也能探索数据。
- `$__timeFilter` 把时间选择器的范围填进 `WHERE`，`$__interval` 随所选时间范围变化，`$__timeGroup` 则展开成 TimescaleDB 的 `time_bucket()`。
- 补洞（gap filling）由 `time()` 函数的第二个参数、即 `$__timeGroup()` 的第三个参数控制；`previous` 模式不会拉取所选范围之前的值。
- 堆叠图必须开启补洞，否则堆叠无法正确渲染；而补大量数据点时要先想清楚一次查询会拉回多少点。
- 查询编辑器与 SQL 编辑器共存：可以用 JOIN 把时序数据和关系型元数据关联起来，再用模板变量把过滤权交给业务方。

## 导读

这篇文章回答的是「Grafana 里查 PostgreSQL 到底该手写 SQL 还是点 UI」。结论是两者都要，而且 UI 生成的查询本身就是一条可继续改写的完整 SQL。文章由 TimescaleDB 的两位工程师撰写，先讲了他们为什么给 Grafana 贡献 PostgreSQL 数据源和查询编辑器——用户把指标存进 TimescaleDB 后，想用完整 SQL 做更有价值的分析，并把这个结果通过动态 dashboard 分享给整个组织。然后是六组具体用法：基础时序查询、聚合、窗口函数、JOIN、TimescaleDB 专有函数、补洞，加上模板变量。读完你能判断自己的场景该用哪一层能力，以及几个容易踩的坑。

---

Grafana、PostgreSQL 与 Timescale 的 logo

Grafana v5.3 为 [PostgreSQL 数据源](https://grafana.com/docs/features/datasources/postgres/?pg=make-time-series-exploration-easier-with-the-postgresql-timescaledb-query-editor&plcmt=in-text)带来了新的可视化查询编辑器。这个查询编辑器通过改善 PostgreSQL 中数据的可发现性，让用户更容易探索时序数据。用户可以用下拉菜单配合有效的选项来构造查询，用宏来表达时序特有的功能，全程不需要对数据库 schema 或 SQL 语言有深入了解。在 Grafana v5.3 之前，用户必须手写 SQL 查询才能取数据。把查询编辑器的易用性与完整 SQL 的能力结合起来，用户就能在 Grafana 里生成动态的 dashboard 与可视化。

查询编辑器与 PostgreSQL 数据源都是 TimescaleDB 的工程师贡献给开源 Grafana 社区的。在这篇文章里，我们会讲讲为什么决定为 PostgreSQL（以及 TimescaleDB）做一个与 Grafana 的一流集成，并概览查询编辑器现在带来的新能力。

## 构建一套开源可视化栈

[TimescaleDB](http://bit.ly/2IeOwEy) 是一个由 PostgreSQL 驱动的开源时序数据库。我们利用 PostgreSQL 的可扩展性，提供一个能扩展到时序数据规模的数据库，同时不牺牲关系型数据库的灵活性与表达力。我们的用户覆盖了很广的场景，包括 IoT、DevOps 与 Web 应用。在与用户打交道的过程中我们意识到，有时序需求的用户同样稳定地有可视化需求，无论他们身处哪个行业。这些可视化的性质往往不同——有些是在给终端用户做自定义可视化 dashboard，另一些则是把可视化工具接到自己的 TimescaleDB 实例上，用来在内部分析与共享运维数据。

具体到 DevOps 监控这个场景，TimescaleDB 是[存储长期指标](https://blog.timescale.com/sql-nosql-data-storage-for-prometheus-devops-monitoring-postgresql-timescaledb-time-series-3cde27fd1e07)的一个有吸引力的选项，因为它能处理复杂的数据 schema 与查询。我们发现，选择把指标存进 TimescaleDB 的 DBA 和 SRE 很快就意识到，他们可以用完整 SQL 跑出更有意思的分析，而这些洞察对整个组织都有价值（例如资源分配、容量规划、内部计费/成本核算）。他们想用动态 dashboard 把这些洞察分享出去，让不同业务单元都能访问。

下图示意一次查询从 UI 选择到数据库执行、再回到面板的完整路径：

![用户在 UI 里点选，宏把时间范围和分桶策略填进 SQL，最终仍是一条完整查询打到 PostgreSQL/TimescaleDB，返回的序列再交给面板渲染。](/images/posts/grafana/124-make-time-series-exploration-easier-with-the-postgresql-timescaledb-query-editor/01-macro-flow.svg)

这个来龙去脉最终激励我们投入时间，为现有的 PostgreSQL 数据源加上 TimescaleDB 兼容性，并为 Grafana 构建 PostgreSQL 查询编辑器。我们注意到 Grafana 正迅速成为监控场景事实上的可视化工具首选。作为开源软件的坚定支持者、同时自身也是开源方案，我们把对 Grafana 的贡献视为对建设活跃开源社区的持续承诺。

## 使用 Grafana 的 PostgreSQL 查询编辑器

[PostgreSQL 查询编辑器](https://grafana.com/docs/features/datasources/postgres/?pg=make-time-series-exploration-easier-with-the-postgresql-timescaledb-query-editor&plcmt=in-text#query-editor)为把 PostgreSQL 作为数据源接入的 Grafana 用户提供了更好的体验。它提供了一个模板，让用户基于它构造 SQL 查询，并对表名与列名给出上下文感知的建议。最终，查询编辑器让那些并不熟悉数据库 schema 的用户也能更容易地探索列与值。

### 构造查询以识别随时间变化的趋势

在 Grafana v5.3 里，当你编辑已有数据源或新建 PostgreSQL 数据源时会看到这个新的查询编辑器。新建图表时，查询编辑器会用一条有效的示例查询开局（如果存在的话）。然后你可以基于这个示例修改成自己需要的。

上手查询编辑器的一个好起点，是构造一条把时序画出来的简单查询。在下面的图里，查询编辑器从 `devops` 表中选出了 `cpu_utilization` 这条时序。`$__timeFilter` 宏会生成把右上角时间选择器的日期填进去的查询，从而实现基于时间范围的动态可视化。

### 用聚合函数识别趋势

画时序时，把数据聚合进时间桶往往很有用。这些聚合通过把原始数据归并成更高层的聚合值，帮助识别随时间变化的趋势。例如，你可能想把按月的原始数据按天求平均，得到更平滑的趋势线；或者统计非数值数据的出现次数。

下面的视频演示了如何用聚合函数修改上面的示例查询，把整年采集的数据按天分桶，得到更平滑的趋势线。有一点需要注意：`time()` 函数里的 `$__interval` 是一个特殊变量，会随你选择的时间范围变化。如果你采集的数据量很大，跑这些查询时一定要考虑会拉回多少个数据点。

*（原文此处内嵌一段操作录像，静态译文无法播放；演示的内容见上文描述。）*

另一种情况是数据本身不是数值型的。在下面的查询里，我们把示例查询改成从另一张包含 usage 指标的表取数。不过 usage 指标是以字符串类型存储的，不同的用户请求对应不同的字符串值。在这个例子里，我们想统计随时间推移任意用户注册的次数。

*（原文此处内嵌一段操作录像，静态译文无法播放；演示的内容见上文描述。）*

### 用窗口函数在时间窗口上做计算

查询编辑器也支持窗口函数，包括 increase、rate、sum 与移动平均。在下面的例子里，我们在前一个例子的基础上加上了 `increase()` 窗口函数。这是一个工具函数，相比用纯 SQL 写公式计算，它让表达「在某个时间窗口上的增量」更容易。该函数接收 `GROUP BY` 子句中指定的时间桶，并计算我们要画的指标在那个指定窗口上的增量。我们演示了窗口函数如何在 24 小时区间上计算 `increase()`，以及当我们把时间区间改成 10 分钟时它如何变化。

*（原文此处内嵌一段操作录像，静态译文无法播放；演示的内容见上文描述。）*

### 把 SQL 与查询编辑器结合，构造复杂查询

除了可视化查询编辑器，Grafana 依然支持写原生 SQL 查询。你可以把查询编辑器生成的查询当成跳板，去调整原生 SQL。用 SQL，你可以通过 JOIN 把时序数据与关系型元数据或其他时序数据关联起来。

在下面的例子里，我们演示如何用 JOIN 把 usage 指标查询与关系型元数据结合起来。在这个例子中，我们按国家分组统计用户注册。不过用户来自哪个国家存在另一张关系表里。**通过连接这两个数据集，你现在可以按合适的关系型元数据来过滤时序结果。**

*（原文此处内嵌一段操作录像，静态译文无法播放；演示的内容见上文描述。）*

### 利用 TimescaleDB 的内置函数

虽然查询编辑器和 SQL 编辑器界面都能与 PostgreSQL 配合，但当 TimescaleDB 在 Grafana 中启用、并正确安装在 PostgreSQL 上时，它们也会利用时序专用函数。你可以用这些函数更轻松地操作时序数据。在下面的例子里，我们演示了 `$__timeGroup` 宏如何自动生成一条利用 TimescaleDB 函数 `time_bucket()` 的查询。然后你可以用 `time_bucket()` 只改一个桶参数就把数据按任意时间区间分组。其他 TimescaleDB 函数同样可用，你可以在[这里](http://bit.ly/2xKKRJQ)探索这些选项。

*（原文此处内嵌一段操作录像，静态译文无法播放；演示的内容见上文描述。）*

### 用补洞功能填补数据缺口

取决于你想展示的图类型，有时你可能需要填补数据中的缺口。在下面的例子里，我们把 CPU 利用率查询放大，以柱状图的形式展示更细粒度的 CPU 利用率指标。你会注意到数据里有很多缺口，导致柱状图里出现空白。`GROUP BY` 子句里的 `time()` 函数有两个参数：第一个指定把时序分桶的时间区间，第二个指定用什么值填补缺口。这个函数使用 `$__timeGroup()` 宏，你也可以在原生 SQL 查询里用它，第三个参数就是填充模式。在下面的例子里，我们选了 `previous`，即用上一次观测到的值填补缺口。要注意一个前提：如果上一个值不在所选时间范围内，它就不会被取到。下面的例子里你也能观察到这个现象。还要注意，如果你要构建堆叠图，同样需要利用这个补洞功能，否则堆叠无法正确渲染。

*（原文此处内嵌一段操作录像，静态译文无法播放；演示的内容见上文描述。）*

> 💡 **译注**：补洞这件事看起来只是「让图好看一点」，实际关系到能否信任图。原始数据在某个时间桶里没有点时，Grafana 默认会把它当空值跳过，于是柱状图出现断口、折线被直接连起来——两种画法对「那段时间到底有没有数据」的暗示完全相反。`previous` 模式用的是前值保持（last-observation-carried-forward），适合计数器类指标；而它对「所选范围之外」无效这一点，意味着你把时间范围缩到缺口之后，图会突然变得坑坑洼洼。堆叠图必须补洞则是另一个层面的原因：堆叠是对同一时间点上各序列求和，任一序列缺值都会让整列高度算错。

### 在组织内共享可配置的 dashboard

Grafana 支持定义模板变量来驱动下拉选择。在下面的例子里，我们创建了一个拉取 `request_type` 列取值的模板变量。这个模板变量在左上角显示为一个下拉菜单。我们把 request\_type 变量插进了查询的 `WHERE` 子句，从而让 Grafana 用下拉菜单里选中的值动态填充 `WHERE` 子句。你可以把这张用户请求类型的 dashboard 分享给业务部门，让他们按自己最关心的请求类型过滤结果，而完全不用改动 Grafana 里的查询本身。

## 下一步

总结一下，我们既分享了向 Grafana 贡献 PostgreSQL/TimescaleDB 集成的动机，也给出了具体例子说明新查询编辑器如何让在 Grafana 里构建 dashboard 更轻松。Grafana 和 TimescaleDB 都可以作为开源软件免费下载，我们非常希望你去试试两者，并告诉我们你的想法。

如果你准备开始，请下载 TimescaleDB（[安装说明](http://bit.ly/2xyjZgX)）和 Grafana（[安装说明](https://grafana.com/docs/installation/?pg=make-time-series-exploration-easier-with-the-postgresql-timescaledb-query-editor&plcmt=in-text)）。

想了解更多关于新查询编辑器的信息，可以看最近的 [Grafana v5.3 发布说明](https://grafana.com/blog/2018/10/10/grafana-v5.3-released/?pg=make-time-series-exploration-easier-with-the-postgresql-timescaledb-query-editor&plcmt=in-text)，并从[官网](https://grafana.com/?pg=make-time-series-exploration-easier-with-the-postgresql-timescaledb-query-editor&plcmt=in-text)了解更多。想深入了解 TimescaleDB，可以看我们的[官网](http://bit.ly/2OPtNd1)、[文档](http://bit.ly/2xDt0Fv)和 [GitHub](https://github.com/timescale/timescaledb)。如果你对时序数据管理与分析感兴趣，可以注册我们 2018 年 10 月 23 日的[网络研讨会](https://register.gotowebinar.com/register/1767014535607994891)。我们也是明年 2 月 [GrafanaCon LA](https://www.grafanacon.org/) 的赞助方，希望在那里见到你！

## 总结

- 查询编辑器不是「不写 SQL 的替代品」，而是 SQL 的生成器：它产出的仍是一条可继续手工改写的完整查询，宏（`$__timeFilter`、`$__interval`、`$__timeGroup`）是唯一被替换的部分。
- 三个宏各有分工：`$__timeFilter` 负责时间范围过滤，`$__interval` 负责随缩放变化的粒度，`$__timeGroup` 负责分桶并映射到 TimescaleDB 的 `time_bucket()`。
- 补洞（`previous`）有明确边界——不拉取所选时间范围之外的前值，也不该被当成「数据是真的存在」；堆叠图则必须开启补洞，否则高度算错。
- 数据量大时最该先问的是「一次查询会拉回多少点」：`$__interval` 随范围变化，长时间范围 + 小粒度会直接打爆数据库和浏览器。
- TimescaleDB 专有函数只在数据源里显式启用 TimescaleDB 且数据库侧装好后才生效；否则同一套 UI 退化成普通 PostgreSQL 语义。
- 模板变量是把 dashboard 分享给业务方的关键：把过滤列做成变量插进 `WHERE`，业务方自己筛，查询逻辑不用改。
