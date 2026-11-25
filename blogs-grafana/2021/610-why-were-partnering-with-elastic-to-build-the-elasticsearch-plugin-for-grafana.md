# 我们为什么与 Elastic 合作，共建 Grafana 的 Elasticsearch 插件

> 原文标题：Why we’re partnering with Elastic to build the Elasticsearch plugin for Grafana
> 原文链接：https://grafana.com/blog/why-were-partnering-with-elastic-to-build-the-elasticsearch-plugin-for-grafana/
> 发布日期：2021-03-05

---

## 核心要点

- Grafana Labs 与 Elastic 达成合作，双方工程师共同开发 Grafana 的**官方** Elasticsearch 插件，所有 Grafana 用户和 Grafana Labs 客户都能用上。
- 分工的关键一句是「由 Elastic 侧投入专职工程资源」，Elastic CEO Shay Banon 亲自表态，意味着数据源插件不再只由 Grafana 单方面维护。
- 动机来自「big tent（大帐篷）」理念：用户自己决定可观测性技术栈，Grafana 负责把散落各处的数据汇到一起看。
- 路线图上有三件事：更多聚合（aggregations）、更广的查询语言支持、对 rollup 这类省空间结构的支持。
- 这段关系的起点是 2013 年：Grafana 脱胎于 Kibana 3 的 fork，而 Kibana 后来被限定为只可视化 Elasticsearch，Grafana 则走向多数据源。

## 导读

这篇是一份合作公告，回答的是「Grafana 的 Elasticsearch 插件以后由谁维护、会往哪走」。结论是：从社区驱动转向 Grafana Labs 与 Elastic 联合开发，Elastic 出专职工程师，插件对全体 Grafana 用户开放。读完你会明白这次合作背后的产品哲学——为什么 Grafana 明知会和 Elastic 的 Kibana 正面竞争，仍要把 Elasticsearch 做成最好的数据源之一；也会知道接下来能期待的具体能力，以及去哪里提需求。

---

我在之前多次谈到过，Grafana Labs 有一条「大帐篷（big tent）」哲学。我们相信，用户应该自己决定自己的可观测性策略、自己选工具；Grafana 的职责是把他们的数据汇聚起来、让人看懂，无论数据在哪里。

落到实践上，这意味着我们要支持用户真正热爱的那些数据源。Elasticsearch 是能在 Grafana 中可视化最流行的数据平台之一，所以我们很高兴地宣布：我们将与 Elastic 合作，为 Grafana 打造一个**官方**的 Elasticsearch 插件。

正如 Elastic CEO Shay Banon 所说：「我们很高兴宣布这项合作，并向用户承诺：他们将在 Elasticsearch 的完整功能范围内，获得 Elasticsearch 与 Grafana 的最佳体验，而 Elastic 一侧会有专门的工程投入。」

来自 Grafana Labs 和 Elastic 的工程师将共同充实现有的 Elasticsearch 插件。这个集成对所有 Grafana 用户以及 Grafana Labs 客户开放。

回看 2013 年，Grafana 项目由 Torkel Ödegaard 创建，起点是 Elasticsearch 平台前端 Kibana 3 的一个 fork。Torkel 后来与 Anthony Woods 和我一起创办了 Grafana Labs，他说 Kibana「问世时是革命性的，我就是爱上了它把做 dashboard 变得如此简单这一点」。于是他着手在此基础上继续前进，打造一个面向时间序列和图表的 dashboard 工具。Elastic 决定让 Kibana 的使命仅限于可视化 Elasticsearch 里的数据，而 Grafana 则被建成支持多种数据源的可视化工具。从那时起，这份数据源清单不断扩大，从 Graphite、Prometheus 到 GitLab、Splunk——当然也包括 Elasticsearch。

> 💡 **译注**：这段历史解释了为什么「合作」不等于「和解」。Grafana 与 Kibana 的分叉点不在渲染能力，而在**查询模型**：Kibana 只需要把一种查询 DSL 翻译成可视化，Grafana 必须为每种数据源维护一层「查询 → 时间序列」的适配器。这条多数据源抽象是 Grafana 的立身之本，也意味着 Elasticsearch 插件的质量直接决定 Elastic 用户看到的 Grafana 是否好用——反过来，插件做得好，Elasticsearch 也就多了一个统一观测入口。让上游厂商投入工程师维护自己的数据源，是这类「前端 + 多后端」项目最经济的分工方式。

选择与互操作是我们「大帐篷」的核心信条，它们也将指导 Elasticsearch 插件的联合开发。我们期待与 Elastic 团队一起，加入更多聚合、更广的查询语言支持，以及 rollup 这类节省空间的结构，还有其他能帮到用户的功能。我们一直在留意社区在 [Grafana 论坛](https://community.grafana.com/c/support/elasticsearch/14)和 [GitHub issue](https://github.com/grafana/grafana/issues?q=is%3Aissue+is%3Aopen+sort%3Acomments-desc+label%3Adatasource%2FElasticsearch+)里提出的各种想法——来加入讨论，告诉我们你的想法。

---

## 总结

- **这是一次维护责任的外包，不是功能发布的新闻稿**：真正的变化是 Elastic 出人参与插件开发，此前这活儿主要压在 Grafana 一侧。
- **合作与竞争可以并存**：Kibana 和 Grafana 在 dashboard 层面对打，但 Elasticsearch 用户越多地用 Grafana 看数据，对 Elastic 越有利。
- **路线图要按「缺什么」读**：更多聚合、更广的查询语言、rollup 支持——这三项恰好是社区长期抱怨的 Elasticsearch 数据源能力短板。
- **官方插件 ≠ 只支持官方版本**：公告说的是 enrich 现有的 Elasticsearch 插件，现有用户的查询和面板不会被推倒重来。
- **想影响方向就去论坛和 issue**：文中明确把 community.grafana.com 与 `datasource/Elasticsearch` 标签的 issue 作为需求来源。
- 一句话：Grafana 把「大帐篷」从口号变成了排期——让厂商自己来维护自家数据源的深度。
