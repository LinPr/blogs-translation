# 用全新的 Grafana 插件，在 Grafana Cloud 中把 Humio 日志与其他数据源一起可视化

> 原文标题：Visualize Humio logs alongside your other data sources in Grafana Cloud with the new plugin for Grafana
> 原文链接：https://grafana.com/blog/visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana/
> 发布日期：2021-06-04

---

## 核心要点

- Grafana Cloud 新增 Humio 数据源插件，可在插件页一键安装到指定 Grafana 实例，把 Humio 日志拉进与其他数据源同一个 dashboard。
- 原有可组合栈已覆盖 Prometheus / Graphite 指标、Loki 日志、Tempo 链路，插件把 Humio 日志作为又一个并列的数据源接进来。
- 插件支持 Grafana 全部 panel 类型、完整的 Humio 查询语言，并支持变量（做面板模板）和 annotation（在图上标注事件）。
- 免费套餐额度：10,000 条 Prometheus 或 Graphite 序列、50GB 日志、500VUh k6 测试、14 天保留、合成监控、最多 3 名成员。
- 挪威媒体集团 Schibsted 的案例：Humio 负责实时搜索与告警，Grafana 负责给业务方和应用 owner 出统一视图。

## 导读

这篇是 Humio 数据源插件的发布公告，回答的是「日志已经在 Humio 里了，还有没有必要进 Grafana 看」。结论是两套界面各管一段：Humio 继续做实时搜索与告警，Grafana 承担面向业务方和应用 owner 的统一 dashboard。读完你会知道插件怎么装、支持到什么程度（panel 类型、查询语言、变量、annotation），以及免费额度的具体数字——这些决定了它是能直接上生产的方案，还是只够做个评估。

---

能纵览全局、并在彼此割裂的数据之间即时切换，是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana&plcmt=in-text) 提供的核心价值之一。我们这个可组合的可观测性平台把 Prometheus 和 Graphite 的指标、Loki 的日志、Tempo 的链路与 Grafana 集成在一起——同时也允许你并行地从任意其他数据源接入数据。

