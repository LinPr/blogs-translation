# 一场关于 Grafana Labs 与 New Relic 新合作的对话

> 原文标题：A conversation about Grafana Labs’ new partnership with New Relic
> 原文链接：https://grafana.com/blog/a-conversation-about-grafana-labs-new-partnership-with-new-relic/
> 发布日期：2020-08-11

---

## 核心要点

- 合作的核心是「Grafana 不绑定数据库」这一立场：Grafana Labs CEO Raj Dutt 直言，组织的可观测性数据在哪儿，就应该从哪儿把它拉进来看。
- 对开源 Grafana 用户，New Relic 的 Telemetry Data Platform 成为又一种可查的数据源，走的是 Grafana 内置的 PromQL 支持。
- 对 Grafana Enterprise 客户，走的是原生 NRQL 插件——即 2020 年 7 月那版改进过的 New Relic 插件。
- New Relic 客户可申请 30 天 Grafana Enterprise 免费试用，用 NRQL 或 PromQL 两种方式查同一份数据。
- 双方都把原生 Prometheus 支持当作关键粘合剂：Prometheus 已是 Grafana 用户中最流行的指标数据库，而 Grafana 是 Prometheus 事实上的可视化层。

## 导读

这篇是一则合作公告，但它的信息量藏在两位 CEO 的对谈里：New Relic 为什么要把「和 Grafana 配合好用」当成一等公民需求，Grafana 为什么把这次合作讲成「Prometheus 又多了一个好后端」而不是「又多接了一家厂商」。读完你能分清两条接入路径（PromQL 与 NRQL）分别对应哪类用户、各自的前置条件，以及为什么两家公司都愿意为 Prometheus 站台——这背后是数据格式标准化带来的解耦。

---

在帮助用户统一并语境化其全部可观测性数据的过程中，Grafana 是完全不绑定数据库的。「我们相信，组织把数据从它所在的地方全部拉进来，才能得到最好的全局视图，」Grafana 背后的公司 Grafana Labs 的 CEO Raj Dutt 说。而截至本周，「我们非常兴奋：这份数据现在也包括 New Relic，供开源 Grafana 用户使用。」

为了宣布这项新合作，Dutt 和 New Relic CEO Lew Cirne 在 Zoom 上聊了一场：为什么联手，以及这对两个社区意味着什么。

「几乎所有客户都爱 Grafana。它无处不在，在我们的客户群里，也在客户群之外，」Cirne 说。「所以当我们决定把 Telemetry Data Platform 做成一等产品时，我们就知道它必须能和 Grafana 配合得很好。我们把它定成了发布时的核心要求。于是我们去联系了 Raj 和团队。我们要确保 Grafana 团队认为这套集成和我们提供的能力是靠谱的。很高兴事实正是如此。」

具体到落地层面，这意味着 [Grafana 成为 New Relic Telemetry Data Platform 的前端](https://blog.newrelic.com/product-news/grafana-dashboards-prometheus-telemetry-data-platform/)。反过来说，开源 Grafana 用户现在可以用内置的 PromQL 支持，让 Grafana 与 Telemetry Data Platform 对话。而对 Grafana Enterprise 客户，还有一个原生的 [NRQL 插件](https://grafana.com/blog/2020/07/22/introducing-the-new-and-improved-new-relic-plugin-for-grafana/?pg=a-conversation-about-grafana-labs-new-partnership-with-new-relic&plcmt=in-text)。

所有 New Relic 客户都可以[申请 Grafana Enterprise 的 30 天免费试用](https://newrelic.com/grafana-enterprise-trial)——除了面向大型组织专门构建的可扩展性与安全能力，它还包含数十家商业厂商的数据源集成——然后用 NRQL 或 PromQL 任一种方式对接 New Relic。

> 💡 **译注**：为什么同一份 New Relic 数据会有两条查询路径？因为两者的落点不同。PromQL 路径走的是 New Relic 对外暴露的 Prometheus 兼容端点，Grafana 侧只需要一个内置的 Prometheus 数据源，无需装插件，代价是只能看到按 Prometheus 模型暴露出来的那部分指标。NRQL 路径走的是 New Relic 自己的查询语言，表达能力更贴 New Relic 的原始数据模型（事件、Span、日志都能查），但必须用 Grafana Enterprise 的插件。换句话说，开源用户拿到的是「能看」，企业用户拿到的是「能按 New Relic 的方式看全」。

对 New Relic 和 Grafana Labs 双方来说，原生的 [Prometheus](https://grafana.com/oss/prometheus/?pg=a-conversation-about-grafana-labs-new-partnership-with-new-relic&plcmt=in-text) 支持都是这次合作的关键一环。「Prometheus 现在是 Grafana 用户中最流行的指标数据库，而 Grafana 是 Prometheus 事实上的可视化软件，」Dutt 说。「所以最令人兴奋的一点是，New Relic 成了又一个很不错的 Prometheus 后端，让开发者在把 Prometheus 数据存到哪儿这件事上有了选择。还有一批其他开源工具原生支持 Prometheus，比如 Timescale 和 InfluxDB，以及包括我们自己的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=a-conversation-about-grafana-labs-new-partnership-with-new-relic&plcmt=in-text) 产品在内的其他云厂商。所以 Prometheus 确实已经成了事实标准，而我认为这对 Prometheus 社区是好事，因为 New Relic 支持原生 Prometheus API。」

想读 Dutt 与 Cirne 关于可观测性、开源以及后续规划的更多对话，[去 New Relic 博客看完整 Q&A](https://blog.newrelic.com/product-news/grafana-new-relic-observability-for-all/)。

---

## 总结

- **这次合作的实质是把 Grafana 的「数据源中立」再往前推一格**，而不是 Grafana 与 New Relic 做了深度绑定；Grafana 仍然是那个只负责查询与可视化的前端。
- **两条路径要分清**：PromQL 走 New Relic 的 Prometheus 兼容端点，开源版即可用；NRQL 走原生插件，属于 Grafana Enterprise。选哪条取决于你要查的是指标还是 New Relic 的全量数据模型。
- **Prometheus 兼容性是双方能合作的技术前提**：正因为 New Relic 暴露了原生 Prometheus API，Grafana 才不需要为它写专用逻辑就能「先连上」。
- **商业动机也别忽略**：对 New Relic 是「客户已经在用 Grafana，我们必须配合好」；对 Grafana Labs 是 Enterprise 试用的获客入口。
- 一句话：公告很短，但它标出了 2020 年可观测性市场的一个共识——存储可以多家，查询与可视化层要统一。
