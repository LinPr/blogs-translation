# Grafana v6.0 正式发布

> 原文标题：Grafana v6.0 Released
> 原文链接：https://grafana.com/blog/grafana-v6-0-released/
> 发布日期：2019-02-26

---

## 核心要点

- **Explore** 是 v6.0 的核心新工作流：剥掉 dashboard 与 panel 的一切配置项，只留查询，支持把视图左右对半切开来并排对比不同查询、不同数据源、以及指标与日志。
- v6.0 把「两大可观测性支柱」放进同一个界面：**Prometheus 指标 + Grafana Loki 日志**，两者共用 label 过滤器，可以从指标查询直接跳到日志查询；下一个计划集成的日志源是 Elasticsearch。
- 平台层面的真正变化是 **React**：panel 与数据源插件从此可以用官方 `@grafana/ui` SDK 以 React 编写，这是 Grafana 代码库与插件生态的「未来-proof」投资。
- 三大云厂商补齐：**Google Stackdriver** 结束 beta 正式发布，**Azure Monitor** 从外部插件转为内置核心数据源（并因此获得告警支持），Amazon CloudWatch 早已是核心数据源。
- 安全与部署有两处破坏性变更：移除 user session 存储、改用频繁轮换的短生命周期 token；Cookie 默认启用 `SameSite`，text panel 里的 `<script>` 默认禁用。**升级后所有用户都需要重新登录**。
- 新增独立的 **Gauge panel**、可视化类型可在编辑态直接切换的新 Panel Editor、支持用户自定义 `uid` 的告警通知 provisioning，以及 `$__from` / `$__to` 内置模板变量。

## 导读

这篇是 Grafana v6.0 的正式发布公告，也是理解 Grafana 从「dashboard 工具」转向「可观测性平台」的关键一手材料。它回答的问题是：v6.0 到底改变了什么工作方式，而不只是加了哪些功能。答案有三层——交互层是 Explore，把「临时查一下」从「建一块 dashboard」里解放出来，并且必须能同时看指标和日志；数据层是 Loki 与三大云数据源的补齐，让 Grafana 能直连几乎所有主流后端；架构层是 React 迁移，决定了此后五年插件怎么写。读完你能判断这次升级值不值得做、哪里会踩坑（尤其是强制重新登录和 Auth Proxy 的例外），以及为什么 2019 年这次改动之后，Grafana 的排障体验才真正成型。

## v6.0 稳定版发布！