有了全新的 [Humio](https://www.humio.com/) Grafana 数据源插件，你可以把 Humio 的日志数据加进这份清单。Humio 的日志管理平台是专门为让 DevOps、ITOps 和安全团队能够实时聚合、搜索、告警和可视化大规模分布式数据而构建的。与 Grafana 的集成让 Humio 用户能轻松地用 Humio 数据（以及其他任意数量的数据源）创建 Grafana dashboard，跨部门共享，从而快速解决问题。

## 开始使用 Grafana Cloud

Grafana Cloud 是开始观测指标、日志、链路和 dashboard 最简单的方式。当你[注册一个 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user?pg=visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana&plcmt=in-text)，以下这些永久免费：

- 10,000 条 Prometheus 或 Graphite 指标序列
- 50GB 日志
- 500VUh 的 k6 测试额度
- 指标与日志 14 天保留期
- 合成监控（Synthetic monitoring）
- 最多 3 名团队成员的使用权限

账号自带 [Grafana Cloud Pro](https://grafana.com/products/cloud/pricing/?pg=visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana&plcmt=in-text) 的 14 天免费试用，其中包含更高的存储上限，以及一系列以团队协作为核心的高级功能，例如更长的数据保留期、高级认证、报表和用量洞察。14 天结束后，你可以决定是否付费继续使用升级后的 Pro 方案，或者自动转为免费方案。

要注册 Grafana Cloud 账号：

1. 打开 [https://grafana.com/products/cloud/](https://grafana.com/products/cloud/?pg=visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana&plcmt=in-text)
2. 点击横幅上的 Start for free。
3. 按提示完成账号设置，并进入 [Cloud Portal](https://grafana.com/docs/grafana-cloud/cloud-portal/?pg=visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana&plcmt=in-text)。

## 安装 Humio 插件

Grafana [插件库](https://grafana.com/grafana/plugins?pg=visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana&plcmt=in-text)中有 40 多个数据源插件，覆盖众多流行的数据存储、云服务和应用程序，全部支持一键安装到 Grafana Cloud。

1. 在浏览器中打开官方 [Grafana Plugins 页面](https://grafana.com/plugins?pg=visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana&plcmt=in-text)，找到 [Humio 插件](https://grafana.com/grafana/plugins/humio-datasource/?pg=visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana&plcmt=in-text)。
2. 点击该插件，然后点击 Installation 标签页。
3. 在 Installation 标签页的 For 字段里，点击你要安装插件的那台 Grafana 实例的名字。

Grafana Cloud 会自动处理插件安装。

你可以在文档中了解更多[Grafana Cloud 入门](https://grafana.com/docs/grafana-cloud/getting-started/gs-visualize/?pg=visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana&plcmt=in-text)的信息。

## Humio + Grafana

Humio 自有一套可定制的 dashboard，而 Grafana 提供的是跨整个组织一致的数据可视化，并且允许你通过插件把自己选的各类技术和工具集成进来。对于需要分析和查看来自多个数据源 dashboard 的业务用户来说，这意味着清晰和易理解。

装好 Humio 插件之后，你可以用所有支持的 panel 类型创建任意 Grafana dashboard，并使用 Humio 查询语言的全部能力从 Humio 取回结果，在 Grafana 中呈现。这一切都可以在 Grafana 界面内完成。

![插件并不搬运数据，只是把 Humio 加进 Grafana 的数据源列表：查询仍在 Humio 侧执行，Grafana 负责把结果与指标、链路放进同一组 panel。](/images/posts/grafana/671-visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana/01-humio-datasource-layers.svg)

新插件还支持在编写 Humio 查询时使用变量，这使得你可以创建模板，在构建多个相似 dashboard panel 时省下时间。对 annotation 的支持则让 dashboard 能够以不熟悉数据格式的查看者也能轻松理解的方式，纳入对重要事件和数据的说明。

Schibsted 是挪威的一家媒体集团，其 DevOps 与安全团队用 Humio 为他们的应用和支撑性基础设施提供日志管理，并选择 Grafana 作为整个业务线的标准 dashboard 工具。Schibsted 内部的 Humio 平台团队使用 Humio 界面做实时搜索，并创建在满足特定条件、超过阈值时触发告警的查询。然而，当团队需要向业务用户和应用 owner 提供汇总 dashboard 时，Grafana 就是答案。

> 💡 **译注**：这里的分工值得注意——Humio 留存的是「能被实时搜索与告警的原始日志」，Grafana 留存的是「查询结果的呈现方式」，两者之间传的只是查询和结果集，不是全量日志。这也是为什么插件安装只需在 Grafana 侧点三下：数据面完全没变，变的只是可视化入口。反过来说，Humio 的保留期、查询开销、权限模型仍然独立于 Grafana，dashboard 变好看不代表底层成本会变低。

「作为一家企业，我们从 Humio 和 Grafana 这类能互操作的工具中看到了巨大价值，」Schibsted 高级站点可靠性工程师 Jeremy Banzhaf 说。「这让我们能把所有相关 dashboard 放在一处，给用户一致的外观和感觉，帮助他们从日志、指标和其他来源中快速获得业务洞察。有了这个新插件，我们可以直接在 Grafana 里使用 Humio 的全部日志数据，既能作为定制日志，也能作为即时生成的指标。这让 Humio 的洞察能与『单一窗格』中的其他数据相互关联，使我们能把数据变成业务用户一眼就能看懂的信息。」

## 结语

如果你已经在把 Grafana 作为所有业务 dashboard 的标准化工具，这个插件让你能把 Humio 无缝纳入可以在 Grafana 中可视化的工具与数据源集合。想了解更多关于 Humio Grafana 数据源插件的信息，请见[插件页面](https://grafana.com/grafana/plugins/humio-datasource/?pg=visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana&plcmt=in-text)。

如果你是 Grafana 新手，可以看看 [Grafana Cloud](https://grafana.com/products/cloud/?pg=visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana&plcmt=in-text)——我们面向指标、日志和链路的完全可组合的可观测性栈；以及为大型组织定制的自托管 [Grafana Enterprise Stack](https://grafana.com/products/enterprise/?pg=visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana&plcmt=in-text)，在你的基础设施上提供可扩展且安全的指标、日志与 Grafana。[你可以从这里开始](https://grafana.com/get/?pg=visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana&plcmt=in-text)。

---

## 总结

- **插件改变的是入口，不是数据面**：日志仍留在 Humio，查询仍在 Humio 执行，Grafana 只负责发起查询并渲染结果，所以接入成本极低，但 Humio 的保留期与查询成本也不会因此下降。
- **能力覆盖到位**：全部 panel 类型、完整 Humio 查询语言、变量与 annotation，这几项决定了它能替代 Humio 自带 dashboard 的大部分展示场景，而不是只能贴个静态图。
- **适合的场景是「统一视图」而非「替代日志平台」**：Schibsted 的做法是 Humio 管实时搜索与告警、Grafana 管面向业务方的汇总，这个分工比试图用一端做完两端更实际。
- **免费额度是评估标尺**：10,000 序列、50GB 日志、14 天保留、3 名成员——团队规模或日志量一旦超出，就要把 Pro 的成本算进选型。
- 一句话：Humio 负责「查得到」，Grafana 负责「看得懂」，插件把这两件事接在了一起。
