# Grafana 8.5 新特性：如何从 traces 一键跳到 Splunk 日志

> 原文标题：New in Grafana 8.5: How to jump from traces to Splunk logs
> 原文链接：https://grafana.com/blog/new-in-grafana-8-5-how-to-jump-from-traces-to-splunk-logs/
> 发布日期：2022-05-10

---

## 核心要点

- Grafana 8.5 起，trace to logs 的日志后端从「只有 Loki」扩展到 Splunk，Tempo / Zipkin / Jaeger 的 trace 都能跳。
- 跳转靠的是自动生成的查询链接：trace 视图里点日志图标，会在 Grafana 中打开一个 Splunk 标签页。
- 该查询的时间范围会被偏移 **1,000 毫秒（1 秒）**，这是 Splunk 在 Grafana 里构造合法查询的硬性要求；副作用是可能需要手动放宽时间范围才能看到结果。
- 查询条件既可按 trace ID 和/或 span ID 过滤，也可叠加日志里的任意 tag 与元数据（如 `job`、`color=white`）。
- Splunk 里 `Select` 出来的字段会以 **Detected** 字段形式出现在 trace to logs 视图中，可直接按 key 或 value 查询；`host`、`source`、`sourceType` 是每条日志都带的默认字段。

## 导读

traces 能告诉你「错在哪一段调用」，但回答不了「为什么错」——后者通常藏在日志里。Grafana 早就支持从 trace 跳到 Loki 日志，8.5 把这根线接上了 Splunk，对那些「数据深度押在 Splunk 上」的团队意义最大。这篇是操作向短文：先讲清为什么需要这条链路，再用六个步骤演示怎么开、怎么配、怎么按 trace ID / span ID 和自定义字段过滤，最后两个坑（1 秒偏移、时间范围要放宽）都写在了步骤里。

---

