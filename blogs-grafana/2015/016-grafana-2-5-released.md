# Grafana 2.5 发布

> 原文标题：Grafana 2.5 Released
> 原文链接：https://grafana.com/blog/grafana-2-5-released/
> 发布日期：2015-10-29

---

## 核心要点

- Elasticsearch 从「能连」升级为功能完整的查询编辑器：支持 Count/Avg/Min/Max/Sum、Percentiles、Std Dev 等聚合，按多 terms/filters 分组（如按 Avg @value 取 Top 5），带字段名自动补全、按时间模式只查相关索引、alias patterns 生成短 series 名。
- 新增两个官方数据源：CloudWatch（指标名 / namespace / dimension 自动补全、支持 templating 查询）与 Prometheus。
- 引入内置的 `-- Mixed --` 数据源，把数据源从 panel 级下移到 query 级——同一张 Graph 上可以并排画不同 Graphite server 的指标，或把 Elasticsearch 数据与 Prometheus 数据混画，自定义插件同样适用。
- 新 timepicker 支持 `Today`、`The day so far`、`This day last week` 等相对区间，并修好了 UTC 模式下的日历选择；代价是不再支持旧版的自定义 quick ranges。
- Organization 管理员可以通过邮件或邀请链接邀请用户，被邀请人自助注册后自动加入该 org，注册流程可选带邮箱验证步骤。
- 破坏性变更：数据源插件 API 有改动，使用自定义插件的实例必须先确认插件已更新再升级。

## 导读

这篇是 Grafana 2.5 的发布公告，回答的是「这一版让 Grafana 从什么变成了什么」。结论是两条主线：数据源侧一次性补齐 Elasticsearch、CloudWatch、Prometheus 三个官方插件，并把数据源的选择粒度从 panel 降到单条 query，于是「一张图混多个后端」成为常规操作；交互侧重做了 timepicker、加了面板缩放手柄与用户邀请。读完你能知道 2.5 里哪些改动值得专门排一次升级、哪些只是顺手修的小东西，以及为什么自定义插件用户要额外留一步验证。文末还给了一条重要线索——alerting 集成和 table panel 已经在路线图上。

---

## 版本亮点

立即下载 Grafana 2.5。

这是一次令人兴奋的发布，我们想分享其中的一些亮点。本次发布包含针对 Grafana 各个部分的许多修复与增强，例如新的数据源、全新的改进版 timepicker、用户邀请、面板缩放手柄，以及对 InfluxDB 和 OpenTSDB 支持的改进、LDAP 改进、Graph 面板单位。

### 新的时间范围控件

新的 timepicker 有空间容纳更多 quick ranges，也带来了新的相对区间类型，例如 `Today`、`The day so far` 和 `This day last week`。同时，改进后的时间与日历选择器现在在 UTC 模式下能正确工作。

### Elasticsearch

本次发布为 Elasticsearch 带来了功能完整的查询编辑器。你现在可以把日志或存储在 Elasticsearch 里的任何类型的数据可视化。查询编辑器既能为日志、也能为指标构建简单和复杂的查询。

- 从你的文档中计算指标，支持的 Elasticsearch 聚合有：

  - Count、Avg、Min、Max、Sum
  - Percentiles、Std Dev 等
- 按多个 terms 或 filters 分组

  - 可指定 group by 选项，例如基于 Avg @value 的 Top 5
- 字段名自动补全
- 依据时间模式只查询相关索引
- 用 alias patterns 生成简短易读的 series 名称