GrafanaCon LA 正在进行中！去 Grafana 的 YouTube 频道看[直播](https://www.youtube.com/channel/UCYCwgQAMm9sTJv0rgwQLCxw)。我很自豪地宣布，今天我们发布 Grafana v6.0 稳定版。每次大版本发布前，我都会为取得的进展感到非常兴奋，而这次尤其如此。

Grafana v6.0 带来许多令人激动的新功能与增强，同时还为 panel 与插件引入了新的 React 平台与架构——这会从根本上改变 Grafana 作为一个平台的未来。

## Grafana v6.0 新特性

- [Explore](#explore) —— 一种以查询为中心的新工作流，用于临时数据探索与排障。
- [Grafana Loki](#explore-与-grafana-loki) —— 与 Grafana Labs 新的开源日志聚合系统集成。
- [Gauge Panel](#gauge-panel) —— 新的独立 gauge 面板。
- [全新的 Panel Editor 交互](#全新的-panel-editor) —— 改进 panel 编辑体验，并能轻松在不同可视化之间切换。
- [Google Stackdriver 数据源](#google-stackdriver-数据源) —— 结束 beta，正式发布。
- [Azure Monitor](#azure-monitor-数据源) —— 从外部插件移植为内置核心数据源。
- [React 插件](#react-panel-与查询编辑器) —— 支持用更简单的方式构建插件。
- 全新改进的取色器支持[命名颜色（Named Colors）](#命名颜色)。
- [移除 user session 存储](#更易部署更安全) —— 让 Grafana 更易部署，并提升安全性。

**立即下载 Grafana 6.0**

## Explore

*（图：Explore 界面——没有 dashboard 与 panel 的配置项，只有查询编辑器和结果）*

Grafana 的 dashboard UI 一切都是为了搭建可视化 dashboard。**Explore** 则把 dashboard 与 panel 的所有选项都剥掉，让你专注于查询与指标的探索。反复迭代直到你有一条能用的查询，然后再去考虑建 dashboard。你也可以从 dashboard 的 panel 直接跳进 **Explore**，以面板里的查询为起点做临时探索。

对基础设施监控与事故响应来说，你不再需要切到别的工具去查到底哪里出了问题。**Explore** 让你能深入指标与日志寻找原因。Grafana 新的日志数据源 [Loki](https://github.com/grafana/loki) 与 Explore 紧密集成，让你可以并排查看指标与日志，从而把两者关联起来。

**Explore** 是 Grafana 的一次范式变化。它创造了一种新的交互式调试工作流，把可观测性的两大支柱——指标与日志——整合在一起。Explore 支持所有数据源，但针对 [Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-v6-0-released&plcmt=in-text) 我们定制了查询编辑器与交互体验，以提供尽可能好的探索体验。

### Explore 与 Prometheus

Explore 提供了新的 [Prometheus 查询编辑器](https://grafana.com/docs/features/explore/?pg=grafana-v6-0-released&plcmt=in-text#prometheus-specific-features)。这个新编辑器有更好的自动补全、指标树选择器、与 Explore 表格视图的联动（便于按 label 过滤），以及能自动给查询套上函数的提示。Prometheus 与 Grafana Loki 之间也有集成（详见下文 Loki 部分），可以在指标查询与日志查询之间跳转，并保留 label 过滤器。

### Explore 分屏

Explore 支持把视图拆开，这样你可以并排对比不同查询、不同数据源，以及指标与日志！

*（图：Explore 分屏——左右两半各自选择数据源与查询，可以一边指标一边日志）*

### Explore 与 Grafana Loki

Explore 里的日志探索与可视化能力对所有数据源开放，但目前只有 Grafana Labs 新的开源日志聚合系统 [Grafana Loki](https://github.com/grafana/loki) 实现了它们。

Loki 是一个水平可扩展、高可用、多租户的日志聚合系统，灵感来自 Prometheus。它的设计非常注重成本效益：它不索引日志正文，而是为每个日志流索引一组 label。查询 Loki 里的日志，方式类似于在 Prometheus 里用 label 选择器查询。它用 label 对日志流分组，而这些 label 可以做到与你的 Prometheus label 对齐。

了解更多关于 Grafana Loki 的内容，请看[这里](https://github.com/grafana/loki)或 [Grafana Labs 托管的 Loki](https://grafana.com/loki?pg=grafana-v6-0-released&plcmt=in-text)。

Explore 让你可以查询日志，并提供了新的日志面板。近期我们还会给 Explore 增加对其他日志源的支持，下一个计划中的集成是 Elasticsearch。

下图示意这一屏里信号是怎么被组织起来的：

![Explore 把「临时查询」做成一个入口，向下扇出到不同数据源；指标与日志共用的 label 过滤器是它能把两边对齐的关键，也是 Loki 与 Prometheus 用同一套 label 模型带来的直接收益。](/images/posts/grafana/150-grafana-v6-0-released/01-fanout.svg)

## 全新的 Panel Editor

Grafana v6.0 彻底重做了 panel 编辑的交互。现在你可以调整可视化区域的大小——想要更多空间写查询和选项就拉大，反过来也可以。你还可以在新的 panel 编辑模式里直接切换可视化类型（panel 类型），不必为了试试另一种图而新建一个 panel！看下面的视频了解新的 Panel Editor 是怎么工作的。

## Gauge Panel

我们把 Gauge 做成了一个全新的独立 panel，因为我们觉得让这种可视化藏在 Singlestat panel 里作为一个隐藏选项并不理想。当它 100% 覆盖 Singlestat 的 Gauge 能力之后，我们计划提供迁移，让所有用到该形态的 singlestat 都变成 Gauge panel。这个新 panel 包含一个新的 **Threshold** 编辑器，我们会持续打磨它，并逐步在其他 panel 里用起来。

## React Panel 与查询编辑器

Grafana v6.0 的全部工作中很大一部分花在了迁移到 React 上。这项投入是 Grafana 代码库与生态「面向未来」的一部分。从 v6.0 开始，**Panel** 与**数据源**插件都可以用我们发布的 `@grafana/ui` SDK 以 React 编写。更多信息我们很快会分享。

## Google Stackdriver 数据源

对 [Google Stackdriver](https://cloud.google.com/stackdriver/) 的内置支持在 Grafana 6.0 中正式发布。beta 支持是在 Grafana 5.3 中加入的，此后我们做了大量改进。

入门请读这份指南：[在 Grafana 中使用 Google Stackdriver](https://grafana.com/docs/features/datasources/stackdriver/?pg=grafana-v6-0-released&plcmt=in-text)。

## Azure Monitor 数据源

v6.0 发布的目标之一，是支持三大主流云。Amazon Cloudwatch 多年来一直是核心数据源，Google Stackdriver 现在也被支持了。去年我们为 Azure Monitor 开发了一个外部插件，而在这个版本里，该[插件](https://grafana.com/plugins/grafana-azure-monitor-datasource?pg=grafana-v6-0-released&plcmt=in-text)被移入 Grafana，成为内置数据源之一。对于使用外部插件的用户，Grafana 会自动开始使用内置版本。作为核心数据源，Azure Monitor 数据源能够获得告警支持——在 6.0 里 Azure Monitor 服务已支持告警，其余部分随后跟上。

Azure Monitor 数据源在 Grafana 中集成了四项 Azure 服务：Azure Monitor、Azure Log Analytics、Azure Application Insights 和 Azure Application Insights Analytics。

## 告警通知渠道的 provisioning 支持

Grafana 现在支持从配置文件 provision 告警通知渠道（alert notifiers），让运维者不必通过 UI 或 API 就能配置通知渠道。新增了一个叫 `uid` 的字段，它是管理员可以自行设置的字符串标识符——与 v5.0 起 dashboard 用的那种标识符相同。这个特性使得同一份通知渠道配置可以在多个环境复用，并且在 dashboard 的 JSON 里用字符串标识符引用通知渠道，而不再用数字 id——后者取决于插入顺序以及实例里已存在多少通知渠道。

> 💡 **译注**：`uid` 这一改动为什么重要？数字 id 是数据库自增的副产品，你无法在两套环境里保证「Slack 渠道」拿到同一个 id；于是导出 dashboard JSON 到另一个环境后，告警指向的渠道可能变成别的东西，甚至指向不存在的 id。字符串 `uid` 把「身份」和「存储顺序」解耦，这正是「配置即代码」的前提——同一个 `uid` 在 dev/staging/prod 里都指向逻辑上同一个通知渠道。同样的模式此前已经用在 dashboard 上（v5.0 引入），这次只是把告警链路补齐；理解这一点，也就理解了 Grafana 后来整套 provisioning 目录（数据源、dashboard、alerting）的设计逻辑。

## 更易部署、更安全

Grafana 6.0 不再需要为 [user session](https://grafana.com/docs/tutorials/ha_setup/?pg=grafana-v6-0-released&plcmt=in-text#user-sessions) 配置和搭建额外存储。这让 Grafana 在高可用部署下、或者在使用 Redis、Memcache、Postgres、MySQL 这类无状态 session 存储时，都更容易部署与运维。

替代 user session 的是一套基于**短期 token、频繁轮换**的方案。它也取代了老的「remember me cookie」方案——后者允许用户在浏览器会话之间保持登录，多年来一直是多个安全漏洞的来源。关于短期 token 方案及其配置，请看[这里](https://grafana.com/docs/auth/overview/?pg=grafana-v6-0-released&plcmt=in-text#login-and-short-lived-tokens)。

> 请注意，由于这些变更，升级后所有用户下次访问时都需要重新登录。

除上述改动外，我们还针对跨站请求伪造（CSRF）与跨站脚本（XSS）漏洞做了安全加固：

- Cookie 默认使用 [SameSite](https://grafana.com/docs/installation/configuration/?pg=grafana-v6-0-released&plcmt=in-text#cookie-samesite) 属性，以防 CSRF 攻击
- text panel 里的 `<script>` 标签默认[禁用](https://grafana.com/docs/installation/configuration/?pg=grafana-v6-0-released&plcmt=in-text#disable-sanitize-html)，以防 XSS 攻击

> 如果你在使用 [Auth Proxy 认证](https://grafana.com/auth/auth-proxy/?pg=grafana-v6-0-released&plcmt=in-text)，仍然需要配置 user session，但我们的目标是在不久的将来移除这一要求。

## 命名颜色

我们更新了取色器，可以显示命名颜色与主色（primary colors）。我们希望这能改善可访问性，并让颜色在不同 dashboard 之间更一致。未来我们还想在这个取色器上做更多，比如显示当前 dashboard 中用到的颜色。

命名颜色还让 Grafana 能根据当前主题自适应配色。

## 其他特性

- ElasticSearch 数据源现在支持 [bucket script 流水线聚合](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-pipeline-bucket-script-aggregation.html)。这让你能做「按 bucket 的计算」，比如两个指标之间的差值或比值。
- 支持 Google Hangouts Chat 告警通知
- 新增内置模板变量 `$__from` 与 `$__to`，表示当前时间范围

## 升级

见[升级说明](https://grafana.com/docs/installation/upgrading/?pg=grafana-v6-0-released&plcmt=in-text#upgrading-to-v6-0)。

## 变更日志

完整的新特性、变更与 bug 修复列表见 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

## 下载

前往[下载页](https://grafana.com/grafana/download?pg=grafana-v6-0-released&plcmt=in-text)获取下载链接与说明。

## 致谢

衷心感谢所有通过提交 PR、报告 bug、提供反馈来贡献 Grafana 的用户！

## 总结

- Explore 的价值不在「多了个页面」，而在它承认了两种工作流的区别：dashboard 是长期维护的产物，排障是随时开始、随时丢弃的临时查询。把这两者混在一个界面里，是 v6 之前 Grafana 最大的体验断层。
- 指标与日志能「对齐」不是因为 UI 做了分屏，而是因为 Loki 复用了 Prometheus 的 label 模型。这意味着接入 Loki 时**label 设计要和指标侧保持一致**，否则分屏只是把两块互不相关的内容放在一起。
- React 迁移是这篇里影响最长远的一条，公告却写得最轻。它的实际后果是：此后插件生态被切成两代，老 Angular 插件虽能继续跑，但新能力（`@grafana/ui` 组件、新的 panel 编辑生命周期）只对 React 插件开放。
- 升级前必须确认三件事：所有用户会被强制重新登录；用 Auth Proxy 的场景仍需 user session 存储；text panel 里的 `<script>` 默认被禁，依赖它的自定义 HTML 会静默失效。
- Azure Monitor 从外部插件转内置的收益是「能接告警」，这揭示了一个不太显眼的规则：在 Grafana 里，告警能力与「是否核心数据源」强绑定，外部插件通常拿不到完整的 alerting 支持。