[Grafana 8.5](https://grafana.com/blog/2022/04/21/new-in-grafana-8.5-updated-panels-new-rbac-features-simplified-reporting-and-more/?pg=new-in-grafana-8-5-how-to-jump-from-traces-to-splunk-logs&plcmt=in-text) 的发布，标志着「从 traces 直接跳到 Splunk 日志」这条能力开始可用。这是一次不小的跨越：无论你的 traces 来自 Tempo、Zipkin 还是 Jaeger，现在都能在 traces 视图里，直接从 trace 拉到更多第三方日志数据。此前，Grafana 的 trace to logs 只覆盖 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 日志；随着这个新特性的引入，Splunk 日志提供的深度洞察现在只隔一次点击。

> 💡 **译注**：为什么「从 trace 跳到日志」这件事值得单独做一个特性？因为 trace 和 log 的关联键不同：trace 有 trace ID / span ID 这种全局唯一的结构化标识，而日志是自由文本。Grafana 的做法是让用户在日志查询里注入这两个 ID 作为过滤条件，从而把「自由文本」变成「可按请求定位的证据」——这也是为什么下文的配置里必须先声明 trace ID 字段名和 span ID 字段名。

## 为什么要从 traces 链接到 Splunk 日志？

traces 告诉你「发生了什么」，更准确地说，是请求路径上哪一段导致了错误。但如果还能进一步把线索串起来，理解「为什么会发生」，会怎样？这个特性正是为此而生——它告诉你事故为什么发生、什么时候发生。所以两者结合起来，trace to logs 的能力非常强大。

Grafana 处理海量日志的方式既简单又有力：它允许你按 trace ID 和/或 span ID 过滤日志，此外还能按日志中可能包含的任何其他 tag 和元数据过滤。

这是一个客户呼声很高的特性，尤其是那些数据深度绑定在 Splunk 上的客户；现在这些用户可以把这种能力加进他们在 Grafana 里「一站式」的工作方式中。

关于 Splunk Enterprise 插件的更多信息（该插件面向拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可的客户提供），请查看 [Splunk 解决方案页面](https://grafana.com/solutions/splunk/visualize/?pg=blog&plcmt=body-txt)或[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=Splunk&pg=blog&plcmt=body-txt)。

## 如何从 traces 跳到 Splunk 日志

与 Loki 的 trace to logs 特性很像：如果你在数据源里启用了针对 Splunk 的 trace to logs（见下文「快速开始」），Grafana 会自动生成一个查询链接；在 trace 视图中点击它，就会在 Grafana 里打开一个 Splunk 标签页。

下图是这条跳转链路：

![trace to logs 的跳转链路：Grafana 用 span 上的 trace ID / span ID 拼出 Splunk 查询，并把时间范围整体偏移 1 秒后打开新的标签页。](/images/posts/grafana/921-new-in-grafana-8-5-how-to-jump-from-traces-to-splunk-logs/01-trace-to-logs.svg)

这个查询的时间会偏移 1,000 毫秒（即 1 秒），这是在 Grafana 中构造一个合法的 Splunk 查询所必需的。它能让结果返回得更快，但也意味着你可能需要在界面上把时间范围调到更长的时间区间，才能看到相关结果（更多细节见下方说明）。

与 Loki 日志一样，这个 trace to Splunk 日志的功能也体现在 URL 里，因此查询可以被保存和分享。

## 快速开始

如果你已经装好了某个 tracing 系统，并且配置好了 Splunk 数据源，那么只需做下面几件事：

1. 进入 **Configuration**，选择你的 **Trace data source**。

2. 在 traces 设置页找到 **Trace to logs** 区域。在 **Data source** 下拉菜单中选择你已配置的 Splunk 数据源。加上数据中存在的 tag（例如图中所示的 `job`），按需要打开按 trace ID 和/或 span ID 过滤的开关，并在此处调整其他任何你想改的设置。然后点击 **Save & test**。

3. 接着，在 Explore 中选择 **Service name**，运行查询以查看 trace 视图。

4. 在 trace 视图中点击 **Log link** 图标。

5. 如果你想搜索 Splunk 日志 [`_raw`](https://grafana.com/docs/plugins/grafana-splunk-datasource/latest/?pg=new-in-grafana-8-5-how-to-jump-from-traces-to-splunk-logs&plcmt=in-text) 列中包含的某些元数据（例如 `color=white`），可以直接在查询搜索区按这些键值对查询，或者只搜索数据中的特定字符串。记得调整时间范围以拿到你想要的数据。

6. 你在 Splunk 中设置的 **Select** 字段，会以 **Detected** 字段的形式出现在 Grafana 的 trace to logs 视图中；你可以直接按 key 和/或 value 查询它们。默认字段 `host`、`source` 和 `sourceType` 会出现在每一条日志事件中。

祝 trace to logging 玩得愉快！

想进一步了解 [Grafana 8.5 的最新特性](https://grafana.com/blog/2022/04/21/new-in-grafana-8.5-updated-panels-new-rbac-features-simplified-reporting-and-more/?pg=blog&plcmt=body-txt)，也可以看看我们的 [Grafana 8.5 新特性文档](https://grafana.com/docs/grafana/next/whatsnew/whats-new-in-v8-5/?pg=blog&plcmt=body-txt)。

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，包含不限量的 metrics、logs、traces 与用户、长期保留，以及一个 Enterprise 插件。*

---

## 总结

- **价值在「为什么」，不在「在哪里」**：trace 定位到出错的那一段调用，日志补上当时的上下文，两者叠加才是完整的排障闭环。
- **关联的桥梁是两个 ID**：Grafana 自动把 trace ID / span ID 注入 Splunk 查询，因此配置时必须先在 Trace to logs 里声明这两个字段，否则生成的查询无从过滤。
- **两个必须记住的坑**：查询的时间范围被 1 秒偏移切过，界面上的区间要放宽；跳转后的 Splunk 标签页默认区间可能偏窄，看不到结果先别怀疑配置。
- **可分享性靠 URL**：与 Loki 版本一致，跳转后的查询完整反映在 URL 中，排障结论可以连同链接一起发给同事。
- **前置条件明确**：Splunk Enterprise 插件只对 Grafana Cloud 账号或 Grafana Enterprise 许可开放，纯 OSS 环境走不通这条路。