请在 [play.grafana.org](https://play.grafana.org/dashboard/db/elasticsearch-metrics) 站点上试用新的 Elasticsearch 查询编辑器。

> 💡 **译注**：Elasticsearch 在 2.5 之前只能算「勉强能用」——文档型存储在 Grafana 里没有真正的查询语义，用户只能靠原始的 query string 硬拼。这里的关键在于 Grafana 引入了统一的 series 模型：任何数据源插件只要返回「时间戳 + 数值」的序列，就能被 Graph 面板画出来。于是 Elasticsearch 这套聚合（`date_histogram` 分桶 + `avg`/`percentiles` 子聚合）被翻译成 series，日志与指标第一次能画在同一套面板里。而「按时间模式只查相关索引」这一条，是因为当时的惯例是每天一个索引（如 `logstash-2015.10.29`），查询若不裁剪索引名，跨月的大范围查询会把整个集群拖垮。

### CloudWatch

Grafana 2.5 附带一个新的 CloudWatch 数据源，让你可以直接在 Grafana 中查询并可视化 CloudWatch 指标。

- 带自动补全的富编辑器：指标名、namespaces 与 dimensions
- 为通用 dashboard 提供 templating 查询
- 用 alias patterns 生成简短易读的 series 名称

### Prometheus

Grafana 2.5 附带一个新的 [Prometheus](/oss/prometheus/?pg=grafana-2-5-released&plcmt=in-text) 数据源，让你可以查询并可视化存储在 Prometheus 中的数据。

### 混用不同数据源

在之前的版本中，你已经可以在同一个 dashboard 上混用不同的数据源。在 v2.5 中，你可以在同一张 graph 上混用它们！选中内置的 `-- Mixed --` 数据源即可启用这一能力。选中之后，你可以按每条 query 分别指定数据源。举例来说，这让你能把来自不同 Graphite server 的指标画在同一张 Graph 上，或者把来自 Elasticsearch 的数据与来自 Prometheus 的数据并排画在一起。同一张 graph 上混用不同数据源对任何数据源都成立，包括自定义数据源。

> 💡 **译注**：这条改动看似只是加了一个下拉选项，实际动的是数据模型。此前 Grafana 假定「一个 panel = 一个数据源」，panel 上的所有 query 共用同一个连接、同一套查询编辑器；`-- Mixed --` 把 datasource 字段下沉到每条 target（query）对象里，渲染时再按 target 分别向对应插件发起请求。所以它真正的能力边界是「同一根 X 轴」：多个后端的时间范围、采样间隔、时区都必须自行对齐，Grafana 只负责把返回的 series 合并到同一张图上，不会替你重采样，也不会把不同后端的 NULL 补齐。混用越好用，越容易画出时间戳错位却看不出错的图。

{{< figure src="/images/posts/grafana/016-grafana-2-5-released/01-mixed-datasources.svg" caption="`-- Mixed --` 的作用点：数据源由 panel 级下移到 query 级，三条 query 各走自己的插件与后端，返回的 series 再合并进同一个 Graph panel。" >}}

### 面板缩放手柄

本次发布为面板的右下角增加了缩放手柄，可以同时方便地调整宽度和高度。

### 用户邀请

这个版本还为用户管理带来了一些新功能。

- Organization 管理员现在可以邀请新用户（通过邮件，或手动通过邀请链接）
- 用户可以用邀请链接注册，并自动加入受邀的 organization
- 用户注册流程可以（如果启用）包含一个邮箱验证步骤
- 更多信息见 [#2353](https://github.com/grafana/grafana/issues/2353)

{{< figure src="/images/posts/grafana/016-grafana-2-5-released/02-invite-flow.svg" caption="2.5 的邀请链路：org admin 发起邀请后，被邀请人凭链接自助注册，邮箱验证只在实例开启该选项时插入，注册完成即自动进入发出邀请的 org。" >}}

### 其他改进

- InfluxDB 查询编辑器现在支持数学运算与 AS 表达式
- InfluxDB 查询编辑器现在支持自定义 group by interval
- 面板的下钻链接更容易点到了
- LDAP 改进（如果你的 LDAP 服务器不支持 `memberOf` 属性，现在可以搜索组成员关系）
- graph 与 singlestat 面板新增更多单位（Length、Volume、Temperature、Pressure、Currency）
- 面向所有 organization 的管理页面（删除 / 编辑）

### 破坏性变更

数据源插件 API 有一些变更。如果你在使用自定义插件，请在升级前确认它有对应的更新版本。另外，新的 time picker 目前不支持旧版那样的自定义 quick ranges，这一点大概率会在未来版本中补上。

> 💡 **译注**：2.5 是 Grafana 从「纯前端」转向「前端 + 可选 backend」之后的第二次插件 API 调整，这次改的是 timepicker 与数据源查询接口之间的契约。自定义插件通常是编译好的前端 bundle，直接依赖旧接口签名，升级后可能出现编辑器渲染异常或查询参数对不上的问题，而这类故障不会在启动时报错。所以公告里的「先确认插件有更新」不是客套话，是升级前必须做的一步核查。

### Changelog

关于 2.5 版本所包含全部内容的详细列表与 GitHub issue 链接，请查看 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md) 文件。

### Grafana 接下来的计划

如果这次发布没能让你兴奋，那下一次也许可以。从下周开始，我们将着手把 alerting 以一种非侵入、可组合的方式集成进 Grafana。我们已经就这个功能与 Grafana 用户社区讨论了很多，也做了 UI mockup 等工作。你可以到 [Issue #2209](https://github.com/grafana/grafana/issues/2209) 加入讨论、查看 mockup。另一个高优先级事项是 table panel，以及更多可视化指标的方式。

---

#### 立即下载 Grafana 2.5

#### 感谢项目赞助商

- [Raintank](http://raintank.io)
- [Squarespace](http://www.squarespace.com)
- [Dreamhost](http://www.dreamhost.com)
- [Demonware](http://www.demonware.net)
- [Mediamath](https://developer.mediamath.com/OpenSource)

---

## 总结

- **2.5 是一次「数据源爆发」的版本**：Elasticsearch 从裸查询字符串变成带聚合与分组的正式编辑器，CloudWatch 与 Prometheus 首次进入官方插件列表，此后 Grafana 的多后端叙事才真正立起来。
- **`-- Mixed --` 是这一版最容易被低估的改动**：它把数据源粒度从 panel 降到 query，代价是把「时间轴对齐」的责任交给使用者——不同后端的 interval、时区、NULL 语义不一致，图能画出来不代表对比是对的。
- **升级前先查插件**：数据源插件 API 有破坏性变更，自定义插件不更新就可能静默失效；新 timepicker 也不兼容旧的自定义 quick ranges，依赖该功能的团队要么等，要么先别升。
- **用户邀请顺带补齐了多租户的最后一环**：此前 organization 建好了却没法自助拉人，2.5 之后邀请链接 + 可选邮箱验证，让「一个 org 服务一个团队」的用法变得可运维。
- **别把 2.5 当成终点**：公告已经明确 alerting 与 table panel 是下一步重点，如果你的核心诉求是告警，2.5 还不值得为此专门升级。
- 一句话：2.5 把 Grafana 的「可接入范围」一次性扩到 Elasticsearch、CloudWatch、Prometheus，并把「一图多源」变成默认能力。
