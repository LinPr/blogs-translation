# 用新的 Grafana GitLab 插件，借 GitLab 活动数据排查问题

> 原文标题：Troubleshoot problems using GitLab activity data with the new plugin for Grafana
> 原文链接：https://grafana.com/blog/troubleshoot-problems-using-gitlab-activity-data-with-the-new-plugin-for-grafana/
> 发布日期：2021-02-26

---

## 核心要点

- GitLab 数据源插件首个 **beta** 版本发布，面向 Grafana Cloud 账号或 Grafana Enterprise 许可用户。
- 插件通过 [GitLab API](https://docs.gitlab.com/ee/api/) 拉取 commits / issues / releases 等资源的原始数据，聚合一概交给 Grafana transformations 完成。
- 作者的示例链路是：**Commits 查询 → Table → Group by（按 `committed_at_date` 分组，Calculate 用 count）→ Graph**，得到「每日提交数」趋势。
- 注解（Annotations）用 `Releases` 查询配 `name` 作显示字段、`created_at` 作时间字段，就能把发布 / 部署事件和其他指标对齐，回答「这次部署是不是内存飙升的原因」。
- 模板变量用 `Projects` 查询，`name` 作标签、`id` 作值，把写死的 Project Id 换成 `$project`，dashboard 才可复用。
- 已知限制：GitLab API 默认 **2,000 请求/分钟/用户**、每页最多 **100 条**，大范围查询容易触发限流且加载很慢；此外暂不支持告警、没有缓存、只覆盖部分资源与过滤器。

## 导读

团队每天都在 GitLab 里留下痕迹——提交、issue、发布——但这些活动数据通常和监控指标活在两个世界。这篇文章介绍了 Grafana 官方 GitLab 数据源插件的 beta 版：它把 GitLab API 的原始 JSON 直接摊成表格，再借 Grafana 7.0 引入的 transformations 做分组聚合，从而在同一个 dashboard 里把「代码活动」和「系统指标」对齐。读完你会拿到三条可直接照做的配置路径（每日提交趋势、发布注解、项目变量），也会清楚这个 beta 版的天花板在哪：限流、无告警、无缓存。

---

> *本文已更新，以反映 GitLab 数据源插件在 Grafana Cloud 用户中可用性的变化。*

GitLab 是世界上最流行的基于 Web 的 DevOps 全生命周期工具之一，数百万人用它管理 Git 仓库，以及做 issue 跟踪、持续集成与部署。

今天，我们很高兴地宣布 [GitLab 数据源插件](https://grafana.com/grafana/plugins/grafana-gitlab-datasource/?pg=blog&plcmt=body-txt) 的首个 beta 版本。它的目标是帮用户从 GitLab 的活动数据里发现有意思的洞察。拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可的用户即可使用该插件，可视化 GitLab API 返回的数据。举几个例子：

- 跟踪细粒度的 GitLab 统计，比如贡献者排行、每日提交数。
- 基于发布和部署创建注解，看它们与其他指标之间的关系。
- 用模板变量（比如 projects）搭建过滤器，把 dashboard 参数化。

插件基于 [GitLab API](https://docs.gitlab.com/ee/api/) 以及它为每种资源（commits、issues 等）返回的原始数据工作。这意味着我们可以给资源加上一些过滤条件（比如「上周的提交」「上个月关闭的 issue」）来取数。最终，还需要用 Grafana 已有的数据转换，把 GitLab API 返回的原始数据变成有意义的洞察。

## 从原始数据到有意义的洞察

当有人坐在一个新 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) dashboard 前，琢磨能从 GitLab 活动里挖出什么洞察时，最容易想到的问题之一是：我的每日提交趋势长什么样？尽管从开发角度看，这是不是一个好指标还有得争，但它确实是个很好的例子，能说清楚我们怎么用这个新插件把这个指标做出来。

### 取回 commits

做出「每日提交数」指标的第一步，是从 GitLab API 取回原始 commits 数据。为此，先选中 GitLab 数据源，然后在查询编辑器里选择 **Commits** 查询，最后选定要查询的 project 标识。本例中我们用的是 [GitLab 项目](https://gitlab.com/gitlab-org/gitlab-foss) 本身。

（原文此处为截图：查询编辑器里选择 Commits 查询并填入 project。）

在插件的查询编辑器里配好查询后，选择 **Table** 可视化，看看 commits 数据长什么样：

（原文此处为截图：commits 数据以表格呈现。）

*注意：这张截图只是示例，因此只展示了每条 commit 的部分可用字段。*

### 按日期分组 commits

有了原始 commits，接下来该用 **Group by** [转换](https://grafana.com/docs/grafana/next/panels/reference-transformation-functions/?pg=troubleshoot-problems-using-gitlab-activity-data-with-the-new-plugin-for-grafana&plcmt=in-text#group-by) 了：

（原文此处为截图：在 Transform 面板里选择 Group by。）

Transformations 是在 [Grafana 7.0](https://grafana.com/blog/2020/06/11/new-in-grafana-7.0-data-transformations-for-all-visualizations-that-support-queries/?pg=blog&plcmt=body-txt) 引入的，用于在 Grafana 内部直接操作数据。对于 GitLab、[GitHub](https://grafana.com/grafana/plugins/grafana-github-datasource?pg=blog&plcmt=body-txt)、[ServiceNow](https://grafana.com/grafana/plugins/grafana-servicenow-datasource?pg=blog&plcmt=body-txt) 这类数据源返回的表格数据，它尤其有用。

选定 **Group by** 转换后，就按 *committed\_at\_date* 字段分组，并用 **Calculate** 运算符「count」出每组（每天）有多少条提交：

（原文此处为截图：按 committed_at_date 分组、Calculate 选择 count。）

最后，切回 **Graph** 可视化，就能看到「每日提交数」这个指标的趋势了：

（原文此处为截图：每日提交数的折线图。）

## 用注解把事件和指标关联起来

[注解（Annotations）](https://grafana.com/docs/grafana/latest/dashboards/annotations/?pg=blog&plcmt=body-txt) 是 GitLab 数据源插件所支持的 Grafana 关键特性之一。它能帮我们把某些事件（比如发布、部署）与其他指标（比如流量、可用性、延迟）关联起来——既可以关联 GitLab 数据源内部的其他数据，也可以关联 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 等外部数据源的指标。注解能帮我们回答这类问题：最近这次部署，是不是内存使用量飙升的原因？

下面看一个基于 releases 创建注解的例子：

（原文此处为截图：Annotations 配置区。）

1. 在 **Annotations** 区域新建一个注解，命名为 `Releases`，**Data source** 选你的 GitLab 插件。
2. **Query Type** 选 *Releases*，并填入 **Project Id**。
3. **Display Field** 选 *name*，**Time Field** 选 *created\_at*（这两个字段决定注解在面板上如何显示）。
4. 最后点 **Update** 保存配置。

从此以后，我们所有的 **Graph** 可视化都会为每次发布显示一条注解（也就是下图里那条竖直的蓝线）：

（原文此处为截图：折线图上叠加的发布注解竖线。）

## 模板变量

从上面的例子你能猜到：如果每次都要在 dashboard 里手工指定 project 标识，那就很烦了。而且在 dashboard 里用静态配置会降低可复用性。正因如此，我们才加了 [模板变量](https://grafana.com/docs/grafana/latest/variables/?pg=blog&plcmt=body-txt) 支持。有了它，dashboard 就能参数化。来看一个创建「project」变量的例子：

（原文此处为截图：Variables 配置区。）

1. 在 **Variables** 区域新建一个变量，**Data source** 选你的 GitLab 插件。
2. **Query type** 选 **Projects**，并把 **Owned** 字段标记为 *Yes*。
3. **Display Field** 选 *name*，**Value Field** 选 *id*。（这两个字段决定变量的标签和取值。）
4. 点 **Update** 保存新配置。

从此以后，dashboard 顶部会多出一个 **project** 字段，你可以从自己的项目里选一个，也可以手工输入：

（原文此处为截图：dashboard 顶部的 project 下拉框。）

最后一步，是在查询里用上刚创建的变量：只需把查询里写死的 **Project Id** 换成新变量（*$project*）。

（原文此处为截图：查询编辑器里的 Project Id 已被 $project 取代。）

> 💡 **译注**：为什么这个插件把聚合推给 transformations 而不是在插件里做？因为 GitLab API 本质是 REST 资源接口，返回的是「记录列表」而不是时间序列，插件最稳妥的职责就是把 JSON 摊平、把过滤条件下推给 API，让 Grafana 侧用统一的转换链处理后续分组与计算。代价是：分组发生在浏览器里，聚合的成本随返回行数线性增长——这正是它后来要补缓存和原生聚合的原因，也是为什么查询范围要尽量收窄。

## 当前的限制与未来计划

### API 限流

[GitLab API 限流](https://docs.gitlab.com/ee/user/gitlab_com/index.html#gitlabcom-specific-rate-limits) 默认是每用户每分钟 2,000 次请求。虽然听起来够高，但查询超大数据量（比如「把过去两年的所有提交都给我」）很可能会出问题。

GitLab API 每页最多只返回 100 条结果，因此结果数量大的查询会被拆成很多次请求，更容易撞上限流。此外，要取回并返回的大量信息也会让查询加载变慢。

### 告警

[告警](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt) 是 Grafana 的另一项关键特性，但由于 GitLab API 能提供的有意义时间序列数据很少，目前还无法针对 GitLab 数据源查询配置告警。

### 聚合

如前所述，我们依赖 Grafana transformations 做数据聚合。为了让 GitLab 插件能支持一个常见场景，我们在上文示例中新增了 *created\_at\_date* 字段，配合 **Group by** 转换使用。不过，如果还能按更大或更小的时间单位（按小时、按周、按月等）聚合数据，也会很有用，所以我们正在开发新的转换，来让这件事（以及其他聚合）成为可能！

### 更多查询类型与过滤器

这个 beta 版本的 GitLab 数据源插件只支持 [GitLab API 资源](https://docs.gitlab.com/ee/api/api_resources.html) 的一个子集，也只支持各资源可用过滤器的一部分。我们计划引入更多查询类型和过滤器。

### 缓存

有些数据源插件带缓存机制，用来降低触发 API 限流的概率、缓解性能问题。GitLab 插件目前还没有缓存，但这是我们近期的主要目标之一。

## 结论

借助 GitLab 数据源插件，我们展示了这样一条路径：快速从 GitLab API 取出一些原始数据，再轻松地转换它，从中提炼出有意义的洞察。这样，我们既能直接从 GitLab 活动里排查问题（比如被阻塞的 issue），也能通过把 GitLab 事件与其他数据源的指标关联起来，诊断相关的问题。

想了解更多，请访问 [GitLab 解决方案页面](https://grafana.com/solutions/gitlab/visualize/?pg=blog&plcmt=body-txt)。GitLab 数据源插件面向拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可的用户开放。[联系我们](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=GitLab&pg=blog&plcmt=body-txt) 即可试用！

感谢我的同事 Tania Batieva 和 Andrew Hackman 在插件上的工作，也感谢 Mitch Seaman、Julie Dam 和 Ursula Kallio 对本文的帮助。

![同一张 GitLab 原始表的三条出口：Group by 出每日提交趋势、Releases 出注解、Projects 出模板变量——插件负责取数，Grafana 负责加工。](/images/posts/grafana/605-troubleshoot-problems-using-gitlab-activity-data-with-the-new-plugin-for-grafana/01-plugin-dataflow.svg)

*如果你还没用 Grafana Cloud——上手可观测性最省事的方式——[现在注册即可获得 Grafana Cloud Pro 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=GitLab)，不限指标、日志、链路的量，也不限用户数，还有长期保留和企业插件。*

---

## 总结

- **插件的职责边界很清楚**：它只把 GitLab REST 资源摊成表并把过滤条件下推到 API，聚合交给 Grafana transformations。判断一个查询会不会慢，看的是「返回行数」，不是查询本身的复杂度。
- **三条配置路径值得先抄下来**：`Commits → Table → Group by(committed_at_date, count) → Graph` 做趋势；`Releases` 注解关联发布与指标；`Projects` 变量把 `Project Id` 换成 `$project`。
- **限流是这个 beta 版的硬约束**：2,000 请求/分钟、每页 100 条，意味着「过去两年的全部提交」这类查询既慢又容易失败；生产使用要把时间范围收窄到有意义的窗口。
- **不要指望用它做告警**：GitLab API 缺乏有意义的时间序列，所以这个插件在 v1 里与告警能力无缘——需要告警时，应把指标落进 Prometheus 之类的时序库。
- **注解才是它最被低估的用法**：把部署、发布这样的离散事件以竖线形式叠在指标上，是排查「变更引发故障」最直接的视觉证据。
