# Grafana Honeycomb 插件正式发布

> 原文标题：Introducing the Honeycomb plugin for Grafana
> 原文链接：https://grafana.com/blog/introducing-the-honeycomb-plugin-for-grafana/
> 发布日期：2021-08-31

---

## 核心要点

- Honeycomb 数据源插件同时提供数据查询、可视化和「跳到 Honeycomb」链接三个能力，让 Honeycomb 的查询结果能与其余可观测性工具出现在同一个 Grafana 看板上。
- 使用前提要同时满足两条：Grafana Cloud 账号或 Grafana Enterprise 许可，外加一个 Honeycomb Enterprise 账号——插件连接的 Query Data API 属于 Honeycomb 的 Enterprise 功能。
- 典型用法是 Grafana 看板先发现异常（例如某 endpoint 的 P99 延迟突增），再点数据点选 `Open in Honeycomb` 跳到 Honeycomb 看单条 trace。
- 在 Honeycomb 侧还能用 BubbleUp 自动解释「这一批请求为什么和其他请求不一样」，这一步 Grafana 侧替代不了。
- 插件定位是补足而非取代：Grafana 负责跨数据源的统一看板与 annotation，Honeycomb 负责高基数、高维度数据的下钻分析。

## 导读

这篇是 Honeycomb 数据源插件的发布公告，回答的是「Grafana 用户为什么需要把 Honeycomb 接进来、接进来之后能做什么」。结论不是「两个工具功能重叠、挑一个就行」，而是分工：Grafana 做统一视图和告警入口，Honeycomb 承接单条 trace 级别的下钻。读完你会清楚这个插件的前置条件与边界、一次典型的调查路径长什么样，以及为什么它不适用于纯 OSS 的 Grafana 部署。

---

> *本文已更新，以反映 Honeycomb 数据源插件在 Grafana Cloud 用户中的可用性变化。*

这些年来，我们听过许多版本相同的故事：大型企业苦于可观测性数据散落在好几个不同的系统里。在 Grafana Labs，我们的「大帐篷」（big tent）理念基于这样一条信念：用户应该自己决定可观测性策略、自己挑选工具。[Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 让他们把所有数据汇集起来并理解它们，无论数据存在哪里。

最近社区里对 [Honeycomb](https://www.honeycomb.io/) 产生了兴趣——这是一个专注于调试[高基数（high cardinality）](https://grafana.com/blog/2022/02/15/what-are-cardinality-spikes-and-why-do-they-matter/?pg=blog&plcmt=body-txt)与高维度数据的可观测性工具。尤其是我们的一位客户，希望用 Honeycomb 的 Query Data（[现在可以通过新 API 访问](https://docs.honeycomb.io/api/query-results/)）来监控应用性能，并与其它可观测性工具以及 Grafana 的特性（例如 [annotation](https://grafana.com/docs/grafana/latest/dashboards/annotations/?pg=blog&plcmt=body-txt)）结合使用。由于 Honeycomb 团队当时正在构建它的 Query Data API，这看起来是个好时机：我们与他们合作，为 Grafana 做一个官方插件。

我们很高兴宣布，[Grafana 的 Honeycomb 插件](https://grafana.com/grafana/plugins/grafana-honeycomb-datasource/?pg=blog&plcmt=body-txt) 现在对拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可的用户可用。此外所有用户还需要有一个 Honeycomb Enterprise 账号。（Grafana 用来连接的 Query Data API，本身就是 Honeycomb Enterprise 的功能。）

这个数据源插件让你可以在 Grafana 内部查询、可视化 Honeycomb 数据，并链接到 Honeycomb 的查询。你可以先在 Grafana 里锁定问题区域，再直接跳到 Honeycomb 进一步分析和调试，比如查看单条 trace，或者利用 Honeycomb 的分析特性。

![插件把两件事分开：看板上的聚合数据通过 Query Data API 回到 Grafana，点开数据点则带着查询上下文跳到 Honeycomb 界面看明细。](/images/posts/grafana/735-introducing-the-honeycomb-plugin-for-grafana/01-panel-and-drilldown.svg)

> 💡 **译注**：为什么插件不干脆把所有 trace 都拉进 Grafana 显示？因为 Honeycomb 的价值恰恰建立在「数据留在原处、按需下钻」上——高基数数据的存储和检索成本很高，把明细全量搬进 Grafana 既不经济，也会丢掉 Honeycomb 那套分析能力（例如 BubbleUp 需要在它的数据模型里做差异比较）。所以插件走的是一条分工路线：聚合值进 Grafana，明细留在 Honeycomb，用链接衔接。理解这一点，就不会误以为装完插件就等于「Honeycomb 变成 Grafana 的又一个数据源」。

## 一个简单示例

下面是 Honeycomb 插件一个常见用法的例子。假设你收到一条 Grafana 告警，说 API 延迟升高。你打开那个报告每个 endpoint 请求延迟第 99 百分位的面板，发现 `/api/v2/tickets/export` 这个 endpoint 出了点奇怪的事。

![按 endpoint 统计的请求延迟 P99 面板，/api/v2/tickets/export 出现明显突刺](https://a-us.storyblok.com/f/1022730/9d0bb5c835/honeycomb_plugin_p99.png)

在图上找到尖峰之后，你可以点某个数据点，然后选择 `Open in Honeycomb`。

![数据点菜单中选择 Open in Honeycomb](https://a-us.storyblok.com/f/1022730/37537b8d11/honeycomb_plugin_open.png)

在 Honeycomb 视图里，你可以点那个流量尖峰，看到详细的 trace 以进一步调试；也可以使用 Honeycomb 的特性，比如 BubbleUp，自动判断这批请求为什么与其它请求不同。

![Honeycomb 中的单条 trace 与 BubbleUp 分析](https://a-us.storyblok.com/f/1022730/92da3ea773/honeycomb_plugin_view.png)

## 了解更多

想进一步了解 Grafana 的 Honeycomb 插件，请参考 [Honeycomb 解决方案页面](https://grafana.com/solutions/honeycomb/visualize/?pg=blog&plcmt=body-txt)，或者[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=Honeycomb&pg=blog&plcmt=body-txt)。你也可以[观看这个演示，了解如何用 Grafana 插件统一你的数据](https://grafana.com/go/webinar/unify-your-data-with-grafana-plugins-datadog-splunk-mongodb-emea/?pg=blog&plcmt=body-txt)。

*如果你还没在用 Grafana Cloud——上手可观测性最简单的方式——[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=Honeycomb)，包含不限量的指标、日志、trace 和用户，长期保留，以及一个 Enterprise 插件的使用权。*

---

## 总结

- **这是一个「桥接」型插件，不是数据搬运**：面板走 Query Data API 取聚合结果，明细留在 Honeycomb，靠 `Open in Honeycomb` 的链接跳转承接下钻。
- **前置条件两条，缺一不可**：Grafana 侧要是 Grafana Cloud 账号或 Grafana Enterprise 许可，Honeycomb 侧要有一个 Enterprise 账号——因为插件依赖的 Query Data API 本身就属于 Honeycomb Enterprise 功能。纯 OSS 的 Grafana 部署装不了，这一点最容易误判。
- **它解决的是「入口统一」而不是「后端统一」**：Grafana 仍然是对外的单一入口（跨数据源看板、annotation、告警），但不必成为所有数据的唯一存储。
- **适合的场景**：已经在 Grafana 里做日常巡检、同时又在 Honeycomb 里查高基数问题；**不适合的场景**：只想把 Honeycomb 数据集中搬到 Grafana 里长期留存，或者没有 Honeycomb Enterprise 账号。
- **可用范围发生过调整**：原文开头特意标注「已更新，以反映 Honeycomb 数据源插件在 Grafana Cloud 用户中的可用性变化」，所以查资料时以插件页面的最新说明为准，别照抄早期版本的限制描述。
